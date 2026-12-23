"""Generate slate-blue matte homespun shirt texture for Male Farmer (reusing all other textures from female farmer).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/farmer_m_tex.py
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as tk

TEX_DIR = r"A:\IdleRealm\3d assets\56 outfits\working\male\farmer\source\tex"


def slate_blue_shirt(d):
    N = 1024
    yy, xx = np.mgrid[0:N, 0:N]
    pitch = 6
    a = np.sin(xx * np.pi / pitch) ** 2
    b = np.sin(yy * np.pi / pitch) ** 2
    over = ((xx // pitch + yy // pitch) % 2).astype(float)
    th = np.where(over > 0, a * (0.58 + 0.42 * b), b * (0.58 + 0.42 * a))
    slub = tk.noise(N, N, 0.8, 710, 48) * (over == 0) + tk.noise(N, N, 48, 711, 0.8) * (over > 0)
    grain = tk.noise(N, N, 2.2, 712)
    gentle = tk.fbm(N, N, 140, 713, 3)
    wrinkle = tk.fbm(N, N, 24, 714, 3)
    base = np.array([0.235, 0.315, 0.390], float)
    t = 0.42 * (th - 0.52) + 0.14 * slub + 0.045 * grain + 0.04 * gentle
    col = tk.ramp(base * 0.48, base, np.minimum(base * 1.38, 1.0), t)
    h = 0.88 * th + 0.22 * slub + 0.11 * wrinkle + 0.08 * grain
    occ = np.clip(0.76 + 0.24 * th - 0.04 * np.abs(wrinkle), 0.55, 1.0)
    rough = np.clip(0.95 - 0.02 * th + 0.02 * grain, 0.90, 0.99)
    tk.write(d, "shirt", col, tk.normal_map(h, 1.9), occ, rough, np.zeros((N, N)))


if __name__ == "__main__":
    os.makedirs(TEX_DIR, exist_ok=True)
    slate_blue_shirt(TEX_DIR)
    print("MALE FARMER TEX PASS")
