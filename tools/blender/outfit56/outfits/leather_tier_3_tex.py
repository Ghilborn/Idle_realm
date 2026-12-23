"""Own sheets of leather tier 3 (female): dragon hide in deep red, orange and amber scales, dark strap leather, charcoal quilting, diamond-quilted skirt leather, dark red cloth.
  blender -b --factory-startup --python-exit-code 1 --python outfits/leather_tier_3_tex.py -- "<tex dir>" "--palette=<json>" [sheet ...]   (after texkit's trim_sheet)

  scale3   4 x 4 cells, u across one scale or plate, v 0 = worn lower edge .. 1 = root. Rows from the bottom: flame, red, dark, special (amber, amber, brown leather, lame with brown ends)
  torso3   u = angle round the body (0.5 front); lower half = bodice z 1.10..1.37, upper half = cuirass z 1.26..1.62
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as K
from texkit import *

A = sys.argv[sys.argv.index("--") + 1:]; K.set_palette(json.load(open(next(a.split("=", 1)[1] for a in A if a.startswith("--palette=")), encoding="utf-8"))); A = [a for a in A if not a.startswith("--")]; d, ONLY = A[0], A[1:]
RED = np.array([0.325, 0.088, 0.062]); RED_HI = np.array([0.48, 0.180, 0.105]); BLACK = np.array([0.062, 0.036, 0.032]); WINE = np.array([0.20, 0.050, 0.042]); ORANGE = np.array([0.53, 0.215, 0.080]); AMBER = np.array([0.60, 0.340, 0.110]); RIM = np.array([0.250, 0.120, 0.075])
STRAP = K.LEATHER; CHAR = np.array([0.100, 0.094, 0.086]); RUST = np.array([0.43, 0.20, 0.075]); SKIRT = np.array([0.150, 0.114, 0.092]); CLOTH = np.array([0.30, 0.062, 0.052]); BOOT = np.array([0.215, 0.092, 0.066]); SHOE = np.array([0.235, 0.155, 0.110]); BRACER = np.array([0.185, 0.088, 0.062]); BRASS = K.GOLD


def grid(h, w):
    y, x = np.mgrid[0:h, 0:w]; return x, y


def cuts(h, w, seed, n, lo, hi, wd, ang, spread):
    """fine scratches and creases, as a mask"""
    s = Strokes(); r = np.random.default_rng(seed)
    for _ in range(n):
        a = r.normal(ang, spread); l = r.uniform(lo, hi); x, y = r.uniform(0, w), r.uniform(0, h); k = np.linspace(-0.5, 0.5, 6); b = r.normal(0, 0.16) * l
        s.add(np.column_stack([x + np.cos(a) * l * k - np.sin(a) * b * k * k * 4, y + np.sin(a) * l * k + np.cos(a) * b * k * k * 4]), np.array([0.2, 0.9, 1.2, 0.8, 0.2]) * r.uniform(0.6, 1.4) * wd)
    return s.raster(h, w)[0]


def cracks(h, w, s, seed, width=0.05):
    return np.exp(-np.abs(noise(h, w, s, seed)) / width) * sstep(-0.4, 0.9, noise(h, w, s * 1.6, seed + 7))


def scale3():
    n = 512; C = np.zeros((4 * n, 4 * n, 3)); H = np.zeros((4 * n, 4 * n)); R = np.zeros_like(H); O = np.ones_like(H); X, Y = grid(n, n); u = (X + 0.5) / n; v = (Y + 0.5) / n
    for i in range(4):
        for j in range(4):
            sd = 1000 + 40 * i + 10 * j; big, mid = fbm(n, n, 70, sd, 3), fbm(n, n, 20, sd + 1, 4); st = noise(n, n, 70, sd + 2, 3.5); st2 = noise(n, n, 34, sd + 3, 1.7); jit = 0.5 + 0.5 * np.tanh(0.8 * st + 0.5 * mid)      # fibres running down the scale
            wr = np.clip(cuts(n, n, sd + 4, 26, 40, 190, 1.6, np.pi / 2, 0.30), 0, 1); ck = cracks(n, n, 26, sd + 5, 0.045); w = v + 0.075 * st + 0.045 * big + 0.02 * st2; tone = 0.11 * big + 0.09 * mid + 0.10 * st2 + 0.08 * st
            if i == 0:                                             # flame: amber and orange below, red, near black at the root
                c = lerp(ORANGE, AMBER, np.clip(sstep(0.3, 1.5, st + 0.6 * big) * sstep(0.75, 0.15, v), 0, 1)); c = lerp(c, RED, sstep(0.30, 0.62, w)); c = lerp(c, BLACK * 1.2, 0.92 * sstep(0.60, 0.92, w))
            elif i == 1:                                           # deep red, a little orange low down
                c = lerp(RED_HI, RED, sstep(0.05, 0.38, w)); c = lerp(c, WINE, sstep(0.45, 0.85, w)); c = lerp(c, BLACK, 0.55 * sstep(0.72, 1.05, w)); c = lerp(c, ORANGE, 0.45 * sstep(0.8, 2.0, st) * sstep(0.45, 0.1, v))
            elif i == 2:                                           # dark wine brown with red wear
                c = lerp(WINE * 1.35, BLACK * 1.7, sstep(0.30, 1.0, w)); c = lerp(c, RED * 1.05, 0.62 * sstep(0.45, 0.02, w)); c = lerp(c, RED * 0.95, 0.60 * ck)
            elif j < 2:                                            # amber belly scale, brown toward the root
                c = lerp(AMBER, ORANGE * 0.95, np.clip(0.30 + 0.35 * mid + 0.3 * st, 0, 1) * 0.6); c = lerp(c, np.array([0.36, 0.13, 0.05]), 0.75 * sstep(0.55, 1.0, w)); c = lerp(c, np.array([0.42, 0.17, 0.05]), 0.6 * sstep(0.30, 0.5, np.abs(u - 0.5) + 0.04 * st))
            elif j == 2:                                           # brown leather mount
                c = np.broadcast_to(np.array([0.255, 0.125, 0.070]), (n, n, 3)) * 1.0; c = lerp(c, STRAP * 0.8, 0.5 * sstep(0.4, 1, w))
            else:                                                  # arm lame: brown riveted ends, flame between
                c = lerp(ORANGE, RED, sstep(0.18, 0.55, w)); c = lerp(c, BLACK * 1.4, 0.85 * sstep(0.5, 0.95, w)); c = lerp(c, np.array([0.235, 0.112, 0.070]), sstep(0.20, 0.27, np.abs(u - 0.5) + 0.02 * mid))
            c = ramp(c * 0.42, c, np.minimum(c * 1.55 + 0.02, 1), tone * (1.0 if i != 3 or j < 2 else 0.8)); c = lerp(c, c * 0.5, 0.40 * wr); ed = np.exp(-(v / 0.030) ** 1.6); c = lerp(c, RIM * 1.15, 0.75 * ed)
            y, x = i * n, j * n; C[y:y + n, x:x + n] = c; H[y:y + n, x:x + n] = 1.0 * st * (0.7 if i < 2 else 0.35) + 0.8 * mid + 0.4 * st2 - 2.2 * gaussian_filter(wr, 1.2) - (1.6 if i == 2 else 0.5) * ck; R[y:y + n, x:x + n] = np.clip(0.57 + 0.05 * mid + 0.04 * st - 0.04 * big, 0.42, 0.85); O[y:y + n, x:x + n] = 1 - 0.35 * sstep(0.7, 1.0, v)
    write(d, "scale3", np.clip(C, 0, 1), normal_map(H, 1.0), O, R, np.zeros_like(H))


def torso3():
    W, h = 2048, 512; X, Y = grid(h, W); a = np.abs((X + 0.5) / W * 360 - 180); v = (Y + 0.5) / h; big, mid, fine = fbm(h, W, 80, 201, 3), fbm(h, W, 24, 202, 4), fbm(h, W, 5, 203, 3); wr = cuts(h, W, 205, 150, 30, 150, 1.5, 1.3, 0.6); ck = cracks(h, W, 30, 206)
    side = np.minimum(a, 180 - a)                                  # 0 front and back middle .. 90 at the sides
    c = lerp(RED, WINE, sstep(24, 62, side + 9 * big)); c = lerp(c, BLACK, 0.88 * np.clip(sstep(52, 86, side + 9 * mid) + sstep(0.80, 0.95, v + 0.04 * big) + sstep(0.24, 0.10, v + 0.03 * mid), 0, 1)); c = lerp(c, RED_HI, 0.25 * sstep(0.8, 2.0, mid) * sstep(60, 20, side)); c = ramp(c * 0.4, c, c * 1.6, 0.14 * big + 0.12 * mid + 0.05 * fine); c = lerp(c, c * 0.4, 0.55 * wr); cu = (c, 1.0 * mid + 0.2 * fine - 2.0 * gaussian_filter(wr, 1.2) - 0.7 * ck, np.clip(0.57 + 0.06 * mid, 0.42, 0.85))
    b = np.array([0.135, 0.070, 0.050]); c = ramp(b * 0.45, b, b * 1.7, 0.14 * big + 0.12 * mid + 0.05 * fine); H = 0.9 * mid + 0.2 * fine
    per = 128.0; x = (X % per) / per; p = 46.0; q = (Y + np.abs(x - 0.5) * per * 0.95) / p; f = q % 1.0; plait = np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)); col = np.abs(x - 0.5); plait = plait * sstep(0.0, 0.05, col) * sstep(0.5, 0.45, col)      # herringbone plait, in pairs of strands
    m = sstep(40, 42, side) * sstep(83, 81, side); pc_ = np.array([0.165, 0.078, 0.052]); cp = ramp(pc_ * 0.22, pc_, pc_ * 1.6, 1.1 * (plait - 0.70) + 0.10 * mid); c = lerp(c, cp, m); H = H * (1 - m) + m * (9 * plait + 0.5 * mid)
    for e in (40.5, 82.5):
        s_ = np.exp(-((side - e) / 0.7) ** 2); c = lerp(c, RIM * 0.55, 0.8 * s_); H = H + 5 * s_
    bo = (c, H, np.clip(0.56 + 0.05 * mid, 0.4, 0.85)); C, Hh, R = (np.concatenate([p_, q_]) for p_, q_ in zip(bo, cu)); write(d, "torso3", np.clip(C, 0, 1), normal_map(Hh, 1.0, False), np.ones(Hh.shape), R, np.zeros(Hh.shape))


def hide3(name, L, seed, rough=0.60, N=1024, rub=None, crackle=0.0, cloud=0.13):
    """0.5 m a side: smooth worn leather with fine grain; rub: colour of the worn places; crackle: deep wrinkled grain"""
    big, mid, fine = fbm(N, N, 80, seed, 3), fbm(N, N, 18, seed + 1, 3), noise(N, N, 1.5, seed + 2); m = cuts(N, N, seed + 3, 120, 10, 60, 0.8, 0.6, 1.5); c = ramp(L * 0.45, L, np.minimum(L * 1.65, 1), cloud * big + 0.09 * mid + 0.05 * fine + 0.30 * m); h = 0.35 * fine + 0.55 * mid - 0.5 * m
    if rub is not None:
        c = lerp(c, rub, 0.45 * sstep(0.4, 2.2, big + 0.7 * mid))
    if crackle:
        k = np.maximum(cracks(N, N, 9, seed + 5, 0.10), cracks(N, N, 13, seed + 6, 0.08)); c = lerp(c, L * 0.30, 0.65 * k); h = h - crackle * gaussian_filter(k, 0.8, mode="wrap")
    write(d, name, np.clip(c, 0, 1), normal_map(h, 1.0), np.ones((N, N)), np.clip(rough - 0.05 * mid - 0.05 * m, 0.4, 0.9), np.zeros((N, N)))


def dhide():
    """0.5 m a side: dragon hide in dark red with near-black clouds, cracks with a red bottom"""
    N = 1024; big, mid, fine = fbm(N, N, 90, 301, 3), fbm(N, N, 22, 302, 4), fbm(N, N, 5, 303, 3); ck = np.maximum(cracks(N, N, 24, 304, 0.035), 0.7 * cracks(N, N, 40, 305, 0.02)); wr = cuts(N, N, 306, 140, 20, 110, 1.0, 1.2, 0.8)
    c = lerp(RED * 0.80, WINE, np.clip(0.5 + 0.35 * big, 0, 1)); c = lerp(c, BLACK * 1.3, 0.55 * sstep(0.0, 2.0, big + 0.4 * mid)); c = ramp(c * 0.45, c, c * 1.6, 0.14 * mid + 0.05 * fine + 0.25 * wr); c = lerp(c, RED_HI * 0.85, 0.35 * ck)
    write(d, "dhide", np.clip(c, 0, 1), normal_map(0.9 * mid + 0.2 * fine - 2.0 * gaussian_filter(ck, 1, mode="wrap") - 0.6 * wr, 1.0), np.ones((N, N)), np.clip(0.57 + 0.06 * mid, 0.42, 0.85), np.zeros((N, N)))


def quilt3():
    """0.28 m a side: charcoal padded cloth, channels 4 cm wide running along v, crossed every 7 cm, stitched in rust"""
    N = 1024; X, Y = grid(N, N); big, mid = fbm(N, N, 90, 401, 3), fbm(N, N, 22, 402, 3); w = np.sin(2 * np.pi * X / 6.4) * np.sin(2 * np.pi * Y / 6.4); wv = 3.0 * noise(N, N, 60, 403); p, q = N / 7, N / 4
    dx = np.abs(((X + wv) / p + 0.5) % 1 - 0.5) * p; dy = np.abs(((Y + wv) / q + 0.5) % 1 - 0.5) * q; puff = np.minimum(1, dx / 34) ** 0.6 * (0.45 + 0.55 * np.minimum(1, dy / 34) ** 0.6); fold = noise(N, N, 9, 404, 40) * sstep(0.2, 0.9, puff)
    dash = (((Y / 26) % 1) < 0.62); dash2 = (((X / 26) % 1) < 0.62); st = np.maximum(np.exp(-(dx / 3.0) ** 2) * dash, 0.9 * np.exp(-(dy / 3.0) ** 2) * dash2); gr = np.maximum(np.exp(-dx / 9), 0.8 * np.exp(-dy / 9))
    c = ramp(CHAR * 0.45, CHAR, CHAR * 1.75, 0.10 * big + 0.09 * mid + 0.12 * fold - 0.55 * gr + 0.10); c = np.clip(c * (1 + 0.07 * w)[..., None], 0, 1); c = lerp(c, RUST, 0.92 * st)
    write(d, "quilt3", c, normal_map(26 * puff + 1.6 * fold + 0.35 * w + 1.5 * st + 0.8 * mid, 0.55), np.clip(1 - 0.4 * gr, 0, 1), np.clip(0.80 - 0.04 * mid, 0.6, 0.95), np.zeros((N, N)))


def diamond3():
    """0.16 m a side: dark leather quilted in diamonds 8 cm high and wide"""
    N = 1024; X, Y = grid(N, N); big, mid, fine = fbm(N, N, 120, 451, 3), fbm(N, N, 34, 452, 3), noise(N, N, 2.0, 453); wv = 3.5 * noise(N, N, 80, 454); p = N / 2.0; a = np.abs(((X + Y + wv) / p + 0.5) % 1 - 0.5) * p * 0.7071; b = np.abs(((X - Y + wv) / p + 0.5) % 1 - 0.5) * p * 0.7071
    k = np.minimum(a, b); puff = np.minimum(1, a / 110) ** 0.55 * np.minimum(1, b / 110) ** 0.55; along = np.where(a < b, X - Y, X + Y); st = np.exp(-(k / 5.0) ** 2) * (((along / 64) % 1) < 0.60); gr = np.exp(-k / 20); wr = cuts(N, N, 455, 60, 60, 220, 1.6, 0.5, 1.2)
    c = ramp(SKIRT * 0.42, SKIRT, SKIRT * 1.7, 0.12 * big + 0.10 * mid + 0.04 * fine - 0.60 * gr + 0.12 + 0.25 * wr); c = lerp(c, RUST * 0.62, 0.85 * st); c = lerp(c, np.array([0.27, 0.165, 0.10]), 0.22 * sstep(0.8, 2.2, big + 0.5 * mid))
    write(d, "diamond3", np.clip(c, 0, 1), normal_map(60 * puff + 2.2 * mid + 0.5 * fine - 2 * wr + 2 * st, 0.42), np.clip(1 - 0.35 * gr, 0, 1), np.clip(0.60 - 0.05 * mid, 0.42, 0.85), np.zeros((N, N)))


def redcloth():
    N = 512; X, Y = grid(N, N); w = np.sin(2 * np.pi * X / 8) * np.sin(2 * np.pi * Y / 8); big, mid = fbm(N, N, 60, 471, 3), fbm(N, N, 16, 472, 3); c = np.clip(ramp(CLOTH * 0.5, CLOTH, CLOTH * 1.5, 0.12 * big + 0.09 * mid) * (1 + 0.10 * w)[..., None], 0, 1)
    write(d, "redcloth", c, normal_map(1.6 * w + 1.0 * mid, 0.8), np.ones((N, N)), np.full((N, N), 0.88), np.zeros((N, N)))


def brass3():
    N = 512; big, mid, fine = fbm(N, N, 60, 481, 3), fbm(N, N, 14, 482, 4), noise(N, N, 1.2, 483); s = cuts(N, N, 484, 60, 15, 80, 0.8, 0.6, 1.5); t = np.clip(0.18 * big + 0.16 * mid + 0.4 * s, -1, 1); c = ramp(BRASS * 0.40, BRASS * 0.95, np.minimum(BRASS * 1.30, 1), 0.8 * t)
    write(d, "brass3", c, normal_map(0.35 * mid + 0.12 * fine - 0.5 * s, 1.0), np.ones((N, N)), np.clip(0.50 - 0.05 * mid, 0.36, 0.7), np.clip(0.85 - 0.12 * np.clip(-t * 3, 0, 1), 0.5, 1))


def edge3():
    """leather fittings on the trim sheet's own layout: row "strap" = dark strap with a rust seam near each edge, everything else = worn red-brown rolled edging"""
    N = 1024; X, Y = grid(N, N); mid, fine = fbm(N, N, 14, 491, 3), noise(N, N, 1.4, 492); c = ramp(RIM * 0.45, RIM, RIM * 1.5, 0.15 * mid + 0.10 * noise(N, N, 30, 493, 60)); h = 0.4 * mid + 0.2 * fine; r = np.clip(0.55 + 0.05 * mid, 0.4, 0.8)
    y0, y1 = int(0.372 * N), int(0.440 * N); t = np.abs((np.arange(y0, y1) / N - 0.40625) / 0.03025)[:, None]; g = fbm(N, N, 26, 495, 4)[y0:y1]; st = np.exp(-((t - 0.74) / 0.055) ** 2) * ((np.arange(N) % 14) < 9)[None]; e = sstep(0.86, 0.99, t)
    s = ramp(STRAP * 0.42, STRAP, STRAP * 1.6, 0.13 * g + 0.05 * fine[y0:y1]); s = lerp(s, RIM * 0.85, 0.75 * e); s = lerp(s, RUST * 0.95, 0.80 * st); c[y0:y1] = s; h[y0:y1] = 0.6 * g + 0.2 * fine[y0:y1] + 1.0 * st - 1.2 * e; r[y0:y1] = np.clip(0.60 + 0.04 * g, 0.45, 0.8)
    write(d, "edge3", np.clip(c, 0, 1), normal_map(h, 0.9), np.ones((N, N)), r, np.zeros((N, N)))


