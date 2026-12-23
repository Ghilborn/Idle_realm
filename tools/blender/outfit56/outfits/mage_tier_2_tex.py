"""Own sheets of mage_tier_2: navy linen with angular copper embroidery (invented lines, no script), frayed edges, soft dirt.
  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/mage_tier_2_tex.py -- "<tex dir>" [sheet ...]
Run texkit.py with the palette first (trim, leather, leather2, wool, wool2, wood, paper)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from texkit import *
import texkit as TK

A = sys.argv[sys.argv.index("--") + 1:]; d = A[0]; only = A[1:]
NAVY = np.array([0.203, 0.208, 0.236]); TUNIC = np.array([0.235, 0.225, 0.220]); COPPER = np.array([0.51, 0.325, 0.225]); FRAY = np.array([0.36, 0.305, 0.26]); DIRT = np.array([0.335, 0.27, 0.205]); LEA = np.array([0.33, 0.225, 0.168]); BOOT = np.array([0.225, 0.195, 0.165]); TAN = np.array([0.50, 0.405, 0.30]); BRASS = np.array([0.41, 0.34, 0.205])


# ---------------------------------------------------------------- cloth
def linen_h(h, w, p, seed):
    """heavy linen: over and under threads p px wide, with thick and thin places"""
    yy, xx = np.mgrid[0:h, 0:w]; a = np.sin(xx * np.pi / p) ** 2; b = np.sin(yy * np.pi / p) ** 2; over = ((xx // p + yy // p) % 2)
    th = np.where(over > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)); sl = noise(h, w, 0.9, seed, 45) * (over == 0) + noise(h, w, 45, seed + 1, 0.9) * (over > 0); return th, sl


def cloth(name, h, w, draw=None, ground=NAVY, fray=None, dirt=None, p=6, seed=700, wear=1.0, thread=COPPER):
    """fray: distance (px) to the nearest free edge; dirt 0..1; both h x w"""
    th, sl = linen_h(h, w, p, seed); big = fbm(h, w, 130, seed + 2, 4); rub = sstep(1.0, 2.6, fbm(h, w, 60, seed + 3, 5)) * 0.30 * wear
    t = 0.42 * (th - 0.55) + 0.10 * sl + 0.07 * big; col = ramp(ground * 0.42, ground, np.minimum(ground * 1.65 + 0.02, 1), t)
    col = lerp(col, (DIRT * 0.95) * (0.75 + 0.5 * th)[..., None], rub * (0.4 + 0.6 * th)); m = np.zeros((h, w)); g = np.zeros((h, w)); H = 0.45 * th + 0.10 * sl
    if draw:
        s = Strokes(); draw(s); m, g = s.raster(h, w); m = m * np.clip(0.93 - 0.35 * sstep(0.9, 2.2, fbm(h, w, 14, seed + 8, 3)), 0, 1)
        sh = gaussian_filter(m, 5); col = col * (1 - 0.35 * np.clip(sh - m, 0, 1))[..., None]; col = lerp(col, ramp(thread * 0.35, thread, np.minimum(thread * 1.5, 1), (g - 0.55) * 1.5 + 0.10 * big), m); H = H * (1 - m) + 1.7 * g * m
    if dirt is not None:
        q = np.clip(dirt * (0.80 + 0.16 * fbm(h, w, 50, seed + 5, 4)), 0, 0.82); col = lerp(col, DIRT * (0.72 + 0.45 * th + 0.05 * sl)[..., None], q * (1 - 0.45 * m))
    if fray is not None:
        e = fray + 2.5 * noise(h, w, 2.2, seed + 6); k = sstep(15, 7, e); f = noise(h, w, 0.8, seed + 7, 3) + noise(h, w, 3, seed + 9, 0.8); col = lerp(col, ramp(FRAY * 0.45, FRAY, FRAY * 1.4, 0.22 * f), k * 0.9); H = H * (1 - k) + k * (0.5 + 0.35 * f)
    write(d, name, np.clip(col, 0, 1), normal_map(H, 1.5), np.clip(0.80 + 0.2 * th, 0, 1), np.clip(0.90 - 0.18 * m, 0.4, 1), 0.10 * m)


def angular(st, o, e, n, L, w, th, r):
    """a run of invented angular embroidery: from o along unit vector e for L px, w wide toward n: two lines and between them a zigzag whose triangles hold smaller corners, bars or ticks"""
    o, e, n = (np.asarray(x, float) for x in (o, e, n)); P = lambda s, t: o + e * s + n * t; ln = lambda *q: st.add(np.array([P(*x) for x in q]), th)
    ln((0, 0), (L, 0)); ln((0, w), (L, w)); a, b = w * 0.17, w * 0.83; h = b - a; k = max(1, int(round(L / (w * 0.92)))); s = L / k
    for i in range(k):
        x = i * s; ln((x + s * 0.03, a), (x + s * 0.5, b), (x + s * 0.97, a)); m = r.integers(0, 4)
        if m == 0:
            ln((x + s * 0.32, a), (x + s * 0.5, a + h * 0.42), (x + s * 0.68, a))
        elif m == 1:
            ln((x + s * 0.36, a + h * 0.08), (x + s * 0.60, a + h * 0.08)); ln((x + s * 0.5, a + h * 0.08), (x + s * 0.5, a + h * 0.52))
        elif m == 2:
            ln((x + s * 0.30, a + h * 0.10), (x + s * 0.52, a + h * 0.56)); ln((x + s * 0.50, a + h * 0.05), (x + s * 0.63, a + h * 0.34))
        else:
            ln((x + s * 0.34, a + h * 0.12), (x + s * 0.66, a + h * 0.12), (x + s * 0.5, a + h * 0.48), (x + s * 0.34, a + h * 0.12))
        if i < k - 1:                                              # the triangle hanging between two peaks
            c = x + s
            if r.random() < 0.5:
                ln((c - s * 0.24, b), (c, b - h * 0.50), (c + s * 0.24, b))
            else:
                ln((c - s * 0.20, b - h * 0.06), (c + s * 0.10, b - h * 0.42)); ln((c + s * 0.02, b), (c + s * 0.18, b - h * 0.24))


def corner(st, x, y, s, k, th):
    """sign in a hem corner at (x, y), s px large, opening toward k (+1 right, -1 left)"""
    q = lambda *p: st.add(np.array([[x + k * a * s, y + b * s] for a, b in p]), th)
    q((0, 1.05), (0, 0), (1.05, 0)); q((0, 1.05), (0.20, 0.72), (0.20, 0.20), (0.78, 0.20), (1.05, 0)); q((0.10, 0.90), (0.92, 0.10)); q((0.33, 0.33), (0.33, 0.62)); q((0.33, 0.33), (0.62, 0.33)); q((0.42, 0.92), (0.72, 0.46), (0.30, 0.60)); q((0.42, 0.92), (0.50, 0.42), (0.86, 0.62), (0.42, 0.92))


def coat():
    """half the coat's skirt: u = 0 its front edge, u = 1 the middle of the back (0.86 m), v = 0 the hem (1.02 m)"""
    h = w = 2048; kx, ky = w / 0.86, h / 1.02; r = np.random.default_rng(31); Y, X = np.mgrid[0:h, 0:w]

    def draw(st):
        b, i = 0.056, 0.011; tx, ty = i * kx, i * ky; bx, by = (b - i) * kx, (b - i) * ky
        angular(st, (tx, ty), (0, 1), (1, 0), h - ty, bx, 4.6, r); angular(st, (tx + bx * 1.02, ty), (1, 0), (0, 1), w - 2 * tx - 2.04 * bx, by, 4.6, r)
        top = 0.42 * ky; angular(st, (w - tx, ty), (0, 1), (-1, 0), top - ty, bx, 4.6, r)      # beside the split, then the pointed arch over it
        st.add([[w - tx, top], [w + 3, top + 0.060 * ky]], 4.6); st.add([[w - tx - bx, top], [w - tx - bx, top + 0.035 * ky], [w + 3, top + 0.165 * ky]], 4.6); st.add([[w - tx - bx * 0.55, top + 0.02 * ky], [w - tx - bx * 0.30, top + 0.070 * ky], [w, top + 0.125 * ky]], 4.0)
        for a in (0.25, 0.6):
            st.add([[w - tx - bx * (0.75 - a * 0.5), top + 0.035 * ky + a * 0.07 * ky], [w - tx - bx * (0.35 - a * 0.4), top + 0.012 * ky + a * 0.075 * ky]], 3.6)
        corner(st, 0.076 * kx, 0.074 * ky, 0.105 * kx, 1, 4.6); corner(st, w - 0.076 * kx, 0.074 * ky, 0.105 * kx, -1, 4.6)
    y = Y / ky; e = np.minimum(np.minimum(X, Y * 1.0), np.where(y < 0.43, w - X, 999)); dirt = 0.85 * sstep(0.36, 0.0, y + 0.035 * fbm(h, w, 90, 41, 3)) ** 1.3
    cloth("coat", h, w, draw, fray=e.astype(float), dirt=dirt, seed=710)


