"""Studio-grade custom PBR textures for Male Alchemist matching Male Alchemist.jpeg & 3-view Breakdown,
harmonized with the female alchemist material family (matte leather, tarnished brass, weathered cloth).
Run: blender -b --factory-startup --python-exit-code 1 --python .../alchemist_m_tex.py -- <tex dir>
"""
import math, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as T
from texkit import *


def _canvas_weave(N, freq=96):
    y, x = np.mgrid[0:N, 0:N]
    wx = np.sin(2 * np.pi * x * freq / N)
    wy = np.sin(2 * np.pi * y * freq / N)
    # Twill weave pattern
    tw = np.sin(2 * np.pi * (x + y) * (freq * 0.5) / N)
    return 0.45 * wx * wy + 0.55 * tw


def bake_coat(d, N=512):
    """Weathered dark slate-indigo heavy alchemist coat with rust/ochre/soot chemical stains."""
    g1 = fbm(N, N, 64, 101, 4)
    g2 = fbm(N, N, 16, 102, 4)
    g3 = fbm(N, N, 6, 103, 3)
    wv = _canvas_weave(N, 128)
    # Base dark slate-indigo charcoal
    base = np.array([0.145, 0.175, 0.215])
    col = base * (1.0 + 0.18 * g2 + 0.12 * g1 + 0.04 * wv)[..., None]
    # Alchemical stains: subtle rust/ochre/verdigris splatters & soot
    stain_r = sstep(0.32, 0.68, g3 + 0.35 * g2)
    stain_o = sstep(0.38, 0.72, fbm(N, N, 9, 104, 3) + 0.3 * g2)
    stain_v = sstep(0.45, 0.78, fbm(N, N, 11, 105, 3))
    col = lerp(col, np.array([0.28, 0.15, 0.08]), stain_r * 0.42)
    col = lerp(col, np.array([0.26, 0.21, 0.11]), stain_o * 0.35)
    col = lerp(col, np.array([0.12, 0.22, 0.18]), stain_v * 0.28)
    # Subtle grime darkening
    soot = sstep(0.25, 0.75, fbm(N, N, 5, 106, 3))
    col *= (1.0 - 0.24 * soot)[..., None]
    h = 0.30 * wv + 0.45 * g1 + 0.25 * g2
    r = np.clip(0.86 + 0.08 * g2 - 0.06 * stain_r, 0.76, 0.96)
    ao = np.clip(0.92 + 0.08 * wv - 0.12 * soot, 0.65, 1.0)
    write(d, "coat", np.clip(col, 0, 1), normal_map(h, 2.2), ao, r, np.zeros((N, N)))


def bake_sleeve_quilted(d, N=512):
    """Diamond-quilted dark slate-indigo upper sleeves with deep recessed stitch channels."""
    y, x = np.mgrid[0:N, 0:N]
    u = x / float(N)
    v = y / float(N)
    # 8x8 diamond grid
    k = 8.0
    a = ((u + v) * k) % 1.0
    b = ((u - v) * k) % 1.0
    da = np.minimum(a, 1.0 - a)
    db = np.minimum(b, 1.0 - b)
    seam = np.minimum(da, db)
    puff = sstep(0.02, 0.18, seam) ** 0.65
    stitch = sstep(0.035, 0.0, seam)
    g1 = fbm(N, N, 32, 201, 3)
    g2 = fbm(N, N, 10, 202, 3)
    wv = _canvas_weave(N, 80)
    base = np.array([0.15, 0.185, 0.235])
    col = base * (0.78 + 0.30 * puff + 0.14 * g2 + 0.06 * g1)[..., None]
    col = lerp(col, np.array([0.07, 0.08, 0.10]), stitch * 0.75)
    h = 1.45 * puff + 0.18 * wv + 0.15 * g1
    ao = np.clip(0.62 + 0.38 * puff, 0.55, 1.0)
    r = np.clip(0.88 - 0.06 * puff + 0.06 * g2, 0.76, 0.96)
    write(d, "sleeve_q", np.clip(col, 0, 1), normal_map(h, 3.6), ao, r, np.zeros((N, N)))


