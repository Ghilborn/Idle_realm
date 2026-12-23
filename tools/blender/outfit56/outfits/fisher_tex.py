"""Own textures of the fisher outfit (female): "jacket" (patched indigo cotton, 1.25 x 1.25 m unrolled), "trousers" (1.25 x 0.82 m, blue front and brown back),
"strip" (rope, cords, belt leather, ribbed collar), three leathers and the sack linen.

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/fisher_tex.py -- "<tex dir>" [jacket trousers strip bootl glovel bagl sackc]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scipy.ndimage import distance_transform_edt, gaussian_filter
from texkit import *

BLUE = np.array([0.128, 0.165, 0.198]); FADE = np.array([0.225, 0.262, 0.280]); OLIVE = np.array([0.275, 0.265, 0.192]); THREAD = np.array([0.48, 0.45, 0.365])
BROWN = np.array([0.220, 0.177, 0.130]); KNEE = np.array([0.270, 0.215, 0.152]); TBLUE = np.array([0.130, 0.150, 0.180])
ROPE = np.array([0.400, 0.328, 0.235]); BELT = np.array([0.225, 0.148, 0.108]); BOOT = np.array([0.245, 0.182, 0.138]); GLOVE = np.array([0.268, 0.180, 0.128]); BAG = np.array([0.225, 0.135, 0.095]); SACK = np.array([0.420, 0.350, 0.258])


def plain(h, w, p, seed):
    Y, X = np.mgrid[0:h, 0:w]; a, b = np.sin(X * np.pi / p) ** 2, np.sin(Y * np.pi / p) ** 2; o = (X // p + Y // p) % 2
    return np.where(o > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)).astype(np.float32)


def big(h, w, s, seed, octaves=3):
    """soft clouds, made small and enlarged (quick on large sheets)"""
    k = 8; q = fbm(h // k, w // k, s / k, seed, octaves); from scipy.ndimage import zoom
    return zoom(q, k, order=1)[:h, :w].astype(np.float32)


class Sheet:
    def __init__(s, w, h, wm, hm, seed):
        s.w, s.h, s.kx, s.ky = w, h, w / wm, h / hm; s.st, s.sm = np.zeros((h, w), bool), np.zeros((h, w), bool); s.rng = np.random.default_rng(seed); s.seed = seed; s.step = np.zeros((h, w), np.float32)

    def line(s, pts, dash=None, wob=0.0012, seam=False):
        """polyline in metres; dash = (period, share) running stitch"""
        p = np.asarray(pts, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); t = np.arange(0, L[-1], 0.0002); q = np.column_stack([np.interp(t, L, p[:, i]) for i in (0, 1)])
        q += np.column_stack([np.interp(t, np.arange(0, L[-1] + 0.03, 0.03), s.rng.normal(0, wob, len(np.arange(0, L[-1] + 0.03, 0.03)))) for _ in (0, 1)])
        if dash:
            q = q[(t / dash[0]) % 1 < dash[1]]
        x = np.round(q[:, 0] * s.kx).astype(int) % s.w; y = np.clip(np.round(q[:, 1] * s.ky).astype(int), 0, s.h - 1); (s.sm if seam else s.st)[y, x] = True

    def patch(s, C, x0, x1, y0, y1, tint, amount, stitch=True, inset=0.006):
        """a sewn-on piece: its own tone, a raised edge, a running stitch inside it"""
        a, b, c, d = (int(v) for v in (x0 * s.kx, x1 * s.kx, y0 * s.ky, y1 * s.ky)); a, b, c, d = max(a, 0), min(b, s.w), max(c, 0), min(d, s.h); s.seed += 7
        q = C[c:d, a:b]; lum = q.mean(2); th = np.clip(lum / np.maximum(gaussian_filter(lum, 12), 0.02), 0.5, 1.6); g = s.rng.uniform(0.94, 1.05); C[c:d, a:b] = lerp(q, np.asarray(tint, np.float32) * th[..., None], amount) * g; s.step[c:d, a:b] += 0.8
        e = inset; s.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], seam=True, wob=0.0008)
        if stitch:
            s.line([(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e), (x0 + e, y0 + e)], (0.0125, 0.6))

    def finish(s, d, name, C, th, strength=1.3):
        dm = distance_transform_edt(~s.sm); m = np.exp(-(dm / 3.0) ** 2); halo = np.exp(-(dm / 16.0) ** 2); C = C * (1 - 0.55 * m - 0.14 * halo)[..., None]
        ds = distance_transform_edt(~s.st); t = np.clip(3.7 - ds, 0, 1); pit = np.exp(-(ds / 8.0) ** 2); C = C * (1 - 0.25 * pit)[..., None]; C = lerp(C, THREAD.astype(np.float32) * (0.8 + 0.3 * np.clip(1 - ds / 5, 0, 1))[..., None], 0.92 * t)
        hgt = 0.55 * th + 0.9 * gaussian_filter(s.step, 2) - 1.3 * m + 1.1 * np.sqrt(np.clip(1 - (ds / 3.9) ** 2, 0, 1)) - 0.5 * pit * (t < 0.1)
        write(d, name, np.clip(C, 0, 1), normal_map(hgt, strength), np.clip(0.75 + 0.25 * th - 0.3 * m, 0, 1), np.full(th.shape, 0.88, np.float32), np.zeros(th.shape, np.float32))


def dyed(h, w, base, seed, olive, fade):
    """hand-dyed cotton: thread relief, uneven warp and weft, soft faded places and greenish brown stains"""
    th = plain(h, w, 6, seed); sx, sy = noise(h, w, 0.8, seed + 1, 70), noise(h, w, 70, seed + 2, 0.8); th = th + 0.10 * (sx + sy); b1, b2, b3 = big(h, w, 330, seed + 3), big(h, w, 260, seed + 4), big(h, w, 60, seed + 5)
    C = np.asarray(base, np.float32) * (1 + 0.50 * (th - 0.55) + 0.075 * sx + 0.075 * sy + 0.06 * b3)[..., None]
    C = lerp(C, FADE.astype(np.float32) * (0.75 + 0.45 * th)[..., None], np.clip(sstep(-0.4, 3.0, b1 + 0.35 * b3 + 0.25 * (sx + sy)) * fade, 0, 1)); g = np.clip(sstep(-0.5, 3.2, b2 + 0.45 * b3 + 0.30 * (sx + sy)) * olive, 0, 1)
    return lerp(C, OLIVE.astype(np.float32) * (0.70 + 0.45 * th)[..., None], g), th


def jacket(d):
    """metres: skirt v 0.01..0.31, bodice v 0.33..0.80 (u = angle, front 0.625), sleeves v 0.82..1.16 (left u 0..0.6, right 0.625..1.225), rolled cuffs v 1.17..1.25"""
    N = 4096; C, th = dyed(N, N, BLUE, 900, 1.0, 0.55); s = Sheet(N, N, 1.25, 1.25, 900); k = s.ky; Y = np.arange(N)[:, None] / k; ST = (0.0125, 0.6); C = C.astype(np.float32)
    hem = sstep(0.10, 0.0, Y) * (0.65 + 0.35 * np.clip(big(N, N, 90, 960) * 0.8 + 0.5, 0, 1)); C = lerp(C, OLIVE.astype(np.float32) * 0.88 * (0.75 + 0.4 * th)[..., None], 0.60 * hem)
    OL, LB, DB = OLIVE * 1.08, FADE * 0.92, BLUE * 0.80
    for p in ((0.445, 0.590, 0.40, 0.60, OL, 0.62), (0.265, 0.400, 0.655, 0.81, OL, 0.40), (0.680, 0.870, 0.33, 0.545, LB, 0.25), (0.985, 1.115, 0.40, 0.54, DB, 0.45), (0.12, 0.25, 0.335, 0.47, LB, 0.35),
              (0.715, 0.880, 0.012, 0.135, DB, 0.55), (0.975, 1.245, 0.012, 0.110, OL, 0.22), (0.30, 0.43, 0.012, 0.16, LB, 0.25), (0.33, 0.50, 0.92, 1.05, OL, 0.42), (0.80, 0.98, 0.93, 1.07, LB, 0.35), (0.07, 0.22, 1.02, 1.155, DB, 0.5)):
        s.patch(C, *p)
    for a, b in ((0.0, 0.345), (0.905, 1.25)):
        s.line([(a, 0.625), (b, 0.635)], ST)
    s.line([(0.715, 0.135), (0.708, 0.31)], ST); s.line([(0.30, 0.16), (0.305, 0.31)], ST); s.line([(0.008, 0.33), (0.008, 0.80)], seam=True); s.line([(1.242, 0.33), (1.242, 0.80)], seam=True); s.line([(0.008, 0.0), (0.008, 0.31)], seam=True)
    s.line([(0, 0.022), (1.25, 0.022)], (0.009, 0.65)); s.line([(0, 0.0275), (1.25, 0.0275)], seam=True)
    for a in (0.0, 0.625):                                         # armhole seam and stitched lines round the sleeves
        s.line([(a, 0.829), (a + 0.6, 0.829)], seam=True); s.line([(a, 0.836), (a + 0.6, 0.836)], ST); s.line([(a + 0.02, 0.985), (a + 0.58, 0.995)], ST)
    q = slice(int(1.165 * k), N); C[q] = lerp(C[q], np.array([0.285, 0.305, 0.298], np.float32) * (0.72 + 0.5 * th[q])[..., None], 0.62); s.line([(0, 1.236), (1.25, 1.236)], ST); s.line([(0, 1.180), (1.25, 1.180)], seam=True)
    s.finish(d, "jacket", C, th)


def trousers(d):
    """metres: v = z - 0.36; each leg 0.6 wide, u from the inner seam: 0.15 front, 0.30 outside, 0.45 back; left leg from 0.0125, right from 0.6375"""
    H, W = 2048, 4096; Cb, th = dyed(H, W, TBLUE, 1200, 0.45, 0.30); s = Sheet(W, H, 1.25, 0.82, 1200); X = np.arange(W)[None] / s.kx; Y = np.arange(H)[:, None] / s.ky; ph = ((X % 0.625) - 0.0125) / 0.6 * 360 - 90; n1, n2 = big(H, W, 160, 1261), big(H, W, 50, 1262)
    brown = BROWN.astype(np.float32) * (1 + 0.50 * (th - 0.55) + 0.10 * n1 + 0.05 * n2)[..., None]; f = sstep(72, 118, ph + 9 * n1) ; f = np.where(ph > 235, 1 - 0.5 * sstep(240, 268, ph), f); f = np.where(ph < -55, 0.5 * sstep(-56, -88, ph), f); C = lerp(Cb, brown, f)
    smear = np.exp(-(((ph - 5) / 85) ** 2) - ((Y - 0.255) / 0.17) ** 2) * np.clip(0.75 + 0.35 * n1, 0, 1); C = lerp(C, KNEE.astype(np.float32) * 0.86 * (0.72 + 0.5 * th)[..., None], 0.75 * smear); C = lerp(C, brown * 0.85, 0.7 * sstep(0.17, 0.08, Y)).astype(np.float32)
    for o in (0.0125, 0.6375):
        s.patch(C, o + 0.065, o + 0.245, 0.185, 0.365, KNEE, 0.80); s.line([(o + 0.305, 0), (o + 0.305, 0.82)], seam=True); s.line([(o + 0.005, 0), (o + 0.005, 0.82)], seam=True); s.line([(o + 0.595, 0), (o + 0.595, 0.82)], seam=True); s.line([(o + 0.298, 0.1), (o + 0.298, 0.8)], (0.011, 0.6))
    s.patch(C, 0.6375 + 0.165, 0.6375 + 0.285, 0.43, 0.60, FADE * 0.8, 0.35); s.patch(C, 0.0125 + 0.04, 0.0125 + 0.15, 0.40, 0.50, BLUE * 0.9, 0.35); s.finish(d, "trousers", C, th)


def strip(d):
    """8 rows of 128 px, u repeats: 0 brown leg cord, 1 rope, 2 lighter strap leather, 3 belt leather, 4 boot leather seam, 5 linen band, 6 blue cord, 7 ribbed collar"""
    W, h = 2048, 128; C = np.zeros((8 * h, W, 3), np.float32); H = np.zeros((8 * h, W), np.float32); R = np.full((8 * h, W), 0.88, np.float32); y = (np.arange(h)[:, None] + 0.5) / h; X = np.arange(W)[None]; n = noise(h, W, 3, 77); n2 = noise(h, W, 14, 78, 60); fine = noise(h, W, 0.8, 79, 14)
    for i, col, per in ((1, ROPE, W / 13), (6, BLUE * 1.2, W / 11), (0, np.array([0.245, 0.205, 0.145]), W / 12)):
        lob, fib = rope(h, W, per); k = slice(i * h, (i + 1) * h); C[k] = col * (0.38 + 0.62 * lob + 0.16 * (fib - 0.5) * lob + 0.07 * fine + 0.05 * n2)[..., None]; H[k] = 3.0 * lob + 0.5 * fib
    for i, col, st in ((3, BELT, 0.13), (2, BELT * 1.22, 0.14), (4, BOOT * 0.95, 0.22)):
        e = np.minimum(y, 1 - y); m = np.exp(-((e - st) / 0.028) ** 4) * (((X * 40 / W) % 1) < 0.62); g = np.exp(-((e - st) / 0.05) ** 2); k = slice(i * h, (i + 1) * h); c = col * (1 + 0.07 * n + 0.10 * n2 - 0.30 * sstep(0.07, 0.0, e) - 0.25 * g)[..., None]
        C[k] = lerp(c, np.array([0.33, 0.245, 0.17]), 0.7 * m); H[k] = 0.15 * n - 1.2 * g + 1.3 * m + 1.5 * sstep(0, 0.06, e); R[k] = 0.66 + 0.05 * n
    k = slice(7 * h, 8 * h); th = plain(h, W, 6, 5) + 0.1 * fine; rib = 0.5 + 0.5 * np.cos((y * 6) * 2 * np.pi); m = np.zeros((h, W))
    for j in range(6):
        m = np.maximum(m, np.exp(-((y - (j + 0.5) / 6) / 0.012) ** 4) * (((X * 56 / W + 0.37 * j) % 1) < 0.55))
    C[k] = lerp(BLUE * 1.12, FADE * 0.85, np.clip(0.30 + 0.22 * noise(h, W, 40, 81, 160), 0, 1)) * (0.62 + 0.42 * rib + 0.35 * (th - 0.55) + 0.05 * n2)[..., None]; C[k] = lerp(C[k], FADE * 0.95, 0.35 * m); H[k] = 2.6 * rib + 0.5 * th + 0.3 * m
    k = slice(5 * h, 6 * h); th = plain(h, W, 8, 6) + 0.1 * fine; e = np.minimum(y, 1 - y); C[k] = LINEN * (0.70 + 0.55 * (th - 0.4) + 0.06 * n2 - 0.25 * np.exp(-((e - 0.2) / 0.04) ** 2))[..., None]; H[k] = th - np.exp(-((e - 0.2) / 0.04) ** 2)
    write(d, "strip", np.clip(C, 0, 1), normal_map(H, 1.5), np.ones(H.shape, np.float32), R, np.zeros(H.shape, np.float32))


def _hide(d, name, base, seed, wear, rough):
    """worn leather, even in tone: fine grain, thin creases, lighter scuffs in one hue"""
    N = 2048; peb = np.abs(noise(N, N, 3.0, seed)); b, mid = big(N, N, 220, seed + 1), fbm(N, N, 26, seed + 2, 3); cr = np.exp(-(np.abs(noise(N, N, 40, seed + 3, 16)) / 0.035)) * sstep(0.3, 1.8, big(N, N, 120, seed + 9)); sc = np.exp(-(np.abs(noise(N, N, 14, seed + 4, 70)) / 0.03)) * sstep(0.7, 2.0, big(N, N, 100, seed + 5))
    rub = sstep(-0.2, 3.0, b + 0.5 * mid) * wear; t = 0.05 * mid + 0.05 * b + 0.07 * (peb - 0.8) - 0.28 * cr + 0.20 * sc
    write(d, name, lerp(ramp(base * 0.40, base, np.minimum(base * 1.7, 1), t), np.minimum(base * 1.42 + 0.02, 1), rub), normal_map(0.35 * np.minimum(peb, 1.6) - 0.9 * cr + 0.2 * mid, 1.3), np.clip(1 - 0.4 * cr, 0.4, 1), np.clip(rough + 0.05 * mid + 0.12 * cr + 0.08 * rub, 0.4, 0.95), np.zeros((N, N)))


def bootl(d): _hide(d, "bootl", BOOT, 1500, 0.22, 0.70)
def glovel(d): _hide(d, "glovel", GLOVE, 1530, 0.18, 0.66)
def bagl(d): _hide(d, "bagl", BAG, 1560, 0.20, 0.62)


def sackc(d):
    N = 2048; th = plain(N, N, 6, 8) + 0.10 * (noise(N, N, 0.8, 9, 50) + noise(N, N, 50, 10, 0.8)); b = fbm(N, N, 170, 11, 3); c = ramp(SACK * 0.5, SACK, np.minimum(SACK * 1.35, 1), 0.5 * (th - 0.5) + 0.10 * b); g = 0.5 * sstep(0.3, 2.2, fbm(N, N, 130, 12, 3))
    write(d, "sackc", lerp(c, np.array([0.33, 0.265, 0.175]) * (0.7 + 0.5 * th[..., None]), g), normal_map(th, 1.3), 0.75 + 0.25 * th, np.full((N, N), 0.88), np.zeros((N, N)))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[0], exist_ok=True); LINEN = np.array([0.43, 0.37, 0.275])
    for f in (jacket, trousers, strip, bootl, glovel, bagl, sackc):
        if len(a) == 1 or f.__name__ in a[1:]:
            f(a[0]); print("made", f.__name__, flush=True)
    print("TEX PASS")