def _arc(x, y, r, a0=0.0, a1=360.0):
    q = np.radians(np.linspace(a0, a1, max(8, int(abs(a1 - a0) / 6)))); return np.column_stack([x + r * np.cos(q), y + r * np.sin(q)])


SIGNS = 12


def sign(s, x, y, a, th, k):
    """one of twelve invented signs, a high, strokes th half wide: rings, crescents, stems, bars and dots, no letters of any real script"""
    L = lambda *p: s.add(np.array(p, float) * a + [x, y], th); O = lambda cx, cy, r, a0=0.0, a1=360.0: s.add(_arc(x + cx * a, y + cy * a, r * a, a0, a1), th); dot = lambda cx, cy: s.add(_arc(x + cx * a, y + cy * a, 0.035 * a), th); k = k % SIGNS
    if k == 0:                                                      # ring on a stem with a hooked foot
        O(0, 0.29, 0.20); L((0, 0.09), (0, -0.30)); O(0.13, -0.33, 0.13, 180, 330); L((-0.24, -0.20), (-0.10, -0.04)); dot(0, 0.29)
    elif k == 1:                                                    # crescent holding a dot
        O(0, 0.12, 0.34, 40, 320); dot(0.06, 0.12); L((-0.10, -0.23), (-0.10, -0.50), (0.20, -0.50))
    elif k == 2:                                                    # peak with a dot under it, on two bars
        L((-0.30, -0.12), (0, 0.48), (0.30, -0.12), (-0.30, -0.12)); dot(0, 0.06); L((-0.20, -0.31), (0.20, -0.31)); L((-0.10, -0.48), (0.10, -0.48))
    elif k == 3:                                                    # two arcs back to back on one line
        O(-0.36, 0, 0.26, -75, 75); O(0.36, 0, 0.26, 105, 255); L((0, 0.50), (0, 0.16)); L((0, -0.16), (0, -0.50)); dot(0, 0)
    elif k == 4:                                                    # lozenge between dots
        L((0, 0.32), (0.26, 0), (0, -0.32), (-0.26, 0), (0, 0.32)); dot(0, 0.48); dot(0, -0.48); L((-0.11, 0), (0.11, 0))
    elif k == 5:                                                    # two open peaks over a ring
        L((-0.28, 0.14), (0, 0.48), (0.28, 0.14)); L((-0.20, -0.08), (0, 0.16), (0.20, -0.08)); O(0, -0.30, 0.18); dot(0, -0.30)
    elif k == 6:                                                    # curl
        q = np.linspace(0, 1, 60); g = np.radians(90 + 620 * q); r = 0.34 * (1 - 0.82 * q); s.add(np.column_stack([x + a * r * np.cos(g), y + a * (0.10 + r * np.sin(g))]), th); L((-0.24, -0.42), (0.24, -0.42))
    elif k == 7:                                                    # cup with a dot over a foot
        O(0, 0.30, 0.30, 180, 360); dot(0, 0.30); L((0, 0.0), (0, -0.46)); L((-0.22, -0.46), (0.22, -0.46)); L((-0.14, -0.22), (0.14, -0.22))
    elif k == 8:                                                    # halved ring with its two dots
        O(0, 0, 0.32); L((0, 0.50), (0, -0.50)); dot(-0.15, 0); dot(0.15, 0)
    elif k == 9:                                                    # wave under a small ring
        q = np.linspace(-0.32, 0.32, 40); O(0, 0.30, 0.15); s.add(np.column_stack([x + a * q, y + a * (-0.06 + 0.09 * np.sin(q * 2 * np.pi / 0.32))]), th); s.add(np.column_stack([x + a * q, y + a * (-0.34 + 0.09 * np.sin(q * 2 * np.pi / 0.32))]), th)
    elif k == 10:                                                   # hourglass with a bar
        L((-0.26, 0.46), (0.26, 0.46), (-0.26, -0.46), (0.26, -0.46), (-0.26, 0.46)); dot(-0.26, 0); dot(0.26, 0)
    else:                                                           # three rays rising from a half ring
        O(0, -0.30, 0.26, 0, 180); L((0, 0.06), (0, 0.50)); L((-0.18, 0.02), (-0.32, 0.34)); L((0.18, 0.02), (0.32, 0.34)); L((-0.34, -0.46), (0.34, -0.46))


