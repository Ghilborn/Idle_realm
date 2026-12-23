"""Own sheets of plate tier 3: dragon-scale plate cells, dark steel, quilted and plain blue cloth, the two muddy skirts, red-brown leather, dark liner.
  blender -b --factory-startup --python-exit-code 1 --python outfits/plate_tier_3_tex.py -- "<tex dir>" "--palette=<json>"   """
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as K
from texkit import *

A = sys.argv[sys.argv.index("--") + 1:]; d = next(a for a in A if not a.startswith("--")); K.set_palette(json.load(open(next(a.split("=", 1)[1] for a in A if a.startswith("--palette=")), encoding="utf-8")))
BLUE, ST, LE = K.BURG, K.STEEL, K.LEATHER; MUD = np.array([0.315, 0.262, 0.205]); RUST = np.array([0.235, 0.130, 0.092]); OLIVE = np.array([0.205, 0.190, 0.145])
ONLY = next((a.split("=")[1].split(",") for a in A if a.startswith("--only=")), None)


def scratches(N, r, n, lo, hi, w=1.2, ang=0.9):
    s = Strokes()
    for i in range(n):
        l = r.uniform(lo, hi); a = r.normal(ang, 0.5) * r.choice([-1, 1]); x, y = r.uniform(l, N - l, 2); k = np.linspace(-0.5, 0.5, 6); b = r.normal(0, 0.12) * l
        s.add(np.column_stack([x + np.cos(a) * l * k - np.sin(a) * b * k * k * 4, y + np.sin(a) * l * k + np.cos(a) * b * k * k * 4]), np.array([0.3, 0.9, 1.0, 0.3]) * r.uniform(0.6, 1.4) * w)
    return s.raster(N, N)[0]


def steel():
    """0.5 m a side: dark worn plate, cloudy, faint rust and olive grime, fine scratches with a bright lip"""
    N = 2048; r = np.random.default_rng(931); big, mid = fbm(N, N, 170, 932, 3), fbm(N, N, 44, 933, 4); fine = fbm(N, N, 8, 934, 3); br = noise(N, N, 0.8, 935, 30)
    m = scratches(N, r, 170, 24, 150); c = scratches(N, r, 46, 40, 170, 2.2); lip = np.clip(np.roll(c, (3, 2), (0, 1)) - c, 0, 1); halo = np.clip(gaussian_filter(c, 10, mode="wrap") * 2.2, 0, 1)
    col = ramp(ST * 0.42, ST, np.minimum(ST * 1.6, 1), 0.10 * big + 0.07 * mid + 0.03 * br + 0.26 * m + 0.8 * lip); stain = sstep(-0.4, 3.4, 0.9 * big + 0.6 * mid + 0.15 * fine)
    col = lerp(col, OLIVE, 0.30 * stain); col = lerp(col, RUST * 0.8, np.clip(0.55 * halo + 0.7 * c, 0, 0.9))
    write(d, "steel", col, normal_map(1.0 * mid + 0.05 * br - 0.5 * gaussian_filter(m, 0.8, mode="wrap") - 3.0 * gaussian_filter(c, 1.3, mode="wrap"), 1.0), np.ones((N, N)), np.clip(0.40 - 0.05 * big + 0.02 * br + 0.16 * stain + 0.2 * halo, 0.26, 0.85), np.clip(0.94 - 0.2 * stain - 0.4 * halo, 0.3, 1))


