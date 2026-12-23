"""Custom medieval forester textures for male common_2: olive wool, earthy brown twill trousers,
tan heavy canvas, and rich worn saddle leather (leather / leather2) without blotchy mottling.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_2_m_tex.py
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as tk

TEX_DIR = r"A:\IdleRealm\3d assets\56 outfits\working\male\common_2\source\tex"


def homespun(d, name, base_col, seed=410, pitch=6, twill=False, slub_amp=0.13, wrinkle_amp=0.10):
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N]
    a = np.sin(xx * np.pi / pitch) ** 2
    b = np.sin(yy * np.pi / pitch) ** 2
    if twill:
        over = (((xx // pitch + yy // pitch) % 4) < 2).astype(float)
    else:
        over = ((xx // pitch + yy // pitch) % 2).astype(float)
    th = np.where(over > 0, a * (0.60 + 0.40 * b), b * (0.60 + 0.40 * a))
    slub = tk.noise(N, N, 0.8, seed, 50) * (over == 0) + tk.noise(N, N, 50, seed + 1, 0.8) * (over > 0)
    grain = tk.noise(N, N, 2.2, seed + 2)
    gentle = tk.fbm(N, N, 145, seed + 3, 3)
    wrinkle = tk.fbm(N, N, 24, seed + 4, 3)
    base = np.array(base_col, float)
    t = 0.44 * (th - 0.52) + slub_amp * slub + 0.045 * grain + 0.035 * gentle
    col = tk.ramp(base * 0.52, base, np.minimum(base * 1.30, 1.0), t)
    h = 0.88 * th + 0.22 * slub + wrinkle_amp * wrinkle + 0.08 * grain
    occ = np.clip(0.75 + 0.25 * th - 0.04 * np.abs(wrinkle), 0.55, 1.0)
    rough = np.clip(0.96 - 0.02 * th + 0.02 * grain, 0.91, 0.99)
    tk.write(d, name, col, tk.normal_map(h, 1.9), occ, rough, np.zeros((N, N)))


def worn_leather(d, name, base_col, seed=510):
    """Rich weathered saddle leather: fine pebble grain, subtle creases & scratches, even earthy tone (no harsh clouds)."""
    N = 1024
    peb = tk.noise(N, N, 2.4, seed)
    fine = tk.noise(N, N, 1.0, seed + 1)
    mid = tk.fbm(N, N, 36, seed + 2, 4)
    broad = tk.fbm(N, N, 130, seed + 3, 3)
    crease = np.maximum(0.0, 1.0 - np.abs(tk.fbm(N, N, 22, seed + 4, 3)) * 5.0) ** 2
    scar = np.maximum(0.0, tk.noise(N, N, 0.7, seed + 5, 32) - 1.9) * 0.6

    base = np.array(base_col, float)
    t = 0.075 * peb + 0.095 * mid + 0.055 * broad - 0.22 * crease + 0.14 * scar
    col = tk.ramp(base * 0.48, base, np.minimum(base * 1.35, 1.0), t)
    h = 0.48 * np.clip(peb, -1.5, 1.5) + 0.22 * fine - 0.95 * crease - 0.45 * scar + 0.20 * mid
    occ = np.clip(0.96 - 0.38 * crease - 0.04 * np.abs(peb), 0.50, 1.0)
    rough = np.clip(0.64 - 0.08 * mid + 0.14 * crease - 0.10 * scar + 0.03 * fine, 0.38, 0.88)
    tk.write(d, name, col, tk.normal_map(h, 1.6), occ, rough, np.zeros((N, N)))


if __name__ == "__main__":
    os.makedirs(TEX_DIR, exist_ok=True)
    # Forest olive wool for hooded cowl & tunic
    homespun(TEX_DIR, "wool", [0.25, 0.30, 0.16], seed=410, pitch=6, twill=False, slub_amp=0.14, wrinkle_amp=0.12)
    # Earthy dark-brown twill for trousers
    homespun(TEX_DIR, "cloth_main", [0.28, 0.20, 0.13], seed=440, pitch=7, twill=True, slub_amp=0.12, wrinkle_amp=0.11)
    # Tan heavy canvas for pouch & bedroll
    homespun(TEX_DIR, "linen", [0.58, 0.53, 0.41], seed=470, pitch=6, twill=False, slub_amp=0.13, wrinkle_amp=0.09)
    # Worn forester saddle leather (vest, shoulder pads, knee patches, pouches)
    worn_leather(TEX_DIR, "leather", [0.33, 0.185, 0.105], seed=510)
    worn_leather(TEX_DIR, "leather2", [0.22, 0.125, 0.072], seed=540)
    print("CUSTOM COMMON_2 TEX PASS")
