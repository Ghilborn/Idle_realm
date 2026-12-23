"""Sheets of common_2 (female): "c2skirt" (blue skirt with patches, tears and mud; the cream underskirt in its lowest part) and "c2bodice" (bodice below, two sleeves above).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_2_tex.py -- "<FOLDER>/source/tex"
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from texkit import fbm, lerp, noise, normal_map, sstep, write

BLUE = np.array([0.138, 0.192, 0.254]); DUST = np.array([0.285, 0.275, 0.255]); MUD = np.array([0.300, 0.240, 0.165]); CREAM = np.array([0.60, 0.53, 0.415]); SOIL = np.array([0.36, 0.295, 0.21]); THREAD = np.array([0.47, 0.43, 0.35])
# layout shared with common_2.py
SK = dict(w=3072, h=2048, cream=(0.150, 0.345), blue=(0.235, 1.225)); SK["tot"] = (SK["cream"][1] - SK["cream"][0]) + (SK["blue"][1] - SK["blue"][0]); SK["split"] = (SK["cream"][1] - SK["cream"][0]) / SK["tot"]
BO = dict(n=2048, v=(1.140, 1.665), x=(0.120, 0.550))


_g = np.random.default_rng(11)
_a = np.cumsum(np.where(np.abs(np.linspace(-180, 180, 44)) < 80, 1.25, 0.85) * _g.uniform(0.55, 1.45, 44)); _a = (_a / _a[-1]) * 360 - 180      # uneven spacing, closer behind
_G = [(a, _g.uniform(-5, 5), -0.40 if _g.random() < 0.55 else _g.uniform(0.55, 0.95), _g.uniform(0.55, 1.0), _g.uniform(2.0, 2.9), _g.uniform(4.6, 7.8), _g.uniform(0, 6.28)) for a in _a]


def folds(th, z):
    """0..1: soft gathers that run down from the waistband at uneven spacing, open as they fall, and partly die out on the way"""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float)); k = np.clip((1.16 - z) / 0.95, 0, 1); h = 0
    for a, drift, end, s, w0, w1, ph in _G:
        d = (th - a - drift * k - 1.1 * np.sin(5 * k + ph) * k + 180) % 360 - 180; h = h + s * sstep(end - 0.05, end + 0.22, z) * np.exp(-(d / (w0 + (w1 - w0) * k ** 0.8)) ** 2)
    r = np.radians(th); h = h * (1 - 0.10 * np.exp(-(((th + 180) % 360 - 180) / 55) ** 2) * sstep(0.75, 1.0, z)) + 0.16 * sstep(0.9, 0.3, z) * (1 + np.sin(6 * r + 1.0 + 1.5 * z)); return 1 - np.exp(-1.15 * h - 0.35 * h * h)


def woven(h, w, seed, p=4):
    """plain weave height 0..1, slubs along both threads"""
    Y, X = np.mgrid[0:h, 0:w]; a = np.sin((X + 0.5) * np.pi / p) ** 2; b = np.sin((Y + 0.5) * np.pi / p) ** 2; o = (X // p + Y // p) % 2
    return np.where(o > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)), noise(h, w, 0.8, seed, 45) * (o == 0) + 0.7 * noise(h, w, 45, seed + 1, 0.8) * (o > 0)


def blue(h, w, seed):
    th, sl = woven(h, w, seed); big = fbm(h, w, 120, seed + 2, 4); fade = fbm(h, w, 160, seed + 9, 3); st = noise(h, w, 90, seed + 14, 7)
    c = BLUE * (1 + 0.15 * (th - 0.55) + 0.070 * sl + 0.07 * big + 0.05 * st)[..., None]; c = lerp(c, c * 1.22 + 0.012, 0.6 * sstep(0.2, 1.8, fade))
    return lerp(c, DUST * (0.75 + 0.45 * th[..., None]), 0.34 * sstep(0.5, 2.3, fbm(h, w, 60, seed + 20, 4) + 0.3 * st)), th, sl


def skirt(d):
    w, h = SK["w"], SK["h"]; C, th, sl = blue(h, w, 900); H = th + 0.12 * sl; Y, X = np.mgrid[0:h, 0:w]; ang = X / w * 360 - 180; z = SK["blue"][0] + (Y / h - SK["split"]) * SK["tot"]
    per = np.interp(z, [0.2, 0.6, 0.9, 1.2], [1.75, 1.45, 1.25, 0.90])                         # metres round the skirt
    n1, n2, n3 = fbm(h, w, 70, 930, 4), fbm(h, w, 26, 940, 4), fbm(h, w, 9, 950, 3)
    m = np.clip(sstep(0.53, 0.235, z + 0.034 * n1 + 0.018 * n2) * (0.80 + 0.10 * n2 + 0.06 * n1 + 0.04 * n3), 0, 0.92); tone = (0.86 + 0.10 * n1 + 0.10 * n2 + 0.05 * n3 + 0.28 * (th - 0.5))[..., None]
    C = lerp(C, MUD * np.clip(tone, 0.45, 1.5), m)
    zg = np.linspace(SK["cream"][0], SK["blue"][1], 200); fo = np.array([np.interp(ang[0], np.linspace(-180, 180, 721), folds(np.linspace(-180, 180, 721), q)) for q in zg]); i = np.clip((z - zg[0]) / (zg[1] - zg[0]), 0, 198.999); j = i.astype(int); g = (i - j)
    fo = fo[j, X] * (1 - g) + fo[j + 1, X] * g; shade = (0.76 + 0.31 * sstep(0.05, 0.75, fo)) ** np.interp(z, [0.2, 0.9, 1.15], [0.8, 1.0, 1.1]); C = C * shade[..., None]            # the light the hollows of the folds lose
    s = np.abs(((ang + 360) % 360) - 180) / 360 * per; C = C * (1 - 0.55 * np.exp(-(s / 0.0016) ** 2))[..., None]; H = H - 0.9 * np.exp(-(s / 0.0016) ** 2)            # seam down the back

    def local(a0, z0, rot):
        x = (((ang - a0 + 180) % 360) - 180) / 360 * per; y = z - z0; r = np.radians(rot); return x * np.cos(r) + y * np.sin(r), -x * np.sin(r) + y * np.cos(r)
    for a0, z0, pw, ph, rot, col, sd in ((44, 0.742, 0.086, 0.112, -2, (0.205, 0.238, 0.250), 1), (-38, 0.560, 0.090, 0.098, 2, (0.205, 0.215, 0.208), 2), (-141, 0.795, 0.084, 0.110, 9, (0.200, 0.202, 0.190), 3)):
        x, y = local(a0, z0, rot); wob = 0.0012 * noise(h, w, 14, 960 + sd); q = np.maximum(np.abs(x) - pw / 2, np.abs(y) - ph / 2) + wob; k = sstep(0.0006, -0.0006, q)
        C = C * (1 - 0.45 * np.exp(-((q - 0.002) / 0.0035) ** 2) * (1 - k))[..., None]; pc = np.array(col) * (0.80 + 0.42 * th + 0.09 * n2 + 0.05 * n1)[..., None]; C = lerp(C, pc, k); H = H + 1.6 * k
        side = np.abs(x) - pw / 2 > np.abs(y) - ph / 2; along = np.where(side, y, x); jit = 0.12 * np.sin(along * 90 + sd); f = np.abs(((along / 0.0105 + jit) % 1) - 0.5)
        t = sstep(0.17, 0.10, f) * sstep(0.0068, 0.0050, np.abs(q + 0.0012 * np.sin(along * 300))); t = t * (np.minimum(np.abs(x) - pw / 2, np.abs(y) - ph / 2) < 0.002); C = lerp(C, THREAD * (0.8 + 0.3 * th)[..., None], 0.92 * t); H = H + 1.4 * t
    for a0, z0, ln, rot in ((37, 0.440, 0.050, 38), (-149, 0.405, 0.030, 14), (152, 0.330, 0.016, -20)):                     # small tears, darned with a few threads
        x, y = local(a0, z0, rot); g = 0.0030 * np.sqrt(np.clip(1 - (2 * x / ln) ** 2, 0, 1)); t = sstep(0.0008, -0.0006, np.abs(y + 0.002 * np.sin(x * 190)) - g) * (np.abs(x) < ln / 2)
        C = C * (1 - 0.88 * t)[..., None]; H = H - 1.5 * t; b = (np.abs(((x / 0.013) % 1) - 0.5) < 0.09) * (np.abs(y) < 0.007) * (np.abs(x) < ln / 2); C = lerp(C, BLUE * 0.55, 0.8 * b); H = H + 1.0 * b
    lo = Y < int(SK["split"] * h); zc = SK["cream"][0] + Y / h * SK["tot"]; f2 = fbm(h, w, 40, 970, 4)                      # the cream underskirt
    cr = CREAM * (0.98 + 0.34 * (th - 0.55) + 0.07 * sl + 0.06 * f2 + 0.05 * n1)[..., None]; cr = lerp(cr, SOIL * (0.9 + 0.35 * (th - 0.5) + 0.06 * n2)[..., None], np.clip(sstep(0.285, 0.165, zc + 0.012 * f2) * 0.62, 0, 1)); C = np.where(lo[..., None], cr, C); H = np.where(lo, th + 0.12 * sl, H)
    write(d, "c2skirt", C, normal_map(H, 0.42), 0.72 + 0.28 * th, np.clip(0.88 - 0.03 * n1, 0.7, 1), np.zeros((h, w)))


def bodice(d):
    n = BO["n"]; C, th, sl = blue(n, n, 1000); H = th + 0.12 * sl; Y, X = np.mgrid[0:n, 0:n]; low = Y < n // 2; ang = X / n * 360 - 180; v = BO["v"][0] + Y / (n / 2) * (BO["v"][1] - BO["v"][0])
    # shaping seams: from the armhole in to the bust (shoulder blade) and down to the waist
    zz = [1.14, 1.20, 1.28, 1.34, 1.40, 1.44, 1.475]
    for lft in (1, -1):
        for tt in ([33, 33, 34, 36.5, 43, 53, 66], [141, 142, 141, 138, 131, 122, 113]):
            s = np.abs(ang - lft * np.interp(v, zz, tt)) / 360 * 0.94; k = np.exp(-(s / 0.0015) ** 2) * low * sstep(1.485, 1.47, v); C = C * (1 - 0.50 * k)[..., None]; H = H - 0.9 * k; pk = np.exp(-(s / 0.010) ** 2) * low * (v < 1.48); H = H + 0.35 * pk * np.sin(v * 520 + noise(n, n, 20, 1040))
    xs = BO["x"][0] + (Y - n / 2) / (n / 2) * (BO["x"][1] - BO["x"][0]); n1 = fbm(n, n, 60, 1050, 4)                      # sleeves: dust toward the cuff and on the elbow
    k = 0.50 * sstep(0.36, 0.52, xs + 0.03 * n1) * (0.6 + 0.25 * n1) * ~low; C = lerp(C, DUST * (0.85, 0.80, 0.72) * (0.75 + 0.45 * th)[..., None], np.clip(k, 0, 0.6))
    write(d, "c2bodice", C, normal_map(H, 0.42), 0.72 + 0.28 * th, np.full((n, n), 0.88), np.zeros((n, n)))


def matte(d, name, least):
    """worn, dry leather: raise the roughness of a finished tile"""
    import bpy
    im = bpy.data.images.load(f"{d}/{name}_orm.png"); im.colorspace_settings.name = "Non-Color"; a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a[1::4] = least + (1 - least) * np.clip(a[1::4], 0, 1) ** 2 * 0.6; im.pixels.foreach_set(a); im.save(); print("matte", name)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]; os.makedirs(out, exist_ok=True); skirt(out); bodice(out); matte(out, "leather", 0.58); matte(out, "leather2", 0.62); matte(out, "hide", 0.74); print("TEX PASS")