def dragon():
    """4 x 4 cells, each one scale field between two ribs: v 0 = its free edge (worn bright), v 1 = where the next plate covers it (dark); u 0 and 1 = the ribs, rust along them.
    Short cracks run in from the free edge, veins from the ribs"""
    N = 2048; n = N // 4; C = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.zeros((N, N)); M = np.zeros((N, N)); O = np.ones((N, N)); r = np.random.default_rng(951)
    big, mid, fine = fbm(N, N, 90, 952, 3), fbm(N, N, 26, 953, 4), fbm(N, N, 6, 954, 3); hair = scratches(N, r, 260, 18, 110, 1.0)
    v, u = np.mgrid[0:n, 0:n] / (n - 1); e = np.minimum(u, 1 - u)
    for j in range(4):
        for i in range(4):
            k = (slice(j * n, j * n + n), slice(i * n, i * n + n)); s = Strokes()
            for q in range(r.integers(5, 10)):                     # cracks up from the free edge
                x = r.uniform(0.08, 0.92) * n; l = r.uniform(0.10, 0.34) * n; t = np.linspace(0, 1, 6); s.add(np.column_stack([x + np.cumsum(r.normal(0, 0.012, 6)) * n + (0.5 - x / n) * -0.05 * n * t, l * t + 1]), np.array([2.6, 2.0, 1.4, 1.0, 0.7, 0.3]))
            for q in range(r.integers(1, 4)):                      # forked veins from a rib
                sd = r.choice([0, 1]); y = r.uniform(0.35, 0.85) * n; l = r.uniform(0.15, 0.36) * n * (1 - 2 * sd); t = np.linspace(0, 1, 6); p = np.column_stack([sd * n + l * t, y - 0.35 * abs(l) * t + np.cumsum(r.normal(0, 0.008, 6)) * n]); s.add(p, np.array([2.2, 1.8, 1.4, 1.1, 0.8, 0.3])); g = p[3]; s.add(np.column_stack([g[0] + l * 0.45 * t, g[1] + abs(l) * 0.28 * t]), np.array([1.2, 1.0, 0.8, 0.6, 0.5, 0.3]))
            c = s.raster(n, n)[0]; hal = np.clip(gaussian_filter(c, 6) * 1.8, 0, 1); lip = np.clip(np.roll(c, 2, 1) - c, 0, 1); b, m, f, h = big[k], mid[k], fine[k], hair[k]
            edge = np.exp(-(v / 0.030) ** 2); rib = np.exp(-(e / 0.022) ** 2); ribs = np.exp(-(e / 0.075) ** 1.3); cov = sstep(0.52, 1.0, v); wear = np.exp(-(v / 0.20) ** 1.5) * np.clip(0.55 + 0.35 * m + 0.2 * b, 0, 1)
            t = 0.10 * b + 0.07 * m + 0.02 * f + 0.22 * h + 0.6 * lip + 0.62 * edge * np.clip(0.8 + 0.3 * m, 0, 1) + 0.26 * wear + 0.30 * rib - 0.42 * cov
            col = ramp(ST * 0.34, ST, np.minimum(ST * 1.85, 1), t); col = lerp(col, OLIVE * 0.9, np.clip(0.22 + 0.16 * b, 0, 0.5)); ru = np.clip(ribs * np.clip(0.52 + 0.34 * m + 0.25 * b, 0, 1) + 0.55 * hal + 0.16 * sstep(0.6, 2.2, b + 0.5 * m), 0, 0.86); col = lerp(col, RUST * (1 + 0.12 * f)[..., None], ru * (1 - 0.75 * edge)); col = lerp(col, RUST * 0.35, 0.8 * c)
            C[k] = np.clip(col, 0, 1); H[k] = 0.42 * m + 0.5 * b + 0.05 * f - 5.0 * gaussian_filter(c, 1.4) - 0.6 * gaussian_filter(h, 0.8) + 4.0 * np.exp(-(v / 0.05) ** 2); R[k] = np.clip(0.46 - 0.04 * b + 0.05 * f + 0.22 * ru + 0.1 * cov - 0.06 * edge, 0.28, 0.85); M[k] = np.clip(0.95 - 0.55 * ru, 0.3, 1); O[k] = 1 - 0.45 * cov
    write(d, "dragon", C, normal_map(H, 0.9), O, R, M)


def quilted(X, Y, w, l):
    """channels w wide along Y with staggered cross seams l apart (pixels): height 0..1, seam mask"""
    a = X / w; i = np.floor(a); s = np.abs(a - i - 0.5) * 2; b = Y / l + 0.5 * (i % 2); t = np.abs(b - np.floor(b) - 0.5) * 2
    h = np.sqrt(np.clip(1 - s ** 2.4, 0, 1)) * (0.72 + 0.28 * np.sqrt(np.clip(1 - t ** 6, 0, 1))); return h, np.maximum(np.exp(-((1 - s) / 0.05) ** 2), 0.55 * np.exp(-((1 - t) / 0.035) ** 2))


def blue_col(h, seam, big, mid, w, dust=0.28):
    col = ramp(BLUE * 0.34, BLUE, np.minimum(BLUE * 1.55 + 0.015, 1), 0.55 * (h - 0.72) + 0.10 * big + 0.09 * mid - 0.55 * seam); col = lerp(col, MUD * 0.7, dust * sstep(0.3, 3.4, 0.9 * big + 0.6 * mid)); return np.clip(col * (1 + w)[..., None], 0, 1)


def weave2(Y, X, f, p=8.0):
    return 0.08 * np.sin(2 * np.pi * X / p) * np.sin(2 * np.pi * Y / p) + 0.045 * f


def quilt():
    """0.28 m a side: gambeson, 8 channels along v"""
    N = 2048; Y, X = np.mgrid[0:N, 0:N] + 0.5; big, mid = fbm(N, N, 170, 961, 3), fbm(N, N, 42, 962, 3); f = noise(N, N, 0.9, 963, 5); w = weave2(Y, X, f); wob = 5 * noise(N, N, 120, 964)
    h, s = quilted(X + wob, Y + wob, N / 8, N / 4); pk = noise(N, N, 14, 965, 46) * np.exp(-((1 - h) / 0.5) ** 2)
    write(d, "quilt", blue_col(h + 0.05 * pk, s, big, mid, w), normal_map(26 * h + 1.6 * mid + 1.4 * pk + 5 * w, 0.75), np.clip(0.55 + 0.5 * h, 0.4, 1), np.full((N, N), 0.86), np.zeros((N, N)))


