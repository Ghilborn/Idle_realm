"""Sheets of the female beggar outfit: coarse sackcloth (seamless), a sheet with the dirt rising from its hem (skirt, cape, sleeves), patch cloths, cords and cloth strips.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/beggar_tex.py -- "<FOLDER>/source/tex" [sheet ...]
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as K
from texkit import fbm, lerp, noise, normal_map, sstep

A = sys.argv[sys.argv.index("--") + 1:]; D = A[0]; ONLY = A[1:]; os.makedirs(D, exist_ok=True)
PAL = json.load(open(os.path.join(os.path.dirname(D.rstrip("/\\")), "palette.json"), encoding="utf-8"))
C = {k: np.array(v, float) for k, v in PAL.items()}
want = lambda n: not ONLY or n in ONLY
SACK, UNDER, BROWN, GREY, DARK, ROPE = C["MAIN"], C["HIDE"], C["WOOL"], C["WOOL2"], C["LEATHER"], C["GOLD"]
DIRT = np.array([0.200, 0.160, 0.122])


def threads(h, w, py, px, seed):
    """plain weave with uneven threads: height 0..1, and streaks along the threads"""
    y, x = np.mgrid[0:h, 0:w]; a = np.sin(x * np.pi / px) ** 2; b = np.sin(y * np.pi / py) ** 2; o = (x // px + y // py) % 2
    return np.where(o > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)), noise(h, w, 0.9, seed, 50) * (o == 0) + noise(h, w, 50, seed + 1, 0.9) * (o > 0)


def put(name, c, th, sl, rough=0.93):
    h, w = th.shape; K.write(D, name, c, normal_map(th + 0.22 * sl, 1.5), 0.62 + 0.38 * th, np.full((h, w), rough), np.zeros((h, w)))


def sack():
    """seamless, 0.5 m a side"""
    n = 2048; th, sl = threads(n, n, 8, 8, 20); big = fbm(n, n, 200, 22, 4); mid = fbm(n, n, 52, 26, 3)
    c = SACK * (1 + 0.46 * (th - 0.55) + 0.045 * sl + 0.075 * big + 0.035 * mid)[..., None]; c = lerp(c, DIRT * (1 + 0.6 * (th - 0.5))[..., None], 0.30 * sstep(0.7, 2.6, big)); put("bsack", c, th, sl)


def hem():
    """two rows of 0.5 m high: v 0 .. 0.5 the darker under-layer, v 0.5 .. 1 the upper cloth, each with dirt that fades out upward from its hem; 1.4 m round"""
    h, w = 1024, 4096; out, T, S = [], [], []
    for i, (base, k0) in enumerate(((UNDER, 0.62), (SACK, 0.52))):
        th, sl = threads(h, w, 4, 6, 40 + 9 * i); big = fbm(h, w, 130, 42 + 9 * i, 4); mid = fbm(h, w, 34, 45 + 9 * i, 4); st = noise(h, w, 120, 47 + 9 * i, 9); V = (np.arange(h)[:, None] + 0.5) / h * 0.5
        t = 0.46 * (th - 0.55) + 0.045 * sl + 0.070 * big + 0.030 * st; c = base * (1 + t)[..., None]
        k = k0 * sstep(0.27, 0.0, V + 0.028 * big + 0.010 * mid + 0.012 * st) ** 1.2 + 0.16 * sstep(0.9, 2.6, mid + 0.3 * big); out.append(lerp(c, DIRT * (1 + 0.7 * t)[..., None], np.clip(k, 0, 0.75))); T.append(th); S.append(sl)
    put("bhem", np.vstack(out), np.vstack(T), np.vstack(S))


def patch():
    """four cloths, 0.25 m a side each: brown and grey below, sack-brown and dark brown above; darker toward their edges only in the garment"""
    n = 512; q = []
    for i, base in enumerate((BROWN, GREY, SACK * [0.90, 0.86, 0.82], UNDER * [0.98, 0.93, 0.88])):
        th, sl = threads(n, n, 5, 5, 80 + 7 * i); big = fbm(n, n, 70, 82 + 7 * i, 4); q.append((base * (1 + 0.40 * (th - 0.55) + 0.10 * sl + 0.07 * big)[..., None], th, sl))
    j = lambda k: np.vstack([np.hstack([q[0][k], q[1][k]]), np.hstack([q[2][k], q[3][k]])]); put("bpatch", j(0), j(1), j(2))


def cord():
    """strips along u, 2048 x 512: rope (v 0 .. 0.25), torn cloth strip (0.25 .. 0.5), dark thread (0.5 .. 0.625), pale loose threads (0.625 .. 0.75), dark wood crack (0.75 .. 1)"""
    w = 2048; c, H = np.zeros((512, w, 3)), np.zeros((512, w))
    b, f = K.rope(128, w, 64, 1); n = noise(128, w, 1.0, 60, 7); g = noise(128, w, 22, 61); H[:128] = b * (0.82 + 0.18 * f) + 0.05 * n; c[:128] = ROPE * (1 + 1.05 * (b - 0.70) + 0.16 * (f - 0.5) + 0.12 * n + 0.05 * g)[..., None]
    th, sl = threads(128, w, 8, 8, 64); e = np.abs((np.arange(128)[:, None] + 0.5) / 64 - 1) + 0.04 * noise(128, w, 3, 66); fold = 0.5 + 0.5 * np.sin((np.arange(128)[:, None] / 128 * 3.0 + 0.12 * noise(1, w, 60, 67)) * 2 * np.pi)
    c[128:256] = SACK * 0.93 * (1 + 0.55 * (th - 0.55) + 0.12 * sl + 0.22 * (fold - 0.5) + 0.05 * noise(128, w, 26, 68) - 0.40 * sstep(0.80, 1.0, e))[..., None]; H[128:256] = 0.5 * th + 0.5 * fold - 0.5 * sstep(0.8, 1, e)
    for y0, base, s in ((256, DARK, 70), (320, ROPE * 1.12, 74)):
        b, f = K.rope(64, w, 32, 1); c[y0:y0 + 64] = base * (1 + 0.6 * (b - 0.7) + 0.15 * noise(64, w, 1.0, s, 6))[..., None]; H[y0:y0 + 64] = 0.6 * b
    c[384:] = np.array([0.085, 0.055, 0.035]) * (1 + 0.1 * noise(128, w, 3, 77))[..., None]; H[384:] = 0.3
    K.write(D, "bcord", c, normal_map(H, 9.0), np.ones((512, w)), np.full((512, w), 0.90), np.zeros((512, w)))


if __name__ == "__main__":
    K.set_palette(PAL)
    for n, f in (("bsack", sack), ("bhem", hem), ("bpatch", patch), ("bcord", cord), ("wood", lambda: K.wood(D)), ("linen", lambda: K.linen(D))):
        if want(n):
            f()
    print("TEX PASS")
