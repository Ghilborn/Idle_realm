"""Kerb strips, round 2 (owner 2026-12-20: the kerb stones "redone too"): the same two seamless strips IslandKerb draws
(assets/rendered/kerb/kerb_top.png 324 x 45, kerb_side.png 324 x 36; one period = 3 blocks = 108 voxels of 1/84 tile, 3 px a
voxel) and the same cream-grey blocks in 2 courses as ground_town_kerb.py, painted per pixel instead of per voxel, with the
light of the kit baked in: a bright arris where the top meets the face, rounded bevels, joints with depth, a stone mottle,
chipped corners, and on the side a darker foot with grime and a little moss.

    python3 tools/kerb4.py <out dir>
"""
import math
import os
import sys

import numpy as np
from PIL import Image

PX = 3
L = 36 * PX            # block length in px (108)
W = 3 * L              # period (324)
TOP_H, SIDE_H = 15 * PX, 12 * PX
PAL = np.array([(0.827, 0.803, 0.749), (0.788, 0.776, 0.733), (0.847, 0.827, 0.776), (0.753, 0.745, 0.706), (0.808, 0.788, 0.733)])


def h(*a):
    x = 2166136261
    for v in a:
        x = ((x ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    x = ((x ^ (x >> 15)) * 2246822519) & 0xFFFFFFFF
    return (x ^ (x >> 13)) / 4294967296.0


def pnoise(w, hgt, cells, seed):
    """Smooth value noise, periodic across the strip's length (w) so the strip tiles."""
    cx, cy = cells, max(2, int(round(cells * hgt / w)))
    lat = np.array([[h(i, j, seed) for j in range(cy + 1)] for i in range(cx)])
    u = (np.arange(w) + 0.5) * cx / w
    v = (np.arange(hgt) + 0.5) * cy / hgt
    i0 = np.floor(u).astype(int)
    j0 = np.floor(v).astype(int)
    fu = u - i0
    fv = v - j0
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    i1 = (i0 + 1) % cx
    j1 = np.minimum(j0 + 1, cy)
    a = lat[i0][:, j0] * (1 - fv)[None] + lat[i0][:, j1] * fv[None]
    b = lat[i1][:, j0] * (1 - fv)[None] + lat[i1][:, j1] * fv[None]
    return (a * (1 - fu)[:, None] + b * fu[:, None]).T          # (hgt, w)


def stone(w, hgt, seed):
    """Mottle and flecks of the cream-grey stone, (hgt, w) multipliers."""
    n = 0.6 * pnoise(w, hgt, 18, seed) + 0.4 * pnoise(w, hgt, 54, seed + 1)
    rng = np.random.default_rng(seed)
    fl = rng.random((hgt, w))
    vox = np.random.default_rng(seed + 5).random((hgt // PX + 1, w // PX + 1))
    vox = np.repeat(np.repeat(vox, PX, 0), PX, 1)[:hgt, :w]           # a voxel-sized grain, like the setts beside it
    m = 0.9 + 0.16 * n + 0.07 * (vox - 0.5)
    m = np.where(fl < 0.012, m * 0.82, np.where(fl > 0.99, m * 1.06, m))
    return m


def block_col(k, course):
    return PAL[int(h(k % 3, course, 7) * len(PAL))] * (0.97 + 0.06 * h(k % 3, course, 9))


def joint_shade(t, period_off):
    """Dark joint every block (3 px wide with soft edges): multiplier along the strip."""
    p = (t + period_off) % L
    d = np.minimum(p, L - p)                     # px from the joint centre
    return np.where(d < 1.0, 0.5, np.where(d < 2.0, 0.66, np.where(d < 3.5, 0.9, 1.0)))


def chips(t, v, period_off, hgt, seed):
    """Small chips at the block corners along both long edges."""
    p = (t + period_off) % L
    d = np.minimum(p, L - p)
    k = np.floor((t + period_off) / L).astype(int)
    out = np.ones(t.shape)
    for edge in (0, hgt - 1):
        r = np.array([3.0 + 5.0 * h(kk, edge, seed) for kk in k.ravel()]).reshape(k.shape)
        dd = np.hypot(d, np.abs(v - edge) * 1.4)
        out = np.where(dd < r * 0.9, 0.78, out)
    return out


def build_top():
    v, t = np.mgrid[0:TOP_H, 0:W].astype(float)
    k = np.floor((t + L / 2) / L).astype(int)
    base = np.stack([block_col(kk, 1) for kk in k.ravel()]).reshape(TOP_H, W, 3)
    m = stone(W, TOP_H, 11)
    # bevels: rounded edges, the light from the upper left falls on the row-0 side's arris
    e0, e1 = v, TOP_H - 1 - v
    bev = np.where(e0 < 2, 1.12 - 0.06 * e0, np.where(e0 < 5, 1.03, 1.0))
    bev = bev * np.where(e1 < 1, 0.7, np.where(e1 < 3, 0.82, np.where(e1 < 6, 0.93, 1.0)))
    js = joint_shade(t, L / 2)
    ch = chips(t, v, L / 2, TOP_H, 13)
    col = base * (m * bev * js * ch)[..., None]
    return col


def build_side():
    z, t = np.mgrid[0:SIDE_H, 0:W].astype(float)    # z: row 0 is the top
    up = z < SIDE_H / 2
    off = np.where(up, L / 2, 0.0)
    k = np.floor((t + off) / L).astype(int)
    cr = np.where(up, 1, 0)
    base = np.stack([block_col(kk, c) for kk, c in zip(k.ravel(), cr.ravel())]).reshape(SIDE_H, W, 3)
    m = stone(W, SIDE_H, 21)
    zc = np.where(up, z, z - SIDE_H / 2)             # within its course
    face = np.where(up, 0.86, 0.8) + 0.03 * (zc / (SIDE_H / 2))
    arris = np.where(z < 1, 1.22, np.where(z < 2, 1.08, 1.0))           # the top edge catching the light
    bed = np.where(np.abs(z - SIDE_H / 2) < 1.0, 0.6, np.where(np.abs(z - SIDE_H / 2) < 2.0, 0.8, 1.0))
    js = np.where(up, joint_shade(t, L / 2), joint_shade(t, 0.0))
    foot = 1.0 - 0.28 * np.clip((z - (SIDE_H - 8)) / 8.0, 0, 1)          # grime toward the ground
    col = base * (m * face * arris * bed * js * foot)[..., None]
    moss = (z > SIDE_H - 5) & (pnoise(W, SIDE_H, 40, 31) > 0.68) & (np.random.default_rng(32).random(z.shape) < 0.5)
    col = np.where(moss[..., None], np.array([0.33, 0.42, 0.2]) * (0.85 + 0.3 * pnoise(W, SIDE_H, 90, 33))[..., None], col)
    return col


def save(col, path):
    a = np.clip(col, 0, 1) ** 2.2    # (stored linear, as ground_town_kerb.py wrote the strips the game draws)
    img = np.concatenate([np.round(a * 255), np.full(a.shape[:2] + (1,), 255)], 2).astype(np.uint8)
    Image.fromarray(img, "RGBA").save(path)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    save(build_top(), os.path.join(out, "kerb_top.png"))
    save(build_side(), os.path.join(out, "kerb_side.png"))
    print("kerb saved", out)


if __name__ == "__main__":
    main()