class Turned:
    """strokes turned by g degrees round (x, y) before they are added"""

    def __init__(self, st, x, y, g):
        self.st, self.c = st, np.array([x, y], float); q = np.radians(g); self.M = np.array([[np.cos(q), np.sin(q)], [-np.sin(q), np.cos(q)]])

    def add(self, p, th):
        self.st.add((np.asarray(p, float) - self.c) @ self.M + self.c, th)


def circle(st, x, y, R, th, n=8, k0=0):
    """an invented magic circle: two rings with n signs between them, a seven-pointed line star, a crescent and a dot"""
    for r, t in ((1.0, 1.0), (0.93, 0.55), (0.66, 0.8)):
        st.add(_arc(x, y, R * r), th * t)
    for i in range(n):
        g = 360 / n * i; q = np.radians(90 - g); c = (x + 0.795 * R * np.cos(q), y + 0.795 * R * np.sin(q)); sign(Turned(st, *c, -g), *c, 0.185 * R, th * 0.72, k0 + (5 * i) % SIGNS); q = np.radians(90 - g - 180 / n); st.add(_arc(x + 0.795 * R * np.cos(q), y + 0.795 * R * np.sin(q), 0.018 * R), th * 0.7)
    q = np.radians(90 + 360 / 7 * 3 * np.arange(8)); st.add(np.column_stack([x + 0.64 * R * np.cos(q), y + 0.64 * R * np.sin(q)]), th * 0.72); st.add(_arc(x, y, 0.125 * R, 50, 310), th * 0.85); st.add(_arc(x + 0.02 * R, y, 0.02 * R), th * 0.8)
    for g in (0, 90, 180, 270):
        q = np.radians(g); d = np.array([np.cos(q), np.sin(q)]); st.add(np.array([[x, y] + d * R * 1.02, [x, y] + d * R * 1.13]), [th, th * 0.4])