def _sdf_seg(x, y, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-12), 0.0, 1.0)
    return np.hypot(x - (x0 + t * dx), y - (y0 + t * dy))


def _draw_ring(buf, x, y, cx, cy, r, w):
    d = np.abs(np.hypot(x - cx, y - cy) - r)
    return np.maximum(buf, sstep(w, w * 0.35, d))


def _draw_line(buf, x, y, x0, y0, x1, y1, w):
    d = _sdf_seg(x, y, x0, y0, x1, y1)
    return np.maximum(buf, sstep(w, w * 0.35, d))


def bake_mantle_runes(d, N=512):
    """Weathered slate-indigo shoulder mantle with gold embroidered alchemical runes along lower band."""
    g1 = fbm(N, N, 56, 301, 4)
    g2 = fbm(N, N, 14, 302, 3)
    wv = _canvas_weave(N, 110)
    base = np.array([0.145, 0.175, 0.215])
    col = base * (1.0 + 0.16 * g2 + 0.10 * g1 + 0.04 * wv)[..., None]
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    rune = np.zeros((N, N), dtype=np.float32)
    # Two thin gold border threads along lower mantle edge (v = 0.16 and 0.20)
    rune = np.maximum(rune, sstep(4.5, 1.5, np.abs(y - N * 0.16)) * 0.85)
    rune = np.maximum(rune, sstep(2.5, 0.8, np.abs(y - N * 0.20)) * 0.65)
    # 24 crisp upright alchemical glyphs (narrower horizontally so 360° mantle UV keeps true 1:1 proportions!)
    step = N / 24.0
    yc = N * 0.42
    rx = step * 0.30
    ry = N * 0.14
    lw = 3.2
    for i in range(24):
        xc = (i + 0.5) * step
        kind = i % 6
        if kind == 0:  # Fire triangle + dot
            rune = _draw_line(rune, x, y, xc, yc + ry, xc - rx, yc - ry, lw)
            rune = _draw_line(rune, x, y, xc - rx, yc - ry, xc + rx, yc - ry, lw)
            rune = _draw_line(rune, x, y, xc + rx, yc - ry, xc, yc + ry, lw)
            rune = np.maximum(rune, sstep(4.5, 1.5, np.hypot((x - xc) * 2.0, y - (yc - ry * 0.25))))
        elif kind == 1:  # Sun oval + dot
            rune = np.maximum(rune, sstep(lw, lw * 0.35, np.abs(np.hypot((x - xc) / rx, (y - yc) / ry) - 1.0) * rx))
            rune = np.maximum(rune, sstep(4.5, 1.5, np.hypot((x - xc) * 2.0, y - yc)))
        elif kind == 2:  # Inverted Water triangle + bar
            rune = _draw_line(rune, x, y, xc - rx, yc + ry, xc + rx, yc + ry, lw)
            rune = _draw_line(rune, x, y, xc + rx, yc + ry, xc, yc - ry, lw)
            rune = _draw_line(rune, x, y, xc, yc - ry, xc - rx, yc + ry, lw)
            rune = _draw_line(rune, x, y, xc - rx, yc, xc + rx, yc, lw * 0.85)
        elif kind == 3:  # Alchemical cross + circle
            rune = np.maximum(rune, sstep(lw, lw * 0.35, np.abs(np.hypot((x - xc) / (rx * 0.65), (y - (yc + ry * 0.25)) / (ry * 0.55)) - 1.0) * rx))
            rune = _draw_line(rune, x, y, xc, yc - ry * 0.3, xc, yc - ry * 1.05, lw)
            rune = _draw_line(rune, x, y, xc - rx * 0.7, yc - ry * 0.68, xc + rx * 0.7, yc - ry * 0.68, lw)
        elif kind == 4:  # Philosopher's Diamond + vertical bar
            rune = _draw_line(rune, x, y, xc, yc + ry, xc + rx, yc, lw)
            rune = _draw_line(rune, x, y, xc + rx, yc, xc, yc - ry, lw)
            rune = _draw_line(rune, x, y, xc, yc - ry, xc - rx, yc, lw)
            rune = _draw_line(rune, x, y, xc - rx, yc, xc, yc + ry, lw)
            rune = _draw_line(rune, x, y, xc, yc - ry, xc, yc + ry, lw * 0.85)
        else:  # Crescent + star
            c1 = sstep(lw, lw * 0.35, np.abs(np.hypot((x - xc) / rx, (y - yc) / ry) - 1.0) * rx)
            rune = np.maximum(rune, c1 * (x < xc + rx * 0.45))
            rune = _draw_line(rune, x, y, xc + rx * 0.35, yc - ry * 0.45, xc + rx * 0.35, yc + ry * 0.45, lw * 0.8)
            rune = _draw_line(rune, x, y, xc - rx * 0.1, yc, xc + rx * 0.85, yc, lw * 0.8)
    rune_w = np.clip(rune * (0.78 + 0.30 * g1), 0, 1)
    gold = np.array([0.74, 0.56, 0.24])
    col = lerp(col, gold, rune_w * 0.92)
    h = 0.25 * wv + 0.35 * g1 + 0.85 * rune_w
    ao = np.clip(0.92 - 0.10 * g2, 0.72, 1.0)
    r = np.clip(0.86 + 0.08 * g2, 0.76, 0.95) * (1.0 - rune_w) + 0.42 * rune_w
    m = rune_w * 0.55
    write(d, "mantle", np.clip(col, 0, 1), normal_map(h, 2.6), ao, r, m)


