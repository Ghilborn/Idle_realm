"""Own sheets of plate tier 4: blackened dragon scales with copper-brown worn ridges and edges, black steel, near-black brown cloth, ragged skirt, strap leather.
  blender -b --factory-startup --python-exit-code 1 --python outfits/plate_tier_4_tex.py -- "<tex dir>" "--palette=<json>"   """
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as K
from texkit import *

A = sys.argv[sys.argv.index("--") + 1:]; d = next(a for a in A if not a.startswith("--")); K.set_palette(json.load(open(next(a.split("=", 1)[1] for a in A if a.startswith("--palette=")), encoding="utf-8")))
ST = K.STEEL; COP = np.array([0.385, 0.262, 0.185]); RUST = np.array([0.175, 0.122, 0.090]); BROWN = K.BURG


def scratches(N, seed, n, lo, hi, wd, ang, spread, M=None):
    s = Strokes(); r = np.random.default_rng(seed); M = M or N
    for _ in range(n):
        a = r.normal(ang, spread); l = r.uniform(lo, hi); x, y = r.uniform(0, M), r.uniform(0, N); k = np.linspace(-0.5, 0.5, 5); b = r.normal(0, 0.12) * l
        s.add(np.column_stack([x + np.cos(a) * l * k - np.sin(a) * b * k * k * 4, y + np.sin(a) * l * k + np.cos(a) * b * k * k * 4]), np.array([0.2, 0.9, 1.2, 0.8, 0.2]) * r.uniform(0.6, 1.3) * wd)
    return s.raster(N, M)[0]


def steel():
    """0.5 m a side: black steel, cloudy, fine scratches, a few brown worn places"""
    N = 2048; big, mid, fine, br = fbm(N, N, 170, 11, 3), fbm(N, N, 44, 12, 4), fbm(N, N, 8, 13, 3), noise(N, N, 0.8, 14, 26); m = scratches(N, 15, 170, 25, 150, 1.0, 1.0, 0.6); c = scratches(N, 16, 60, 30, 110, 1.9, 1.1, 0.5)
    st = sstep(0.2, 3.2, 0.9 * big + 0.6 * mid + 0.25 * fine); w = np.clip(gaussian_filter(c, 7, mode="wrap") * 1.6, 0, 1) * sstep(-0.3, 1.2, big)
    col = ramp(ST * 0.45, ST, np.minimum(ST * 1.75, 1), 0.13 * big + 0.09 * mid + 0.04 * br + 0.45 * m); col = lerp(col, RUST, 0.42 * st); col = lerp(col, COP, np.clip(0.75 * c * sstep(-0.3, 1.2, big) + 0.30 * w, 0, 0.8))
    write(d, "steel", col, normal_map(1.1 * mid + 0.05 * br - 0.5 * gaussian_filter(m, 0.8, mode="wrap") - 1.8 * gaussian_filter(c, 1.4, mode="wrap"), 1.0), np.ones((N, N)), np.clip(0.40 - 0.05 * big + 0.02 * br + 0.16 * st + 0.12 * w, 0.26, 0.8), np.clip(0.93 - 0.22 * st - 0.15 * w, 0.3, 1))