def spark(st, x, y, r, th):
    """four-pointed star of light"""
    q = np.radians(90 + 45 * np.arange(9)); k = np.where(np.arange(9) % 2 == 0, 1.0, 0.30) * np.where(np.arange(9) % 4 == 2, 0.65, 1.0); st.add(np.column_stack([x + r * k * np.cos(q), y + r * k * np.sin(q)]), th)


def runeb():
    """band of signs for hood and cuffs (1 u = 8 widths), frayed at v = 0"""
    h, w = 512, 4096; Y, X = np.mgrid[0:h, 0:w]; order = (3, 8, 0, 6, 4, 11, 1, 2, 9, 5, 7, 10)

    def draw(st):
        for y, t in ((74, 11.0), (h - 42, 11.0), (100, 5.5), (h - 68, 5.5)):
            st.add([[-9, y], [w + 9, y]], t)
        for k in range(12):
            q = (k + 0.5) * w / 12; sign(st, q, 272, 262, 13.0, order[k]); st.add(_arc(q + w / 24, 272, 9), 9.0)
    cloth("runeb", h, w, draw, fray=(Y * 0.32).astype(float), p=8, seed=780, wear=0.4)


FP = dict(z0=0.21, z1=1.17, w=0.22)                                 # the front panel's sheet, laid 1 : 1
FHW = lambda z: np.interp(z, [0.30, 0.62, 0.95, 1.17], [0.078, 0.092, 0.086, 0.070])      # half the panel's width; its lower edge falls from 0.297 at the sides to a point at 0.222


def fpanel():
    """the long pointed front panel on tunic cloth: a sign, the magic circle, a column of signs, a star over the point"""
    h = 4096; k = h / (FP["z1"] - FP["z0"]); w = int(round(FP["w"] * k / 8)) * 8; X = lambda x: w / 2 + np.asarray(x) * k; Zp = lambda z: (np.asarray(z) - FP["z0"]) * k; mm = k / 1000; Yy = np.arange(h)[:, None] / k + FP["z0"] + np.zeros((1, w)); Xx = np.abs(np.arange(w)[None] - w / 2) / k + np.zeros((h, 1))

    def draw(st):
        for d, t in ((0.0085, 1.7), (0.0235, 1.7), (0.0200, 0.9)):
            z = np.linspace(0.297, 1.17, 80); L = np.column_stack([FHW(z) - d, np.maximum(z, 0.297 + d * 0.55)]); q = np.vstack([L[::-1], [[0, 0.222 + d * 1.45]], L * [-1, 1]]); st.add(np.column_stack([X(q[:, 0]), Zp(q[:, 1])]), t * mm)
        for s in (-1, 1):                                          # small teeth between the two border lines
            for z in np.arange(0.325, 1.15, 0.030):
                x = FHW(z) - 0.016; st.add(np.column_stack([X(s * np.array([x - 0.003, x + 0.0045, x - 0.003])), Zp(np.array([z - 0.008, z, z + 0.008]))]), 1.05 * mm)
        circle(st, X(0), Zp(0.862), 0.052 * k, 1.6 * mm, 7); sign(st, X(0), Zp(1.015), 0.066 * k, 2.4 * mm, 3)
        for i, z in enumerate((0.725, 0.625, 0.525, 0.425)):
            sign(st, X(0), Zp(z), 0.066 * k, 2.4 * mm, (2, 8, 6, 11)[i])
            if i:
                spark(st, X(0), Zp(z + 0.050), 0.0085 * k, 1.1 * mm)
        spark(st, X(0), Zp(0.325), 0.034 * k, 1.8 * mm); st.add(np.column_stack([X([0, 0]), Zp([0.277, 0.262])]), 1.6 * mm)
    cloth("fpanel", h, w, draw, ground=TUNIC, fray=np.minimum((FHW(Yy) - Xx) * k * 0.4, 99), dirt=0.60 * sstep(0.50, 0.20, Yy + 0.03 * fbm(h, w, 90, 43, 3)) ** 1.3, p=8, seed=785, wear=0.5)