def smooth_plain():
    """the "plain" row of the trim sheet as smooth worn brass (idea from plate_tier_2)"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{d}/trim_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); n = b - a; r = gaussian_filter(noise(1, w, 150, 71), (0, 10), mode="wrap") * np.ones((n, 1))
        q[a:b] = (BRASS * (1 + 0.14 * np.clip(r, -2, 2))[..., None]) if k == "col" else ([0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), np.clip(0.40 + 0.03 * r, 0.2, 0.6), np.full_like(r, 0.88)])); save(np.clip(q, 0, 1), f"{d}/trim_{k}.png")


for f, a in ((scale3, ()), (torso3, ()), (dhide, ()), (quilt3, ()), (diamond3, ()), (redcloth, ()), (brass3, ()), (edge3, ()), (smooth_plain, ())):
    if not ONLY or f.__name__ in ONLY:
        f(*a)
for n, a in {"lbrown": (STRAP * 1.15, 501, 0.60), "ldark": (np.array([0.135, 0.078, 0.056]), 511, 0.58), "lboot": (BOOT, 521, 0.56), "lshoe": (SHOE, 531, 0.68, 1024, np.array([0.36, 0.23, 0.125])), "crackle": (BRACER, 541, 0.58, 1024, None, 3.2), "sole3": (np.array([0.165, 0.130, 0.100]), 551, 0.82, 512)}.items():
    if not ONLY or n in ONLY:
        hide3(n, *a)
print("TEX PASS own")