def bluecloth():
    """0.5 m a side: trousers, soft crumples, a little dust"""
    N = 2048; Y, X = np.mgrid[0:N, 0:N]; big, mid = fbm(N, N, 170, 971, 3), fbm(N, N, 46, 972, 3); f = noise(N, N, 0.9, 973, 5); w = weave2(Y, X, f); cr = gaussian_filter(np.abs(noise(N, N, 60, 974, 110)), 6, mode="wrap")
    write(d, "bluecloth", blue_col(0.72 + 0.22 * (cr - 0.7), 0 * w, big, mid, w, 0.42), normal_map(10 * cr + 1.6 * mid + 5 * w, 0.8), np.ones((N, N)), np.full((N, N), 0.88), np.zeros((N, N)))


def skirts():
    """u = once round from front edge to front edge; v 0..0.5 the long ragged skirt (height 0.66 .. 1.16), 0.5..1 the quilted one (height 0.80 .. 1.16). Mud fades up from the hems"""
    h, N = 1024, 2048; Y, X = np.mgrid[0:h, 0:N]; out = []
    for q in (0, 1):
        z0, H = ((0.66, 0.50), (0.80, 0.36))[q]; z = z0 + H * Y / h; big, mid, fine = fbm(h, N, 110, 981 + q, 3), fbm(h, N, 32, 983 + q, 4), fbm(h, N, 6, 985 + q, 3); f = noise(h, N, 0.9, 987 + q, 5); w = weave2(Y, X, f); run = noise(h, N, 80, 989 + q, 10)
        base = np.interp(z, [0.68, 0.73, 0.79, 0.86, 0.96], [1.05, 0.92, 0.55, 0.20, 0.05]) if q == 0 else np.interp(z, [0.85, 0.875, 0.91, 0.96, 1.02], [0.85, 0.66, 0.36, 0.14, 0.04])
        mud = np.clip(base * (1 + 0.24 * big + 0.07 * mid + 0.14 * run), 0, 0.94)
        if q:
            hh, s = quilted(X + 4 * noise(h, N, 90, 991), Y * 0 + 300.0, N / 30, 1e6)
        else:
            fo = gaussian_filter(noise(h, N, 150, 992, 24), (30, 0)); fo /= fo.std(); hh = 0.72 + 0.10 * fo; s = np.zeros((h, N))
            for u in (0.03, 0.5, 0.97):
                s = np.maximum(s, 0.8 * (np.abs(X / N - u) < 0.0012))
        c = blue_col(hh, s, big, mid, w, 0.15); c = lerp(c, np.clip(MUD * (0.92 + 0.12 * np.clip(mid + 0.6 * fine, -1.8, 1.8) + 0.25 * (hh - 0.72))[..., None] * (1 + w)[..., None], 0, 1), mud); out.append((c, (20 if q else 26) * hh + 1.6 * mid + 5 * w - 4 * gaussian_filter(s, 1.2) * (1 - q), np.clip(0.62 + 0.45 * hh, 0.4, 1)))
    write(d, "skirts", np.vstack([o[0] for o in out]), np.vstack([normal_map(o[1], 0.7) for o in out]), np.vstack([o[2] for o in out]), np.full((2 * h, N), 0.9), np.zeros((2 * h, N)))


def redleather(name, base, seed, N=2048):
    """0.5 m a side: smooth oiled strap leather, one hue, fine grain, worn lighter in patches, a few scuffs"""
    big, mid, fine = fbm(N, N, 130, seed, 3), fbm(N, N, 30, seed + 1, 4), noise(N, N, 1.6, seed + 2); m = scratches(N, np.random.default_rng(seed + 3), 120, 20, 120)
    col = ramp(base * 0.42, base, np.minimum(base * 1.7, 1), 0.15 * big + 0.12 * mid + 0.05 * fine + 0.22 * m); write(d, name, col, normal_map(0.32 * fine + 0.7 * mid - 0.5 * m, 0.9), np.ones((N, N)), np.clip(0.60 - 0.05 * big - 0.04 * mid + 0.04 * fine, 0.45, 0.85), np.zeros((N, N)))


def smooth_plain(name):
    """the "plain" row of a trim sheet (rims, buckles, rivets) as smooth worn metal, without its grain"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{d}/{name}_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); n = b - a; r = gaussian_filter(noise(1, w, 150, 871), (0, 10), mode="wrap") * np.ones((n, 1))
        if k == "col":
            q[a:b] = K.GOLD * (1.10 + 0.08 * r)[..., None]
        else:
            q[a:b] = [0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), np.clip(0.38 + 0.03 * r, 0.2, 0.6), np.full_like(r, 0.95)])
        save(np.clip(q, 0, 1), f"{d}/{name}_{k}.png")


JOBS = {"trim": lambda: (K.trim_sheet(d), smooth_plain("trim")), "mail": lambda: K.mail(d), "linen": lambda: K.linen(d), "steel": steel, "dragon": dragon, "quilt": quilt, "bluecloth": bluecloth, "skirts": skirts, "rleather": lambda: redleather("rleather", LE, 1001), "gloveleather": lambda: redleather("gloveleather", LE * np.array([0.72, 0.80, 0.85]), 1011), "dark": lambda: redleather("dark", np.array([0.045, 0.042, 0.040]), 1021, 512)}
for n, f in JOBS.items():
    if ONLY is None or n in ONLY:
        f(); print("made", n, flush=True)
print("TEX PASS own")