HC = dict(z0=0.25, z1=1.62, w=0.44)                                 # the half cape's sheet in metres along the cloth


def hcape():
    """the half cape: ground, a magic circle between the shoulder blade and the hip, signs falling from it; its borders are bands laid on it"""
    h = 4096; k = h / (HC["z1"] - HC["z0"]); w = int(round(HC["w"] * k / 8)) * 8; X = lambda x: w / 2 + np.asarray(x) * k; Zp = lambda z: (np.asarray(z) - HC["z0"]) * k; mm = k / 1000; Yy = np.arange(h)[:, None] / k + HC["z0"] + np.zeros((1, w))

    def draw(st):
        circle(st, X(0), Zp(0.965), 0.094 * k, 1.9 * mm, 9, 1); spark(st, X(0), Zp(1.135), 0.026 * k, 1.6 * mm)
        for i, z in enumerate((0.780, 0.665, 0.550)):
            sign(st, X(0), Zp(z), 0.074 * k, 2.5 * mm, (3, 0, 4)[i]); spark(st, X(0), Zp(z - 0.0575), 0.010 * k, 1.2 * mm)
        for s in (-1, 1):
            spark(st, X(s * 0.062), Zp(0.815), 0.014 * k, 1.2 * mm); spark(st, X(s * 0.052), Zp(0.700), 0.010 * k, 1.1 * mm); spark(st, X(s * 0.070), Zp(1.115), 0.012 * k, 1.1 * mm)
    cloth("hcape", h, w, draw, dirt=0.62 * sstep(0.52, 0.22, Yy + 0.04 * fbm(h, w, 90, 42, 3)) ** 1.2, p=7, seed=720)


def crystal():
    """pale grey-green stone, the colour of the flask's glass; one facet per third of u"""
    h = w = 256; Y, X = np.mgrid[0:h, 0:w] / h; b = fbm(h, w, 40, 790, 3); c = np.array([0.62, 0.66, 0.59]) * (0.80 + 0.30 * Y + 0.07 * b)[..., None]; v = np.exp(-(np.abs(noise(h, w, 9, 791, 30)) / 0.10)); c = lerp(c, np.array([0.86, 0.90, 0.85]), 0.35 * v); write(d, "crystal", np.clip(c, 0, 1), normal_map(0.1 * b, 0.6), np.ones((h, w)), np.full((h, w), 0.12), np.zeros((h, w)))


def bands():
    """strips along u (one u = 8 widths): 0 and 1 borders with a frayed edge at v = 0, 2 the collar on tunic cloth, 3 a frayed fold"""
    w = 2048; q = 256; out = []; r = np.random.default_rng(34); keep = {}
    def grab(img, path, alpha=False):
        keep[os.path.basename(path).split("_")[-1][:3]] = img
    real = TK.save; TK.save = grab
    for i in range(4):
        def draw(st):
            if i < 2:
                angular(st, (0, 52), (1, 0), (0, 1), w, 176, 6.5, r)
            elif i == 2:
                angular(st, (0, 40), (1, 0), (0, 1), w, 176, 6.0, r)
        Y, X = np.mgrid[0:q, 0:w]
        cloth("x", q, w, draw if i < 3 else None, ground=TUNIC if i == 2 else NAVY, fray=(Y * 0.45 if i < 2 else (np.minimum(Y, q - Y) * 0.5 if i == 2 else 0.0 * Y)).astype(float), p=8, seed=740 + 11 * i, wear=0.5); out.append(dict(keep))
    TK.save = real
    for k in ("col", "nrm", "orm"):
        save(np.vstack([o[k] for o in out]), f"{d}/bands_{k}.png")


def navy():
    cloth("navy", 2048, 2048, p=8, seed=750)


def tunicc():
    cloth("tunicc", 2048, 2048, ground=TUNIC, p=8, seed=760, wear=0.6)


