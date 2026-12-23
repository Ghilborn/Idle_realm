"""Custom weathered fisherman textures: oiled leather (hat/pouch/straps), bold woven wicker (creel basket),
and weathered tan canvas.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/fisherman_m_tex.py
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as tk

TEX_DIR = r"A:\IdleRealm\3d assets\56 outfits\working\male\fisherman\source\tex"


def worn_leather(d, name, base_col, seed=610):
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
    occ = np.clip(0.96 - 0.42 * crease - 0.05 * np.abs(peb), 0.45, 1.0)
    rough = np.clip(0.76 - 0.06 * mid + 0.12 * crease - 0.06 * scar + 0.04 * fine, 0.58, 0.94)
    tk.write(d, name, col, tk.normal_map(h, 2.2), occ, rough, np.zeros((N, N)))


def wicker_weave(d, name, base_col, seed=650):
    """Bold, deep-grooved woven wicker reed basket texture."""
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N]
    # Bold horizontal reeds woven over vertical ribs with deep dark crevices between reeds
    rx = 48
    ry = 22
    cell_x = (xx // rx) % 2
    cell_y = (yy // ry) % 2
    over = ((cell_x + cell_y) % 2).astype(float)
    reed_y = np.abs(np.sin(yy * np.pi / ry)) ** 0.75
    reed_x = np.abs(np.sin(xx * np.pi / rx)) ** 0.55
    # Deep groove where reeds meet horizontally
    h_reed = reed_y * (0.42 + 0.58 * np.where(over > 0, reed_x, 0.45 + 0.55 * (1.0 - reed_x)))
    fiber = tk.noise(N, N, 1.0, seed, 36)
    var = tk.fbm(N, N, 70, seed + 1, 3)
    base = np.array(base_col, float)
    t = 0.95 * (h_reed - 0.48) + 0.12 * fiber + 0.08 * var
    col = tk.ramp(base * 0.26, base, np.minimum(base * 1.38, 1.0), t)
    h = 1.65 * h_reed + 0.18 * fiber
    occ = np.clip(0.35 + 0.65 * h_reed, 0.28, 1.0)
    rough = np.clip(0.86 - 0.08 * h_reed + 0.04 * fiber, 0.62, 0.96)
    tk.write(d, name, col, tk.normal_map(h, 3.2), occ, rough, np.zeros((N, N)))


if __name__ == "__main__":
    os.makedirs(TEX_DIR, exist_ok=True)
    worn_leather(TEX_DIR, "leather", [0.30, 0.19, 0.11], seed=610)
    worn_leather(TEX_DIR, "leather2", [0.21, 0.13, 0.075], seed=630)
    wicker_weave(TEX_DIR, "straw", [0.46, 0.33, 0.19], seed=650)
    print("CUSTOM FISHERMAN TEX PASS")