def bake_cuff_brocade(d, N=512):
    """Crimson-rust & antique gold embroidered sleeve cuff band."""
    y, x = np.mgrid[0:N, 0:N]
    u = x / float(N)
    v = y / float(N)
    g1 = fbm(N, N, 32, 351, 3)
    wv = _canvas_weave(N, 96)
    # Deep oxblood-crimson woven center
    col = np.broadcast_to(np.array([0.42, 0.13, 0.10]), (N, N, 3)) * (1.0 + 0.14 * g1 + 0.06 * wv)[..., None]
    # Gold border stripes top & bottom + zigzag chevron in center
    border = (sstep(0.14, 0.08, v) + sstep(0.86, 0.92, v)) * sstep(0.02, 0.06, v) * sstep(0.98, 0.94, v)
    chev = np.abs(v - (0.50 + 0.16 * np.sin(2 * np.pi * u * 10.0)))
    pat = np.clip(border + sstep(0.055, 0.02, chev), 0, 1)
    col = lerp(col, np.array([0.72, 0.54, 0.22]), pat * 0.92)
    h = 0.22 * wv + 0.65 * pat + 0.18 * g1
    r = 0.84 * (1.0 - pat) + 0.44 * pat
    m = pat * 0.45
    write(d, "cuff", np.clip(col, 0, 1), normal_map(h, 2.2), np.ones((N, N)) * 0.92, r, m)


