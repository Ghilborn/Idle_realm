"""Own sheets of plate tier 2: dark scratched steel with rust in the cuts, blue wool, the ragged muddy skirt, dark arming cloth.
  blender -b --factory-startup --python-exit-code 1 --python outfits/plate_tier_2_tex.py -- "<tex dir>" "--palette=<json>"   """
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as K
from texkit import *

A = sys.argv[sys.argv.index("--") + 1:]; d = next(a for a in A if not a.startswith("--")); K.set_palette(json.load(open(next(a.split("=", 1)[1] for a in A if a.startswith("--palette=")), encoding="utf-8")))
BLUE, ST = K.BURG, K.STEEL; MUD = np.array([0.290, 0.245, 0.195]); RUST = np.array([0.27, 0.150, 0.090])


def steel():
    """0.5 m a side: smooth dark plate, soft cloudy polish, groups of short gouges with a bright lip and rust, thin long scratches"""
    N = 2048; r = np.random.default_rng(822); big, mid = fbm(N, N, 190, 823, 3), fbm(N, N, 48, 824, 4); fine, br = fbm(N, N, 9, 825, 3), noise(N, N, 0.8, 826, 34); hair, cut = Strokes(), Strokes()
    for i in range(120):
        a = r.normal(1.0, 0.5) * r.choice([-1, 1], p=[0.35, 0.65]); l = r.uniform(25, 140); x, y = r.uniform(l, N - l, 2); k = np.linspace(-0.5, 0.5, 7); b = r.normal(0, 0.10) * l
        hair.add(np.column_stack([x + np.cos(a) * l * k - np.sin(a) * b * k * k * 4, y + np.sin(a) * l * k + np.cos(a) * b * k * k * 4]), np.array([0.3, 0.8, 1.1, 0.8, 0.3]) * r.uniform(0.6, 1.1))
    for i in range(34):
        x0, y0 = r.uniform(260, N - 260, 2); a0 = r.normal(0.95, 0.35) * r.choice([-1, 1], p=[0.3, 0.7])
        for j in range(r.integers(1, 4)):
            a = a0 + r.normal(0, 0.25); l = r.uniform(45, 170); x, y = x0 + r.normal(0, 40), y0 + r.normal(0, 40); k = np.linspace(-0.5, 0.5, 5)
            cut.add(np.column_stack([x + np.cos(a) * l * k, y + np.sin(a) * l * k]), np.array([0.4, 1.4, 2.4, 1.2, 0.3]) * r.uniform(1.0, 2.3))
    m, _ = hair.raster(N, N); c, _ = cut.raster(N, N); lip = np.clip(np.roll(c, (3, 2), (0, 1)) - c, 0, 1); halo = np.clip(gaussian_filter(c, 11, mode="wrap") * 2.4, 0, 1)
    stain = sstep(-0.6, 3.6, 0.9 * big + 0.5 * mid + 0.12 * fine)
    col = ramp(ST * 0.40, ST, np.minimum(ST * 1.55, 1), 0.09 * big + 0.05 * mid + 0.03 * br + 0.30 * m + 0.85 * lip); col = lerp(col, np.array([0.235, 0.165, 0.120]), np.clip(0.30 * stain + 0.42 * halo * (0.7 + 0.3 * np.clip(fine, -1, 1)), 0, 1)); col = lerp(col, RUST * 0.72, 0.9 * c)
    write(d, "steel", col, normal_map(0.9 * mid + 0.05 * br - 0.5 * gaussian_filter(m, 0.8, mode="wrap") - 3.0 * gaussian_filter(c, 1.3, mode="wrap"), 1.0), np.ones((N, N)), np.clip(0.36 - 0.05 * big + 0.02 * br + 0.18 * stain + 0.22 * halo + 0.2 * c, 0.22, 0.85), np.clip(0.95 - 0.20 * stain - 0.35 * halo - 0.4 * c, 0.2, 1))


def weave(X, Y, f, p=7.0):
    a = np.sin(2 * np.pi * X / p) * np.sin(2 * np.pi * Y / p); return 0.09 * a + 0.05 * f


def bluecloth():
    """0.5 m a side: tunic and trousers, one blue with a little brown dust"""
    N = 2048; Y, X = np.mgrid[0:N, 0:N]; big, mid = fbm(N, N, 170, 831, 3), fbm(N, N, 40, 832, 3); f = noise(N, N, 0.9, 833, 6); w = weave(X, Y, f, 8.0)
    col = ramp(BLUE * 0.38, BLUE, np.minimum(BLUE * 1.5 + 0.02, 1), 0.13 * big + 0.09 * mid); col = lerp(col, MUD * 0.8, 0.30 * sstep(-0.4, 3.6, 0.6 * mid + 0.9 * big)); col = np.clip(col * (1 + w)[..., None], 0, 1)
    write(d, "bluecloth", col, normal_map(7 * w + 1.4 * mid, 0.9), np.ones((N, N)), np.full((N, N), 0.88), np.zeros((N, N)))