def plas():
    """the tunic's front with its emblem: 0.24 x 0.42 m"""
    h, w = 1536, 880; k = w / 0.24; c = w / 2

    def draw(st):
        P = lambda *q, th=5.0: [st.add(np.array([[c + s * x * k, (y + 0.07) * h / 0.42] for x, y in q]), th) for s in (1, -1)]
        P((0.030, 0.40), (0.030, 0.105), (0, 0.062)); P((0.030, 0.30), (0.040, 0.285), (0.040, 0.265), (0.030, 0.25)); P((0.022, 0.40), (0.022, 0.118), (0.0, 0.085)); P((0.0045, 0.40), (0.0045, 0.135), (0, 0.118), th=4.5)
        for i in range(8):
            y = 0.150 + i * 0.030; P((0.019, y), (0.010, y + 0.007), (0.010, y + 0.015), (0.019, y + 0.022), th=5.0); P((0.0165, y + 0.024), (0.0085, y + 0.026), th=4.0)
        P((0.014, 0.142), (0.0065, 0.132), th=4.5)
        for y in (0.215, 0.285):
            st.add(np.array([[c + x * k, (y + 0.077 * 1.0 - 0.007 * (x / 0.021) ** 2) * h / 0.42] for x in np.linspace(-0.021, 0.021, 20)]), 6.5)
    cloth("plas", h, w, draw, ground=TUNIC, p=7, seed=770, wear=0.4)


# ---------------------------------------------------------------- leather
def hide_h(h, w, seed, s=1.0):
    cell = np.abs(noise(h, w, 2.6 * s, seed)); mid = fbm(h, w, 24, seed + 1, 3); big = fbm(h, w, 110, seed + 2, 3); return cell, mid, big


def lbelt():
    """strips along u: 0 the broad belt (plait, chevrons, plait), 1 a plaited strap, 2 a stitched strap and a round cord (half height each), 3 plain leather"""
    w = 2048; q = 256; C = np.zeros((1024, w, 3)); H = np.zeros((1024, w)); R = np.full((1024, w), 0.66); cell, mid, big = hide_h(1024, w, 800); X = np.arange(w)[None]

    def chev(y0, n, per, rows, gap=0.10):
        """chevron plait n px high: rows of slanting strands, turning at every row"""
        y = (np.arange(n) + 0.5)[:, None] / n * rows; j = np.floor(y); f = y - j; s = np.where(j % 2 == 0, f, 1 - f); ph = (X / per + s * 0.85) % 1; strand = np.sqrt(np.clip(1 - np.abs(2 * ph - 1) ** 2.6, 0, 1)); edge = np.sqrt(np.clip(1 - np.abs(2 * f - 1) ** 5, 0, 1)); h = strand * edge
        t = 1.15 * (h - 0.72) + 0.05 * mid[y0:y0 + n] + 0.04 * (cell[y0:y0 + n] - 0.8); C[y0:y0 + n] = ramp(LEA * 0.28, LEA, np.minimum(LEA * 1.55, 1), t); H[y0:y0 + n] = h; R[y0:y0 + n] = 0.70 - 0.10 * h

    def flat(y0, n, stitch=True, tone=1.0):
        y = np.abs((np.arange(n) + 0.5) / n * 2 - 1)[:, None]; e = sstep(0.86, 1.0, y); st = np.exp(-((y - 0.72) / 0.07) ** 2) * ((np.arange(w) % 32) < 20)[None] * stitch; z = slice(y0, y0 + n); C[z] = ramp(LEA * 0.35, LEA * tone, LEA * 1.6, 0.07 * mid[z] + 0.05 * (cell[z] - 0.8) + 0.05 * big[z] - 0.55 * e); C[z] = lerp(C[z], LEA * 0.45, st * 0.8); H[z] = 0.06 * cell[z] - 0.4 * e - 0.25 * st + 0.5
    chev(0, 62, 32, 2); flat(62, 8, False, 0.6); chev(70, 116, 50, 2); flat(186, 8, False, 0.6); chev(194, 62, 32, 2); flat(256, 30, False); flat(482, 30, False); chev(286, 196, 64, 4); flat(512, 128)
    b, f = rope(128, w, 64); C[640:768] = ramp(LEA * 0.30, LEA * 0.9, LEA * 1.4, (b * (0.8 + 0.2 * f) - 0.62) * 1.6); H[640:768] = b; flat(768, 256, False)
    write(d, "lbelt", np.clip(C, 0, 1), normal_map(H, 9.0), np.clip(0.55 + 0.45 * sstep(0.1, 0.7, H), 0, 1), np.clip(R, 0.4, 0.95), np.zeros((1024, w)))
    C = C * np.array([0.62, 0.72, 0.80]); write(d, "lboot", np.clip(C, 0, 1), normal_map(H, 9.0), np.clip(0.55 + 0.45 * sstep(0.1, 0.7, H), 0, 1), np.clip(R, 0.4, 0.95), np.zeros((1024, w)))      # the boots' darker straps