def bake_apron_embossed(d, N=512):
    """Distressed mahogany-chestnut leather apron with debossed alchemical sigils & edge stitching."""
    g1 = fbm(N, N, 72, 401, 4)
    g2 = fbm(N, N, 18, 402, 4)
    g3 = fbm(N, N, 6, 403, 3)
    grain = fbm(N, N, 160, 404, 2)
    base = np.array([0.26, 0.145, 0.095])
    col = base * (1.0 + 0.24 * g2 + 0.15 * g1 + 0.08 * grain)[..., None]
    # Darker oil/chemical patina blotches
    dark = sstep(0.28, 0.72, g3)
    col *= (1.0 - 0.30 * dark)[..., None]
    # Debossed geometric alchemical circles & triangle in leather (pure NumPy SDF)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    cx, cy = N * 0.50, N * 0.50
    sigil = np.zeros((N, N), dtype=np.float32)
    for rr in (N * 0.24, N * 0.19, N * 0.10):
        sigil = _draw_ring(sigil, x, y, cx, cy, rr, 5.5)
    sigil = _draw_line(sigil, x, y, cx, cy + N * 0.22, cx - N * 0.19, cy - N * 0.12, 5.0)
    sigil = _draw_line(sigil, x, y, cx - N * 0.19, cy - N * 0.12, cx + N * 0.19, cy - N * 0.12, 5.0)
    sigil = _draw_line(sigil, x, y, cx + N * 0.19, cy - N * 0.12, cx, cy + N * 0.22, 5.0)
    sigil = _draw_line(sigil, x, y, cx, cy - N * 0.30, cx, cy + N * 0.30, 4.0)
    sigil = _draw_line(sigil, x, y, cx - N * 0.28, cy, cx + N * 0.28, cy, 4.0)
    col *= (1.0 - 0.36 * sigil)[..., None]
    h = 0.25 * grain + 0.45 * g1 + 0.25 * g2 - 0.75 * sigil
    ao = np.clip(0.95 - 0.35 * sigil - 0.12 * dark, 0.50, 1.0)
    r = np.clip(0.68 + 0.12 * g2 + 0.08 * dark, 0.54, 0.86)
    write(d, "apron", np.clip(col, 0, 1), normal_map(h, 2.8), ao, r, np.zeros((N, N)))


def bake_patched_trousers(d, N=512):
    """Dark olive-charcoal worn trousers with visible stitched contrasting fabric patches."""
    g1 = fbm(N, N, 64, 501, 4)
    g2 = fbm(N, N, 16, 502, 3)
    wv = _canvas_weave(N, 120)
    base = np.array([0.165, 0.180, 0.135])
    col = base * (1.0 + 0.20 * g2 + 0.12 * g1 + 0.05 * wv)[..., None]
    patch_h = np.zeros((N, N), dtype=np.float32)
    stitch_m = np.zeros((N, N), dtype=np.float32)
    # 5 contrasting worn rectangular patches
    patches = [
        (0.12, 0.18, 0.34, 0.36, np.array([0.28, 0.22, 0.15])),
        (0.56, 0.12, 0.80, 0.30, np.array([0.22, 0.18, 0.14])),
        (0.24, 0.52, 0.48, 0.72, np.array([0.30, 0.24, 0.16])),
        (0.66, 0.48, 0.88, 0.68, np.array([0.20, 0.21, 0.15])),
        (0.08, 0.76, 0.30, 0.92, np.array([0.25, 0.20, 0.14])),
    ]
    y, x = np.mgrid[0:N, 0:N]
    u = x / float(N)
    v = y / float(N)
    for x0, y0, x1, y1, pcol in patches:
        inside = (u >= x0) & (u <= x1) & (v >= y0) & (v <= y1)
        col = np.where(inside[..., None], pcol * (1.0 + 0.18 * g2 + 0.06 * wv)[..., None], col)
        patch_h = np.where(inside, 0.65, patch_h)
        # Coarse whip-stitching around patch border
        d_edge = np.minimum(np.minimum(np.abs(u - x0), np.abs(u - x1)), np.minimum(np.abs(v - y0), np.abs(v - y1)))
        near = (u >= x0 - 0.012) & (u <= x1 + 0.012) & (v >= y0 - 0.012) & (v <= y1 + 0.012) & (d_edge < 0.008)
        dash = (np.sin(2 * np.pi * (u + v) * 60.0) > 0.2)
        stitch_m = np.where(near & dash, 1.0, stitch_m)
    col = lerp(col, np.array([0.55, 0.48, 0.36]), stitch_m * 0.85)
    h = 0.28 * wv + 0.35 * g1 + patch_h + 0.45 * stitch_m
    ao = np.clip(0.92 - 0.15 * (patch_h > 0) * (stitch_m > 0), 0.70, 1.0)
    r = np.clip(0.90 + 0.06 * g2, 0.82, 0.97)
    write(d, "trou", np.clip(col, 0, 1), normal_map(h, 2.4), ao, r, np.zeros((N, N)))