def darkcloth():
    """0.25 m a side: near-black padded arming cloth"""
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; base = np.array([0.105, 0.100, 0.100]); mid = fbm(N, N, 40, 841, 4); f = noise(N, N, 0.9, 842, 6); w = weave(X, Y, f, 8.0)
    col = np.clip(ramp(base * 0.5, base, base * 1.7, 0.22 * mid) * (1 + w)[..., None], 0, 1); write(d, "darkcloth", col, normal_map(6 * w + 1.5 * mid, 0.9), np.ones((N, N)), np.full((N, N), 0.82), np.zeros((N, N)))


def ragskirt():
    """whole skirt: u = once round (front edge to front edge, about 1.25 m), v = height 0.66 .. 1.16. Mud fades up from the hem"""
    h, N = 1024, 2048; Y, X = np.mgrid[0:h, 0:N]; z = 0.66 + 0.5 * Y / h; big, mid, fine = fbm(h, N, 110, 851, 3), fbm(h, N, 30, 852, 4), fbm(h, N, 6, 853, 3); f = noise(h, N, 0.9, 854, 6); w = weave(X, Y, f); run = noise(h, N, 70, 855, 9)
    fold = gaussian_filter(noise(h, N, 160, 856, 26), (30, 0)); fold /= fold.std(); low = sstep(1.12, 0.80, z)
    mud = np.clip(np.interp(z, [0.70, 0.76, 0.84, 0.95, 1.06], [1.50, 1.12, 0.46, 0.13, 0.04]) * (1 + 0.24 * big + 0.16 * mid + 0.14 * run + 0.05 * fine), 0, 1); spots = 0.45 * sstep(0.6, 3.4, 0.7 * mid + 0.8 * big + 0.1 * fine)
    col = ramp(BLUE * 0.32, BLUE, np.minimum(BLUE * 1.55 + 0.02, 1), 0.10 * big + 0.07 * mid + 0.17 * fold * low); col = lerp(col, MUD * (0.88 + 0.13 * np.clip(mid + 0.6 * fine, -1.8, 1.8) + 0.08 * np.clip(fold, -1.5, 1.5))[..., None], np.maximum(0.88 * mud, spots * 0.75))
    seam = np.zeros((h, N), bool)
    for u in (0.018, 0.25, 0.5, 0.75, 0.982):
        seam |= np.abs(X / N - u) < 0.0011
    col = np.clip(col * (1 + w)[..., None], 0, 1); col = lerp(col, col * 0.45, 0.8 * seam)
    write(d, "ragskirt", col, normal_map(6 * w + 1.3 * mid + 3.0 * fold * low + 0.8 * mud * fine - 3 * gaussian_filter(seam.astype(float), 1.2), 0.9), np.clip(0.92 + 0.10 * fold * low, 0.6, 1), np.full((h, N), 0.9), np.zeros((h, N)))


def leather():
    """0.5 m a side: smooth worn strap leather, fine grain, soft rubbing (the shared sheet looks cracked on narrow straps)"""
    N = 2048; L = K.LEATHER; big, mid, fine = fbm(N, N, 130, 861, 3), fbm(N, N, 30, 862, 3), noise(N, N, 2.6, 863); s = Strokes(); r = np.random.default_rng(864)
    for i in range(160):
        a = r.uniform(0, np.pi); l = r.uniform(15, 90); x, y = r.uniform(l, N - l, 2); k = np.linspace(-0.5, 0.5, 4); s.add(np.column_stack([x + np.cos(a) * l * k, y + np.sin(a) * l * k]), np.array([0.3, 1.0, 0.8, 0.3]) * r.uniform(0.6, 1.4))
    m, _ = s.raster(N, N); write(d, "leather", ramp(L * 0.42, L, np.minimum(L * 1.7, 1), 0.13 * big + 0.09 * mid + 0.05 * fine + 0.35 * m), normal_map(0.30 * fine + 0.5 * mid - 0.5 * m, 1.0), np.ones((N, N)), np.clip(0.60 - 0.05 * mid - 0.10 * m, 0.35, 0.9), np.zeros((N, N)))


def smooth_plain(name):
    """the "plain" row of a trim sheet (rims, buckles, rivets) as smooth worn metal, without its grain"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{d}/{name}_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); n = b - a; r = gaussian_filter(noise(1, w, 150, 871), (0, 10), mode="wrap") * np.ones((n, 1))
        if k == "col":
            m = np.median(q[a:b].reshape(-1, 3), 0); q[a:b] = m * (1 + 0.05 * r)[..., None] * (1.12 + 0.0 * m)
        else:
            q[a:b] = [0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), np.clip(0.34 + 0.02 * r, 0.2, 0.6), np.full_like(r, 0.95)])
        save(np.clip(q, 0, 1), f"{d}/{name}_{k}.png")


leather(); smooth_plain("trim"); smooth_plain("trim2"); steel(); bluecloth(); darkcloth(); ragskirt(); print("TEX PASS own")