def leath():
    """seamless even brown leather, 0.5 m a side: fine grain, few creases, no clouds"""
    N = 2048; cell, mid, big = hide_h(N, N, 810); cr = np.exp(-(np.abs(noise(N, N, 34, 815, 18)) / 0.05)) * sstep(0.6, 1.8, big); t = 0.045 * mid + 0.09 * (cell - 0.8) + 0.035 * big - 0.28 * cr; write(d, "leath", ramp(LEA * 0.35, LEA, np.minimum(LEA * 1.6, 1), t), normal_map(0.40 * np.minimum(cell, 1.6) - 0.8 * cr, 1.3), np.clip(1 - 0.4 * cr, 0.4, 1), np.clip(0.68 - 0.04 * mid + 0.1 * cr, 0.45, 0.9), np.zeros((N, N)))


def tooled():
    """the bracer's plate: raised edge and curling relief (0.20 along v, 0.13 across u)"""
    h, w = 1536, 1024; cell, mid, big = hide_h(h, w, 820); s = Strokes(); c = w / 2; Y, X = np.mgrid[0:h, 0:w]
    for k, x0 in ((1, 40), (-1, w - 40)):
        s.add([[x0, 0], [x0, h]], 9); s.add([[x0 + k * 34, 0], [x0 + k * 34, h]], 5)
    for k in (1, -1):
        for y, r, n in ((330, 150, 1.15), (760, 175, 1.25), (1190, 140, 1.1)):
            s.add(spiral(c + k * 175, y, r, np.pi * (0.5 if k > 0 else 0.5), n, -k), [11, 11, 7]); s.add(spiral(c + k * 175, y, r * 0.66, np.pi * 0.5, n * 0.8, -k), [7, 7, 5])
        t = np.linspace(0, 1, 60); s.add(np.column_stack([c + k * (25 + 95 * np.sin(t * np.pi * 3) ** 2), 80 + t * (h - 160)]), 10); s.add(np.column_stack([c + k * (60 + 250 * np.sin(t * np.pi * 3 + 0.5) ** 2), 60 + t * (h - 120)]), 7)
    m, g = s.raster(h, w); g = gaussian_filter(g * m, 2.0); sh = gaussian_filter(m, 7); col = ramp(LEA * 0.30, LEA, np.minimum(LEA * 1.6, 1), 0.07 * mid + 0.05 * (cell - 0.8) + 0.05 * big + 0.55 * g - 0.55 * np.clip(sh - m, 0, 1) - 0.05)
    write(d, "tooled", np.clip(col, 0, 1), normal_map(4.0 * g + 0.15 * cell, 1.6), np.clip(1 - 0.4 * np.clip(sh - m, 0, 1), 0, 1), np.clip(0.66 - 0.10 * g, 0.4, 0.9), np.zeros((h, w)))


def bootx():
    """boot atlas: u 0-0.5 the sides (y -0.27..0.05, z -0.01..0.36), 0.5-0.75 from the front (|x| 0.09..0.27, z), 0.75-1 from above (|x|, y): worn pale at the toes and the sole's edge"""
    h, w = 2048, 2048; cell, mid, big = hide_h(h, w, 840, 0.9); Y, X = np.mgrid[0:h, 0:w]; v = Y / h; u = X / w; y = np.where(u < 0.5, -0.27 + u / 0.5 * 0.32, np.where(u < 0.75, 0, -0.27 + v * 0.32)); z = np.where(u < 0.75, -0.01 + v * 0.37, 0)
    y = np.where((u >= 0.5) & (u < 0.75), np.interp(z, [0, 0.03, 0.06, 0.10, 0.13], [-0.250, -0.243, -0.205, -0.140, -0.075]), y); z = np.where(u >= 0.75, np.interp(y, [-0.25, -0.22, -0.16, -0.10], [0.03, 0.055, 0.085, 0.115]), z)
    n = 0.012 * fbm(h, w, 40, 846, 4); toe = sstep(-0.165, -0.245, y + n) * sstep(0.105, 0.03, z); low = sstep(0.045, 0.0, z + 0.5 * n) * 0.65; heel = sstep(-0.01, 0.03, y + n) * sstep(0.09, 0.02, z) * 0.5; shaft = sstep(0.12, 0.3, z) * 0.10
    cr = np.exp(-(np.abs(noise(h, w, 10, 847, 70)) / 0.16)) * sstep(-0.21, -0.17, y) * sstep(-0.05, -0.10, y); k = np.clip(np.maximum(np.maximum(toe, low), heel) * (0.80 + 0.12 * mid + 0.10 * noise(h, w, 2.0, 848, 14)), 0, 0.9)
    base = ramp(BOOT * 0.35, BOOT, np.minimum(BOOT * 1.8, 1), 0.035 * mid + 0.06 * (cell - 0.8) + 0.02 * big - 0.30 * cr + shaft); col = lerp(base, ramp(TAN * 0.45, TAN * 0.92, TAN * 1.3, 0.12 * mid + 0.10 * (cell - 0.8)), k * 0.85)
    write(d, "bootx", np.clip(col, 0, 1), normal_map(0.45 * np.minimum(cell, 1.5) - 1.2 * cr + 0.2 * mid, 1.4), np.clip(1 - 0.4 * cr, 0.4, 1), np.clip(0.70 + 0.15 * k - 0.04 * mid, 0.45, 0.95), np.zeros((h, w)))