def bake_leather(d, name, base_rgb, seed, N=512):
    """Rich full-grain oiled leather with pebble grain, edge wear, and matte-satin roughness."""
    g1 = fbm(N, N, 64, seed, 4)
    g2 = fbm(N, N, 16, seed + 1, 4)
    grain = fbm(N, N, 180, seed + 2, 2)
    col = np.array(base_rgb) * (1.0 + 0.24 * g2 + 0.14 * g1 + 0.10 * grain)[..., None]
    # Warm saddle-brown highlights on raised grain
    hi = sstep(0.25, 0.70, g2 + 0.4 * g1)
    col = lerp(col, np.array(base_rgb) * 1.38 + np.array([0.04, 0.02, 0.0]), hi * 0.35)
    h = 0.35 * grain + 0.42 * g1 + 0.25 * g2
    ao = np.clip(0.88 + 0.12 * g1, 0.70, 1.0)
    r = np.clip(0.64 + 0.14 * g2 - 0.08 * hi, 0.48, 0.82)
    write(d, name, np.clip(col, 0, 1), normal_map(h, 2.5), ao, r, np.zeros((N, N)))


def bake_brass(d, N=512):
    """Aged hammered antique brass/bronze with dark crevice patina."""
    g1 = fbm(N, N, 36, 601, 4)
    g2 = fbm(N, N, 10, 602, 3)
    col = np.array([0.58, 0.42, 0.18]) * (0.82 + 0.28 * g2 + 0.14 * g1)[..., None]
    pat = sstep(0.35, 0.78, fbm(N, N, 14, 603, 3))
    col = lerp(col, np.array([0.22, 0.17, 0.10]), pat * 0.55)
    h = 0.45 * g1 + 0.30 * g2
    r = np.clip(0.34 + 0.22 * pat + 0.08 * g1, 0.24, 0.65)
    m = np.clip(0.88 - 0.35 * pat, 0.45, 0.94)
    write(d, "brass", np.clip(col, 0, 1), normal_map(h, 1.8), np.clip(0.92 - 0.22 * pat, 0.65, 1.0), r, m)


def bake_potion(d, name, deep_col, glow_col, N=256):
    """Authentic dark-fantasy smoky-glass potion vial with meniscus, bubbles, and deep jewel glow."""
    y, x = np.mgrid[0:N, 0:N]
    v = y / float(N)
    u = x / float(N)
    g = fbm(N, N, 20, abs(hash(name)) % 900 + 20, 3)
    # Liquid fills bottom 62%; clear smoky glass neck above 64%
    liq = sstep(0.66, 0.59, v + 0.012 * np.sin(u * 4 * np.pi))
    meniscus = np.exp(-((v - 0.625) / 0.022) ** 2)
    # Jewel-toned depth: deeper at base/edges, luminous warm core in middle
    core = np.sin(np.clip(v / 0.64, 0, 1) * np.pi) ** 0.7
    liq_c = lerp(np.array(deep_col), np.array(glow_col), np.clip(0.25 + 0.65 * core + 0.18 * g, 0, 1))
    # Subtle effervescent bubbles inside liquid
    bub = sstep(0.58, 0.78, fbm(N, N, 42, abs(hash(name)) % 700 + 50, 2)) * liq
    liq_c = lerp(liq_c, np.array(glow_col) * 1.35 + 0.15, bub * 0.55)
    # Dark smoky antique glass neck (not opaque white!)
    glass_c = np.array([0.22, 0.25, 0.26]) * (0.85 + 0.25 * g)[..., None]
    col = lerp(glass_c, liq_c, liq)
    # Crisp luminous meniscus ring
    col = lerp(col, np.array(glow_col) * 1.25 + 0.20, meniscus * 0.65)
    r = np.clip(0.08 + 0.06 * (1 - liq) + 0.04 * g, 0.05, 0.20)
    m = np.full((N, N), 0.10)
    write(d, name, np.clip(col, 0, 1), normal_map(0.12 * g + 0.25 * meniscus, 0.6), np.ones((N, N)), r, m)


