"""Textures of the male cloth outfits (leather tier 1, mage tiers 1-4, alchemist).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/robes_m_tex.py -- <OUTFIT> [sheet ...]

Colours are sampled from the owner's pictures. The gold drawing on capes, tabards and yokes is traced from the picture itself (emb): only the lines are taken, as a mask, and drawn as thread on new cloth."""
import os, sys
import bpy
import numpy as np
from scipy.ndimage import gaussian_filter, zoom
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as T
from texkit import *

_L = T._leather; T._leather = lambda d, name, base, seed, cloud=0.20: _L(d, name, base, seed, 0.09)      # the pictures show even hide, not clouds
_W = T.write


RENAME = {}


def _write(d, name, col, nrm, ao, rough, metal):
    name = RENAME.get(name, name)
    if OUT in ("common", "common_2") and name == "trim":            # hemp instead of gold thread, and a smooth worn strap instead of a rough one
        col, nrm, ao, rough, metal = (np.array(np.broadcast_to(x, np.shape(col)[:2] + np.shape(x)[2:]), float) for x in (col, nrm, ao, rough, metal)); metal[:768] = 0; rough[:768] = .92; s = slice(768, 896); f = np.array([0, 0, 1.0]) if nrm.min() < -.01 else np.array([.5, .5, 1.0]); nrm[s] = f + (nrm[s] - f) * .30; c = col[s]; m = c.mean(1, keepdims=True); col[s] = m + (gaussian_filter(c, (2, 5, 0), mode="nearest") - m) * .70 + (c - m) * .12; ao[s] = 1 - (1 - ao[s]) * .4
    _W(d, name, col, nrm, ao, np.clip(rough + 0.14, 0.62 if OUT == "alchemist" else 0, 1) if name.startswith("leather") else np.clip(rough + 0.25, 0, 1) if name == "trim2" else rough, metal * 0.15 if name == "trim2" else metal)


T.write = write = _write
ART = "A:/IdleRealm/3d assets/56 outfits/working/male"
A = lambda *c: np.array(c, float)


def dull(c, chroma=0.58, value=0.80):
    """the light of the shots (and the game) lifts and saturates: sheets are kept that much duller than the colour read from the picture"""
    c = np.asarray(c, float); g = c @ A(.3, .55, .15); return (g + chroma * (c - g)) * value


def cloth(d, name, base, seed, weave=0.10, tone=0.10, stains=(), hem=None, size=(1024, 1024), pitch=8, crease=0.5, wear=0.0):
    """plain woven cloth: thread, soft tone, creases. stains: [(colour, share 0..1, size px)]; hem: (colour, height 0..1 of the sheet) = dirt that climbs from the lower edge"""
    base = base if OUT == "leather_tier_1" else dull(base, 0.60, 0.82); stains = [(np.asarray(c) * 0.75, k, q) for c, k, q in stains]; hem = (np.asarray(hem[0]) * 0.75, hem[1]) if hem else None; h, w = size; Y, X = np.mgrid[0:h, 0:w]; wv = np.sin(2 * np.pi * X / pitch) * np.sin(2 * np.pi * Y / pitch) * 0.6 + 0.4 * np.sin(2 * np.pi * (X + Y) / pitch); th = noise(h, w, 0.8, seed, 9) + noise(h, w, 9, seed + 1, 0.8); big = fbm(h, w, 150, seed + 2, 3); mid = fbm(h, w, 34, seed + 3, 3)
    cr = np.exp(-(np.abs(noise(h, w, 46, seed + 4, 22)) / 0.05)) * sstep(0.0, 1.4, noise(h, w, 90, seed + 5)); t = weave * wv + 0.05 * th + tone * 0.35 * big + tone * 0.35 * mid - 0.16 * crease * cr; col = ramp(base * 0.42, base, np.minimum(base * 1.75 + 0.02, 1), t)
    for i, (c, k, s) in enumerate(stains):
        m = k * sstep(0.7, 2.0, fbm(h, w, s, seed + 20 + i, 4)); col = lerp(col, np.asarray(c) * (1 + 0.25 * wv[..., None] * 0.5 + 0.1 * th[..., None]), m)
    if hem:
        m = sstep(hem[1], hem[1] * 0.18, Y / h + 0.045 * fbm(h, w, 40, seed + 40, 4)); col = lerp(col, np.asarray(hem[0]) * (1 + 0.10 * wv + 0.10 * th + 0.12 * mid)[..., None], 0.80 * m)
    if wear:
        col = lerp(col, np.minimum(base * 1.9 + 0.05, 1), 0.35 * wear * sstep(1.0, 2.4, th * 0.6 + mid))
    write(d, name, np.clip(col, 0, 1), normal_map(0.30 * wv + 0.12 * th - 0.9 * crease * cr + 0.25 * mid, 1.3), np.clip(1 - 0.35 * cr, 0.5, 1), np.clip(0.90 + 0.03 * wv, 0.7, 1), np.zeros((h, w)))


def quilt(d, name, base, seed, cells=7, stains=()):
    base = dull(base); N = 1024; Y, X = np.mgrid[0:N, 0:N] / N; a, b = ((X + Y) * cells) % 1, ((X - Y) * cells) % 1; s = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)); puff = sstep(0.0, 0.30, s); line = np.exp(-(s / 0.022) ** 2); yy, xx = np.mgrid[0:N, 0:N]; wv = np.sin(2 * np.pi * (xx + yy) / 8); big = fbm(N, N, 90, seed, 3); th = noise(N, N, 0.8, seed + 1, 8)
    col = ramp(base * 0.42, base, base * 1.8, 0.07 * wv + 0.05 * th + 0.08 * big + 0.20 * (puff - 0.7) - 0.45 * line)
    for i, (c, k, q) in enumerate(stains):
        col = lerp(col, np.asarray(c), k * sstep(0.8, 2.0, fbm(N, N, q, seed + 9 + i, 4)))
    write(d, name, np.clip(col, 0, 1), normal_map(7.0 * puff + 0.2 * wv, 1.3), np.clip(0.55 + 0.45 * puff, 0, 1), np.full((N, N), 0.9), np.zeros((N, N)))


def patch2(d, name, a, b, seed):
    """two colours in torn patches (the alchemist's cuffs)"""
    N = 512; f = fbm(N, N, 26, seed, 4); Y, X = np.mgrid[0:N, 0:N]; wv = np.sin(2 * np.pi * (X + Y) / 8); col = lerp(np.broadcast_to(np.asarray(a), (N, N, 3)), np.asarray(b), sstep(-0.15, 0.15, f)); e = np.exp(-(np.abs(f) / 0.10) ** 2); col = col * (1 + 0.10 * wv + 0.10 * fbm(N, N, 60, seed + 1, 3) - 0.35 * e)[..., None]; write(d, name, np.clip(col, 0, 1), normal_map(0.3 * wv + 1.2 * sstep(-0.15, 0.15, f), 1.3), np.ones((N, N)), np.full((N, N), 0.85), np.zeros((N, N)))