def scale_sheet(name, seed, brown=0.0, wrinkle=0.0):
    """4 x 4 cells, one tooth of a scale plate each: u across (ridge in the middle), v 0 at the worn lower edge, 0.11 m high"""
    n = 512; N = 4 * n; big, mid, fine = fbm(N, N, 90, seed, 3), fbm(N, N, 28, seed + 1, 4), fbm(N, N, 6, seed + 2, 3); br = noise(N, N, 18, seed + 3, 0.9); Y, X = np.mgrid[0:N, 0:N]; cx, cy_ = X // n, Y // n; x = ((X % n) + 0.5) / n * 2 - 1; v = ((Y % n) + 0.5) / n; r = np.random.default_rng(seed + 9); pick = lambda a, b: r.uniform(a, b, (4, 4))[cy_, cx]
    ax = np.abs(x); jit = 0.5 + 0.5 * np.tanh(1.1 * mid + 0.7 * fine); s = Strokes()
    for i in range(4):                                             # cuts running down and out from the ridge, like veins
        for j in range(4):
            for _ in range(r.integers(7, 12)):
                g = r.choice([-1, 1]); x0, y0 = (0.5 + g * r.uniform(0.02, 0.28)) * n, r.uniform(0.05, 0.85) * n; a = -np.pi / 2 + g * r.uniform(0.15, 0.75); l = r.uniform(0.08, 0.34) * n; k = np.linspace(0, 1, 5); q = np.column_stack([x0 + np.cos(a) * l * k + g * 12 * k * k, y0 + np.sin(a) * l * k]); q = np.clip(q, 5, n - 5); s.add(q + [j * n, i * n], np.array([2.6, 2.4, 1.7, 0.9, 0.2]) * r.uniform(0.6, 1.5))
    cut = s.raster(N, N)[0]; hair = scratches(N, seed + 5, 260, 15, 90, 0.8, 1.2, 0.7)
    rg = np.exp(-(ax / (0.030 + 0.050 * jit)) ** 2) * np.clip(pick(0.45, 1.0) * (0.45 + 0.9 * jit) * (1.12 - 0.55 * v), 0, 1); hal = np.exp(-ax / 0.17) * (0.10 + 0.40 * jit) * (1.1 - 0.7 * v)
    ed = np.clip(np.exp(-(v / (0.030 + 0.030 * jit)) ** 1.4) * 1.05, 0, 1); eh = np.exp(-v / 0.13) * (0.20 + 0.55 * jit)
    st = ramp(ST * 0.42, ST * np.array([0.97, 1.0, 0.99]), np.minimum(ST * 1.8, 1), 0.10 * big + 0.12 * mid + 0.05 * br * wrinkle + 0.35 * hair - 0.10 * sstep(0.6, 1.0, v)); st = lerp(st, RUST, np.clip(0.16 * sstep(-0.5, 2.2, big + 0.5 * mid) + brown, 0, 1))
    col = lerp(st, lerp(RUST * np.ones_like(st), COP, 0.35 * np.ones_like(v)), np.clip(0.75 * np.maximum(hal, eh), 0, 0.8)); col = lerp(col, COP * (0.85 + 0.30 * jit)[..., None], np.clip(np.maximum(0.92 * rg, 0.95 * ed), 0, 1)); col = lerp(col, COP * 0.9, 0.70 * cut * (0.3 + 0.7 * jit)); col = col * (1 - 0.22 * sstep(0.80, 1.0, ax) * sstep(0.02, 0.10, v) - 0.15 * sstep(0.7, 1, v))[..., None]
    wear = np.maximum(rg, ed); h = 0.7 * mid + 0.10 * fine + 0.55 * wrinkle * br + 0.9 * wrinkle * mid - 1.4 * gaussian_filter(cut, 1.2) + 1.2 * wear
    write(d, name, np.clip(col, 0, 1), normal_map(h, 1.0), np.clip(1 - 0.35 * sstep(0.7, 1, v), 0, 1), np.clip(0.41 - 0.04 * big + 0.05 * mid + 0.10 * np.maximum(hal, eh) - 0.06 * wear, 0.24, 0.8), np.clip(0.92 - 0.30 * np.maximum(hal, eh) - 0.05 * wear, 0.4, 1))


def weave(X, Y, f, p=8.0):
    return 0.09 * np.sin(2 * np.pi * X / p) * np.sin(2 * np.pi * Y / p) + 0.05 * f


def browncloth():
    """0.25 m a side: near-black brown padded cloth of sleeves and trousers"""
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; big, mid = fbm(N, N, 120, 41, 3), fbm(N, N, 34, 42, 4); w = weave(X, Y, noise(N, N, 0.9, 43, 6)); b = BROWN
    col = np.clip(ramp(b * 0.5, b, b * 1.6, 0.16 * mid + 0.10 * big) * (1 + w)[..., None], 0, 1); write(d, "browncloth", col, normal_map(6 * w + 1.5 * mid, 0.9), np.ones((N, N)), np.full((N, N), 0.86), np.zeros((N, N)))


