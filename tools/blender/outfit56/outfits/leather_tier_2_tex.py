"""Texture sheets of the female leather armour (tier 1) that no other outfit has: hide (dark undersuit), bootl (boots), armor (atlas of plates,
cops, scales and the embossed brow band) and cuirass (laid out on the cuirass's own grid: u = angle -180..180, v = hem..neckline).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/leather_tier_2_tex.py -- <tex dir> [sheet ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as X
from texkit import *

BASE = np.array([0.245, 0.135, 0.090]); LO = BASE * 0.24; HI = np.array([0.53, 0.345, 0.23])
# the armor atlas, 2048 square: name -> (u0, v0, width, height); shared with leather_tier_2.py
CELLS = {"lame": (0.0, 0.0, 1.0, 0.25), "plate": (0.0, 0.25, 0.5, 0.5), "cop": (0.5, 0.25, 0.5, 0.5),
         "scale0": (0.0, 0.75, 0.25, 0.25), "scale1": (0.25, 0.75, 0.25, 0.25), "emboss": (0.5, 0.75, 0.5, 0.125), "strip": (0.5, 0.875, 0.5, 0.125)}


def skin(h, w, seed):
    """tone and height of worn hide"""
    peb = np.abs(noise(h, w, 2.6, seed)); mid = fbm(h, w, 24, seed + 1, 3); big = fbm(h, w, 110, seed + 2, 4)
    cr = np.exp(-(np.abs(noise(h, w, 34, seed + 3, 16)) / 0.045)) * sstep(0.4, 1.7, big)
    return 0.09 * mid + 0.10 * big + 0.08 * (peb - 0.8) - 0.38 * cr, 0.40 * np.minimum(peb, 1.6) - 0.9 * cr + 0.25 * mid


def scars(h, w, n, seed, lmin=60, lmax=220):
    r = np.random.default_rng(seed); s = Strokes()
    for _ in range(n):
        x, y, a, l = r.uniform(0, w), r.uniform(0, h), r.uniform(0, np.pi), r.uniform(lmin, lmax)
        s.add([[x, y], [x + np.cos(a) * l, y + np.sin(a) * l]], [0.3, 1.6, 2.2, 1.2, 0.3])
    return s.raster(h, w)[0]


def border(d, stitch, along, width=1.0):
    """d = pixels from the edge: rubbed light rim, dark groove, stitches inside it. Returns tone, height, stitch mask"""
    rim = sstep(13 * width, 3 * width, d); groove = np.exp(-((d - 21 * width) / (5.5 * width)) ** 2)
    st = np.exp(-((d - 40 * width) / (6.0 * width)) ** 4) * (np.mod(along, 34 * width) < 21 * width) * stitch
    shade = np.exp(-np.clip(d - 21 * width, 0, None) / (60 * width)) * (d > 21 * width)
    return 0.62 * rim - 0.75 * groove - 0.20 * shade, 0.6 * rim - 1.6 * groove + 1.5 * st, st


def cell(kind, h, w, seed):
    t, g = skin(h, w, seed); yy, xx = np.mgrid[0:h, 0:w] + 0.5; k = np.zeros((h, w)); wd = 1.0
    if kind in ("cop",):
        r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)); a = np.arctan2(yy - h / 2, xx - w / 2); d = (1 - r) * w / 2
        ray = sstep(0.55, 0.85, np.cos(a * 34)) * np.exp(-((d - 38) / 26) ** 4)                     # whip stitches over the rim
        t = t + 0.5 * sstep(16, 4, d) - 0.7 * np.exp(-((d - 66) / 8) ** 2) + 0.30 * np.exp(-(r / 0.45) ** 2); g = g - 1.6 * np.exp(-((d - 66) / 8) ** 2) + 2.2 * ray; k = ray
    elif kind.startswith("scale"):
        x = np.abs(xx / w - 0.5) * 2; y = 1 - yy / h; lim = np.where(y < 0.45, 1.0, np.clip(1 - np.clip((y - 0.45) / 0.55, 0, 1) ** 1.45, 0, 1))
        d = np.minimum((lim - x) * w / 2, h * 1.0 * (1 - y) + 0 * x); t = t - 0.32 + 0.50 * sstep(30, 8, d) - 0.55 * np.exp(-((d - 52) / 13) ** 2) - 0.75 * sstep(0.42, 0.0, y) + 0.18 * np.exp(-(x / 0.35) ** 2); g = g - 1.2 * np.exp(-((d - 52) / 13) ** 2) + 1.4 * np.exp(-(x / 0.08) ** 2)
    elif kind == "emboss":
        s = Strokes(); q = h / 256.0                               # half of the band: the middle of the brow at x = 0
        for r_ in (1.0, 0.62, 0.28):                               # nested lozenge in the middle
            s.add([[0, h * (0.5 - 0.40 * r_)], [150 * r_ * q, h * 0.5], [0, h * (0.5 + 0.40 * r_)]], 5.5)
        s.add([[0, h * 0.5], [150 * q, h * 0.5]], 4.0)
        scroll_band(s, 175 * q, w - 30, h / 2, h * 0.25, (w - 205 * q) / 3, 5.5)
        for y in (0.09, 0.91):
            s.add([[0, y * h], [w, y * h]], 4.5)
        m, q = s.raster(h, w); near = gaussian_filter(m, 7); t = t - 0.10 - 0.55 * np.clip(near * 2, 0, 1) * (1 - m) + 0.60 * m * (0.5 + 0.5 * q); g = 0.4 * g + 5.0 * gaussian_filter(m, 1.6)
    else:
        d = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); al = np.where(np.minimum(xx, w - xx) < np.minimum(yy, h - yy), yy, xx)
        b, bh, k = border(d, 1.0, al); m = scars(h, w, 9, seed + 7, 50, 200)
        if kind == "plate":                                        # a big X cut into the pauldron
            s = Strokes()
            for p, q in (((0.36, 0.36), (0.64, 0.66)), ((0.35, 0.63), (0.66, 0.38))):
                s.add([[p[0] * w, p[1] * h], [q[0] * w, q[1] * h]], [0.5, 4.5, 5.5, 4.0, 0.5])
            m = np.maximum(m, s.raster(h, w)[0])
        t = t + b + 0.45 * gaussian_filter(m, 2.5) - 0.8 * m; g = g + bh - 1.4 * m
    col = ramp(LO, BASE, HI, t); col = lerp(col, np.array([0.50, 0.33, 0.21]), 0.75 * k)
    return col, g, np.clip(0.52 - 0.20 * t, 0.34, 0.85)


def armor(d):
    N = 2048; C = np.zeros((N, N, 3)); G = np.zeros((N, N, 3)); R = np.zeros((N, N))
    for i, (n, (u, v, w, h)) in enumerate(CELLS.items()):
        y, x, a, b = int(v * N), int(u * N), int(h * N), int(w * N); c, g, r = cell(n, a, b, 500 + 20 * i); C[y:y + a, x:x + b] = c; G[y:y + a, x:x + b] = normal_map(g, 1.5, False); R[y:y + a, x:x + b] = r
    write(d, "armor", C, G, np.ones((N, N)), R, np.zeros((N, N)))


def cuirass(d):
    W, H = 4096, 1024; t, g = skin(H, W, 700); U = ((np.arange(W) + 0.5) / W - 0.5)[None] * 360; V = ((np.arange(H) + 0.5) / H)[:, None]; T = np.abs(U)
    t = t + 0.34 * np.exp(-((T - 33) / 17) ** 2 - ((V - 0.66) / 0.17) ** 2) - 0.35 * np.exp(-(T / 11) ** 2) - 0.30 * np.exp(-((T - 33) / 26) ** 2 - ((V - 0.42) / 0.07) ** 2)      # rubbed bust, shade under and between
    px = W / 360.0; vv = np.linspace(0, 1, 80); seams = [lambda v: 21 + 13 * np.sin(np.clip(v, 0, 0.8) * 2.2) + 14 * np.clip(v - 0.62, 0, 1) ** 1.2 * 1.5, lambda v: 62 + 8 * v, lambda v: 118 - 4 * v, lambda v: 152 - 6 * v]
    st = np.zeros((H, W))
    for f in seams:
        q = (T - np.interp(V, vv, f(vv))) * px; t = t - 0.85 * np.exp(-(q / 5.5) ** 2) + 0.28 * np.exp(-((np.abs(q) - 13) / 6) ** 2); g = g - 1.8 * np.exp(-(q / 5.5) ** 2) + 0.5 * np.exp(-((np.abs(q) - 13) / 6) ** 2)
        z = np.mod(V * H + 0.55 * q, 40); st = np.maximum(st, (z < 9) * (np.abs(q) < 24))       # slanting whip stitches across the seam
    b, bh, k = border(np.minimum(V, 1 - V) * H + 0 * U, 1.0, U * px); st = np.maximum(st, k); m = scars(H, W, 46, 707, 40, 170)
    st = gaussian_filter(st.astype(float), 1.0); t = t + b + 0.40 * gaussian_filter(m, 2.5) - 0.65 * m; g = g + bh + 1.8 * st - 1.2 * m
    col = lerp(ramp(LO, BASE, HI, t), np.array([0.47, 0.30, 0.19]), 0.8 * st); write(d, "cuirass", col, normal_map(g, 1.6), np.ones((H, W)), np.clip(0.50 - 0.20 * t, 0.32, 0.85), np.zeros((H, W)))


def tile_of(d, name, base, seed, hi=1.9, rough=0.60):
    """seamless worn hide, 0.5 m a side: even tone, fine grain, a few creases"""
    t, g = skin(2048, 2048, seed); write(d, name, ramp(base * 0.30, base, np.minimum(base * hi, 1), t), normal_map(g, 1.4), np.ones(t.shape), np.clip(rough - 0.14 * t, 0.36, 0.9), np.zeros(t.shape))


def leather(d):
    tile_of(d, "leather", BASE, 860, 1.9, 0.54)


def leather2(d):
    tile_of(d, "leather2", BASE * 0.62, 890, 1.9, 0.60)


def hide(d):
    tile_of(d, "hide", np.array([0.165, 0.128, 0.100]), 800, 1.7, 0.72)


def glove(d):
    t, g = skin(2048, 2048, 920); t = 0.85 * t; write(d, "glove", ramp(BASE * 0.25, BASE * 0.74, BASE * 1.5, t), normal_map(g, 1.3), np.ones(t.shape), np.clip(0.76 - 0.06 * t, 0.66, 0.9), np.zeros(t.shape))       # soft and matt: no shiny patches on the fingers


def bootl(d):
    tile_of(d, "bootl", np.array([0.225, 0.150, 0.105]), 830, 1.8, 0.62)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[0], exist_ok=True); fns = {f.__name__: f for f in (armor, cuirass, leather, leather2, hide, bootl, glove)}
    for n in a[1:] or fns:
        fns[n](a[0])
    print("TEX PASS")