def bake_parchment(d, N=512):
    g, m = fbm(N, N, 45, 811, 3), fbm(N, N, 12, 812, 3)
    y, x = np.mgrid[0:N, 0:N]
    u, v = x / float(N), y / float(N)
    # Aged darkened scroll edges + handwritten ink lines
    edge = sstep(0.14, 0.0, np.minimum(v, 1.0 - v))
    lines = (np.sin(2 * np.pi * y / 16.0) > 0.72).astype(float) * (0.5 + 0.5 * np.sin(x * 0.18 + g * 5.0))
    base = np.array([0.70, 0.60, 0.42])
    col = base * (1.0 + 0.12 * g + 0.08 * m)[..., None] * (1.0 - 0.28 * lines[..., None]) * (1.0 - 0.30 * edge[..., None])
    write(d, "parch", np.clip(col, 0, 1), normal_map(0.35 * m + 0.12 * g, 1.0), np.ones((N, N)), np.full((N, N), 0.86), np.zeros((N, N)))


def bake_herb(d, N=256):
    """Dried sage-olive alchemical herb bundle."""
    g1, g2 = fbm(N, N, 32, 901, 3), fbm(N, N, 10, 902, 3)
    col = lerp(np.array([0.14, 0.22, 0.11]), np.array([0.30, 0.38, 0.18]), np.clip(0.5 + 0.45 * g1 + 0.25 * g2, 0, 1))
    write(d, "herb", np.clip(col, 0, 1), normal_map(0.5 * g1 + 0.25 * g2, 2.0), np.ones((N, N)) * 0.88, np.full((N, N), 0.88), np.zeros((N, N)))


def bake_scarfc(d, N=512):
    """Warm burnt-rust ochre woven inner hood lining."""
    g1, g2 = fbm(N, N, 36, 951, 3), fbm(N, N, 12, 952, 3)
    wv = _canvas_weave(N, 96)
    col = np.array([0.44, 0.20, 0.11]) * (1.0 + 0.18 * g2 + 0.10 * g1 + 0.06 * wv)[..., None]
    write(d, "scarfc", np.clip(col, 0, 1), normal_map(0.35 * wv + 0.30 * g1, 2.0), np.ones((N, N)) * 0.90, np.full((N, N), 0.90), np.zeros((N, N)))


def bake_wood(d, N=256):
    """Dark turned walnut wood for mortar & pestle."""
    y, x = np.mgrid[0:N, 0:N]
    g = fbm(N, N, 14, 981, 3)
    ring = 0.5 + 0.5 * np.sin(2 * np.pi * (x / float(N) * 10.0 + 0.8 * g))
    col = lerp(np.array([0.16, 0.10, 0.06]), np.array([0.30, 0.19, 0.11]), ring)
    write(d, "wood", np.clip(col, 0, 1), normal_map(0.35 * ring + 0.25 * g, 1.4), np.ones((N, N)) * 0.90, np.full((N, N), 0.62), np.zeros((N, N)))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    out = a[0]
    bake_coat(out)
    bake_sleeve_quilted(out)
    bake_mantle_runes(out)
    bake_cuff_brocade(out)
    bake_apron_embossed(out)
    bake_patched_trousers(out)
    bake_leather(out, "brown", [0.16, 0.095, 0.062], 701)
    bake_brass(out)
    bake_potion(out, "pot_grn", [0.03, 0.28, 0.05], [0.22, 0.88, 0.16])
    bake_potion(out, "pot_red", [0.36, 0.04, 0.02], [0.92, 0.26, 0.06])
    bake_potion(out, "pot_blu", [0.03, 0.16, 0.42], [0.18, 0.66, 0.95])
    bake_potion(out, "pot_purp", [0.22, 0.04, 0.38], [0.68, 0.18, 0.92])
    bake_potion(out, "pot_yel", [0.42, 0.26, 0.03], [0.92, 0.72, 0.14])
    bake_parchment(out)
    bake_herb(out)
    bake_scarfc(out)
    bake_wood(out)
    print("ALCH_M_TEX_V3_PASS")
