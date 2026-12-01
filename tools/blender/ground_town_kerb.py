"""Kerb art for planted islands and main-street edges (town ground tier 3): two seamless strips on the 1/84 u voxel grid, 3 px a voxel,
cream-grey blocks in 2 courses (the approved tier-1 kerb): the top face (45 px wide = 15 voxels) and the side wall (36 px = 12 voxels high).
IslandKerb draws them as textured strips along the island curve (uv along the segment), so any curve is followed smoothly.

  blender -b --python tools/blender/ground_town_kerb.py -- A:/IdleRealm/<worktree>/assets/rendered/kerb
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

PX = 3
L = 36            # block length in voxels
NB = 3            # blocks per period
W = L * NB        # 108 voxels
KW, KH = 15, 12
PAL = [(0.827, 0.803, 0.749), (0.788, 0.776, 0.733), (0.847, 0.827, 0.776), (0.753, 0.745, 0.706), (0.808, 0.788, 0.733)]  # sRGB, cream-grey


def srgb(c):
    return np.array(c, dtype=np.float32)


def h(*a):
    x = 2166136261
    for v in a:
        x = ((x ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    x = ((x ^ (x >> 15)) * 2246822519) & 0xFFFFFFFF
    return (x ^ (x >> 13)) / 4294967296.0


def block_col(k, course):
    return srgb(PAL[int(h(k % NB, course, 7) * len(PAL))]) * (0.97 + 0.06 * h(k % NB, course, 9))


def build():
    top = np.zeros((KW, W, 3), np.float32)
    for d in range(KW):
        for t in range(W):
            k_hi = (t + L // 2) // L
            j_hi = (t + L // 2) % L < 1
            j_lo = t % L < 1
            rim = d < 1 or d >= KW - 1
            bevel = d < 2 or d >= KW - 2
            if rim:
                c = block_col((t // L), 0) * 0.86
                if j_lo:
                    c = c * 0.55
            else:
                c = block_col(k_hi, 1) * (0.93 if bevel else 1.0)
                if j_hi:
                    c = block_col(t // L, 0) * 0.62
            c = c * (0.97 + 0.06 * h(d, t, 3))
            top[d, t] = c
    side = np.zeros((KH, W, 3), np.float32)
    for z in range(KH):
        zz = KH - 1 - z   # row 0 is the top
        for t in range(W):
            if zz < 6:
                c = block_col(t // L, 0) * (0.80 + 0.04 * zz)
                if t % L < 1:
                    c = c * 0.55
                if zz == 0:
                    c = c * 0.72   # the bed joint under the upper course
            else:
                c = block_col((t + L // 2) // L, 1) * (0.84 + 0.02 * (zz - 6))
                if (t + L // 2) % L < 1:
                    c = c * 0.58
                if zz == KH - 1:
                    c = c * 1.05
            side[z, t] = c * (0.97 + 0.06 * h(z, t, 5))
    return top, side


def save(arr, path):
    a = np.repeat(np.repeat(arr, PX, 0), PX, 1)
    rgb = np.clip(a, 0, 1) ** 2.2    # sRGB -> linear: save_rgba writes linear like the renders (the image is saved with colour management off)
    px = np.concatenate([rgb, np.ones(a.shape[:2] + (1,), np.float32)], 2)
    C.save_rgba(px, path)


out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
top, side = build()
save(top, os.path.join(out, "kerb_top.png"))
save(side, os.path.join(out, "kerb_side.png"))
print("kerb saved", out)
