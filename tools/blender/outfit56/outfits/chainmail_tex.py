"""Own sheets of the chainmail outfit: plain oiled strap leather, worn boot leather, blue wool, the muddy ragged blue skirt, smooth fittings.
  blender -b --factory-startup --python-exit-code 1 --python outfits/chainmail_tex.py -- "<tex dir>" "--palette=<json>"   """
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as K
from texkit import *

A = sys.argv[sys.argv.index("--") + 1:]; d = next(a for a in A if not a.startswith("--")); K.set_palette(json.load(open(next(a.split("=", 1)[1] for a in A if a.startswith("--palette=")), encoding="utf-8")))
BLUE = np.array([0.090, 0.122, 0.215]); MUD = np.array([0.185, 0.150, 0.118]); BOOT = np.array([0.172, 0.122, 0.088])


def hide_(name, base, seed, cloud, wear):
    """0.5 m a side: fine grain, a few soft creases, rubbed lighter in places; one hue, dull"""
    N = 2048; peb = np.abs(noise(N, N, 3.0, seed)); big, mid = fbm(N, N, 130, seed + 1, 4), fbm(N, N, 22, seed + 2, 4); cr = np.exp(-np.abs(noise(N, N, 30, seed + 3, 14)) / 0.05) * sstep(0.4, 1.8, big); rub = sstep(0.5, 2.2, 0.8 * big + 0.7 * mid)
    t = cloud * big + 0.10 * mid + 0.06 * (peb - 0.8) - 0.25 * cr + wear * rub
    write(d, name, ramp(base * 0.40, base, np.minimum(base * 1.8, 1), t), normal_map(0.40 * np.minimum(peb, 1.6) - 0.8 * cr + 0.3 * mid, 1.3), np.clip(1 - 0.4 * cr, 0.4, 1), np.clip(0.62 - 0.06 * mid + 0.12 * cr - 0.06 * rub, 0.42, 0.9), np.zeros((N, N)))


def weave_(col, seed, name):
    N = col.shape[0]; yy, xx = np.mgrid[0:N, 0:col.shape[1]]; p = 5; a = np.sin(xx * np.pi / p) ** 2; b = np.sin(yy * np.pi / p) ** 2; th = np.where((xx // p + yy // p) % 2 > 0, a, b); fz = fbm(N, col.shape[1], 9, seed, 3); big = fbm(N, col.shape[1], 120, seed + 1, 4)
    write(d, name, np.clip(col * (1 + 0.22 * (th - 0.5) + 0.06 * fz + 0.10 * big)[..., None], 0, 1), normal_map(0.5 * th + 0.5 * fz, 0.9), 0.75 + 0.25 * th, np.clip(0.88 - 0.03 * big, 0.7, 1), np.zeros(th.shape))


def mail_():
    """iron mail, 0.16 m a side, 6 rings x 8 rows (owner 2026-12-23: smaller rings blur into dark cloth in the game): rings that overlap so far that no holes stay open; the raised side of each ring
    catches the light, rows leaning left and right in turn, so the glints run in zigzags"""
    N = 2048; nx, ny = 6, 8; px, py = N / nx, N / ny; Y, X = np.mgrid[0:N, 0:N] + 0.5; H = np.full((N, N), -1.0); Q = np.zeros((N, N)); j0 = np.floor(Y / py); R, wr = 0.52 * px, 0.125 * px; r = np.random.default_rng(910).uniform(-1, 1, (ny, nx))
    for dj in (-2, -1, 0, 1, 2, 3):
        j = j0 + dj; ln = np.where(j % 2 == 0, 1.0, -1.0); off = np.where(j % 2 == 0, 0.0, 0.5); i0 = np.round(X / px - off)
        for di in (-1, 0, 1):
            i = i0 + di; x = (X - (i + off) * px) / 0.90; y = Y - (j + 0.5) * py; e = np.hypot(x, y) - R; z = np.sqrt(np.clip(1 - (e / wr) ** 2, 0, 1)); up = 0.86 * ln * x / R + 0.42 * y / R; h = np.where(np.abs(e) < wr, 0.50 * z + 0.46 * up + 0.5, -1.0); t = h > H; H = np.where(t, h, H); Q = np.where(t, (z - 0.45) * 0.55 + 0.80 * up + 0.16 * r[(j % ny).astype(int), (i % nx).astype(int)], Q)
    on = H > -0.5; base = np.where(on, H, -0.1); g = fbm(N, N, 90, 911, 3); lit = np.clip(Q, -1, 1.2); M = np.minimum(K.MAIL * 1.75, 1); DK = np.array([0.050, 0.044, 0.037]); col = np.where(on[..., None], lerp(DK, M, sstep(-0.55, 0.75, lit)), DK * 0.45); col = lerp(col, np.minimum(M * 1.9, 1), 0.85 * on * sstep(0.70, 1.15, lit)); col = lerp(col, col * np.array([1.05, 0.88, 0.74]), np.clip(0.16 + 0.14 * g, 0, 0.5))
    write(d, "mail", col, normal_map(gaussian_filter(base, 3.0, mode="wrap"), 26.0), np.clip(0.30 + 0.70 * sstep(-0.1, 1.2, base), 0.2, 1), np.clip(np.where(on, 0.44 - 0.10 * sstep(0.5, 1.1, lit), 0.9), 0.2, 1), np.where(on, 0.70, 0.1))


def mud():
    """the skirt's own sheet: u once round, v 0 hem .. 1 top (z 0.66 .. 1.18). Mud soft, heaviest at the hem, fading upward"""
    h, w = 1024, 2048; v = (np.arange(h) / h)[:, None]; big, mid, fine = fbm(h, w, 70, 71, 4), fbm(h, w, 24, 72, 4), fbm(h, w, 6, 73, 3)
    k = sstep(-0.9, 1.5, 1.75 - 7.0 * v + 0.62 * big + 0.36 * mid) * (0.80 + 0.06 * fine); dark = sstep(0.5, 2.0, fbm(h, w, 90, 74, 3)) * 0.2
    col = lerp(np.ones((h, w, 1)) * BLUE * (1 - dark)[..., None], MUD * (1 + 0.10 * mid)[..., None], np.clip(k, 0, 0.85)); weave_(col, 75, "mudskirt")


def smooth_plain(name):
    """the "plain" row of a trim sheet as smooth worn metal, without its grain (helper of plate_tier_2)"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{d}/{name}_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); n = b - a; r = gaussian_filter(noise(1, w, 150, 871), (0, 10), mode="wrap") * np.ones((n, 1))
        if k == "col":
            m = np.median(q[a:b].reshape(-1, 3), 0); q[a:b] = m * (1 + 0.05 * r)[..., None]
        else:
            q[a:b] = [0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), np.clip(0.36 + 0.02 * r, 0.2, 0.6), np.full_like(r, 0.95)])
        save(np.clip(q, 0, 1), f"{d}/{name}_{k}.png")


mail_(); hide_("leather", K.LEATHER, 610, 0.05, 0.07); hide_("bootleather", BOOT, 640, 0.12, 0.26); weave_(np.ones((1024, 1024, 1)) * BLUE, 660, "blue"); mud(); smooth_plain("trim"); print("TEX PASS own")
