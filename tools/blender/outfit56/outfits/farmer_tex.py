"""Own textures of the farmer outfit (female): canvas, rust shirt linen, sack cloth, three leathers and the "seam" sheet of stitched strips.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/farmer_tex.py -- "<tex dir>" [canvas shirt sackcloth seam boot glove belt]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from texkit import *
from texkit import _leather

CANVAS = np.array([0.425, 0.325, 0.225]); SHIRT = np.array([0.565, 0.335, 0.235]); SACK = np.array([0.545, 0.435, 0.285])
BOOT = np.array([0.300, 0.205, 0.130]); GLOVE = np.array([0.400, 0.235, 0.135]); BELT = np.array([0.345, 0.175, 0.105]); THREAD = np.array([0.60, 0.50, 0.35]); LIN = np.array([0.66, 0.58, 0.46])


def twill(h, w, p, seed):
    """diagonal twill, threads p pixels wide: height 0..1"""
    Y, X = np.mgrid[0:h, 0:w]; d = 0.5 + 0.5 * np.sin(2 * np.pi * (X + Y) / (2 * p)); t = 0.5 + 0.5 * np.sin(2 * np.pi * (X - Y) / p)
    return 0.75 * d + 0.25 * t * d + 0.10 * noise(h, w, 0.8, seed, 5)


def plain(h, w, p, seed):
    Y, X = np.mgrid[0:h, 0:w]; a, b = np.sin(X * np.pi / p) ** 2, np.sin(Y * np.pi / p) ** 2; o = (X // p + Y // p) % 2
    return np.where(o > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)) + 0.12 * (noise(h, w, 0.8, seed, 50) * (o == 0) + noise(h, w, 50, seed + 1, 0.8) * (o > 0))


def cloth(d, name, base, th, seed, dirt, dirt_col, rub=0.10):
    """woven tile: thread relief, soft worn patches (lighter) and ground-in earth (toward dirt_col)"""
    N = len(th); big = fbm(N, N, 150, seed, 4); mid = fbm(N, N, 30, seed + 5, 3); cr = np.exp(-(np.abs(noise(N, N, 46, seed + 9, 20)) / 0.05)) * sstep(0.3, 1.6, noise(N, N, 80, seed + 10))
    c = ramp(base * 0.40, base, np.minimum(base * 1.50, 1), 0.45 * (th - 0.52) + rub * big + 0.05 * mid + 0.18 * cr); g = np.clip(sstep(0.3, 2.4, fbm(N, N, 95, seed + 20, 4)) * dirt, 0, 1)
    c = lerp(c, c * 0.45 + np.asarray(dirt_col) * (0.45 + 0.3 * th[..., None]), g); write(d, name, c, normal_map(th + 0.10 * mid, 1.3), np.clip(0.72 + 0.28 * th, 0, 1), np.clip(0.88 - 0.05 * mid, 0.65, 1), np.zeros((N, N)))


def canvas(d):
    cloth(d, "canvas", CANVAS, twill(2048, 2048, 8, 700), 701, 0.38, [0.27, 0.20, 0.13], 0.07)


def shirt(d):
    cloth(d, "shirt", SHIRT, plain(2048, 2048, 8, 730), 731, 0.50, [0.38, 0.27, 0.18], 0.07)


def sackcloth(d):
    cloth(d, "sackcloth", SACK, plain(2048, 2048, 8, 760), 761, 0.75, [0.30, 0.23, 0.12], 0.13)


def boot(d):
    _leather(d, "boot", BOOT, 780, 0.17)


def glove(d):
    _leather(d, "glove", GLOVE, 800, 0.13)


def belt(d):
    _leather(d, "belt", BELT, 820, 0.13)


def seam(d):
    """eight strips (rows b_vine .. b_stitch of parts.ROW, 1 u = 8 widths): 0 canvas fell seam, 1 canvas strap or hem, 2 shirt band, 3 plain belt leather, 4 boot leather with stitches, 5 linen edge, 6 sheath leather, pale
    stitches, 7 glove leather with stitches"""
    N = 2048; h = 256; C, H, R = np.zeros((N, N, 3)), np.zeros((N, N)), np.zeros((N, N)); Y, X = np.mgrid[0:h, 0:N]; y = np.abs((Y + 0.5) / 128 - 1)
    rows = [(CANVAS, "t", 9, (0.45,), 26, 0.075), (CANVAS, "t", 5, (0.70,), 64, 0.045), (SHIRT, "p", 8, (0.62,), 32, 0.06), (BELT, "l", 0, (), 0, 0), (BOOT, "l", 0, (0.60,), 30, 0.065), (LIN, "p", 8, (0.60,), 32, 0.06), (BELT, "l", 0, (0.55,), 30, 0.075), (GLOVE, "l", 0, (0.45,), 26, 0.075)]
    for i, (base, kind, p, st, n, wd) in enumerate(rows):
        f = fbm(h, N, 40, 850 + 7 * i, 4); g = noise(h, N, 2.2, 851 + 7 * i)
        if kind == "l":
            t = 0.15 * f + 0.05 * np.abs(g) - 0.50 * sstep(0.84, 1.0, y) + 0.16 * np.exp(-((y - 0.80) / 0.05) ** 2); z = 0.5 + 0.10 * np.minimum(np.abs(g), 1.6) - 0.35 * sstep(0.84, 1, y); r = 0.52 - 0.06 * f
        else:
            th = (twill if kind == "t" else plain)(h, N, p, 852 + 7 * i); t = 0.55 * (th - 0.55) + 0.11 * f + 0.20 * sstep(0.80, 0.97, y) - 0.22 * np.exp(-((y - (st[0] if st else 0)) / 0.16) ** 2) * (0.5 + 0.5 * noise(h, N, 6, 853 + 7 * i, 12)); z = 0.5 * th + 0.15 * f; r = 0.88 + 0 * f
        c = ramp(base * 0.36, base * 1.04, np.minimum(base * 1.6, 1), t)
        for q in st:                                               # stitches: slanted dashes with a dimple at each end
            u = (X * n / N) % 1; m = np.exp(-((y - q) / wd) ** 4) * sstep(0.10, 0.20, u) * sstep(0.86, 0.76, u); pit = np.exp(-((y - q) / (wd * 1.6)) ** 4) - m; tc = np.minimum(base * 1.55 + 0.04, 1) if i != 6 else np.array([0.62, 0.50, 0.34])
            c = lerp(c * (1 - 0.35 * np.clip(pit, 0, 1))[..., None], tc, 0.8 * m); z = z + 0.9 * m - 0.5 * np.clip(pit, 0, 1)
        k = slice(i * h, (i + 1) * h); C[k], H[k], R[k] = c, z, r
    write(d, "seam", C, normal_map(H, 2.2), np.ones((N, N)), np.clip(R, 0.3, 1), np.zeros((N, N)))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[0], exist_ok=True)
    for f in (canvas, shirt, sackcloth, seam, boot, glove, belt):
        if len(a) == 1 or f.__name__ in a[1:]:
            f(a[0])
    print("TEX PASS")
