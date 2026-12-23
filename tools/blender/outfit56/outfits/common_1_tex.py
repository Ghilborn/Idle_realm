"""Own sheets of the common_1 outfit: shirt (stained linen), denim (worn blue trousers, laid out round one leg), kerchief (rust print, laid out from the crown), collar
(embroidered neckline and shield panel), gleather (glove and patch leather); and the shared tiles it uses.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_1_tex.py -- <tex dir> <palette.json> [sheet ...]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *


def weave_h(N, p):
    yy, xx = np.mgrid[0:N, 0:N]; a = np.sin(xx * np.pi / p) ** 2; b = np.sin(yy * np.pi / p) ** 2; o = (xx // p + yy // p) % 2
    return np.where(o > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a))


def shirt(d):
    """seamless, 1 m a side: cream linen, soft hanging folds, washed-in dirt"""
    N = 2048; c = np.array([0.690, 0.612, 0.485]); th = weave_h(N, 4)
    sl = noise(N, N, 0.8, 900, 45) + noise(N, N, 45, 901, 0.8); drape = noise(N, N, 190, 902, 15) + 0.6 * noise(N, N, 120, 903, 32); dirt = np.maximum(fbm(N, N, 120, 904, 4) - 0.25, 0); streak = np.maximum(noise(N, N, 100, 905, 26) - 0.5, 0); soft = fbm(N, N, 60, 906, 3)
    t = 0.30 * (th - 0.5) + 0.025 * sl + 0.045 * drape + 0.05 * soft - 0.10 * dirt - 0.09 * streak
    col = ramp(c * np.array([0.50, 0.44, 0.36]), c, np.array([0.86, 0.80, 0.68]), t)
    write(d, "shirt", col, normal_map(0.35 * th + 0.05 * sl + 1.8 * drape, 1.5), np.clip(0.95 + 0.05 * drape, 0.7, 1), np.clip(0.87 - 0.02 * soft, 0.7, 1), np.zeros((N, N)))


def denim(d):
    """one leg unrolled: u 0 inside, 0.25 front, 0.5 outside, 0.75 back; v = (height - 0.30 m) / 1.0 m"""
    N = 2048; Y, X = np.mgrid[0:N, 0:N]; u = X / N; z = 0.30 + Y / N; c = np.array([0.118, 0.130, 0.162]); tw = np.sin(2 * np.pi * (X + Y) / 7) * 0.5 + 0.5
    def spot(u0, z0, su, sz):
        du = (u - u0 + 0.5) % 1 - 0.5; return np.exp(-(du / su) ** 2 - ((z - z0) / sz) ** 2)
    grain = noise(N, N, 1.0, 910, 26) + 0.8 * noise(N, N, 14, 911, 1.0); cloud = fbm(N, N, 70, 912, 4)
    wear = 0.95 * spot(0.27, 0.80, 0.105, 0.13) + 0.55 * spot(0.27, 0.56, 0.10, 0.10) + 0.85 * spot(0.78, 0.98, 0.10, 0.075) + 0.45 * spot(0.72, 0.66, 0.10, 0.10) + 0.45 * spot(0.5, 0.44, 0.35, 0.05) + 0.25 * spot(0.5, 0.95, 0.10, 0.12)
    wear = np.clip(wear * (0.72 + 0.26 * cloud + 0.09 * grain) + 0.05 * np.maximum(cloud, 0), 0, 0.85)
    fold = noise(N, N, 17, 913, 95) * (0.45 + 0.9 * sstep(0.66, 0.50, z)) + 0.7 * noise(N, N, 30, 914, 60)
    t = 0.18 * (tw - 0.5) + 0.05 * grain + 0.09 * cloud + 0.10 * fold
    col = lerp(ramp(c * 0.42, c, c * 1.9, t), ramp(np.array([0.17, 0.125, 0.085]), np.array([0.345, 0.265, 0.180]), np.array([0.50, 0.40, 0.28]), t), wear * 0.80)
    for u0 in (0.5,):                                              # outer seam: two rows of tan stitches beside a sunk line
        du = np.abs(u - u0) * 0.55; col *= (1 - 0.55 * np.exp(-(du / 0.0012) ** 2))[..., None]; st = np.exp(-((du - 0.005) / 0.0010) ** 2) * ((Y % 14) < 9); col = lerp(col, np.array([0.48, 0.36, 0.23]), 0.8 * st)
    write(d, "denim", col, normal_map(0.25 * tw + 0.05 * grain + 2.0 * fold, 1.7), np.clip(1 + 0.10 * np.minimum(fold, 0), 0.6, 1), np.clip(0.84 - 0.02 * grain, 0.6, 1), np.zeros((N, N)))


SHEET = 0.46                                                       # metres across the kerchief sheet; crown in the middle, distance from it = way along the cloth


def kerchief(d):
    r = np.random.default_rng(31); N = 2048; k = N / SHEET; pts = []

    def draw(st, w, h):
        def put(s0, f0, ang, local, th):
            a, b = np.cos(ang) * local[:, 0] - np.sin(ang) * local[:, 1], np.sin(ang) * local[:, 0] + np.cos(ang) * local[:, 1]; s = s0 + b; rr = 0.105 * np.sin(np.minimum(np.maximum(s, 0.012) / 0.105, np.pi / 2)); f = f0 + a / rr
            st.add(np.column_stack([N / 2 + k * s * np.sin(f), N / 2 - k * s * np.cos(f)]), th)
        t = np.linspace(0, 1, 40); q = np.linspace(0, 2 * np.pi, 50)
        petal = lambda L, W: np.column_stack([np.concatenate([W * np.sin(np.pi * t) ** 0.8, -W * np.sin(np.pi * t[::-1]) ** 0.8]), np.concatenate([L * t, L * t[::-1]])])
        for _ in range(6000):
            s = 0.215 * np.sqrt(r.random()); f = r.uniform(0, 2 * np.pi); rr = max(0.012, 0.105 * np.sin(min(s / 0.105, np.pi / 2))); P = np.array([rr * np.sin(f), rr * np.cos(f), s])
            if any(np.linalg.norm(P - o) < 0.026 for o in pts):
                continue
            pts.append(P); g = r.uniform(0, 2 * np.pi); m = r.integers(0, 5); th = 4.2
            if m == 0:                                             # a pair of leaves
                for e in (-0.42, 0.42):
                    put(s, f, g + e, petal(0.020, 0.0055), th); put(s, f, g + e, petal(0.011, 0.0018) + [0, 0.004], th * 0.7)
            elif m == 1:                                           # one leaf with its rib
                put(s, f, g, petal(0.024, 0.0070), th); put(s, f, g, petal(0.014, 0.0025) + [0, 0.005], th * 0.7)
            elif m == 2:                                           # drop
                put(s, f, g, petal(0.022, 0.0085) * [1, 1], th); put(s, f, g, np.column_stack([0.0030 * np.cos(q), 0.013 + 0.0035 * np.sin(q)]), th * 0.8)
            elif m == 3:                                           # flower of three
                for e in (0, 2.1, 4.2):
                    put(s, f, g + e, petal(0.0145, 0.0048), th)
            else:                                                  # sprig and dots
                put(s, f, g, np.column_stack([0.004 * np.sin(t * 4), 0.020 * t]), th * 0.8); put(s, f, g + 0.6, petal(0.013, 0.0042), th)
                put(s, f, g + 2.5, np.column_stack([0.010 + 0.0010 * np.cos(q), 0.0010 * np.sin(q)]), th)
        print("motifs", len(pts))
    embroidery(d, "kerchief", N, N, draw, [0.45, 0.150, 0.088], [0.66, 0.45, 0.21], "wool", 920)


def collar(d):
    """v 0..0.25: the neckline band, running along u; above it, at 4.8 px per mm: the shield panel, x from the middle at u = 0.25, z from 1.33 m at v = 0.27"""
    w, h = 2048, 1024

    def draw(st, w, h):
        scroll_band(st, 0, w, 128, 78, w / 12, 6.0)
        for y in (22, 234):
            st.add([[-8, y], [w + 8, y]], 5.0)
        px = lambda x, z: np.column_stack([512 + np.asarray(x) * 4800, 276 + (np.asarray(z) - 1.33) * 4000])
        for s in (1, -1):
            for i, z in enumerate(np.arange(1.372, 1.500, 0.0165)):
                xi, xo = slit_x(z), panel_x(z); x = 0.5 * (xi + xo); q = px([s * x], [z])[0]; rad = max(18, 0.40 * (xo - xi) * 4800)
                st.add(spiral(q[0], q[1], rad, 0.5 * np.pi + (i % 2) * np.pi, 1.3, s * (1 if i % 2 else -1)), [5.5, 5.5, 4]); leaf(st, q[0] + s * rad * 0.8, q[1] + 20, 0.8 * s, 34, 9)
            zz = np.linspace(1.352, 1.505, 60); st.add(px([s * (panel_x(z) - 0.0052) for z in zz], zz), 5.0)
    embroidery(d, "collar", w, h, draw, [0.47, 0.165, 0.100], [0.68, 0.47, 0.32], "wool", 930)


def slit_x(z):
    """half width of the neck slit at height z"""
    return float(np.interp(z, [1.405, 1.44, 1.50, 1.53], [0.0, 0.0125, 0.0300, 0.0360]))


def panel_x(z):
    """half width of the embroidered shield round it"""
    return float(np.interp(z, [1.350, 1.374, 1.44, 1.53], [0.0, 0.0350, 0.0420, 0.0560]))


def gleather(d):
    T._leather(d, "gleather", T.LEATHER * np.array([0.82, 0.86, 0.94]), 940, 0.07)


def leather(d):
    """the shared tile with less cloud, so gaiters and belts keep one brown"""
    T._leather(d, "leather", T.LEATHER, 200, 0.08)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; T.set_palette(json.load(open(a[1], encoding="utf-8"))); os.makedirs(a[0], exist_ok=True)
    fns = {f.__name__: f for f in (T.trim_sheet, leather, T.leather2, T.linen, T.hide, shirt, denim, kerchief, collar, gleather)}
    for n in a[2:] or fns:
        fns[n](a[0]); print("wrote", n, flush=True)
    print("TEX PASS")
