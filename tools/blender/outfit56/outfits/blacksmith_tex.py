"""Own sheets of the blacksmith outfit: bapron (the scorched apron, unrolled on its own grid), btrousR / btrousL (one leg unrolled), and the tiles bshirt (stained linen),
bglove, bboot, bstrap (worn leathers) and bband (rows for belts, welts and stitched seams). Also smooths the "plain" metal row of the shared trim sheets.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/blacksmith_tex.py -- <tex dir> <palette.json> [sheet ...]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *

# the apron sheet covers 0.95 m each way: u = 0.5 + arc / 0.95 (arc = angle * 0.165 m), v = (z - 0.66) / 0.95. Same curve as APRON in blacksmith.py
APZ = [0.68, 0.80, 1.00, 1.14, 1.185, 1.235, 1.275, 1.32, 1.38, 1.456]
APA = [106, 111, 122, 133, 137, 136, 100, 76, 62, 47]


def edge_arc(z):
    from scipy.interpolate import PchipInterpolator
    return np.radians(PchipInterpolator(APZ, APA)(np.clip(z, 0.68, 1.456))) * 0.165


def hide_cols(N, base, dark, rust, seed, s=1.0, H=None):
    """worn work leather: colour, height and roughness; burnished dark clouds, rust-brown rubbed areas, fine pebble, long soft creases"""
    H = H or N; cell = noise(H, N, 2.4 * s, seed); peb = np.minimum(np.abs(cell), 1.6); big = fbm(H, N, 120 * s, seed + 1, 4); big2 = fbm(H, N, 95 * s, seed + 7, 4); mid = fbm(H, N, 22 * s, seed + 2, 3); fine = noise(H, N, 1.0, seed + 9)
    scr = np.exp(-(np.abs(noise(H, N, 46 * s, seed + 4, 8 * s)) / 0.010)) * sstep(1.1, 2.1, noise(H, N, 40 * s, seed + 5))
    t = 0.10 * mid + 0.05 * (peb - 0.8) + 0.04 * fine; col = ramp(base * 0.45, base, base * 1.6, t)
    k = np.clip(sstep(-1.4, 2.6, big + 0.22 * mid), 0, 1); col = lerp(col, ramp(dark * 0.5, dark, dark * 1.5, t), 0.85 * k)
    r = np.clip(sstep(-1.0, 3.0, big2 + 0.45 * mid + 0.30 * fine), 0, 1); col = lerp(col, ramp(rust * 0.5, rust, rust * 1.4, t * 1.4), 0.72 * r); col = lerp(col, rust * 1.15, 0.45 * scr)
    return col, 0.34 * peb + 0.22 * mid - 0.4 * scr, 0.55 - 0.05 * mid + 0.07 * r - 0.05 * k, big, mid, fine


BASE, DARK, RUST = np.array([0.240, 0.140, 0.086]), np.array([0.128, 0.084, 0.062]), np.array([0.420, 0.246, 0.135])


def bapron(d):
    N = 2048; L = 0.95; m = N / L; Y, X = np.mgrid[0:N, 0:N]; a = (X / N - 0.5) * L; z = 0.66 + Y / N * L
    col, h, ro, big, mid, fine = hide_cols(N, BASE * 1.02, DARK * 1.05, RUST, 1200, 1.0)
    w1, w2 = fbm(N, N, 60, 1230, 4), fbm(N, N, 60, 1240, 4); sc = np.zeros((N, N))              # soot and scorch: soft patches with ragged insides
    for x0, z0, sx, sz, k in ((-0.045, 1.335, 0.070, 0.065, 1.0), (0.050, 1.345, 0.060, 0.065, 0.9), (0.010, 1.415, 0.045, 0.022, 0.55), (0.085, 1.27, 0.03, 0.03, 0.5), (-0.105, 0.800, 0.085, 0.060, 1.0), (0.065, 0.785, 0.085, 0.060, 0.95),
                              (0.105, 0.90, 0.045, 0.05, 0.6), (-0.02, 0.715, 0.07, 0.02, 0.45), (0.21, 0.80, 0.05, 0.06, 0.6), (-0.23, 0.84, 0.05, 0.07, 0.6), (-0.13, 1.03, 0.04, 0.03, 0.4)):
        q = ((a - x0) / sx + 0.25 * w1) ** 2 + ((z - z0) / sz + 0.25 * w2) ** 2; sc = np.maximum(sc, k * np.exp(-0.75 * q))
    sc = np.clip(sc * (0.92 + 0.16 * mid), 0, 1); soot = np.array([0.118, 0.122, 0.128]); col = lerp(col, ramp(soot * 0.55, soot, soot * 1.7, 0.10 * mid + 0.05 * fine), 0.80 * sstep(0.05, 0.95, sc))
    hem = sstep(0.80, 0.68, z + 0.018 * w1); col = lerp(col, RUST * 0.98 * (1 + 0.10 * np.clip(mid, -2, 2))[..., None], 0.42 * hem)
    ed = np.minimum(np.minimum(edge_arc(z) - np.abs(a), z - 0.68), 1.456 - z); col = lerp(col, RUST * 0.9, 0.35 * np.exp(-(np.maximum(ed, 0) / 0.010) ** 2))
    st = Strokes(); r = np.random.default_rng(1250)                                              # cuts and cracks
    def crack(x0, z0, ang, ln, wd):
        n = 9; s = np.linspace(0, 1, n); p = np.column_stack([x0 + np.cos(ang) * ln * s, z0 + np.sin(ang) * ln * s]) + r.normal(0, ln * 0.035, (n, 2)); q = np.column_stack([(p[:, 0] / L + 0.5) * N, (p[:, 1] - 0.66) * m]); wds = np.array([0.2, 0.7, 1, 0.6, 0.2]) * wd; st.add(q, wds)
        for i in range(2, n - 2, 2):
            b = ang + r.choice([-1, 1]) * r.uniform(0.6, 1.2); l = ln * r.uniform(0.08, 0.22) * m; st.add(np.column_stack([q[i, 0] + np.cos(b) * l * np.linspace(0, 1, 4), q[i, 1] + np.sin(b) * l * np.linspace(0, 1, 4)]), np.array([0.7, 0.4, 0.1]) * wd)
    for c in ((0.018, 1.412, 0.55, 0.030, 3.2), (-0.070, 1.318, 0.35, 0.034, 3.6), (0.028, 1.330, 1.2, 0.035, 3.4), (0.045, 1.375, 0.8, 0.012, 3.0), (-0.115, 0.835, -0.75, 0.080, 4.2), (0.012, 0.785, 1.35, 0.030, 3.4), (0.050, 0.762, 0.35, 0.045, 3.4), (0.035, 0.840, 0.6, 0.025, 2.8), (0.190, 0.82, 1.1, 0.04, 3.2), (-0.21, 0.78, 0.4, 0.04, 3.2)):
        crack(*c)
    cm, cg = st.raster(N, N); halo = gaussian_filter(cm, 3.5); col = lerp(col, RUST * 1.05, np.clip(1.2 * halo - cm, 0, 1) * 0.55); col = lerp(col, np.array([0.045, 0.040, 0.038]), 0.92 * cm)
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(edge_arc(z[:, 0])), np.diff(z[:, 0])))])[:, None]                 # stitching along the edges, as sewn
    def stitch(dist, along, step=0.0066, wd=0.0011):
        return np.exp(-(dist / wd) ** 2) * ((along % step) < step * 0.66)
    ins = (z > 0.688) & (z < 1.448); inx = np.abs(a) < edge_arc(z) - 0.006
    s1 = stitch((np.abs(a) - edge_arc(z) + 0.0125) * 0.9, arc) * ins; s2 = np.maximum(stitch(z - 1.4435, np.abs(a)), stitch(z - 0.6935, np.abs(a))) * inx; s = np.clip(np.maximum(s1, s2), 0, 1)
    gr = np.maximum(np.exp(-(((np.abs(a) - edge_arc(z) + 0.0125)) / 0.0024) ** 2) * ins, np.maximum(np.exp(-((z - 1.4435) / 0.0024) ** 2), np.exp(-((z - 0.6935) / 0.0024) ** 2)) * inx)
    col = col * (1 - 0.45 * gr)[..., None]; col = lerp(col, np.array([0.36, 0.215, 0.12]), 0.85 * s)
    write(d, "bapron", col, normal_map(h * (1 - 0.3 * sc) + 0.30 * big - 1.4 * gaussian_filter(cm, 0.8) - 0.9 * gr + 1.2 * s, 1.5), np.clip(1 - 0.4 * cm - 0.3 * gr, 0.4, 1), np.clip(ro - 0.10 * sc + 0.2 * cm, 0.36, 0.9), np.zeros((N, N)))


def _hide(d, name, base, dark, rust, seed):
    """seamless, 0.5 m a side"""
    N = 2048; col, h, ro, big, mid, _ = hide_cols(N, base, dark, rust, seed, 1.0); write(d, name, col, normal_map(h + 0.35 * mid, 1.4), np.ones((N, N)), np.clip(ro, 0.36, 0.9), np.zeros((N, N)))


def bglove(d):
    _hide(d, "bglove", np.array([0.262, 0.158, 0.098]), np.array([0.150, 0.098, 0.070]), np.array([0.390, 0.232, 0.130]), 1300)


def bboot(d):
    _hide(d, "bboot", np.array([0.240, 0.160, 0.110]), np.array([0.165, 0.116, 0.084]), np.array([0.300, 0.198, 0.128]), 1330)


def bstrap(d):
    _hide(d, "bstrap", np.array([0.240, 0.138, 0.088]), np.array([0.150, 0.092, 0.064]), np.array([0.345, 0.195, 0.110]), 1360)


def bshirt(d):
    """seamless, 0.5 m a side: greige linen, slubs, faint hanging creases, washed-in work dirt"""
    N = 2048; p = 7; yy, xx = np.mgrid[0:N, 0:N]; P = N / round(N / p / 2) / 2; a = np.sin(xx * np.pi / P) ** 2; b = np.sin(yy * np.pi / P) ** 2; o = (np.floor(xx / P) + np.floor(yy / P)) % 2
    th = np.where(o > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)); c = np.array([0.655, 0.575, 0.460]); sl = noise(N, N, 1.0, 1400, 70) + noise(N, N, 70, 1401, 1.0); drape = noise(N, N, 170, 1402, 22) + 0.7 * noise(N, N, 60, 1403, 26); dirt = np.maximum(fbm(N, N, 150, 1404, 4) - 0.1, 0); soft = fbm(N, N, 60, 1405, 3)
    t = 0.26 * (th - 0.5) + 0.040 * sl + 0.050 * drape + 0.045 * soft - 0.17 * dirt; col = ramp(c * np.array([0.50, 0.44, 0.36]), c, np.array([0.84, 0.785, 0.67]), t)
    write(d, "bshirt", col, normal_map(0.35 * th + 0.07 * sl + 1.6 * drape, 1.4), np.clip(0.95 + 0.04 * drape, 0.7, 1), np.clip(0.88 - 0.02 * soft, 0.7, 1), np.zeros((N, N)))


def _trous(d, name, seed):
    """one leg unrolled: u 0 inside, 0.25 front, 0.5 outside, 0.75 back (0.60 m round); v = (z - 0.22) / 1.0"""
    H, N = 2048, 1228; Y, X = np.mgrid[0:H, 0:N]; u = X / N; z = 0.22 + Y / H; c = np.array([0.148, 0.143, 0.136]); br = np.array([0.335, 0.232, 0.142]); tw = np.sin(2 * np.pi * (X * (N // 7) / N * 7 / 7 + Y * 293 / H * 0 + Y / 7)) * 0.5 + 0.5
    sp = lambda u0, z0, su, sz: np.exp(-(((u - u0 + 0.5) % 1 - 0.5) / su) ** 2 - ((z - z0) / sz) ** 2)
    cloud, cl2, fine = fbm(H, N, 60, seed, 4), fbm(H, N, 34, seed + 1, 3), noise(H, N, 1.0, seed + 2, 12) + noise(H, N, 12, seed + 3, 1.0)
    wear = 0.75 * sp(0.26, 0.66, 0.16, 0.11) + 0.55 * sp(0.76, 1.00, 0.12, 0.09) + 0.40 * sp(0.74, 0.80, 0.14, 0.09) + 0.30 * sp(0.70, 0.50, 0.16, 0.08) + 0.25 * sp(0.5, 0.95, 0.10, 0.12) + 0.22 * sp(0.3, 0.42, 0.2, 0.05) + 0.12
    wear = np.clip(wear * (0.62 + 0.36 * cloud + 0.14 * cl2 + 0.03 * fine), 0, 0.85); fold = noise(H, N, 15, seed + 4, 70) * (0.35 + 0.9 * sstep(0.62, 0.45, z)) + 0.6 * noise(H, N, 34, seed + 5, 55)
    t = 0.14 * (tw - 0.5) + 0.028 * fine + 0.07 * cl2 + 0.08 * fold; kn = lambda q: sstep(0.004, -0.004, q)
    um, zz = u * 0.60, z; col = lerp(ramp(c * 0.45, c, c * 1.9, t), ramp(br * 0.5, br, br * 1.4, t), 0.80 * wear); ht = 0.22 * tw + 0.05 * fine + 1.6 * fold
    def patch(poly, tint=0.0, lift=2.0):                          # outline sewn on: a sunk edge, a worn rim and one or two rows of stitches
        nonlocal col, ht
        q = np.array(poly, float); d2 = np.full(u.shape, 9.0); al = np.zeros(u.shape); ins = np.zeros(u.shape, bool); run_ = 0.0
        for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
            ex, ey = x1 - x0, y1 - y0; ln = np.hypot(ex, ey); k = np.clip(((um - x0) * ex + (zz - y0) * ey) / ln ** 2, 0, 1); dd = np.hypot(um - x0 - k * ex, zz - y0 - k * ey); mm = dd < d2; d2 = np.where(mm, dd, d2); al = np.where(mm, run_ + k * ln, al); run_ += ln
            ins ^= ((y0 > zz) != (y1 > zz)) & (um < (x1 - x0) * (zz - y0) / (y1 - y0 + 1e-12) + x0)
        col = lerp(col, ramp(br * 0.45, br * 0.80, br * 1.2, t + 0.07 * cloud), tint * ins); edge = np.exp(-(d2 / 0.0016) ** 2); col = col * (1 - 0.55 * edge)[..., None]
        rim = np.exp(-((d2 - 0.0030) / 0.0016) ** 2) * ins; col = lerp(col, br * 1.05, 0.40 * rim); s = np.maximum(np.exp(-((d2 - 0.0050) / 0.0009) ** 2), np.exp(-((d2 - 0.0100) / 0.0009) ** 2)) * ins * ((al % 0.0052) < 0.0034); col = lerp(col, np.array([0.40, 0.29, 0.18]), 0.75 * s); ht = ht + lift * np.where(ins, sstep(0, 0.003, d2), 0) + 0.8 * s
    patch([(0.055, 0.515), (0.150, 0.498), (0.265, 0.525), (0.262, 0.84), (0.060, 0.84)], 0.42)                 # knee panel
    patch([(0.402, 0.945), (0.452, 0.918), (0.500, 0.945), (0.505, 1.075), (0.398, 1.075)], 0.10)                # seat pocket
    patch([(0.322, 0.700), (0.388, 0.700), (0.388, 0.862), (0.322, 0.862)], 0.08); patch([(0.322, 0.862), (0.388, 0.862), (0.388, 0.885), (0.322, 0.885)], 0.05, 1.0)   # tool pocket
    for u0 in (0.300, 0.0, 0.60):
        dd = np.abs(um - u0); col = col * (1 - 0.50 * np.exp(-(dd / 0.0014) ** 2))[..., None]; s = np.exp(-((um - u0 - 0.0055) / 0.0009) ** 2) * ((z % 0.0052) < 0.0034); col = lerp(col, np.array([0.40, 0.29, 0.18]), 0.7 * s); ht = ht - 1.2 * np.exp(-(dd / 0.0016) ** 2)
    write(d, name, col, normal_map(ht, 1.5), np.clip(1 + 0.10 * np.minimum(fold, 0), 0.6, 1), np.clip(0.85 - 0.02 * fine, 0.6, 1), np.zeros((H, N)))


def btrousR(d):
    _trous(d, "btrousR", 1500)


def btrousL(d):
    _trous(d, "btrousL", 1540)


def bband(d):
    """four rows, u along the band, 8 band widths to a tile: 0 belt leather, 1 worn welt, 2 stitched linen, 3 stitched trouser cloth"""
    N, R = 2048, 256; C, Hh, Ro = np.zeros((1024, N, 3)), np.zeros((1024, N)), np.zeros((1024, N)); Yr = np.abs((np.arange(R) + 0.5) / R * 2 - 1)[:, None] * np.ones(N); xs = np.arange(N)[None] * np.ones((R, 1)); sy = ((np.arange(R) + 0.5) / R * 2 - 1)[:, None]
    big, mid, fine = fbm(R, N, 70, 1600, 3), fbm(R, N, 16, 1601, 3), noise(R, N, 1.6, 1602); lt, dk, ru = np.array([0.255, 0.145, 0.092]), np.array([0.150, 0.092, 0.064]), np.array([0.385, 0.220, 0.125])
    t = 0.11 * mid + 0.06 * fine + 0.04 * noise(R, N, 1.2, 1603, 30); c = lerp(ramp(lt * 0.5, lt, lt * 1.6, t), dk, 0.55 * sstep(0.2, 1.8, big)); eg = sstep(0.86, 0.95, Yr); cr = np.exp(-((Yr - 0.80) / 0.022) ** 2); c = lerp(c, ru, 0.65 * eg); c = c * (1 - 0.45 * cr)[..., None]
    C[0:R], Hh[0:R], Ro[0:R] = c, 0.25 * mid + 0.15 * fine - 1.6 * cr, 0.52 - 0.04 * mid + 0.1 * eg
    c = ramp(ru * 0.35, ru * 0.82, ru * 1.35, 0.20 * mid + 0.10 * fine); s = np.exp(-((sy + 0.35) / 0.12) ** 2) * ((xs % 128) < 84); c = lerp(c, lt * 0.5, 0.6 * s); C[R:2 * R], Hh[R:2 * R], Ro[R:2 * R] = c, 0.25 * mid, 0.60
    li = np.array([0.645, 0.567, 0.453]); wv = 0.5 + 0.25 * (np.sin(xs * 2 * np.pi / 16) + np.sin(np.arange(R)[:, None] * 2 * np.pi / 16))
    for k, (cc, th) in enumerate(((li, li * 0.80), (np.array([0.150, 0.143, 0.134]), np.array([0.40, 0.29, 0.18])))):
        a = (2 + k) * R; c = ramp(cc * 0.5, cc, cc * 1.35, 0.30 * (wv - 0.5) + 0.07 * mid + 0.05 * fine - 0.10 * np.maximum(big, 0)); s = np.maximum(np.exp(-((sy - 0.68) / 0.055) ** 2), np.exp(-((sy + 0.68) / 0.055) ** 2)); g = s ** 0.5; s = s * ((xs % 64) < 42); c = c * (1 - 0.28 * g)[..., None]; c = lerp(c, th, 0.75 * s)
        C[a:a + R], Hh[a:a + R], Ro[a:a + R] = c, 0.4 * wv + 0.2 * mid - 1.5 * g + 2.0 * s, 0.87
    write(d, "bband", C, normal_map(Hh, 1.6), np.ones((1024, N)), Ro, np.zeros((1024, N)))


def smooth_plain(d, name):
    """the "plain" row of a trim sheet as smooth worn metal, without its grain (technical helper, as in plate_tier_2)"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{d}/{name}_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); n = b - a; r = gaussian_filter(noise(1, w, 150, 871), (0, 10), mode="wrap") * np.ones((n, 1)); f = fbm(n, w, 14, 872, 3)
        if k == "col":
            q[a:b] = np.median(q[a:b].reshape(-1, 3), 0) * (1 + 0.07 * r + 0.05 * f)[..., None] * 1.12
        else:
            q[a:b] = [0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), np.clip(0.40 + 0.03 * r + 0.03 * f, 0.2, 0.6), np.full_like(r, 0.92)])
        save(np.clip(q, 0, 1), f"{d}/{name}_{k}.png")


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; d = A[0]; set_palette(json.load(open(A[1], encoding="utf-8"))); os.makedirs(d, exist_ok=True)
    def trims(d):
        T.trim_sheet(d); T.trim2(d); smooth_plain(d, "trim"); smooth_plain(d, "trim2")
    def steel(d):
        T.steel(d)
    for f in (trims, steel, bapron, bglove, bboot, bstrap, bshirt, btrousR, btrousL, bband):
        if f.__name__ in A[2:] or not A[2:]:
            f(d)
    print("TEX PASS own")
