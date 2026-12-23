"""Texture sheets of the male leather armour (tier 1): brown (worn hide), olive (trousers and sleeves), boots, helm (dark lacquered hide),
iron (dark bands), mail (rings), fur, rag (stained cloth), cuir (laid out on the cuirass: u = angle -180..180, v = hem..neck) and
atlas (plates, round cops, scales).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/leather_tier_2_m_tex.py -- <tex dir> [sheet ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from texkit import *

RUST = np.array([0.186, 0.122, 0.092]); RUST_LO = np.array([0.050, 0.034, 0.028]); RUST_HI = np.array([0.40, 0.285, 0.210])
# atlas cells: name -> (u, v, width, height); leather_tier_2_m.py has the same table
CELL_AT = {"shoulder": (0, 0, 0.5, 0.5), "round": (0.5, 0, 0.5, 0.5), "long": (0, 0.5, 1.0, 0.25), "scale_a": (0, 0.75, 0.25, 0.25), "scale_b": (0.25, 0.75, 0.25, 0.25), "small": (0.5, 0.75, 0.5, 0.25)}
gauss = lambda x, c, w: np.exp(-((x - c) / w) ** 2)


def hide_field(h, w, seed, wrinkle=1.0):
    """tone and height of old hide: pores, soft mottling, wrinkles that run mostly one way"""
    pore = np.abs(noise(h, w, 2.2, seed)); soft = fbm(h, w, 95, seed + 1, 3); fine = fbm(h, w, 18, seed + 2, 3)
    line = np.exp(-np.abs(noise(h, w, 26, seed + 3, 48)) / 0.040) * sstep(0.3, 1.5, noise(h, w, 80, seed + 4)) * wrinkle
    return 0.11 * soft + 0.07 * fine + 0.06 * (pore - 0.8) - 0.34 * line, 0.36 * np.minimum(pore, 1.5) + 0.20 * fine - 0.8 * line


def cuts(h, w, n, seed, lo, hi):
    """light scratches with a dark core"""
    r = np.random.default_rng(seed); s = Strokes()
    for _ in range(n):
        x, y, l, a = r.uniform(0.05, 0.95) * w, r.uniform(0.08, 0.92) * h, r.uniform(lo, hi), r.uniform(-1.2, 1.2) + (np.pi if r.random() < 0.5 else 0); b = r.uniform(-0.15, 0.15) * l
        s.add([[x, y], [x + 0.5 * l * np.cos(a) - b * np.sin(a), y + 0.5 * l * np.sin(a) + b * np.cos(a)], [x + l * np.cos(a), y + l * np.sin(a)]], [0.3, 1.8, 0.4])
    return s.raster(h, w)[0]


def finish(d, name, col, g, rough, metal=0.0, k=1.5, wrap=True, occ=None):
    s = g.shape; write(d, name, col, normal_map(g, k, wrap), np.ones(s) if occ is None else occ, np.clip(rough, 0.18, 0.95), np.broadcast_to(metal, s).astype(float))


def plain_hide(d, name, base, seed, rough, wrinkle=1.0, hi=1.8):
    t, g = hide_field(2048, 2048, seed, wrinkle); finish(d, name, ramp(base * 0.30, base, np.minimum(base * hi, 1), t), g, rough - 0.15 * t)


def brown(d): plain_hide(d, "brown", RUST * 0.92, 1100, 0.55)
def olive(d): plain_hide(d, "olive", np.array([0.205, 0.182, 0.142]), 1120, 0.66, 1.3, 1.9)
def boots(d): plain_hide(d, "boots", np.array([0.205, 0.146, 0.108]), 1140, 0.60, 1.2)


def helm(d):
    t, g = hide_field(2048, 2048, 1160, 0.5); m = cuts(2048, 2048, 34, 1163, 50, 190); base = np.array([0.180, 0.126, 0.100]); t = 0.8 * t + 0.75 * m
    finish(d, "helm", ramp(base * 0.35, base, np.array([0.50, 0.37, 0.28]), t), 0.7 * g - 1.2 * m, 0.40 - 0.12 * t)


def iron(d):
    N = 1024; pat = fbm(N, N, 60, 1180, 5); dent = noise(N, N, 16, 1181); scr = noise(N, N, 0.7, 1182, 26); t = 0.09 * pat + 0.08 * dent + 0.05 * scr; base = np.array([0.255, 0.232, 0.212])
    finish(d, "iron", ramp(base * 0.32, base, np.array([0.60, 0.56, 0.51]), t), 1.1 * dent + 0.07 * scr, 0.52 - 0.10 * t + 0.04 * pat, np.clip(0.62 + 0.06 * pat, 0.4, 0.8), 1.2)


def mail(d):
    """rows of linked rings, 0.128 m a side"""
    N = 1024; p = N / 16.0; yy, xx = np.mgrid[0:N, 0:N] + 0.5; best = np.zeros((N, N)); q = p * 0.75
    rows = int(round(N / q)); q = N / rows; rows += rows % 2
    for j in range(-2, rows + 2):
        s = 1 if j % 2 else -1
        for i in (0,):
            dx = (xx - (0.5 * (j % 2)) * p + 0.5 * p) % p - 0.5 * p; dy = yy - (j + 0.5) * q; r = np.hypot(dx, dy * 1.05); z = np.sqrt(np.clip(1 - ((r - 0.50 * p) / (0.135 * p)) ** 2, 0, 1)) * (0.70 + 0.30 * s * np.sign(dx) * np.minimum(np.abs(dx) / (0.3 * p), 1)); best = np.maximum(best, z)
    dirt = fbm(N, N, 70, 1200, 4); t = 1.5 * (best - 0.62) + 0.12 * dirt; col = ramp(np.array([0.020, 0.018, 0.016]), np.array([0.175, 0.165, 0.150]), np.array([0.46, 0.44, 0.40]), t)
    finish(d, "mail", col, 3.0 * best, 0.46 - 0.08 * t, 0.85 * sstep(0.05, 0.4, best), 1.6, True, np.clip(0.35 + best, 0, 1))


def fur(d):
    """hairs along u, clumps across v"""
    N = 512; h = noise(N, N, 1.1, 1220, 60); c = noise(N, N, 9, 1221, 90); t = 0.30 * h + 0.32 * c; b = np.array([0.200, 0.158, 0.130]); finish(d, "fur", ramp(b * 0.28, b, np.array([0.44, 0.38, 0.31]), t), 1.2 * h + c, 0.88 - 0.03 * h)


def belt(d):
    """a stitched strap: u along it (seamless), v across"""
    H, W = 256, 2048; t, g = hide_field(H, W, 1260, 0.4); y = np.arange(H)[:, None] + 0.5; e = np.minimum(y, H - y) + np.zeros((H, W)); a, b, st = rim(e, np.arange(W)[None] + np.zeros((H, W)), 32, 0.95)
    finish(d, "belt", lerp(ramp(RUST_LO, RUST * 0.93, RUST_HI, 0.8 * t + a), np.array([0.44, 0.31, 0.21]), 0.75 * np.clip(st, 0, 1)), 0.6 * g + 0.8 * b, 0.56 - 0.15 * t, 0.0, 1.3)


def rag(d):
    """coarse stained cloth, 0.5 m a side"""
    N = 2048; p = 8; yy, xx = np.mgrid[0:N, 0:N]; a, b = np.sin(xx * np.pi / p) ** 2, np.sin(yy * np.pi / p) ** 2; th = np.where((xx // p + yy // p) % 2 > 0, a, b); slub = noise(N, N, 1.0, 1240, 50) + noise(N, N, 50, 1241, 1.0)
    big = fbm(N, N, 120, 1242, 4); base = np.array([0.150, 0.132, 0.110]); col = ramp(base * 0.42, base, np.array([0.32, 0.275, 0.225]), 0.17 * big + 0.012 * slub + 0.22 * (th - 0.5)); finish(d, "rag", col, 0.8 * th + 0.03 * slub, 0.88 - 0.02 * big, 0.0, 1.1)


def cowl(d):
    """the cowl's own cloth, u once round the neck, v neck..hem: the weave, dark in the creases between its rolls, rubbed on their backs"""
    W, H = 4096, 1024; a = ((np.arange(W) + 0.5) / W * 2 * np.pi)[None]; V = ((np.arange(H) + 0.5) / H)[:, None]; roll = cowl_roll(a, V); p = 7; yy, xx = np.mgrid[0:H, 0:W]; th = np.where((xx // p + yy // p) % 2 > 0, np.sin(xx * np.pi / p) ** 2, np.sin(yy * np.pi / p) ** 2)
    big = fbm(H, W, 130, 1500, 4); k = sstep(0.0, 0.10, V) * sstep(0.98, 0.72, V); shade = (gaussian_filter(roll, (14, 10), mode=("nearest", "wrap")) - 0.55) * k; hem = sstep(0.80, 1.0, V); base = np.array([0.172, 0.146, 0.120])
    finish(d, "cowl", ramp(base * 0.26, base, np.array([0.35, 0.29, 0.235]), 0.15 * big + 0.18 * (th - 0.5) + 0.62 * shade + 0.12 * hem), 0.7 * th + 5.0 * shade, 0.88 - 0.02 * big, 0.0, 1.0, True, np.clip(0.80 + 0.6 * shade, 0.35, 1))


def cowl_roll(a, V):
    """height 0..1 of the rolls; a = angle in radians, V 0 neck .. 1 hem. leather_tier_2_m.py has the same function"""
    back = np.clip(-np.cos(a), 0, 1); q = V * (3.3 + 0.7 * back) + 0.42 * np.sin(a + 0.7) + 0.10 * np.sin(3 * a + 1.0) + 0.05 * np.sin(7 * a); saw = np.mod(q, 1.0)
    return np.where(saw < 0.72, np.sin(np.pi / 2 * np.clip(saw / 0.72, 0, 1)) ** 1.2, np.clip(np.cos(np.pi / 2 * np.clip((saw - 0.72) / 0.28, 0, 1)), 0, 1) ** 1.3)


def rim(d, along, step=30, w=1.0):
    """from the edge inwards: a rubbed bead, a pressed groove, a row of stitches. d = pixels from the edge"""
    bead = sstep(12 * w, 4 * w, d); groove = gauss(d, 17 * w, 4.5 * w); st = gauss(d, 30 * w, 3.4 * w) * (np.mod(along, step) < step * 0.62)
    return 0.55 * bead - 0.70 * groove - 0.22 * np.exp(-np.clip(d - 17 * w, 0, None) / (70 * w)) * (d > 17 * w), 0.8 * bead - 1.5 * groove + 1.3 * st, st


def picture(kind, h, w, seed):
    t, g = hide_field(h, w, seed, 0.7); yy, xx = np.mgrid[0:h, 0:w] + 0.5; st = np.zeros((h, w))
    if kind == "round":                                            # a domed cop, whipped round its rim, scored in the middle
        x, y, r, a = polar(w); e = (1 - r) * w / 2; st = 0.0 * r; m = np.zeros((h, w)); s = Strokes()
        for p, q in (((0.30, 0.66), (0.46, 0.52)), ((0.70, 0.67), (0.58, 0.50)), ((0.40, 0.36), (0.52, 0.30)), ((0.55, 0.42), (0.66, 0.35))):
            s.add([[p[0] * w, p[1] * h], [q[0] * w, q[1] * h]], [0.5, 3.6, 0.5])
        m = s.raster(h, w)[0]; t = 1.5 * t + 0.14 * gauss(r, 0, 0.45) - 0.65 * gauss(e, 78, 8) - 0.20 * sstep(110, 40, e) + 0.30 * sstep(12, 3, e) + 0.35 * gaussian_filter(m, 4) - 0.6 * m; g = g + 2.0 * st - 1.5 * gauss(e, 78, 8) - 1.2 * m
    elif kind.startswith("scale"):                                 # v = 1 the hidden root, v = 0 the point
        x = np.abs(xx / w - 0.5) * 2; y = yy / h; half = np.clip(np.where(y > 0.55, 1.0, np.sin(np.pi / 2 * np.clip(y / 0.55, 0, 1)) ** 0.62), 0, 1); e = np.minimum((half - x) * w / 2, y * h)
        t = t - 0.12 + 0.55 * sstep(26, 6, e) - 0.55 * gauss(e, 36, 9) - 0.50 * sstep(0.50, 0.95, y) + 0.22 * gauss(x, 0, 0.4); g = g - 1.4 * gauss(e, 36, 9); rv = np.hypot(xx - w / 2, yy - 0.24 * h) / (0.045 * w); dome = np.sqrt(np.clip(1 - rv ** 2, 0, 1)); t = t - 0.5 * gauss(rv, 1.25, 0.3) + 0.7 * dome; g = g + 9 * dome
    else:
        dx, dy = np.minimum(xx, w - xx), np.minimum(yy, h - yy); a, b, st = rim(np.minimum(dx, dy), np.where(dx < dy, yy, xx), 30, 1.0); m = cuts(h, w, 16 if kind == "long" else 8, seed + 9, 60, 210)
        if kind == "shoulder":                                     # an old star-shaped slash
            s = Strokes()
            for an in np.radians([20, 75, 140, 205, 262, 318]):
                s.add([[0.5 * w, 0.52 * h], [(0.5 + 0.15 * np.cos(an)) * w, (0.52 + 0.15 * np.sin(an)) * h]], [4.5, 2.5, 0.4])
            m = np.maximum(m, s.raster(h, w)[0])
        t = t + a + 0.40 * gaussian_filter(m, 3) - 0.75 * m; g = g + b - 1.4 * m
    return lerp(ramp(RUST_LO, RUST, RUST_HI, t), np.array([0.47, 0.32, 0.21]), 0.7 * np.clip(st, 0, 1)), g, (0.64 if kind.startswith("scale") else 0.50) - 0.18 * t


def atlas(d):
    N = 2048; C = np.zeros((N, N, 3)); M = np.zeros((N, N, 3)); R = np.zeros((N, N))
    for i, (n, (u, v, w, h)) in enumerate(CELL_AT.items()):
        s = (slice(int(v * N), int((v + h) * N)), slice(int(u * N), int((u + w) * N))); c, g, r = picture(n, int(h * N), int(w * N), 1300 + 20 * i); C[s], M[s], R[s] = c, normal_map(g, 1.5, False), r
    write(d, "atlas", C, M, np.ones((N, N)), np.clip(R, 0.3, 0.9), np.zeros((N, N)))


def cuir(d):
    """breast and back plate: panels parted by seams (their raised edges and studs are real geometry), rubbed over the chest"""
    W, H = 4096, 1024; t, g = hide_field(H, W, 1400, 0.8); A = np.abs(((np.arange(W) + 0.5) / W - 0.5) * 360)[None]; V = ((np.arange(H) + 0.5) / H)[:, None]; px = W / 360.0
    t = t + 0.30 * gauss(A, 34, 16) * gauss(V, 0.62, 0.16) + 0.16 * gauss(A, 140, 22) * gauss(V, 0.6, 0.25) - 0.30 * gauss(A, 0, 4) - 0.22 * gauss(A, 88, 13) - 0.18 * sstep(0.22, 0.0, V)
    for f, dark in ((SEAM_F, 0.8), (SEAM_B, 0.8)):
        q = (A - f(V)) * px; t = t - dark * gauss(q, 0, 7) - 0.25 * gauss(q, 0, 38); g = g - 1.6 * gauss(q, 0, 7)
    a, b, st = rim(np.minimum(V, 1 - V) * H + 0 * A, np.arange(W)[None] + 0 * V, 34); m = cuts(H, W, 44, 1409, 40, 150); t = t + a + 0.35 * gaussian_filter(m, 3) - 0.6 * m; g = g + b - 1.2 * m
    finish(d, "cuir", lerp(ramp(RUST_LO, RUST, RUST_HI, t), np.array([0.47, 0.32, 0.21]), 0.7 * st), g, 0.47 - 0.17 * t, 0.0, 1.6)


# the two shaped seams each side, angle by height 0..1 on the cuirass; leather_tier_2_m.py lays its cords on them
SEAM_F = lambda v: np.interp(v, [0, 0.25, 0.5, 0.75, 1], [25, 24, 28, 38, 56]); SEAM_B = lambda v: np.interp(v, [0, 0.25, 0.5, 0.75, 1], [153, 154, 150, 141, 126])

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[0], exist_ok=True); fns = {f.__name__: f for f in (belt, brown, olive, boots, helm, iron, mail, fur, rag, cowl, atlas, cuir)}
    for n in a[1:] or fns:
        fns[n](a[0])
    print("TEX PASS")
