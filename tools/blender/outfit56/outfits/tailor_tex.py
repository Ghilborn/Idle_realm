"""Sheets of the female tailor: "tlvest" (front right brown, front left near-black and quilted, back), "tlapron" (the two apron panels), "tltrou" (waxed trouser cloth),
"tlred" "tlblk" "tlboot" (leather tiles), "tlbits" (straps, thread, tape, swatches, feathers, steel).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/tailor_tex.py -- "<FOLDER>/source/tex" [sheet ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.spatial import cKDTree
from texkit import fbm, lerp, noise, normal_map, sstep, write

RED = np.array([0.238, 0.141, 0.096]); BLK = np.array([0.142, 0.126, 0.114]); BOOT = np.array([0.225, 0.150, 0.102]); TAN = np.array([0.50, 0.36, 0.23]); TROU = np.array([0.205, 0.172, 0.135])
# layouts shared with tailor.py: (left edge of the island on the sheet, first s, last s) in metres; s = radians(theta) * r
VEST = dict(w=2816, h=1280, z0=1.105, r=0.15, ppm=2130.0, isl=dict(FR=(0.006, -0.290, 0.110), FL=(0.418, -0.055, 0.290), BK=(0.775, 0.183, 0.716)))
APR = dict(w=2048, h=1152, z0=0.645, r=0.19, ppm=2220.0, isl=dict(R=(0.004, -0.405, 0.062), L=(0.480, -0.030, 0.405)))
ROWS = dict(strap=(0.0, 0.10), edge=(0.105, 0.135), edgeb=(0.14, 0.17), hband=(0.18, 0.28), tblue=(0.29, 0.35), tbrown=(0.355, 0.415), ttan=(0.42, 0.465), xcord=(0.470, 0.487), wood=(0.49, 0.55),
            tape=(0.56, 0.60), swb=(0.61, 0.71), swm=(0.72, 0.82), barred=(0.83, 0.88), pea=(0.885, 0.915), eyeg=(0.92, 0.935), eyet=(0.94, 0.955), eyeb=(0.96, 0.975), xsteel=(0.98, 0.995))


def hide_field(h, w, seed, s=1.0):
    """leather as numbers: tone (about -1..1) and height"""
    peb = np.minimum(np.abs(noise(h, w, 2.6 * s, seed)), 1.6); big = fbm(h, w, 150 * s, seed + 1, 4); mid = fbm(h, w, 30 * s, seed + 2, 3)
    cr = np.exp(-(np.abs(noise(h, w, 30 * s, seed + 3, 20 * s)) / 0.05)) * sstep(0.4, 1.8, big); scar = np.exp(-(np.abs(noise(h, w, 55 * s, seed + 4, 11 * s)) / 0.010)) * sstep(1.2, 2.1, noise(h, w, 45 * s, seed + 5))
    return 0.075 * big + 0.075 * mid + 0.06 * (peb - 0.8) - 0.22 * cr + 0.30 * scar, 0.36 * peb - 0.8 * cr - 0.4 * scar + 0.2 * mid, mid


def shade(base, t):
    """leather colour at tone t, one hue: darker is a little redder, worn is a little paler"""
    k = np.exp(1.15 * np.clip(t, -1.2, 1.0))[..., None]; c = base * k; return np.clip(lerp(c, c.mean(-1, keepdims=True) * np.array([1.22, 0.97, 0.78]), 0.25 * sstep(0.25, 0.8, t)), 0, 1)


def near(h, w, lines, far):
    """per pixel: distance to the nearest polyline, length along it, side"""
    q, s, d = [], [], []
    for L in lines:
        L = np.asarray(L, float); g = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]); n = max(4, int(g[-1])); u = np.linspace(0, g[-1], n); p = np.column_stack([np.interp(u, g, L[:, i]) for i in (0, 1)]); q.append(p); s.append(u); t = np.gradient(p, axis=0); d.append(t / (np.linalg.norm(t, axis=1, keepdims=True) + 1e-9))
    q, s, d = np.vstack(q), np.concatenate(s), np.vstack(d); Y, X = np.mgrid[0:h, 0:w]; D, S, Q = np.full(h * w, 1e3), np.zeros(h * w), np.zeros(h * w); P = np.column_stack([X.ravel() + 0.5, Y.ravel() + 0.5]); e, i = cKDTree(q).query(P, distance_upper_bound=far, workers=-1)
    ok = np.isfinite(e); D[ok] = e[ok]; S[ok] = s[i[ok]]; v = P[ok] - q[i[ok]]; Q[ok] = d[i[ok], 0] * v[:, 1] - d[i[ok], 1] * v[:, 0]; return D.reshape(h, w), S.reshape(h, w), Q.reshape(h, w)


def smoothline(pts, n=60):
    from scipy.interpolate import PchipInterpolator
    p = np.asarray(pts, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); u = np.linspace(0, L[-1], n); return np.column_stack([PchipInterpolator(L, p[:, i])(u) for i in (0, 1)])


def sew(col, hgt, seams, stitches, ppm, thread=TAN):
    """grooves along seams (with a stitch row on each side) and single stitch rows; all in pixels"""
    h, w = hgt.shape
    if seams:
        D, S, Q = near(h, w, seams, 20); g = np.exp(-(D / 1.7) ** 2); col = col * (1 - 0.72 * g - 0.20 * np.exp(-(D / 7) ** 2))[..., None]; hgt = hgt - 3.0 * g + 1.0 * np.exp(-((D - 5) / 3) ** 2)
        m = sstep(2.6, 1.6, np.abs(np.abs(Q) - 9.0)) * (D < 14) * sstep(0, 2.5, (S % 27)) * sstep(18, 15.5, (S % 27)); col = lerp(col, thread * 0.88, 0.85 * m); hgt = hgt + 1.8 * m
    if stitches:
        D, S, Q = near(h, w, stitches, 16); d2 = np.exp(-(D / 5) ** 2); m = sstep(3.0, 1.9, D) * sstep(0, 2.5, (S % 28)) * sstep(19, 16.5, (S % 28)); col = lerp(col * (1 - 0.25 * d2)[..., None], thread, 0.85 * m); hgt = hgt - 0.8 * d2 + 2.4 * m
    return col, hgt


def vest(d):
    L = VEST; h, w, k = L["h"], L["w"], L["ppm"]; t, H, mid = hide_field(h, w, 700); Y, X = np.mgrid[0:h, 0:w]; z = L["z0"] + Y / k; col = np.zeros((h, w, 3)); xm = X / k; seams, st = [], []
    px = lambda isl, pts: np.array([((L["isl"][isl][0] + np.radians(a) * L["r"] - L["isl"][isl][1]) * k, (b - L["z0"]) * k) for a, b in pts]); T = {n: np.degrees((xm - o + a) / L["r"]) for n, (o, a, b) in L["isl"].items()}
    low = sstep(1.30, 1.13, z); mfr = xm < 0.412; mfl = (xm >= 0.412) & (xm < 0.770)
    fr = shade(RED, t * 0.9 - 0.16 * low + 0.10 * sstep(1.30, 1.42, z) - 0.25 * sstep(-70, -95, T["FR"])); fl = shade(BLK, t * 0.85 + 0.14 * sstep(1.40, 1.48, z) - 0.15 * low)
    warm = np.clip(0.80 * np.exp(-((T["BK"] - 132) / 42) ** 2) * sstep(1.25, 1.42, z) + 0.45 * np.exp(-((T["BK"] - 180) / 60) ** 2) * sstep(1.40, 1.58, z) + 0.16 * mid, 0, 1); bk = shade(lerp(BLK * 1.02, RED * 0.74, warm), t * 0.85 + 0.20 * np.exp(-(((T["BK"] - 222) / 20) ** 2 + ((z - 1.47) / 0.07) ** 2)))
    col = np.where(mfr[..., None], fr, np.where(mfl[..., None], fl, bk))
    pr = [(82, 1.49), (75, 1.43), (64, 1.35), (56, 1.27), (52, 1.19), (51, 1.11)]; seams += [px("FR", smoothline([(-a, b) for a, b in pr])), px("FL", smoothline(pr))]
    bp = [(108, 1.50), (117, 1.42), (126, 1.33), (131, 1.23), (132, 1.11)]; seams += [px("BK", smoothline(bp)), px("BK", smoothline([(360 - a, b) for a, b in bp])), px("BK", [(180, 1.11), (180, 1.64)])]
    # quilting on the upper left breast
    a, b = (T["FL"] + 1.5 * np.sin(z * 40)) / 11.5, (z + 0.003 * np.sin(np.radians(T["FL"]) * 9)) / 0.029; q = np.minimum(np.abs(a - np.round(a)) * 11.5 * np.pi / 180 * L["r"], np.abs(b - np.round(b)) * 0.029) * k; on = mfl * sstep(1.415, 1.43, z) * sstep(66, 58, T["FL"])
    g = np.exp(-(q / 2.2) ** 2) * on; col = col * (1 - 0.55 * g)[..., None] * (1 + 0.16 * on * np.clip(q / 26, 0, 1))[..., None]; H = H + on * (5.0 * np.sqrt(np.clip(q / 26, 0, 1)) - 2)
    st += [px("FL", [(100, 1.163), (-15, 1.163)]), px("FR", [(-100, 1.163), (24, 1.163)]), px("BK", [(80, 1.163), (280, 1.163)])]
    st += [px("FR", smoothline([(14.5, 1.17), (16.5, 1.25), (18, 1.32), (21, 1.38)])), px("FR", [(-78, 1.58), (-72, 1.60)]), px("BK", [(128, 1.575), (124, 1.535)]), px("BK", [(228, 1.555), (236, 1.53), (232, 1.50)]), px("BK", [(236, 1.53), (243, 1.525)])]
    col, H = sew(col, H, seams, st, k); write(d, "tlvest", np.clip(col, 0, 1), normal_map(H, 1.0, False), np.clip(1 - 0.35 * g, 0.4, 1), np.clip(0.67 - 0.06 * mid, 0.5, 0.88), np.zeros((h, w)))


def apron(d):
    L = APR; h, w, k = L["h"], L["w"], L["ppm"]; t, H, mid = hide_field(h, w, 760); Y, X = np.mgrid[0:h, 0:w]; z = L["z0"] + Y / k; xm = X / k; right = xm < 0.4755; T = {n: np.degrees((xm - o + a) / L["r"]) for n, (o, a, b) in L["isl"].items()}
    px = lambda isl, pts: np.array([((L["isl"][isl][0] + np.radians(a) * L["r"] - L["isl"][isl][1]) * k, (b - L["z0"]) * k) for a, b in pts])
    hem = sstep(0.76, 0.70, z); st1 = noise(h, w, 90, 791, 9); r = shade(RED * 0.97, t * 1.1 - 0.26 * hem + 0.05 * st1 - 0.20 * sstep(-78, -110, T["R"])); g0 = np.clip(0.55 * sstep(0.80, 0.70, z) + 0.16 * mid + 0.35 * sstep(70, 105, T["L"]), 0, 0.8); l = shade(lerp(BLK * 1.08, RED * 0.72, g0), t * 1.1 + 0.05 * st1 - 0.12 * hem)
    col = np.where(right[..., None], r, l); hemst = lambda n, a, b: px(n, [(a, 0.722), (b, 0.722)])
    st = [hemst("R", -108, -13), hemst("L", 19, 108), px("R", smoothline([(13, 1.13), (4, 0.95), (-9, 0.725)])), px("L", smoothline([(12, 1.13), (14, 0.95), (17, 0.725)])), px("R", [(-113, 1.13), (-108, 0.725)]), px("L", [(113, 1.13), (108, 0.725)])]
    col, H = sew(col, H, [], st, k)
    for n, a in (("R", -44), ("L", 60)):                            # mended tears above the notches in the hem
        D, S, Q = near(h, w, [px(n, [(a, 0.715), (a - 1, 0.80)])], 40); m = sstep(3.2, 2.0, np.abs((S % 24) - 12)) * sstep(18, 15, np.abs(Q)) * (D < 19); e = np.exp(-(D / 1.6) ** 2); col = lerp(col * (1 - 0.7 * e)[..., None], TAN * 0.85, 0.8 * m); H = H - 2 * e + 2 * m
    write(d, "tlapron", np.clip(col, 0, 1), normal_map(H, 1.0, False), np.ones((h, w)), np.clip(0.71 - 0.06 * mid, 0.55, 0.9), np.zeros((h, w)))


def tile_leather(d, name, base, seed, rough=0.69):
    n = 1024; t, H, mid = hide_field(n, n, seed); write(d, name, shade(base, t), normal_map(H, 0.9), np.ones((n, n)), np.clip(rough - 0.06 * mid, 0.4, 0.9), np.zeros((n, n)))


def trou(d):
    n = 1536; Y, X = np.mgrid[0:n, 0:n]; tw = 0.5 + 0.5 * np.sin((X + Y) * 2 * np.pi / 6.0); sl = noise(n, n, 0.7, 810, 9); big = fbm(n, n, 150, 811, 4); mid = fbm(n, n, 26, 812, 3); cr = np.exp(-(np.abs(noise(n, n, 40, 813, 26)) / 0.05)) * sstep(0.3, 1.6, noise(n, n, 90, 814))
    k = 1 + 0.10 * (tw - 0.5) + 0.05 * sl + 0.09 * big + 0.06 * mid + 0.20 * cr; c = TROU * k[..., None]; c = lerp(c, np.array([0.27, 0.205, 0.135]) * k[..., None], 0.30 * sstep(0.5, 2.0, fbm(n, n, 110, 815, 3)))
    write(d, "tltrou", np.clip(c, 0, 1), normal_map(0.7 * tw + 0.3 * sl + 0.5 * cr, 0.9), np.ones((n, n)), np.clip(0.80 - 0.03 * big, 0.6, 0.95), np.zeros((n, n)))


def bits(d):
    n = 2048; col = np.full((n, n, 3), 0.2); H = np.zeros((n, n)); R = np.full((n, n), 0.62); M = np.zeros((n, n)); t, lh, mid = hide_field(n, n, 830, 0.8); X = np.broadcast_to(np.arange(n), (n, n)); per = 2 * np.pi / 256
    f1, f2 = noise(n, n, 0.8, 841, 40), noise(n, n, 40, 842, 0.8); wv = (np.sin(X * np.pi / 4) ** 2 + np.sin(np.arange(n)[:, None] * np.pi / 4) ** 2) / 2
    for name, (a, b) in ROWS.items():
        i, j = max(0, int(a * n) - 5), min(n, int(b * n) + 5); s = slice(i, j); q = ((np.arange(i, j) + 0.5) / n - a)[:, None] / (b - a) * np.ones(n); x, tt = X[s], t[s]; e = np.minimum(q, 1 - q); hh, rr, mm = 0.8 * lh[s], 0.68 - 0.05 * mid[s], 0.0
        if name in ("strap", "edge", "edgeb", "hband"):
            c = shade({"edgeb": BLK * 1.05, "edge": RED * 0.92, "strap": RED * 0.80, "hband": RED * 0.86}[name], tt * 0.8 + (0.20 * sstep(0.10, 0.02, e) if name in ("strap", "hband") else 0))
            if name == "strap":
                m = sstep(0.022, 0.012, np.abs(e - 0.14)) * (x % 32 < 20); g = np.exp(-((e - 0.14) / 0.03) ** 2); c = lerp(c * (1 - 0.3 * g)[..., None], TAN * 0.8, 0.75 * m); hh = hh + 3 * m - 1.5 * g
            if name == "hband":                                     # tooled leaves and lozenges between two lines
                u = (x % 256) / 256; y = q - 0.5; D = np.full(q.shape, 9.0)
                for sg in (1, -1):
                    for amp, ph in ((0.30, 0.0), (0.16, 0.5)):
                        cv = sg * amp * np.sin(np.pi * ((u + ph) % 1)) ** 0.8; D = np.minimum(D, np.abs(y - cv))
                D = np.minimum(D, np.abs(np.hypot((u - 0.5) * 2.4, y) - 0.07)); D = np.minimum(D, np.abs(e - 0.10)); g = np.exp(-(D / 0.020) ** 2); c = c * (1 - 0.60 * g + 0.12 * np.exp(-((D - 0.05) / 0.03) ** 2))[..., None]; hh = hh - 7 * g
        elif name in ("tblue", "tbrown", "ttan"):
            ln = np.abs(np.sin(np.pi * (np.arange(i, j)[:, None] + 2.0 * np.sin(x * per)) / 9)); c = {"tblue": np.array([0.135, 0.195, 0.275]), "tbrown": np.array([0.29, 0.155, 0.085]), "ttan": np.array([0.56, 0.36, 0.16])}[name] * (0.52 + 0.62 * ln + 0.05 * f1[s])[..., None]; hh = 3 * ln; rr = 0.62
        elif name == "xcord":
            ln = np.abs(np.sin(np.pi * (x + np.arange(i, j)[:, None] * 1.0) / 16)); c = np.array([0.40, 0.29, 0.18]) * (0.55 + 0.6 * ln)[..., None]; hh = 3 * ln; rr = 0.8
        elif name == "wood":
            c = np.array([0.52, 0.37, 0.22]) * (1 + 0.10 * f1[s] + 0.06 * tt)[..., None]; hh = 0.5 * f1[s]; rr = 0.6
        elif name == "tape":
            u = x % 64; tick = (np.abs(u - 32) < 2) & (q < np.where((x // 64) % 4 == 0, 0.65, 0.35)); num = (np.abs(q - 0.72) < 0.14) & (np.abs((x % 256) - 60) < 13) & ((np.arange(i, j)[:, None] // 5 + x // 6) % 2 == 0); c = np.array([0.56, 0.475, 0.33]) * (1 + 0.05 * f2[s] + 0.10 * tt)[..., None]; c = lerp(c, np.array([0.17, 0.12, 0.08]), 0.85 * (tick | num)); hh = 0.4 * f2[s]; rr = 0.8
        elif name in ("swb", "swm"):
            c = {"swb": np.array([0.150, 0.190, 0.230]), "swm": np.array([0.54, 0.37, 0.17])}[name] * (0.86 + 0.24 * wv[s] + 0.05 * f1[s] + 0.05 * f2[s] + 0.10 * tt)[..., None]; hh = 1.2 * wv[s]; rr = 0.85
        elif name == "barred":
            bar = sstep(-0.1, 0.35, np.sin(x * per * 2 - 5.0 * np.abs(q - 0.5) + 0.3 * f2[s])); c = lerp(np.array([0.085, 0.055, 0.040]), np.array([0.34, 0.225, 0.14]), bar); hh = f2[s]; rr = 0.7
        elif name == "pea":
            c = lerp(np.array([0.145, 0.165, 0.075]), np.array([0.40, 0.36, 0.19]), sstep(-1, 1.4, f1[s] + 0.8 * np.sin(x * per))); hh = f1[s]; rr = 0.5
        elif name in ("eyeg", "eyet", "eyeb"):
            c = {"eyeg": np.array([0.36, 0.30, 0.10]), "eyet": np.array([0.06, 0.30, 0.31]), "eyeb": np.array([0.045, 0.10, 0.32])}[name] * (1 + 0.12 * f2[s])[..., None]; rr = 0.42
        else:
            c = np.array([0.40, 0.40, 0.40]) * (1 + 0.06 * f1[s] + 0.10 * tt)[..., None]; hh = 0.5 * f1[s]; rr = 0.36 + 0.04 * mid[s]; mm = 1.0
        col[s] = c; H[s] = hh; R[s] = rr; M[s] = mm
    write(d, "tlbits", np.clip(col, 0, 1), normal_map(H, 0.8), np.ones((n, n)), np.clip(R, 0.25, 0.95), M)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; d = a[0]; os.makedirs(d, exist_ok=True)
    jobs = dict(tlvest=vest, tlapron=apron, tltrou=trou, tlbits=bits, tlred=lambda d: tile_leather(d, "tlred", RED, 850), tlblk=lambda d: tile_leather(d, "tlblk", BLK, 860), tlboot=lambda d: tile_leather(d, "tlboot", BOOT, 870, 0.68))
    for n in a[1:] or jobs:
        jobs[n](d)
    print("TEX PASS")
