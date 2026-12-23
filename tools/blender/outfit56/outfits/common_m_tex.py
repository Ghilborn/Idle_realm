"""Custom medieval homespun fabric textures for the male common outfit (no blotchy mottling, crisp slubbed weave).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_m_tex.py
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as tk

TEX_DIR = r"A:\IdleRealm\3d assets\56 outfits\working\male\common\source\tex"


def homespun_linen(d, name, base_col, seed=310, pitch=6, slub_amp=0.14, wrinkle_amp=0.10):
    """Crisp hand-woven medieval linen: fine warp/weft, slubbed flax threads, subtle micro-wrinkles, no big blotches."""
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N]
    a = np.sin(xx * np.pi / pitch) ** 2
    b = np.sin(yy * np.pi / pitch) ** 2
    over = ((xx // pitch + yy // pitch) % 2).astype(float)
    th = np.where(over > 0, a * (0.58 + 0.42 * b), b * (0.58 + 0.42 * a))

    # Distinct yarn-by-yarn color/thickness variation (warp & weft slubs)
    warp_slub = tk.noise(N, N, 0.7, seed, 48)
    weft_slub = tk.noise(N, N, 48, seed + 1, 0.7)
    slub = warp_slub * (over == 0) + weft_slub * (over > 0)

    # Fine yarn grain + very gentle broad variation (low amplitude so zero blotchiness)
    grain = tk.noise(N, N, 2.2, seed + 2)
    gentle = tk.fbm(N, N, 140, seed + 3, 3)
    wrinkle = tk.fbm(N, N, 26, seed + 4, 3)

    base = np.array(base_col, float)
    t = 0.42 * (th - 0.52) + slub_amp * slub + 0.045 * grain + 0.032 * gentle
    col = tk.ramp(base * 0.56, base, np.minimum(base * 1.28, 1.0), t)

    h = 0.85 * th + 0.22 * slub + wrinkle_amp * wrinkle + 0.08 * grain
    occ = np.clip(0.76 + 0.24 * th - 0.04 * np.abs(wrinkle), 0.55, 1.0)
    rough = np.clip(0.95 - 0.02 * th + 0.02 * grain, 0.90, 0.99)
    tk.write(d, name, col, tk.normal_map(h, 1.8), occ, rough, np.zeros((N, N)))


def homespun_twill(d, name, base_col, seed=340, pitch=7):
    """Coarse medieval peasant twill/homespun for trousers: diagonal weave ribs, slubbed threads, subtle wear."""
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N]
    # 2/2 diagonal twill pattern
    phase = ((xx // pitch + yy // pitch) % 4)
    over = (phase < 2).astype(float)
    a = np.sin(xx * np.pi / pitch) ** 2
    b = np.sin(yy * np.pi / pitch) ** 2
    th = np.where(over > 0, a * (0.62 + 0.38 * b), b * (0.62 + 0.38 * a))

    warp_slub = tk.noise(N, N, 0.8, seed, 55)
    weft_slub = tk.noise(N, N, 55, seed + 1, 0.8)
    slub = warp_slub * (over == 0) + weft_slub * (over > 0)
    grain = tk.noise(N, N, 2.5, seed + 2)
    gentle = tk.fbm(N, N, 150, seed + 3, 3)
    wrinkle = tk.fbm(N, N, 22, seed + 4, 3)

    base = np.array(base_col, float)
    t = 0.45 * (th - 0.52) + 0.13 * slub + 0.05 * grain + 0.035 * gentle
    col = tk.ramp(base * 0.54, base, np.minimum(base * 1.26, 1.0), t)

    h = 0.90 * th + 0.24 * slub + 0.12 * wrinkle + 0.08 * grain
    occ = np.clip(0.74 + 0.26 * th - 0.04 * np.abs(wrinkle), 0.55, 1.0)
    rough = np.clip(0.96 - 0.02 * th + 0.02 * grain, 0.91, 0.99)
    tk.write(d, name, col, tk.normal_map(h, 2.0), occ, rough, np.zeros((N, N)))


if __name__ == "__main__":
    os.makedirs(TEX_DIR, exist_ok=True)
    # Oatmeal-tan homespun tunic linen (matches Male Common 1.png)
    homespun_linen(TEX_DIR, "linen", [0.58, 0.53, 0.42], seed=310, pitch=6, slub_amp=0.14, wrinkle_amp=0.11)
    # Darker warm taupe-brown coarse woven trousers
    homespun_twill(TEX_DIR, "cloth_main", [0.41, 0.36, 0.29], seed=340, pitch=7)
    # Lighter pale unbleached cream linen for neck scarf & undershirt
    homespun_linen(TEX_DIR, "wool", [0.71, 0.66, 0.56], seed=370, pitch=5, slub_amp=0.11, wrinkle_amp=0.08)
    print("CUSTOM COMMON TEX PASS")