def gems(d):
    """16 cells: liquids and stones, light at the top of a cell (v 1), deep below"""
    C = {0: (.13, .22, .04), 1: (.24, .02, .035), 2: (.52, .19, .03), 3: (.24, .09, .40), 4: (.05, .27, .44), 5: (.50, .35, .05), 6: (.78, .80, .84), 7: (.50, .33, .19), 8: (.78, .67, .47), 9: (.30, .34, .17), 10: (.80, .71, .55), 11: (.62, .68, .68), 12: (.55, .42, .22), 13: (.50, .51, .53), 14: (.33, .19, .12), 15: (.10, .08, .07)}
    n = 256; img, R, M, H = np.zeros((4 * n, 4 * n, 3)), np.full((4 * n, 4 * n), 0.6), np.zeros((4 * n, 4 * n)), np.zeros((4 * n, 4 * n)); Y, X = np.mgrid[0:n, 0:n] / n
    for i, c in C.items():
        c = A(*c); q = (slice((i // 4) * n, (i // 4 + 1) * n), slice((i % 4) * n, (i % 4 + 1) * n)); f = fbm(n, n, 18, 700 + i, 3)
        if i < 6:                                                  # liquid up to 0.55, glass over it
            liq = c * (0.55 + 0.9 * sstep(0.0, 0.5, Y))[..., None]; gl = A(.33, .36, .345) * (0.75 + 0.25 * Y)[..., None] + 0.12 * c; col = lerp(liq, gl, sstep(0.52, 0.56, Y)); col = col + 0.14 * (np.exp(-((X - 0.3) / 0.035) ** 2) + 0.5 * np.exp(-((X - 0.72) / 0.03) ** 2))[..., None] * A(.9, 1, .95) * sstep(0.03, 0.1, Y)[..., None]; r = 0.12 + 0 * Y; m = 0 * Y
        elif i in (6, 11):
            fa = (np.floor(X * 6) % 2) * 0.16 + 0.10 * f; col = c * (0.62 + 0.45 * Y + fa)[..., None]; r = 0.10 + 0 * Y; m = 0 * Y
        else:
            g = noise(n, n, 1.0, 720 + i, 8) if i in (7, 8, 14) else fbm(n, n, 6, 730 + i, 3); col = c * (1 + 0.10 * f + 0.09 * g)[..., None]; r = np.full((n, n), 0.42 if i in (12, 13) else 0.75); m = np.full((n, n), 0.75 if i in (12, 13) else 0.0)
        img[q], R[q], M[q], H[q] = np.clip(col, 0, 1), r, m, 0.2 * f
    write(d, "gems", img, normal_map(H, 0.6), np.ones(R.shape), R, M)


_IM = {}


def picture(f):
    if f not in _IM:
        i = bpy.data.images.load(f); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); _IM[f] = a.reshape(h, w, 4)[..., :3].astype(float)
    return _IM[f]


def emb(d, name, f, cx, floor, ppm, win, ground, thread, clear=(), up=2, gain=1.0, tint=0.45, seed=900, sig=7, metal=0.5):
    """the drawing of a part of the picture as gold thread on new cloth. win: (x0, x1, z0, z1) metres; clear: windows with nothing taken from them (hands, belts, folds); tint: how much of the picture's slow change of colour is kept"""
    ground = dull(ground); I = picture(f); H = I.shape[0]; x0, x1, z0, z1 = win; r0, r1 = int(H - floor + z0 * ppm), int(H - floor + z1 * ppm); c0, c1 = int(cx + x0 * ppm), int(cx + x1 * ppm); P = I[max(r0, 0):r1, c0:c1]; g = 0.5 * (P[..., 0] + P[..., 1]) - 0.80 * P[..., 2]; hp = g - gaussian_filter(g, sig); sd = np.sqrt(gaussian_filter(hp ** 2, 45)) + 0.012
    m = sstep(0.75, 2.0, gain * hp / sd); lum = P.mean(2); fig = gaussian_filter((lum > 0.05).astype(float), 25) + 0.02; low = np.stack([gaussian_filter(P[..., k] * (lum > 0.05), 25) / fig for k in range(3)], -1); hh, ww = m.shape
    for a, b, c, e in clear:
        ya, yb, xa, xb = int((c - z0) * ppm), int((e - z0) * ppm), int((a - x0) * ppm), int((b - x0) * ppm); m[max(ya, 0):max(yb, 0), max(xa, 0):max(xb, 0)] = 0
    m = np.clip(zoom(m, up, order=1), 0, 1); low = zoom(low, (up, up, 1), order=1); h, w = m.shape; Y, X = np.mgrid[0:h, 0:w]; wv = np.sin(2 * np.pi * X / 6) * np.sin(2 * np.pi * Y / 6); th = noise(h, w, 0.8, seed, 8) + noise(h, w, 8, seed + 1, 0.8); big = fbm(h, w, 120, seed + 2, 3)
    q = low / np.maximum(np.median(low.reshape(-1, 3), 0), 0.02); q = np.clip(q, 0.45, 1.8) ** tint; base = ramp(ground * 0.42, ground, np.minimum(ground * 1.75 + 0.02, 1), 0.08 * wv + 0.055 * th + 0.05 * big) * q; tcol = ramp(thread * 0.4, thread, np.minimum(thread * 1.6, 1), 0.15 * th - 0.1 + 0.3 * (m - 0.5)); col = lerp(base, tcol, m); sh = gaussian_filter(m, 4)
    write(d, name, np.clip(col * (1 - 0.30 * np.clip(sh - m, 0, 1))[..., None], 0, 1), normal_map(0.12 * wv + 0.08 * th + 1.5 * gaussian_filter(m, 1.0), 1.4), np.ones((h, w)), np.clip(0.88 - 0.42 * m, 0.35, 1), metal * m); print(name, w, "x", h, "thread %.0f %%" % (100 * m.mean()))


OUT = sys.argv[sys.argv.index("--") + 1]; ONLY = sys.argv[sys.argv.index("--") + 2:]; D = f"{ART}/{OUT}/source/tex"; os.makedirs(D, exist_ok=True)
want = lambda *n: not ONLY or any(x in ONLY for x in n)


def base_sheets(pal, border=None, names=("trim_sheet", "leather", "leather2")):
    T.set_palette({k: list(map(float, v)) for k, v in pal.items()})
    for n in names:
        if want(n):
            getattr(T, n)(D)
    if border and want("border"):
        T.set_palette({k: list(map(float, v)) for k, v in border.items()}); T.border(D); T.set_palette({k: list(map(float, v)) for k, v in pal.items()})
    if want("gems"):
        gems(D)
    if want("paper"):
        cloth(D, "paper", A(.80, .68, .47), 77, weave=0.02, tone=0.16, stains=((A(.45, .33, .20), .5, 40),), size=(512, 512))


MUD = A(.27, .22, .15)
if OUT == "leather_tier_1":
    base_sheets(dict(LEATHER=(.255, .155, .115), LEATHER_HI=(.40, .27, .21), LEATHER_LO=(.09, .05, .035), GOLD=(.36, .35, .335), GOLD_HI=(.60, .585, .56), GOLD_LO=(.10, .095, .09), MAIN=(.20, .125, .09), SECOND=(.20, .125, .09)), dict(MAIN=(.25, .15, .11), SECOND=(.22, .13, .10), GOLD=(.36, .235, .175), GOLD_HI=(.48, .33, .25), GOLD_LO=(.10, .06, .04)))
    if want("robe"): cloth(D, "robe", A(.195, .180, .152), 10, stains=((A(.25, .20, .15), .40, 60),), wear=0.10)
    if want("skirt"): cloth(D, "skirt", A(.190, .177, .150), 11, stains=((A(.26, .20, .15), .35, 70),), hem=(A(.29, .215, .155), .55), size=(1536, 1024), wear=0.12)
    if want("mantle"): cloth(D, "mantle", A(.225, .180, .145), 12, stains=((A(.16, .13, .10), .5, 60),), wear=0.12)
    if want("trouser"): cloth(D, "trouser", A(.215, .178, .142), 13, stains=((A(.29, .22, .16), .4, 50),), crease=0.9)
if OUT == "mage_tier_1":
    base_sheets(dict(LEATHER=(.255, .160, .112), LEATHER_LO=(.12, .065, .04), LEATHER_HI=(.42, .29, .21), GOLD=(.31, .235, .155), GOLD_HI=(.47, .37, .26), GOLD_LO=(.12, .085, .05), MAIN=(.27, .19, .125), SECOND=(.21, .20, .17)), dict(MAIN=(.155, .195, .235), SECOND=(.185, .20, .195), GOLD=(.36, .37, .31), GOLD_HI=(.48, .49, .42), GOLD_LO=(.14, .145, .13)))
    if want("robe"): cloth(D, "robe", A(.20, .285, .370), 20, stains=((A(.33, .31, .25), .30, 60),), wear=0.15, crease=0.6)
    if want("skirt"): cloth(D, "skirt", A(.20, .285, .370), 21, stains=((A(.33, .30, .22), .38, 70),), hem=(A(.29, .27, .21), .52), size=(1536, 1024), wear=0.15)
    if want("under"): cloth(D, "under", A(.56, .47, .36), 22, stains=((A(.40, .31, .22), .35, 60),), crease=0.7)
    if want("lining"): cloth(D, "lining", A(.285, .29, .265), 23)
    if want("sash"): cloth(D, "sash", A(.31, .235, .18), 24, tone=0.06)
    if want("trouser"): cloth(D, "trouser", A(.27, .245, .175), 25, stains=((MUD, .35, 60),))
    if want("wrap"): cloth(D, "wrap", A(.47, .385, .28), 26, stains=((A(.33, .25, .17), .4, 40),), pitch=6)
if OUT == "mage_tier_2":
    base_sheets(dict(LEATHER=(.25, .155, .11), LEATHER_LO=(.12, .065, .04), LEATHER_HI=(.40, .27, .20), GOLD=(.40, .32, .19), MAIN=(.22, .145, .10), SECOND=(.22, .155, .12), METAL2=(.25, .155, .11)), dict(MAIN=(.205, .14, .112), SECOND=(.205, .14, .112), GOLD=(.38, .27, .21), GOLD_HI=(.50, .37, .295), GOLD_LO=(.15, .10, .08)), ("trim_sheet", "trim2", "leather", "leather2"))
    if want("robe"): cloth(D, "robe", A(.155, .182, .250), 30, stains=((A(.27, .25, .22), .30, 70),), wear=0.16, crease=0.8)
    if want("skirt"): cloth(D, "skirt", A(.155, .182, .250), 31, stains=((A(.30, .25, .19), .28, 60),), hem=(A(.31, .25, .17), .50), size=(1536, 1024), wear=0.15)
    if want("cape"): cloth(D, "cape", A(.185, .205, .255), 32, stains=((A(.32, .26, .18), .35, 60),), wear=0.14)
    if want("under"): cloth(D, "under", A(.275, .26, .23), 33, stains=((A(.20, .17, .14), .4, 50),))
    if want("trouser"): cloth(D, "trouser", A(.225, .20, .145), 34, stains=((A(.33, .24, .15), .4, 60),))
    if want("knit"): cloth(D, "knit", A(.27, .165, .11), 35, weave=0.28, pitch=16, tone=0.16)
if OUT in ("mage_tier_3", "mage_tier_4"):
    g = dict(GOLD=(.56, .44, .27), GOLD_HI=(.86, .73, .48), GOLD_LO=(.16, .115, .06)); f = f"{ART}/{OUT}/reference_1.jpeg"; gold = A(.62, .49, .29)
    base_sheets(dict(LEATHER=(.22, .145, .11), LEATHER_LO=(.08, .05, .035), LEATHER_HI=(.36, .25, .19), MAIN=(.17, .10, .155), SECOND=(.17, .125, .125), **g), dict(MAIN=(.185, .105, .155), SECOND=(.135, .13, .20), **g), ("trim_sheet", "leather", "leather2", "brocade"))
    if OUT == "mage_tier_4" and want("border_p"):                  # the same strips on purple cloth: stoles, ribbons, chest
        RENAME["border"] = "border_p"; T.set_palette({k: list(map(float, v)) for k, v in dict(MAIN=(.20, .085, .175), SECOND=(.20, .085, .175), **g).items()}); T.border(D); RENAME.clear()
    if OUT == "mage_tier_3":
        if want("robe"): cloth(D, "robe", A(.20, .20, .355), 40, tone=0.10, crease=0.9)
        if want("skirt"): cloth(D, "skirt", A(.205, .195, .345), 41, stains=((A(.29, .15, .27), .45, 90),), hem=(A(.29, .165, .24), .50), size=(1536, 1024), crease=0.8)
        if want("robe2"): cloth(D, "robe2", A(.265, .175, .335), 42, crease=0.9)
        if want("gloves"): T.set_palette(dict(LEATHER=[.17, .10, .17])); T._leather(D, "gloves", np.array([.17, .10, .17]), 480)
        if want("mantle"): cloth(D, "mantle", A(.315, .125, .265), 43, tone=0.13, weave=0.04)
        if want("under"): cloth(D, "under", A(.255, .20, .33), 44, stains=((A(.33, .26, .18), .4, 60),), hem=(A(.40, .32, .22), .30), size=(1536, 1024))
        if want("cape"): emb(D, "cape", f, 2016, 1477, 751, (-.40, .40, .22, 1.46), A(.30, .125, .265), gold, clear=((-.17, -.10, 1.03, 1.42), (.10, .20, 1.03, 1.42)), tint=0.55)
        if want("yoke_f"): emb(D, "yoke_f", f, 671.5, 1477, 751, (-.32, .32, 1.22, 1.60), A(.285, .15, .235), gold, tint=0.35)
        if want("yoke_b"): emb(D, "yoke_b", f, 2016, 1477, 751, (-.32, .32, 1.22, 1.60), A(.285, .15, .235), gold, tint=0.35)
        if want("tabard"): emb(D, "tabard", f, 671.5, 1477, 751, (-.10, .10, .28, 1.10), A(.32, .125, .235), gold, clear=((-.10, .10, .74, 1.10), (.03, .10, .62, .75)), tint=0.45)
    else:
        if want("robe"): cloth(D, "robe", A(.19, .18, .32), 50, crease=0.9)
        if want("skirt"): cloth(D, "skirt", A(.185, .175, .31), 51, stains=((A(.27, .15, .27), .40, 90),), hem=(A(.27, .19, .21), .34), size=(1536, 1024), crease=0.8)
        if want("mantle"): cloth(D, "mantle", A(.27, .135, .28), 53, weave=0.05)
        if want("brocade2"): cloth(D, "brocade2", A(.27, .20, .215), 57, tone=0.14, weave=0.04)      # ground of the embossed yoke
        if want("sash"): cloth(D, "sash", A(.25, .15, .27), 54, weave=0.05)
        if want("under"): cloth(D, "under", A(.22, .185, .32), 55, stains=((A(.27, .20, .15), .4, 60),), hem=(A(.30, .225, .19), .20), size=(1536, 1024))
        if want("cape"): emb(D, "cape", f, 1983.5, 1476, 750, (-.45, .45, .14, 1.42), A(.205, .175, .30), gold, clear=((-.20, -.13, .83, 1.30), (.13, .20, .83, 1.30)), tint=0.50)
        if want("yoke_f"): emb(D, "yoke_f", f, 704, 1476, 750, (-.32, .32, 1.24, 1.62), A(.27, .20, .20), gold, tint=0.35)
        if want("yoke_b"): emb(D, "yoke_b", f, 1983.5, 1476, 750, (-.32, .32, 1.24, 1.62), A(.27, .20, .20), gold, tint=0.35)
        if want("bib"): emb(D, "bib", f, 704, 1476, 750, (-.13, .13, 1.18, 1.46), A(.215, .185, .31), gold, tint=0.35)
        if want("tabard"): emb(D, "tabard", f, 704, 1476, 750, (-.11, .11, .21, 1.10), A(.20, .165, .29), gold, clear=((-.11, .11, .72, 1.10),), tint=0.45)
        if want("stole_r"): emb(D, "stole_r", f, 704, 1476, 750, (-.24, -.13, .52, 1.34), A(.31, .15, .28), gold, tint=0.35)
        if want("stole_l"): emb(D, "stole_l", f, 704, 1476, 750, (.12, .23, .52, 1.34), A(.31, .15, .28), gold, tint=0.35)
if OUT == "alchemist":
    f = f"{ART}/alchemist/reference.jpeg"
    base_sheets(dict(LEATHER=(.235, .125, .080), LEATHER_LO=(.09, .045, .027), LEATHER_HI=(.33, .195, .135), GOLD=(.50, .38, .19), GOLD_HI=(.78, .63, .36), GOLD_LO=(.15, .10, .045), MAIN=(.17, .11, .08), SECOND=(.17, .115, .085)))
    ST = ((A(.34, .22, .12), .40, 45), (A(.30, .29, .15), .22, 38))
    if want("ochre"): cloth(D, "ochre", A(1.0, .72, .32), 68, tone=0.25, size=(256, 256))
    if want("copper"): _W(D, "copper", *(lambda n: (np.broadcast_to(A(.62, .30, .17), (n, n, 3)) * (1 + .12 * fbm(n, n, 20, 69, 3))[..., None], normal_map(0.2 * fbm(n, n, 8, 70, 3), 1.0), np.ones((n, n)), np.full((n, n), .32), np.full((n, n), .85)))(256))
    if want("robe"): cloth(D, "robe", A(.19, .205, .255), 60, stains=ST, wear=0.10, crease=0.9)
    if want("skirt"): cloth(D, "skirt", A(.185, .20, .245), 61, stains=ST + ((A(.36, .12, .10), .22, 50),), hem=(A(.31, .245, .165), .46), size=(1536, 1024), wear=0.10, crease=0.9)
    if want("mantle"): cloth(D, "mantle", A(.20, .21, .235), 62, stains=((A(.34, .22, .12), .35, 50),), wear=0.12)
    if want("quilt"): quilt(D, "quilt", A(.20, .215, .275), 63, stains=((A(.36, .22, .13), .40, 40),))
    if want("under"): cloth(D, "under", A(.45, .365, .265), 64, stains=((A(.34, .22, .14), .4, 50),))
    if want("lining"): cloth(D, "lining", A(.66, .27, .09), 65, stains=((A(.30, .10, .05), .4, 50),))
    if want("trouser"): cloth(D, "trouser", A(.31, .26, .175), 66, stains=((A(.36, .24, .15), .45, 50),))
    if want("cuffs"): patch2(D, "cuffs", A(.27, .065, .04), A(.37, .25, .06), 67)
    if want("signs_f"): emb(D, "signs_f", f, 707.5, 1474, 731.6, (-.32, .32, 1.30, 1.60), A(.20, .21, .235), A(.60, .42, .20), clear=((-.20, .16, 1.30, 1.60),), tint=0.3, gain=0.75)
    if want("signs_b"): emb(D, "signs_b", f, 2018.5, 1472, 731.6, (-.32, .32, 1.30, 1.60), A(.20, .21, .235), A(.60, .42, .20), clear=((-.18, .18, 1.42, 1.60), (.06, .20, 1.30, 1.60)), tint=0.3, gain=0.75)
# ================================================================ blacksmith, chainmail, desert, fancy, noble
def tiled(d, name, base, seed, paint, weave=0.10, tone=0.10, N=1024, rough=0.88):
    """seamless cloth with a pattern: paint(X, Y 0..1) -> [(mask, colour)]"""
    base = dull(base, 0.72, 0.85); Y, X = np.mgrid[0:N, 0:N] / N; yy, xx = np.mgrid[0:N, 0:N]; wv = np.sin(2 * np.pi * xx / 8) * np.sin(2 * np.pi * yy / 8); th = noise(N, N, 0.8, seed, 8) + noise(N, N, 8, seed + 1, 0.8); big = fbm(N, N, 110, seed + 2, 3); col = np.broadcast_to(base, (N, N, 3)).copy(); h = 0 * X
    for m, c in paint(X, Y):
        m = np.clip(m + 0.10 * th * (m > 0.1) * (m < 0.9), 0, 1); col = lerp(col, dull(c, 0.72, 0.85), m); h = np.maximum(h, m)
    col = col * (1 + weave * wv + 0.07 * th + tone * big)[..., None]; write(d, name, np.clip(col, 0, 1), normal_map(0.28 * wv + 0.12 * th + 0.8 * h, 1.3), np.ones((N, N)), np.full((N, N), rough), np.zeros((N, N)))


def satin(d, name, base, seed):
    """shiny crumpled silk"""
    N = 1024; base = np.asarray(base, float); f = fbm(N, N, 46, seed, 4); g = np.abs(noise(N, N, 38, seed + 1, 90)); t = 0.40 * f + 0.45 * np.exp(-(g / 0.22) ** 2) - 0.20; write(d, name, ramp(base * 0.40, base, np.minimum(base * 1.9 + 0.03, 1), np.clip(t, -1, 1)), normal_map(2.6 * f, 1.4), np.ones((N, N)), np.full((N, N), 0.42), np.zeros((N, N)))


def damask(d, name, base, thread, seed, n=2):
    """woven leaves and vines, 0.5 m a side"""
    N = 1536; st = Strokes(); c = N / n; base = np.asarray(base, float); thread = np.asarray(thread, float)
    for i in range(-1, n + 1):
        for j in range(-1, 2 * n + 1):
            x, y = (i + 0.5 + 0.5 * (j % 2)) * c, (j + 0.5) * c / 2
            st.add(np.array([[x, y - .22 * c], [x, y], [x, y + .20 * c]]), 9)
            for k in range(5):
                for q in (1, -1):
                    leaf(st, x, y + (-.16 + .075 * k) * c, np.pi / 2 - q * (1.05 - .13 * k), (.17 - .018 * k) * c, 26)
            leaf(st, x, y + .17 * c, np.pi / 2, .13 * c, 30)
            for q in (1, -1):
                st.add(spiral(x + q * .30 * c, y + .02 * c, .075 * c, 0 if q > 0 else np.pi, 1.3, q), 8); leaf(st, x + q * .27 * c, y - .10 * c, np.pi / 2 + q * .8, .12 * c, 20)
    jr = np.random.default_rng(seed); st.p = [p + jr.normal(0, .02, p.shape) for p in st.p]; m = np.clip(st.raster(N, N)[0], 0, 1); yy, xx = np.mgrid[0:N, 0:N]; wv = np.sin(2 * np.pi * (xx + yy) / 8); th = noise(N, N, 0.8, seed, 8); big = fbm(N, N, 120, seed + 1, 3); wear = np.clip(0.72 + 0.25 * fbm(N, N, 40, seed + 2, 3), 0.25, 1)
    col = lerp(np.broadcast_to(base, (N, N, 3)), thread, m * wear) * (1 + 0.08 * wv + 0.06 * th + 0.10 * big)[..., None]; write(d, name, np.clip(col, 0, 1), normal_map(0.22 * wv + 0.9 * m, 1.3), np.ones((N, N)), np.clip(0.88 - 0.25 * m, 0.4, 1), 0.25 * m)


IRON = dict(GOLD=(.34, .33, .315), GOLD_HI=(.58, .565, .54), GOLD_LO=(.10, .095, .09)); BRASS = dict(GOLD=(.56, .44, .27), GOLD_HI=(.86, .73, .48), GOLD_LO=(.16, .115, .06))
one = lambda name, **k: (T.set_palette({a: list(map(float, b)) for a, b in k.items()}), getattr(T, name)(D)) if want(name) else None
if OUT == "blacksmith":
    base_sheets(dict(LEATHER=(.255, .155, .105), LEATHER_LO=(.09, .05, .035), LEATHER_HI=(.40, .27, .20), MAIN=(.2, .13, .1), SECOND=(.2, .13, .1), **IRON)); one("steel", STEEL=(.30, .285, .275))
    if want("apron"):
        T.set_palette(dict(LEATHER=[.27, .165, .11])); _L(D, "apron", np.array([.23, .148, .105]), 660, 0.11)
    SM = ((A(.17, .13, .10), .45, 60), (A(.36, .24, .15), .25, 45))
    if want("robe"): cloth(D, "robe", A(.365, .285, .205), 70, stains=SM, wear=0.12, crease=0.8)
    if want("skirt"): cloth(D, "skirt", A(.355, .275, .195), 71, stains=SM, hem=(A(.27, .19, .13), .50), size=(1536, 1024), wear=0.12, crease=0.8)
    if want("trouser"): cloth(D, "trouser", A(.24, .178, .125), 72, stains=SM, crease=0.9)
if OUT == "chainmail":
    base_sheets(dict(LEATHER=(.225, .15, .11), LEATHER_LO=(.08, .05, .035), LEATHER_HI=(.36, .26, .20), MAIN=(.2, .13, .1), SECOND=(.2, .13, .1), **IRON)); one("mail", MAIL=(.245, .235, .21)); one("steel", STEEL=(.40, .39, .375))
    if want("robe"): cloth(D, "robe", A(.10, .13, .27), 80, stains=((A(.24, .20, .16), .30, 60),), wear=0.12)
    if want("skirt"): cloth(D, "skirt", A(.10, .13, .27), 81, stains=((A(.27, .22, .17), .40, 50),), hem=(A(.27, .22, .17), .62), size=(1536, 1024), wear=0.12)
    if want("trouser"): cloth(D, "trouser", A(.22, .17, .13), 82)
if OUT == "desert":
    base_sheets(dict(LEATHER=(.26, .145, .105), LEATHER_LO=(.09, .05, .035), LEATHER_HI=(.40, .25, .19), MAIN=(.30, .10, .06), SECOND=(.20, .12, .09), **BRASS), dict(MAIN=(.42, .15, .07), SECOND=(.075, .070, .062), GOLD=(.66, .43, .19), GOLD_HI=(.82, .60, .32), GOLD_LO=(.24, .13, .05))); one("steel", STEEL=(.44, .425, .41))
    if want("robe"): cloth(D, "robe", A(.84, .42, .05), 90, stains=((A(.52, .27, .09), .35, 70),), wear=0.10)
    if want("skirt"): cloth(D, "skirt", A(.84, .41, .05), 91, stains=((A(.50, .25, .08), .35, 70),), hem=(A(.66, .30, .09), .55), size=(1536, 1024), wear=0.10)
    if want("robe2"): cloth(D, "robe2", A(.115, .105, .095), 92, wear=0.05)
    if want("trouser"): cloth(D, "trouser", A(.53, .185, .095), 93, stains=((A(.36, .13, .08), .35, 60),), crease=0.9)
    if want("trimo"):                                             # the trim sheet once more in orange, for tassels
        keep = {k: getattr(T, k) for k in ("GOLD", "GOLD_HI", "GOLD_LO")}; T.set_palette(dict(GOLD=[.66, .22, .07], GOLD_HI=[.86, .40, .15], GOLD_LO=[.26, .07, .03]))
        for k in ("col", "nrm", "orm"):
            os.replace(f"{D}/trim_{k}.png", f"{D}/keep_{k}.png")
        T.trim_sheet(D)
        for k in ("col", "nrm", "orm"):
            os.replace(f"{D}/trim_{k}.png", f"{D}/trimo_{k}.png"); os.replace(f"{D}/keep_{k}.png", f"{D}/trim_{k}.png")
        T.set_palette({k: list(map(float, v)) for k, v in keep.items()})
    if want("iron"):                                              # the circlet's dark iron: the steel sheet, darker
        T.set_palette(dict(STEEL=[.15, .15, .155])); T.steel(D)
        for k in ("col", "nrm", "orm"):
            os.replace(f"{D}/steel_{k}.png", f"{D}/iron_{k}.png")
        T.set_palette(dict(STEEL=[.44, .425, .41])); T.steel(D)
    if want("wrap"): cloth(D, "wrap", A(.60, .39, .19), 94, stains=((A(.40, .25, .13), .4, 40),), pitch=6)
    if want("scarf"): tiled(D, "scarf", A(.84, .42, .13), 95, lambda X, Y: [(sstep(.30, .22, np.maximum(np.abs((X * 22 + .5 * np.floor(Y * 22)) % 1 - .5), np.abs((Y * 14) % 1 - .5))) * .9, A(.60, .22, .08))])
    if want("sash"): tiled(D, "sash", A(.46, .15, .09), 96, lambda X, Y, w_=lambda Y: (Y * 2) % 1: [(0 * X, A(0, 0, 0))] + (lambda X, Y: [(sstep(.055, .045, np.abs(Y - .14)), A(.18, .34, .36)), (sstep(.030, .022, np.abs(Y - .26)), A(.72, .40, .13)), (sstep(.075, .065, np.abs(Y - .42)), A(.66, .27, .09)), (sstep(.30, .20, np.abs((X * 12) % 1 - .5) + 4.5 * np.abs(Y - .42)), A(.30, .09, .07)), (sstep(.030, .022, np.abs(Y - .56)), A(.18, .34, .36)), (sstep(.050, .040, np.abs(Y - .72)), A(.24, .10, .09)), (sstep(.018, .010, np.abs(Y - .82)), A(.74, .46, .18)), (sstep(.26, .16, np.abs((X * 16) % 1 - .5) + 9 * np.abs(Y - .72)), A(.70, .36, .12))])(X, w_(Y)))
if OUT == "fancy":
    f = f"{ART}/{OUT}/reference_1.png"; gold = A(.60, .43, .20)
    base_sheets(dict(LEATHER=(.30, .185, .13), LEATHER_LO=(.10, .055, .04), LEATHER_HI=(.45, .31, .23), MAIN=(.55, .34, .13), SECOND=(.10, .23, .28), **BRASS), dict(MAIN=(.075, .19, .235), SECOND=(.30, .23, .12), GOLD=(.58, .42, .21), GOLD_HI=(.80, .64, .38), GOLD_LO=(.20, .13, .06))); one("fur", FUR=(.10, .20, .20))
    if want("brass"):                                             # the pomander's brass: the steel sheet in gold
        T.set_palette(dict(STEEL=[.50, .37, .17])); T.steel(D)
        for k in ("col", "nrm", "orm"):
            os.replace(f"{D}/steel_{k}.png", f"{D}/brass_{k}.png")
    if want("robe"): cloth(D, "robe", A(.105, .275, .345), 100, weave=0.04, tone=0.16, stains=((A(.22, .38, .42), .30, 60),))
    if want("ochre"): satin(D, "ochre", A(.60, .35, .10), 101)
    if want("redsilk"): satin(D, "redsilk", A(.42, .07, .06), 102)
    if want("lace"): cloth(D, "lace", A(.80, .74, .62), 103, weave=0.14, crease=0.3)
    if want("hose"): quilt(D, "hose", A(.15, .15, .155), 104, cells=8)
    if want("hose2"): cloth(D, "hose2", A(.15, .148, .145), 105, weave=0.05, stains=((A(.22, .19, .15), .35, 60),))
    def vines(st, w, h):                                           # scrolls rising on both halves, as on his doublet
        for q in (1, -1):
            c = w / 2; plant(st, c + q * .185 * w, .02 * h, .47 * h, q, 4.6, .10); plant(st, c + q * .205 * w, .50 * h, .44 * h, -q, 4.6, .06)
            for k in range(8):
                a = k * np.pi / 4; leaf(st, c + q * .36 * w, .80 * h, a + .1, 30, 11)
            for y in (.22, .62):
                leaf(st, c + q * .40 * w, y * h, np.pi / 2 - q * .5, 60, 11); st.add(spiral(c + q * .39 * w, y * h - 26, 24, 0.0 if q < 0 else np.pi, 1.3, q), 4.2)
        jr = np.random.default_rng(3); st.p = [p + jr.normal(0, .02, p.shape) for p in st.p]
    for n in ("emb_f", "emb_b"):
        if want(n): embroidery(D, n, 760, 960, vines, dull(A(.105, .275, .345)), gold, "velvet")
    if want("damask"): damask(D, "damask", A(.60, .33, .10), A(.78, .52, .22), 106, n=3)
if OUT == "noble":
    f = f"{ART}/{OUT}/reference_1.jpeg"; gold = A(.60, .43, .22)
    base_sheets(dict(LEATHER=(.225, .145, .105), LEATHER_LO=(.08, .05, .035), LEATHER_HI=(.36, .25, .19), MAIN=(.12, .12, .125), SECOND=(.34, .07, .07), **BRASS), dict(MAIN=(.33, .065, .06), SECOND=(.24, .14, .09), GOLD=(.54, .36, .19), GOLD_HI=(.76, .56, .33), GOLD_LO=(.18, .10, .05))); one("steel", STEEL=(.42, .41, .40)); one("mail", MAIL=(.34, .325, .30)); one("fur", FUR=(.25, .205, .165))
    if want("brass"):
        T.set_palette(dict(STEEL=[.50, .37, .17])); T.steel(D)
        for k in ("col", "nrm", "orm"):
            os.replace(f"{D}/steel_{k}.png", f"{D}/brass_{k}.png")
        T.set_palette(dict(STEEL=[.34, .33, .32])); T.steel(D)
    if want("robe"): cloth(D, "robe", A(.44, .085, .085), 110, weave=0.05, tone=0.13)
    if want("damask"): damask(D, "damask", A(.36, .070, .070), A(.52, .28, .14), 111)
    if want("cape"): cloth(D, "cape", A(.42, .050, .065), 112, weave=0.04, tone=0.16, hem=(A(.27, .19, .13), .36), size=(1536, 1024))
    if want("quilt"): quilt(D, "quilt", A(.205, .185, .17), 113, cells=5)
    if want("trouser"): cloth(D, "trouser", A(.24, .20, .13), 114)
    if want("lace"): cloth(D, "lace", A(.78, .72, .60), 115, weave=0.14, crease=0.3)
    if want("tree"): emb(D, "tree", f, 1989, 1408, 697, (-.19, .19, 1.16, 1.52), A(.36, .070, .070), gold, tint=0.3)
if OUT == "tailor":
    base_sheets(dict(LEATHER=(.25, .145, .10), LEATHER_LO=(.085, .045, .03), LEATHER_HI=(.40, .27, .20), MAIN=(.33, .215, .115), SECOND=(.34, .07, .07), GOLD=(.50, .36, .17), GOLD_HI=(.74, .58, .33), GOLD_LO=(.17, .10, .045)), dict(MAIN=(.10, .10, .19), SECOND=(.50, .225, .05), GOLD=(.52, .37, .20), GOLD_HI=(.74, .57, .34), GOLD_LO=(.17, .10, .05)))
    if want("brass"):
        T.set_palette(dict(STEEL=[.52, .39, .17])); T.steel(D)
        for k in ("col", "nrm", "orm"):
            os.replace(f"{D}/steel_{k}.png", f"{D}/brass_{k}.png")
    if want("steel"): one("steel", STEEL=(.50, .49, .47))
    if want("robe"): cloth(D, "robe", A(.36, .055, .115), 130, weave=0.04, tone=0.17)
    if want("navy"): cloth(D, "navy", A(.125, .125, .25), 131, weave=0.05, tone=0.12)
    if want("skirt"): cloth(D, "skirt", A(.07, .19, .29), 132, weave=0.04, tone=0.18)
    if want("trouser"): cloth(D, "trouser", A(.145, .135, .235), 133)
    if want("lace"): cloth(D, "lace", A(.80, .74, .62), 134, weave=0.14, crease=0.5)
    if want("cushion"): cloth(D, "cushion", A(.62, .05, .05), 135, weave=0.05, tone=0.12)
    if want("scrap"): damask(D, "scrap", A(.52, .37, .12), A(.70, .54, .24), 136)
    if want("ochre"):                                             # waistcoat: woven diamonds inside diamonds
        tiled(D, "ochre", A(.66, .30, .06), 137, lambda X, Y: [(sstep(.055, .025, np.abs(((np.abs((X * 5) % 1 - .5) + np.abs((Y * 4) % 1 - .5)) * 3) % 1 - .5)) * .60, A(.36, .13, .025)), (sstep(.06, .03, np.abs(np.abs((X * 5) % 1 - .5) + np.abs((Y * 4) % 1 - .5) - .10)) * .6, A(.80, .46, .14))])
    if want("tape"):                                              # measuring tape: lines at both edges, figures in the middle; v runs along it, 0.25 m a sheet
        tiled(D, "tape", A(.82, .62, .27), 138, lambda X, Y: [(sstep(.10, .06, np.abs((Y * 50) % 1 - .5)) * ((X < .17) | (X > .83)), A(.16, .11, .06)), (sstep(.09, .05, np.abs((Y * 10) % 1 - .5)) * ((X < .30) | (X > .70)), A(.16, .11, .06)), (((np.abs((Y * 10) % 1 - .5) > .16) & (np.abs((Y * 10) % 1 - .5) < .34) & (np.abs(np.abs(X - .5) - .075) < .030)) * 1.0, A(.16, .11, .06)), (((np.abs(np.abs((Y * 10) % 1 - .5) - .25) < .02) & (np.abs(X - .5) < .10)) * 1.0, A(.16, .11, .06))], weave=.05)

# ================================================================ common 1 and 2 (version 2)
def homespun(d, name, base, seed, size=(2048, 2048), pitch=10, fold=0.20, slub=0.10, stains=(), hem=None, crease=0.8, twill=False):
    """coarse hand-woven cloth with uneven threads, long soft hanging folds, sharp creases and dirt, so that it does not look flat from afar"""
    h, w = size; base = dull(base, 0.80, 0.80); Y, X = np.mgrid[0:h, 0:w]; a, b = np.sin(X * np.pi / pitch * 1.0) ** 2, np.sin(Y * np.pi / pitch) ** 2; ov = ((X // pitch + Y // pitch * (1 if not twill else 1)) % (4 if twill else 2) < (2 if twill else 1)).astype(float); wv = np.where(ov > 0, a * (.55 + .45 * b), b * (.55 + .45 * a)) - .5
    th = noise(h, w, 0.8, seed, 60) * (ov == 0) + noise(h, w, 60, seed + 1, 0.8) * (ov > 0); f1 = noise(h, w, h * .13, seed + 2, w * .017); f2 = noise(h, w, h * .035, seed + 3, w * .030); big = fbm(h, w, h * .12, seed + 4, 3); cr = np.exp(-(np.abs(noise(h, w, h * .045, seed + 5, w * .022)) / .05)) * sstep(.1, 1.5, noise(h, w, h * .08, seed + 6))
    t = .16 * wv + slub * .55 * th + fold * (.60 * f1 + .30 * f2 + .30 * big) - .22 * crease * cr; col = ramp(base * .36, base, np.minimum(base * 1.75 + .02, 1), t)
    for i, (c, k, s) in enumerate(stains):
        m = k * sstep(.5, 1.9, fbm(h, w, s * h / 1024, seed + 20 + i, 4)); col = lerp(col, np.asarray(c, float) * .80 * (1 + .30 * wv + .10 * th)[..., None], m)
    if hem:
        m = sstep(hem[1], hem[1] * .20, Y / h + .06 * fbm(h, w, 40 * h / 1024, seed + 40, 4)); col = lerp(col, np.asarray(hem[0], float) * .80 * (1 + .30 * wv + .10 * th + .10 * big)[..., None], .85 * m)
    write(d, name, np.clip(col, 0, 1), normal_map(.9 * wv + .25 * th + 1.6 * f1 + 1.1 * f2 - 1.6 * crease * cr, 1.2), np.clip(1 + .10 * f1 - .45 * cr, .45, 1), np.clip(.92 + .03 * wv, .7, 1), np.zeros((h, w)))


def worn_hide(d, name, base, seed, N=2048, rub=0.55):
    """old leather: pebbled grain, dark creases, pale scars and rubbed, lighter places"""
    peb = np.minimum(np.abs(noise(N, N, 4.0, seed)), 1.6); big = fbm(N, N, 230, seed + 1, 4); mid = fbm(N, N, 60, seed + 2, 4); cr = np.exp(-(np.abs(noise(N, N, 70, seed + 3, 36)) / .05)) * sstep(.2, 1.7, big); sc = np.exp(-(np.abs(noise(N, N, 130, seed + 4, 20)) / .012)) * sstep(1.0, 2.0, noise(N, N, 90, seed + 5)); st = noise(N, N, 5, seed + 6, 160)
    base = dull(base, .88, .86); t = .07 * big + .10 * mid + .05 * (peb - .8) + .04 * st - .26 * cr + .30 * sc; col = ramp(base * .34, base, np.minimum(base * 2.1 + .02, 1), t); m = rub * sstep(.6, 2.0, .9 * mid + .2 * big + .35 * peb); col = lerp(col, np.minimum(base * np.array([1.50, 1.55, 1.50]), 1), m); write(d, name, np.clip(col, 0, 1), normal_map(.40 * peb - 1.4 * cr - .5 * sc + .9 * mid, 1.1), np.clip(1 - .4 * cr, .5, 1), np.clip(.66 - .08 * m + .05 * mid, .45, .85), np.zeros((N, N)))


def more(names, palette):
    T.set_palette({k: list(map(float, v)) for k, v in palette.items()})
    for n in names:
        if want(n): getattr(T, n)(D)


HEMP = dict(GOLD=(.47, .37, .235), GOLD_HI=(.68, .56, .38), GOLD_LO=(.17, .12, .07))
if OUT == "common":
    base_sheets(dict(LEATHER=(.30, .165, .095), LEATHER_LO=(.09, .045, .028), LEATHER_HI=(.47, .29, .18), MAIN=(.3, .25, .17), SECOND=(.3, .25, .17), **HEMP)); more(("wood", "bone"), {})
    if want("leather"): worn_hide(D, "leather", A(.31, .185, .115), 300, 1024, .45)
    if want("leather2"): worn_hide(D, "leather2", A(.23, .14, .09), 301, 1024, .30)
    G = ((A(.47, .385, .27), .32, 90), (A(.74, .68, .56), .35, 60))
    if want("linen"): homespun(D, "linen", A(.66, .575, .45), 310, crease=1.0, stains=G)
    if want("skirt"): homespun(D, "skirt", A(.66, .57, .445), 311, (1536, 1536), stains=G, hem=(A(.46, .365, .245), .50))
    if want("wool"): homespun(D, "wool", A(.80, .73, .61), 312, (1024, 1024), 6, .14, stains=((A(.48, .40, .29), .35, 60),))
    if want("cloth_main"): homespun(D, "cloth_main", A(.43, .355, .265), 313, (1536, 1536), 9, .09, stains=((A(.35, .28, .20), .22, 90),), crease=0.0)
if OUT == "common_2":
    base_sheets(dict(LEATHER=(.29, .160, .10), LEATHER_LO=(.085, .045, .03), LEATHER_HI=(.45, .28, .18), MAIN=(.3, .25, .17), SECOND=(.3, .25, .17), **HEMP)); more(("wood", "bone"), {})
    if want("vest"): worn_hide(D, "vest", A(.29, .175, .115), 320)
    if want("leather"): worn_hide(D, "leather", A(.30, .185, .12), 321, 1024, .45)
    if want("leather2"): worn_hide(D, "leather2", A(.225, .135, .09), 322, 1024, .50)
    MUD2 = A(.29, .235, .14); G = ((MUD2, .50, 70), (A(.33, .35, .21), .35, 50))
    if want("robe"): homespun(D, "robe", A(.250, .270, .165), 330, (1536, 1536), stains=G)
    if want("skirt"): homespun(D, "skirt", A(.255, .275, .165), 331, (1536, 1536), stains=G, hem=(A(.25, .175, .10), .66))
    if want("mantle"): homespun(D, "mantle", A(.235, .255, .155), 332, (1536, 1536), stains=((MUD2, .60, 90), (A(.36, .30, .19), .35, 34)))
    if want("under"): homespun(D, "under", A(.30, .235, .155), 333, (1024, 1024), 6)
    if want("trouser"): homespun(D, "trouser", A(.265, .180, .115), 334, (1536, 1536), 7, .22, stains=((A(.38, .26, .15), .50, 55), (A(.15, .10, .065), .45, 70)), crease=1.0)
    if want("canvas"): homespun(D, "canvas", A(.56, .485, .355), 335, (1024, 1024), 6, .16, stains=((A(.36, .28, .175), .50, 60),))
    if want("patch"): homespun(D, "patch", A(.33, .285, .185), 336, (512, 512), 8, .10)
    if want("wrapw"): homespun(D, "wrapw", A(.300, .250, .185), 337, (1024, 1024), 10, .14, .22, stains=((A(.20, .155, .105), .45, 60),))
    if want("dark"): cloth(D, "dark", A(.05, .035, .025), 338, size=(256, 256))
print("TEX PASS")