def knit():
    """seamless rib with plaited cables, 0.10 m a side"""
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; c = 64; ph = (X % c) / c; s = np.where(ph < 0.5, ph * 2, 2 - ph * 2); st = (Y / 42 + s * 0.75) % 1; loop = np.sqrt(np.clip(1 - np.abs(2 * st - 1) ** 2.2, 0, 1)) * np.sqrt(np.clip(1 - np.abs(2 * ((ph * 2) % 1) - 1) ** 3, 0, 1)); wave = 0.5 + 0.5 * np.sin(2 * np.pi * X / 256 + 1.6 * np.sin(2 * np.pi * Y / 512)); f = noise(N, N, 1.0, 860, 3)
    K = np.array([0.33, 0.265, 0.21]); t = 0.9 * (loop - 0.65) + 0.25 * (wave - 0.5) + 0.07 * f; write(d, "knit", ramp(K * 0.35, K, K * 1.55, t), normal_map(1.0 * loop + 1.4 * wave + 0.08 * f, 5.0), np.clip(0.6 + 0.4 * loop, 0, 1), np.full((N, N), 0.93), np.zeros((N, N)))


def flask():
    """clear flask as an opaque sheet: v = 0 the bottom, 1 the lip: liquid below, empty glass above, pale streak of light"""
    h, w = 512, 512; v = np.arange(h)[:, None] / h * np.ones((1, w)); u = np.arange(w)[None] / w * np.ones((h, 1)); G = np.array([0.31, 0.325, 0.29]); L = np.array([0.45, 0.455, 0.375]); lv = 0.33; k = sstep(lv - 0.006, lv + 0.006, v)
    c = lerp(L * np.ones((h, w, 1)), G * np.ones((h, w, 1)), k); c = c * (0.80 + 0.25 * np.sin(np.pi * np.clip(v / lv, 0, 1)))[..., None] ** (1 - k[..., None]); c = lerp(c, np.array([0.62, 0.66, 0.59]) * np.ones((h, w, 1)), 0.8 * np.exp(-((v - lv) / 0.010) ** 2)); s = np.exp(-(((u * 4) % 1 - 0.3) / 0.05) ** 2) * sstep(0.08, 0.2, v) * sstep(0.62, 0.5, v); c = lerp(c, np.array([0.72, 0.76, 0.72]) * np.ones((h, w, 1)), 0.45 * s)
    write(d, "flask", np.clip(c, 0, 1), normal_map(0 * v, 1), np.ones((h, w)), np.full((h, w), 0.08), np.zeros((h, w)))


def trimfix():
    """the trim sheet's "plain" row as smooth aged brass (its grain shows as speckles on rims)"""
    import bpy
    for k in ("col", "nrm", "orm"):
        i = bpy.data.images.load(f"{d}/trim_{k}.png"); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(h, w, 4)[..., :3].astype(float); bpy.data.images.remove(i); a, b = int(0.440 * h), int(0.498 * h); r = gaussian_filter(noise(1, w, 90, 871), (0, 8), mode="wrap") * np.ones((b - a, 1)); y = np.abs(np.linspace(-1, 1, b - a))[:, None]
        q[a:b] = BRASS * (1.08 + 0.10 * r - 0.35 * y ** 3)[..., None] if k == "col" else ([0.5, 0.5, 1.0] if k == "nrm" else np.dstack([np.ones_like(r), 0.40 + 0.03 * r, np.full_like(r, 0.9)])); save(np.clip(q, 0, 1), f"{d}/trim_{k}.png")


for f in (coat, bands, runeb, fpanel, hcape, crystal, navy, tunicc, plas, lbelt, leath, tooled, bootx, knit, flask, trimfix):
    if not only or f.__name__ in only:
        f()
print("TEX PASS own")
