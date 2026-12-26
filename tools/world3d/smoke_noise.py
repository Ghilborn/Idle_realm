"""The noise that smoke is made of (shaders/world3d/fx_plume.gdshader): 256 x 256, repeats at its edges.

  python3 -I tools/world3d/smoke_noise.py

R: round billows of four sizes, G: soft waves that bend them, B: fine wisps. Needs numpy and Pillow.
"""
import os
import numpy as np
from PIL import Image

N = 256
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'world3d', 'fx', 'smoke_noise.png')


def balls(cells, seed):
    """1 in the middle of each ball, 0 between them; jittered middles on a grid that repeats."""
    q = np.random.default_rng(seed)
    at = q.random((cells, cells, 2)) * .9 + .05
    y, x = np.mgrid[0:N, 0:N] / N * cells
    best = np.full((N, N), 9.)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cy, cx = np.floor(y).astype(int) + dy, np.floor(x).astype(int) + dx
            p = at[cy % cells, cx % cells]
            best = np.minimum(best, (cx + p[..., 0] - x) ** 2 + (cy + p[..., 1] - y) ** 2)
    return 1 - np.clip(np.sqrt(best), 0, 1)


def waves(cells, seed):
    q = np.random.default_rng(seed)
    a = q.random((cells, cells)) * 2 * np.pi
    g = np.stack((np.cos(a), np.sin(a)), -1)
    y, x = np.mgrid[0:N, 0:N] / N * cells
    iy, ix = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx = y - iy, x - ix
    u, v = (t ** 3 * (t * (t * 6 - 15) + 10) for t in (fx, fy))

    def dot(dy, dx):
        c = g[(iy + dy) % cells, (ix + dx) % cells]
        return c[..., 0] * (fx - dx) + c[..., 1] * (fy - dy)
    return (dot(0, 0) * (1 - u) + dot(0, 1) * u) * (1 - v) + (dot(1, 0) * (1 - u) + dot(1, 1) * u) * v


def spread(a):
    lo, hi = np.percentile(a, (.5, 99.5))
    return np.clip((a - lo) / (hi - lo), 0, 1)


r = sum(balls(c, 10 + c) * w for c, w in ((4, .50), (8, .27), (16, .15), (32, .08))) + .25 * waves(4, 3)
g = waves(3, 5) + .5 * waves(6, 6) + .25 * waves(12, 7)
b = sum(np.abs(waves(c, 20 + c)) * w for c, w in ((6, .5), (12, .3), (24, .2)))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
Image.fromarray((np.stack([spread(c) for c in (r, g, 1 - b)], -1) * 255 + .5).astype(np.uint8)).save(OUT)
