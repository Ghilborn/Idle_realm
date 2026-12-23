"""Male cleric texture sheets (Male Cleric.png, adapted from female cleric_tex.py):
- robe: deep indigo-purple brocade weave with woven damask motifs, gold lower border, and subtle weathering (ultra-matte)
- undercloth: dark charcoal diamond-quilted wool under-robe with mud-stained ragged lower hem (ultra-matte)
- tabard: left half = crimson gold-embroidered front stole with ornate crosses & borders;
          right half = indigo-purple brocade back panel with gold ornate cross & filigree borders
- goldband: antique worn gold embroidered trim band
- fit: reused female cleric trim layout (gold braid, rope, leather strap, bronze/brass, wooden beads, sunburst medallion, reliquary, pages)
- leather, leather2, paper: matte worn leather & parchment via texkit

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/cleric_m_tex.py -- "<FOLDER>/source/tex" "<palette.json>"
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *

out, pal_path = sys.argv[sys.argv.index("--") + 1:][:2]
pal = json.load(open(pal_path, encoding="utf-8"))
T.set_palette(pal)
os.makedirs(out, exist_ok=True)

INDIGO = np.array(pal["MAIN"])
CHAR = np.array(pal["SECOND"])
CRIMSON = np.array(pal.get("WOOL", [0.34, 0.105, 0.115]))
GCLOTH = np.array(pal["GOLD"])
LEA = np.array(pal["LEATHER"])
MUD = np.array([0.245, 0.185, 0.125])
MUD_HI = np.array([0.40, 0.320, 0.220])
DUST = np.array([0.36, 0.30, 0.25])


def threads(h, w, p, seed):
    Y, X = np.mgrid[0:h, 0:w]
    a = np.sin(X * np.pi / p) ** 2
    b = np.sin(Y * np.pi / p) ** 2
    ov = (X // p + Y // p) % 2
    th = np.where(ov > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a))
    sl = noise(h, w, 0.8, seed, 40) * (ov == 0) + noise(h, w, 40, seed + 1, 0.8) * (ov > 0)
    return th, sl


def cloth(base, h, w, p, seed, big):
    th, sl = threads(h, w, p, seed)
    d = fbm(h, w, big, seed + 2, 4)
    return base * (1 + 0.30 * (th - 0.5) + 0.040 * sl + 0.090 * d)[..., None], th + 0.12 * sl


def damask_pattern(h, w, tile_px=128):
    """Subtle woven medieval damask/fleur-de-lis jacquard relief for the indigo-purple brocade."""
    Y, X = np.mgrid[0:h, 0:w]
    u = (X % tile_px) / float(tile_px) * 2 * np.pi
    v = (Y % tile_px) / float(tile_px) * 2 * np.pi
    # Ogee lattice + inner floral scroll
    ogee = np.exp(-((np.abs(np.sin(u * 0.5) - 0.5 * np.sin(v)) - 0.08) / 0.08) ** 2)
    ogee2 = np.exp(-((np.abs(np.sin(u * 0.5 + np.pi * 0.5) + 0.5 * np.sin(v)) - 0.08) / 0.08) ** 2)
    med = np.exp(-((np.cos(u) ** 2 + np.cos(v) ** 2 - 0.35) / 0.18) ** 2)
    pat = np.clip(0.55 * np.maximum(ogee, ogee2) + 0.45 * med, 0, 1)
    return gaussian_filter(pat, 1.2)


def dust(col, h, w, s, seed, cover, amount):
    n = fbm(h, w, s, seed, 5) + 0.35 * noise(h, w, 1.2, seed + 9)
    k = sstep(cover, cover + 1.3, n) * amount
    return lerp(col, DUST * (0.92 + 0.08 * noise(h, w, 1.0, seed + 11))[..., None], k)


def robe():
    """Indigo-purple brocade tileable cloth used on robe top, over-skirt, shoulder mantle, and waist sash."""
    N = 1024
    c, hh = cloth(INDIGO, N, N, 4, 700, 110)
    pat = damask_pattern(N, N, 128)
    # Subtle darker indigo-purple jacquard & faint warm gold threads in damask
    c = lerp(c, INDIGO * 1.38 + GCLOTH * 0.10, 0.32 * pat)
    c = lerp(c, INDIGO * 0.72, 0.22 * (1 - pat) * sstep(0.1, 0.6, fbm(N, N, 40, 705, 4)))
    c = dust(c, N, N, 36, 710, 0.9, 0.20)
    hh = hh + 0.22 * pat
    write(out, "robe", np.clip(c, 0, 1), normal_map(hh, 1.15),
          np.clip(0.76 + 0.24 * hh, 0, 1), np.full((N, N), 0.94), np.zeros((N, N)))


ZR = (0.12, 1.20)


def undercloth():
    """Dark charcoal diamond-quilted under-robe sheet (full skirt height) with mud-stained lower hem."""
    w, h = 2048, 1536
    c, hh = cloth(CHAR, h, w, 5, 720, 120)
    z = (ZR[0] + (ZR[1] - ZR[0]) * (np.arange(h) + 0.5) / h)[:, None]
    X = (np.arange(w) + 0.5)[None] / w
    # Diamond quilting across the cloth (most visible on the front slit, subtle all around)
    qx = X * 34.0
    qz = z * 18.0
    d1 = np.abs(((qx + qz) % 1.0) - 0.5)
    d2 = np.abs(((qx - qz) % 1.0) - 0.5)
    seam = np.exp(-(np.minimum(d1, d2) / 0.032) ** 2)
    puff = np.clip(1.0 - 2.2 * np.minimum(d1, d2) ** 0.8, 0, 1)
    qmask = sstep(0.24, 0.34, z)  # quilting stops in the muddy frayed hem
    c = c * (1.0 - 0.35 * seam * qmask + 0.10 * (1.0 - puff) * qmask)[..., None]
    hh = hh - 0.55 * seam * qmask + 0.28 * (1.0 - puff) * qmask

    # Heavy mud & weathering along the lower hem (Male Cleric.png)
    st = noise(h, w, 160, 730, 14)
    c = c * (1 + 0.06 * st)[..., None]
    c = dust(c, h, w, 75, 731, 0.95, 0.22)
    a, b = fbm(h, w, 70, 735, 5), fbm(h, w, 24, 736, 4)
    edge = z - 0.315 - 0.055 * a - 0.022 * b - 0.025 * st
    k = sstep(0.060, -0.070, edge) * np.clip(0.88 + 0.10 * b, 0.65, 1.0)
    m = ramp(MUD * 0.52, MUD, MUD_HI, 0.55 * fbm(h, w, 44, 738, 5) + 0.12 * noise(h, w, 1.0, 739))
    c = lerp(c, m * (1 + 0.26 * (hh - 0.5))[..., None], k)
    write(out, "undercloth", np.clip(c, 0, 1), normal_map(hh + 0.14 * a * k, 1.25),
          np.clip(0.74 + 0.26 * hh, 0, 1), np.clip(0.93 + 0.05 * k, 0.91, 0.99), np.zeros((h, w)))


ZT = (0.34, 1.56)
HW = 0.14


def tabard():
    """Left half (u 0..0.5): crimson gold-embroidered front stole with repeating ornate gold crosses & filigree.
    Right half (u 0.5..1.0): indigo-purple brocade back panel with wide gold vertical filigree column & borders."""
    w, h = 1024, 2048
    s = w // 2
    sx, sy = s / (2 * HW), h / (ZT[1] - ZT[0])

    # ---- LEFT HALF: crimson stole embroidery
    st_f = Strokes()
    qf = lambda x, z: [s / 2 + x * sx, (z - ZT[0]) * sy]
    Af = lambda pts, wd: st_f.add([qf(x, z) for x, z in pts], np.asarray(wd, float) * sx)

    def ornate_cross(Afn, cx, cz, ch, cw, wd):
        # Vertical & horizontal arms with flared serif ends
        Afn([(cx, cz - ch * 0.5), (cx, cz + ch * 0.5)], wd)
        Afn([(cx - cw * 0.5, cz + ch * 0.12), (cx + cw * 0.5, cz + ch * 0.12)], wd)
        # Flared tips
        for dx in (-cw * 0.5, cw * 0.5):
            Afn([(cx + dx, cz + ch * 0.12 - wd * 2.0), (cx + dx, cz + ch * 0.12 + wd * 2.0)], wd * 0.75)
        for dy in (-ch * 0.5, ch * 0.5):
            Afn([(cx - wd * 2.1, cz + dy), (cx + wd * 2.1, cz + dy)], wd * 0.75)
        # Center diamond/circle
        a = np.radians(np.linspace(0, 360, 36))
        Afn(np.column_stack([cx + wd * 2.2 * np.cos(a), cz + ch * 0.12 + wd * 2.2 * np.sin(a)]), wd * 0.6)

    # Repeating crosses & diamond cartouches down the crimson stole
    for cz in (0.50, 0.72, 0.94, 1.24, 1.42):
        ornate_cross(Af, 0.0, cz, 0.115, 0.088, 0.0052)
        # Diamond frame around each cross
        Af([(0.0, cz - 0.085), (0.068, cz), (0.0, cz + 0.085), (-0.068, cz), (0.0, cz - 0.085)], 0.0024)
    # Inner vertical gold pinstripes
    for k in (-1, 1):
        Af([(k * 0.095, 0.38), (k * 0.095, 1.54)], 0.0028)
    Af([(-0.095, 0.40), (0.095, 0.40)], 0.0032)

    mf, gf = st_f.raster(h, s)

    # ---- RIGHT HALF: indigo-purple back vestment panel with ornate central gold pillar & cross
    st_b = Strokes()
    qb = lambda x, z: [s / 2 + x * sx, (z - ZT[0]) * sy]
    Ab = lambda pts, wd: st_b.add([qb(x, z) for x, z in pts], np.asarray(wd, float) * sx)

    # Central ornamental gold vertical band (z 0.42..1.52)
    for k in (-1, 1):
        Ab([(k * 0.044, 0.44), (k * 0.044, 1.52)], 0.0036)
        Ab([(k * 0.036, 0.44), (k * 0.036, 1.52)], 0.0018)
    for cz in (0.56, 0.74, 0.92, 1.10, 1.32):
        ornate_cross(Ab, 0.0, cz, 0.095, 0.056, 0.0040)
        Ab([(-0.036, cz - 0.075), (0.0, cz - 0.055), (0.036, cz - 0.075)], 0.0022)
    # Outer V-pointed border guide lines
    for k in (-1, 1):
        Ab([(k * 0.098, 0.56), (k * 0.098, 1.52)], 0.0024)

    mb, gb = st_b.raster(h, s)

    m = np.hstack([mf, mb])
    g = np.hstack([gf, gb])

    Y = (ZT[0] + (np.arange(h) + 0.5) / sy)[:, None] * np.ones(w)
    X = np.abs(np.tile((np.arange(s) + 0.5) / s * 2 - 1, 2))[None] * HW * np.ones((h, 1))

    # Left half crimson cloth, right half indigo-purple damask cloth
    c_cr, hh_cr = cloth(CRIMSON, h, s, 4, 760, 110)
    c_in, hh_in = cloth(INDIGO, h, s, 4, 765, 110)
    pat_b = damask_pattern(h, s, 112)
    c_in = lerp(c_in, INDIGO * 1.38 + GCLOTH * 0.10, 0.34 * pat_b)
    c = np.hstack([c_cr, c_in])
    hh = np.hstack([hh_cr, hh_in + 0.20 * pat_b])

    # Gold embroidery threads
    th = np.clip(0.82 + 0.14 * fbm(h, w, 6, 770, 3) + 0.10 * fbm(h, w, 60, 771, 3), 0.30, 1.0)
    c = lerp(c, ramp(GCLOTH * 0.48, GCLOTH * 1.10, GCLOTH * 1.65, (g - 0.55) * 1.1 + 0.05 * noise(h, w, 1.2, 772)), m * th)

    # Gold cloth edge border along both sides & bottom
    gc, gh = cloth(GCLOTH, h, w, 5, 780, 60)
    gc = lerp(gc, GCLOTH * 0.42, np.clip(0.30 * (fbm(h, w, 26, 785, 5) - 0.3), 0, 0.55))
    low = Y - 0.425
    band = np.maximum(sstep(HW - 0.032, HW - 0.030, X), sstep(0.001, -0.001, low))
    line = np.minimum(np.abs(X - (HW - 0.031)), np.where(X < HW - 0.029, np.abs(low), 9))
    seam = np.exp(-(line / 0.0014) ** 2)
    c = lerp(c, gc, band)
    c = c * (1 - 0.58 * seam)[..., None]
    hh = hh * (1 - band) + gh * band

    # Light dust & mud near hem
    c = lerp(c, DUST * (0.9 + 0.2 * hh)[..., None], 0.20 * sstep(0.8, 2.2, fbm(h, w, 46, 790, 5)))
    k = sstep(0.22, -0.02, Y - 0.38) * sstep(0.0, 1.4, fbm(h, w, 40, 792, 5) + 1.0 * sstep(0.10, 0.0, Y - 0.38)) * 0.60
    c = lerp(c, ramp(MUD * 0.6, MUD, MUD_HI, 0.5 * fbm(h, w, 25, 794, 4)), np.clip(k, 0, 0.75))

    write(out, "tabard", np.clip(c, 0, 1), normal_map(hh + 1.1 * g * m - 1.2 * seam, 1.15),
          np.clip(0.76 + 0.24 * hh, 0, 1), np.clip(0.92 - 0.16 * m * th, 0.72, 0.96), 0.14 * m * th)


def goldband():
    h, w = 256, 2048
    c, hh = cloth(GCLOTH, h, w, 5, 800, 60)
    c = lerp(c, GCLOTH * 0.38, np.clip(0.32 * (fbm(h, w, 24, 805, 5) - 0.2), 0, 0.60))
    c = lerp(c, np.minimum(GCLOTH * 1.55, 1), np.clip(0.22 * (fbm(h, w, 8, 807, 4) - 0.5), 0, 0.42))
    y = ((np.arange(h) + 0.5) / h)[:, None] * np.ones(w)
    x = np.arange(w)[None]
    # Ornate repeating diamond/scroll motif along the gold trim band
    pat = np.exp(-((np.abs(y - 0.5) - 0.22 * np.abs(np.sin(x * np.pi / 48.0))) / 0.055) ** 2)
    c = lerp(c, GCLOTH * 0.45, 0.35 * pat)
    s = (np.exp(-((y - 0.89) / 0.015) ** 2)
         + np.exp(-((y - 0.985) / 0.018) ** 2)
         + np.exp(-((y - 0.11) / 0.015) ** 2))
    c = c * (1 - 0.60 * np.clip(s, 0, 1))[..., None]
    write(out, "goldband", np.clip(c, 0, 1), normal_map(hh + 0.4 * pat - 1.2 * s, 1.3),
          np.clip(0.78 + 0.22 * hh, 0, 1), np.full((h, w), 0.78), np.full((h, w), 0.16))


def fit():
    """Trim sheet in standard layout (reused from female cleric_tex.py with matte worn leather)."""
    N = 2048
    H = np.zeros((N, N))
    R = np.full((N, N), 0.82)
    M = np.zeros((N, N))
    O = np.ones((N, N))
    C = np.zeros((N, N, 3))
    BR = np.array([0.400, 0.325, 0.200])
    HEMP = np.array([0.360, 0.285, 0.195])
    WD = np.array([0.34, 0.185, 0.105])

    def put(y, x, hh, col, rough, metal):
        a, b = hh.shape
        H[y:y + a, x:x + b] = hh
        C[y:y + a, x:x + b] = col
        R[y:y + a, x:x + b] = rough
        M[y:y + a, x:x + b] = metal
        O[y:y + a, x:x + b] = np.clip(1 + 1.6 * (hh - gaussian_filter(hh, max(4, a / 40))), 0.5, 1)

    def bronze(y, x, hh, wear):
        cav = hh - gaussian_filter(hh, max(hh.shape[0], 64) / 36)
        t = 3.0 * cav + 0.13 * wear - 0.05
        put(y, x, hh, ramp(BR * 0.24, BR, np.minimum(BR * 2.0, 1), t),
            np.clip(0.42 - 0.12 * t + 0.06 * wear, 0.28, 0.72), 0.88)

    b, f = braid(256, N, 3, 256.0)
    put(0, 0, b * (0.85 + 0.15 * f), ramp(GCLOTH * 0.3, GCLOTH, GCLOTH * 1.7, (b * (0.8 + 0.2 * f) - 0.6) * 1.8), 0.82, 0.10)
    b, f = rope(128, N, 64)
    put(256, 0, b * (0.75 + 0.25 * f), ramp(HEMP * 0.26, HEMP, HEMP * 1.75, (b * (0.72 + 0.28 * f) - 0.60) * 1.9 + 0.07 * noise(128, N, 6, 810)), 0.94, 0)
    b, f = rope(128, N, 48)
    put(384, 0, b * 0.8, ramp(LEA * 0.3, LEA * 0.95, LEA * 1.8, (b - 0.62) * 1.6), 0.74, 0)
    X = np.arange(N)[None] + 4 * np.sin(np.linspace(0, 5, 256))[:, None]
    th = (0.5 + 0.5 * np.sin(X * 2 * np.pi / 16)) ** 0.7
    put(512, 0, th * 0.8, ramp(GCLOTH * 0.32, GCLOTH, GCLOTH * 1.6, (th - 0.6) * 1.4 + 0.20 * noise(256, N, 60, 815, 5)), 0.84, 0.10)
    g = fbm(128, N, 9, 820, 4)
    y = np.abs((np.arange(128) + 0.5) / 64 - 1)[:, None] * np.ones(N)
    e = sstep(0.84, 1.0, y)
    gr = np.exp(-((y - 0.74) / 0.045) ** 2)
    put(768, 0, 0.5 + 0.03 * g - 0.4 * e - 0.25 * gr,
        ramp(LEA * 0.35, LEA, LEA * 1.85, 0.11 * g + 0.10 * fbm(128, N, 40, 822, 4) + 0.35 * np.exp(-((y - 0.92) / 0.05) ** 2) - 0.45 * gr - 0.5 * e), 0.72, 0)
    w5 = fbm(128, N, 16, 825, 5)
    bronze(896, 0, 0.5 + 0.05 * w5, 1.4 * w5)
    for i in range(3):
        a, wr = coin(512, i, 830 + i)
        bronze(1024, 512 * i, a, wr)
    # Sunburst medallion with ruby cabochon center (Male Cleric.png chest medallion)
    x, y, r, a = polar(512)
    rays = np.clip(0.5 + 0.5 * np.cos(a * 16), 0, 1) ** 2 * sstep(0.98, 0.52, r) * sstep(0.38, 0.50, r)
    hh = (0.60 * np.exp(-((r - 0.48) / 0.045) ** 2)
          + 0.42 * np.exp(-((r - 0.36) / 0.030) ** 2)
          + 0.48 * rays
          + 0.85 * np.sqrt(np.clip(1 - (r / 0.24) ** 2, 0, 1)))
    bronze(1024, 1536, gaussian_filter(hh, 1.5), fbm(512, 512, 34, 835))
    # Tint center cabochon deep crimson
    cab = sstep(0.24, 0.18, r)
    C[1024:1536, 1536:2048] = lerp(C[1024:1536, 1536:2048], np.array([0.45, 0.06, 0.07]), cab)
    M[1024:1536, 1536:2048] = M[1024:1536, 1536:2048] * (1 - cab) + 0.15 * cab
    R[1024:1536, 1536:2048] = R[1024:1536, 1536:2048] * (1 - cab) + 0.28 * cab

    # Wooden prayer bead
    gl = fbm(512, 512, 40, 840, 4)
    gx = noise(512, 512, 50, 841, 3)
    put(1536, 0, np.full((512, 512), 0.5), ramp(WD * 0.35, WD, WD * 1.65, 0.20 * gl + 0.16 * gx), 0.55, 0)
    # Reliquary / ornate cross cell
    Yy, Xx = np.mgrid[0:512, 0:512] / 256.0 - 1
    ar = np.minimum(0.86 - np.abs(Xx), np.where(Yy > 0.2, 0.86 - np.hypot(Xx, Yy - 0.02) * 0.98, 0.95 + Yy))
    hh = 0.5 * sstep(0.0, 0.05, ar) - 0.35 * sstep(0.12, 0.16, ar)
    cr = np.maximum(sstep(0.085, 0.065, np.abs(Xx)) * sstep(0.62, 0.60, np.abs(Yy + 0.05)),
                    sstep(0.07, 0.05, np.abs(Yy - 0.24)) * sstep(0.32, 0.30, np.abs(Xx)))
    bronze(1536, 512, gaussian_filter(np.maximum(hh, 0.55 * cr), 1.6), fbm(512, 512, 34, 845))
    # Pages / parchment lines
    pg = np.sin(Yy * 110 + 2.0 * np.sin(Xx * 3) + 1.2 * noise(512, 512, 3, 850, 90)) * 0.5 + 0.5
    P_col = np.array([0.54, 0.45, 0.31])
    put(1536, 1024, 0.5 * pg, ramp(P_col * 0.35, P_col, P_col * 1.35, 0.8 * (pg - 0.62) + 0.14 * fbm(512, 512, 50, 852, 4)), 0.92, 0)
    g = fbm(512, 512, 8, 855, 4)
    put(1536, 1536, 0.5 + 0.04 * g, ramp(LEA * 0.35, LEA, LEA * 1.85, 0.12 * g + 0.14 * fbm(512, 512, 60, 856, 4)), 0.72, 0)
    n = normal_map(H, 12.0)
    n[0:896] = normal_map(H[0:896], 20.0)
    write(out, "fit", np.clip(C, 0, 1), n, O, np.clip(R, 0.05, 1), M)


def legcloth():
    N = 256
    f = noise(N, N, 1.0, 77)
    c = np.clip(CHAR * 0.65 * (1 + 0.06 * f)[..., None], 0, 1)
    write(out, "legcloth", c, normal_map(0.10 * f, 1.0), np.ones((N, N)), np.full((N, N), 0.96), np.zeros((N, N)))


only = sys.argv[sys.argv.index("--") + 3:]
for fn in (robe, undercloth, tabard, goldband, fit, legcloth):
    if not only or fn.__name__ in only:
        fn()
if not only:
    T.leather(out)
    T.leather2(out)
    T.paper(out)
print("TEX PASS")
