"""Custom PBR texture sheets for Female Leather Tier 1 (warm chestnut oiled leather, embossed brow leather,
weathered olive linen cloth, worn dark-brown trouser leather, and aged steel hardware).
Run: blender -b --factory-startup --python-exit-code 1 --python .../leather_tier_1_f_tex.py -- <tex dir> <palette.json>
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as T
from texkit import *

CHESTNUT = np.array([0.300, 0.165, 0.100])
WARM_HI  = np.array([0.470, 0.290, 0.180])
DARKLEA  = np.array([0.190, 0.138, 0.102])
BOOTLEA  = np.array([0.215, 0.138, 0.096])
OLIVE    = np.array([0.195, 0.185, 0.155])
OLIVE_WR = np.array([0.265, 0.235, 0.185])
STEEL    = np.array([0.34, 0.33, 0.32])


def leather_tile(d, name, base, hi, seed, N=1024, rough=0.52, crease=0.30, worn=0.25, nrm=1.35):
    big = fbm(N, N, 100, seed, 3)
    mid = fbm(N, N, 24, seed + 1, 3)
    pore = np.abs(noise(N, N, 2.2, seed + 2))
    cr = np.exp(-(np.abs(noise(N, N, 38, seed + 3, 20)) / 0.055)) * sstep(0.15, 1.35, noise(N, N, 55, seed + 4))
    w = sstep(0.75, 2.2, fbm(N, N, 44, seed + 5, 4)) * worn
    col = ramp(base * 0.38, base, np.minimum(base * 1.65, 1.0), 0.10 * big + 0.08 * mid + 0.06 * (pore - 0.8) - crease * cr)
    col = lerp(col, hi, w)
    h = 0.35 * np.minimum(pore, 1.4) + 0.38 * mid - 1.25 * cr
    ao = np.clip(1.0 - 0.42 * cr, 0.45, 1.0)
    r = np.clip(rough - 0.04 * mid + 0.12 * cr - 0.06 * w, 0.48, 0.94)
    write(d, name, np.clip(col, 0, 1), normal_map(h, nrm), ao, r, np.zeros((N, N)))


def embossed_band(d, N=1024):
    """Tooled/embossed chestnut leather with ranger chevron/scroll filigree for helmet brow band."""
    y, x = np.mgrid[0:N, 0:N]
    u = x / float(N)
    v = y / float(N)
    big, mid = fbm(N, N, 80, 910, 3), fbm(N, N, 18, 911, 3)
    # Raised border strips along v=0.10 and v=0.90 + central diamond/scroll tooling
    border = np.exp(-((v - 0.10) / 0.045) ** 2) + np.exp(-((v - 0.90) / 0.045) ** 2)
    wave = np.sin(u * 24.0 * np.pi) * np.sin(v * 3.0 * np.pi)
    scroll = np.exp(-((np.abs(v - 0.50 + 0.18 * np.sin(u * 16.0 * np.pi))) / 0.045) ** 2)
    relief = np.clip(0.85 * border + 0.70 * scroll + 0.25 * np.maximum(wave, 0), 0, 1.2)
    col = lerp(CHESTNUT * 0.72, WARM_HI * 0.95, np.clip(0.45 * relief + 0.12 * mid, 0, 1))
    col = col * (1.0 + 0.08 * big + 0.06 * mid)[..., None]
    h = 2.8 * relief + 0.35 * mid
    r = np.clip(0.68 - 0.08 * relief + 0.05 * mid, 0.52, 0.88)
    write(d, "emboss", np.clip(col, 0, 1), normal_map(h, 1.6), np.clip(0.75 + 0.25 * relief, 0.5, 1.0), r, np.zeros((N, N)))


def olive_linen(d, name="olive", N=1024):
    """Weathered dark olive-brown coarse woven linen for sleeves, cowl, and overskirt."""
    y, x = np.mgrid[0:N, 0:N]
    g, m = fbm(N, N, 90, 920, 3), fbm(N, N, 20, 921, 3)
    wx = np.sin(2 * np.pi * x / 4.0)
    wy = np.sin(2 * np.pi * y / 4.0)
    weave = 0.5 * (wx + wy)
    fold = noise(N, N, 110, 922, 8)
    col = lerp(np.broadcast_to(OLIVE, (N, N, 3)), np.broadcast_to(OLIVE_WR, (N, N, 3)), np.clip(0.24 + 0.20 * g + 0.10 * fold, 0, 1))
    col = col * (1.0 + 0.07 * m + 0.11 * weave)[..., None]
    h = 0.95 * weave + 0.40 * m + 0.75 * fold
    write(d, name, np.clip(col, 0, 1), normal_map(h, 1.55), np.clip(0.84 + 0.12 * weave, 0.55, 1.0), np.clip(0.92 + 0.04 * m, 0.84, 0.98), np.zeros((N, N)))


def cowl_wool(d, N=1024):
    """the torn cowl: brown wool, lighter than the sleeves, even, with a coarse weave (no long streaks: they read as wood grain)"""
    y, x = np.mgrid[0:N, 0:N]; g, m = fbm(N, N, 60, 960, 3), fbm(N, N, 14, 961, 3); w = 0.5 * (np.sin(2 * np.pi * x / 8) + np.sin(2 * np.pi * y / 8)); c = np.array([0.255, 0.195, 0.135])
    write(d, "cowlw", np.clip(c * (1 + 0.10 * g + 0.08 * m + 0.13 * w)[..., None], 0, 1), normal_map(1.0 * w + 0.5 * m, 1.5), np.clip(0.86 + 0.12 * w, 0.55, 1), np.clip(0.93 + 0.03 * m, 0.85, 0.98), np.zeros((N, N)))


def olive_rag(d):
    """Skirt & mantle sheet: u around, v 0 hem (worn/dusty) .. 1 waist/neck (darker olive)."""
    h, w = 1024, 2048
    Y = (np.arange(h)[:, None] + 0.5) / h
    g, m = fbm(h, w, 85, 930, 3), fbm(h, w, 18, 931, 3)
    th = 0.5 * (np.sin(2 * np.pi * np.arange(w)[None] / 4.0) + np.sin(2 * np.pi * np.arange(h)[:, None] / 4.0))
    low = sstep(0.55, 0.04, Y + 0.06 * g)
    drape = noise(h, w, 90, 932, 10)
    col = lerp(np.broadcast_to(OLIVE, (h, w, 3)), np.broadcast_to(OLIVE_WR, (h, w, 3)), 0.48 * low + 0.10 * np.clip(g, 0, 1))
    col = col * (1.0 + 0.08 * g + 0.06 * m + 0.06 * drape + 0.10 * th)[..., None]
    write(d, "orag", np.clip(col, 0, 1), normal_map(0.45 * m + 0.85 * th + 1.1 * drape, 1.55), np.ones((h, w)), np.clip(0.92 + 0.04 * m, 0.85, 0.98), np.zeros((h, w)))


def custom_trim(d):
    """Trim sheet with rich stitched chestnut leather straps & aged steel hardware."""
    old = T.write
    def mine(d_, name, C, nrm, O, R, M):
        Y = np.abs((np.arange(128) + 0.5) / 64 - 1)[:, None]
        # Strap row (768..896): rich chestnut leather with dark crease groove & subtle edge burnish
        for y0, sd, base in ((768, 940, CHESTNUT * 0.90), (256, 944, DARKLEA * 1.05)):
            g, m = fbm(128, 2048, 28, sd, 3), fbm(128, 2048, 8, sd + 1, 3)
            q = slice(y0, y0 + 128)
            ed = sstep(0.68, 0.86, Y + 0.04 * m)
            gr = np.exp(-((Y - 0.64) / 0.05) ** 2)
            # Subtle dashed stitching along groove
            st = (np.sin(2 * np.pi * np.arange(2048)[None] / 28.0) > 0.25).astype(float) * gr
            C[q] = lerp(ramp(base * 0.42, base, base * 1.65, 0.10 * g + 0.06 * m - 0.42 * gr), WARM_HI, 0.45 * ed + 0.35 * st)
            nrm[q] = normal_map((0.55 * ed - 0.55 * gr + 0.45 * st + 0.06 * m) * 6.0, 1.1)
            R[q] = 0.52; M[q] = 0.0; O[q] = 1.0
        # Steel metal row (896..1024)
        q = slice(896, 1024)
        g, m = fbm(128, 2048, 36, 950, 3), fbm(128, 2048, 9, 951, 3)
        C[q] = ramp(STEEL * 0.45, STEEL, STEEL * 1.45, 0.12 * g + 0.06 * m)
        nrm[q] = normal_map(0.25 * m, 1.0)
        R[q] = 0.36; M[q] = 0.88; O[q] = 1.0
        old(d_, name, C, nrm, O, R, M)
    T.write = mine; T.trim_sheet(d); T.write = old


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    out = a[0]
    set_palette(json.load(open(a[1], encoding="utf-8")))
    custom_trim(out)
    leather_tile(out, "chestnut", CHESTNUT, WARM_HI, 901, rough=0.70, crease=0.32, worn=0.22, nrm=1.45)
    leather_tile(out, "darklea", DARKLEA, CHESTNUT * 1.08, 902, rough=0.82, crease=0.40, worn=0.16, nrm=1.40)
    leather_tile(out, "bootlea", BOOTLEA, WARM_HI * 0.82, 903, rough=0.74, crease=0.36, worn=0.20, nrm=1.45)
    embossed_band(out)
    olive_linen(out, "olive")
    olive_rag(out)
    cowl_wool(out)
    print("T1F_TEX_PASS")