def ragskirt():
    """whole skirt: u = once round, v = height 0.64 .. 1.16; dust fades up from the hem in the cloth's own hue"""
    h, N = 1024, 2048; Y, X = np.mgrid[0:h, 0:N]; z = 0.64 + 0.52 * Y / h; big, mid, fine = fbm(h, N, 110, 51, 3), fbm(h, N, 30, 52, 4), fbm(h, N, 6, 53, 3); w = weave(X, Y, noise(h, N, 0.9, 54, 6), 7.0); fold = gaussian_filter(noise(h, N, 150, 56, 24), (30, 0)); fold /= fold.std(); b = np.array([0.150, 0.108, 0.082]); dust = np.array([0.285, 0.215, 0.160])
    k = np.clip(np.interp(z, [0.68, 0.76, 0.86, 1.0], [0.95, 0.62, 0.24, 0.05]) * (1 + 0.32 * big + 0.24 * mid + 0.05 * fine), 0, 1); col = ramp(b * 0.4, b, b * 1.6, 0.14 * big + 0.10 * mid + 0.16 * fold); col = lerp(col, dust * (0.95 + 0.10 * np.clip(mid, -2, 2))[..., None], 0.85 * k); col = np.clip(col * (1 + w)[..., None], 0, 1)
    write(d, "ragskirt", col, normal_map(6 * w + 1.3 * mid + 2.5 * fold, 0.9), np.clip(0.92 + 0.08 * fold, 0.6, 1), np.full((h, N), 0.9), np.zeros((h, N)))


def hide(name, L, seed, rough):
    """0.5 m a side: smooth worn leather, fine grain, soft rubbing"""
    N = 2048; big, mid, fine = fbm(N, N, 130, seed, 3), fbm(N, N, 30, seed + 1, 3), noise(N, N, 2.4, seed + 2); m = scratches(N, seed + 3, 170, 15, 90, 0.9, 0.5, 1.5)
    write(d, name, ramp(L * 0.42, L, np.minimum(L * 1.7, 1), 0.14 * big + 0.10 * mid + 0.05 * fine + 0.35 * m), normal_map(0.30 * fine + 0.6 * mid - 0.5 * m, 1.0), np.ones((N, N)), np.clip(rough - 0.05 * mid - 0.08 * m, 0.35, 0.9), np.zeros((N, N)))


def smooth_plain(name):
    """the "plain" row of a trim sheet as smooth worn metal, without its grain (helper of plate_tier_2)"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{d}/{name}_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); n = b - a; r = gaussian_filter(noise(1, w, 150, 71), (0, 10), mode="wrap") * np.ones((n, 1))
        if k == "col":
            m = K.METAL2 * np.ones((n, w, 3)); g = sstep(-0.9, 0.7, noise(1, w, 60, 72) * np.ones((n, 1))); g = np.where(np.arange(w)[None] < 0.2 * w, 1, g); m = lerp(m * 0.75, COP * 0.92, g) if name == "trim" else m; q[a:b] = m * (1 + 0.10 * r)[..., None]
        else:
            q[a:b] = [0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), np.clip(0.37 + 0.03 * r, 0.2, 0.6), np.full_like(r, 0.93)])
        save(np.clip(q, 0, 1), f"{d}/{name}_{k}.png")


if "--scales" in A:
    steel(); scale_sheet("dscale", 81); scale_sheet("dscaleb", 91, 0.26, 0.22); raise SystemExit(0)
L = K.LEATHER; smooth_plain("trim"); smooth_plain("trim2"); hide("leather", L, 61, 0.66); hide("leather2", L * np.array([0.52, 0.56, 0.60]), 65, 0.70); steel(); scale_sheet("dscale", 81); scale_sheet("dscaleb", 91, 0.26, 0.22); browncloth(); ragskirt(); print("TEX PASS own")
Z = np.zeros((256, 256)); write(d, "blackcut", np.full((256, 256, 3), 0.018), normal_map(Z, 1.0), Z + 1, Z + 0.95, Z)
