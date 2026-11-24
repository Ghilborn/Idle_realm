"""More hair styles for the heroes and townsfolk, built of the same locks as the two in build.py.

Each grow(m) adds its hair to a bald head (no TIE needed for most). STYLES: style -> (female?, grow, tail?);
tail: hair gathered high behind, which a hat must leave room for (pieces.hat_hair)."""
import math

import numpy as np

import build as B
from build import AX, HAIR, TIE, X, Y, Z, ell, lin, lock, scalp

EAR = (AX > 5) & (np.abs(Y - 1) < 2.2) & (Z < 106.5)


def tie(m, c, r, col):
    k = (ell(c, r) <= 0) & ((m.mat == 0) | (m.mat == HAIR))
    m.put(k, TIE, "head", 3)
    m.over[k] = lin(col)


def short_m(m):
    """Cropped at the sides, combed over from a side parting."""
    line = (Z >= 108.6) | ((Y > 1.5) & (Z >= 102)) | ((Y > 4.5) & (Z >= 98)) | ((Y > -2.5) & (Z > 104.5))
    scalp(m, line & ~EAR, 1.0)
    m.tone[(m.mat == HAIR) & (np.round(Z * 1.3 + Y * .5) % 3 < 1)] += .8
    rng = np.random.default_rng(3)
    for i, y in enumerate(np.linspace(-6.4, 6.5, 8)):              # the long side, from the parting over the crown
        z = 112.6 - max(0, abs(y - .5) - 4) * .7
        lock(m, ((3.6, y, z), (-1.5, y - .6, z + 4.6), (-7.0, y + .8, z - 5.4)), 2.1, 1.1, [2.2, 3.8, 3.0, 4.4][i % 4])
        lock(m, ((3.8, y, z), (6.0, y, z + 1.2), (7.2, y + .9, z - 5)), 1.5, .9, [3.2, 2.0, 2.6][i % 3])
    for x0, x2, z2, t in ((3.2, -1.0, 110.0, 4.2), (2.6, -4.2, 109.4, 3.2), (1.0, -6.8, 108.2, 2.4)):   # quiff
        lock(m, ((x0, -4.6, 112.0), ((x0 + x2) / 2, -9.4, 116.4), (x2, -7.2, z2)), 2.2, 1.0, t)
    for a in np.linspace(-70, 70, 7):                              # back of the head
        r = math.radians(a)
        lock(m, ((math.sin(r) * 6, 1 + math.cos(r) * 5.5, 109), (math.sin(r) * 8, 1 + math.cos(r) * 9, 106), (math.sin(r) * 6.6, 1 + math.cos(r) * 7.4, 98.6)), 1.6, .9,
             rng.choice([2.0, 3.0, 3.8]))


def long_m(m):
    """Shoulder length, swept back off the brow with a middle parting."""
    line = (Z >= 109) | ((Y > 1.5) & (Z >= 101)) | ((Y > 4.0) & (Z >= 95)) | ((Y > -2.5) & (Z > 105.5))
    scalp(m, line & ~EAR, 1.2)
    for s in (-1, 1):
        for i, (a, drop) in enumerate(((88, 93), (106, 90), (126, 88.5), (150, 88), (175, 87.5))):
            r = math.radians(a)
            x, y = s * math.sin(r), -math.cos(r)
            lock(m, ((s * 1.0, y * 3.2 - .6, 113.4), (x * 9.4 + s * 1.0, y * 9.6 + .8, 113.2), (x * 8.2 + s * 1.2, y * 8.0 + 2.4, 103)), 2.1, 1.6, [2.4, 3.8, 3.0][i % 3])
            lock(m, ((x * 8.2 + s * 1.2, y * 8.0 + 2.4, 104), (x * 9.4 + s, y * 9.0 + 2.8, 96), (x * 8.0 + s * 1.2, y * 6.6 + 3.6, drop)), 1.9, .9, [3.2, 2.0, 2.8][i % 3])
    for i in range(5):
        x = (i - 2) * 2.6
        lock(m, ((x * .6, 7.0, 108), (x * 1.1, 10.4, 98), (x * 1.3, 8.4, 86.5 + (i % 2) * 1.5)), 2.0, .9, [2.2, 3.6, 2.8][i % 3])
    for x0, x2, z2, t in ((1.2, 8.2, 101, 3.8), (-1.2, -8.2, 100, 3.2), (.8, 6.6, 107.4, 4.4), (-.8, -6.6, 107.2, 2.8), (.4, 4.0, 110.4, 3.4), (-.4, -3.8, 110.2, 4.0)):
        lock(m, ((x0, -4.6, 112.8), (x2 * .6, -6.8, 112.8), (x2, -4.2 if abs(x2) > 8 else -6.2, z2)), 1.8, .9, t)


def topknot_m(m):
    """Drawn back tight into a knot high behind, sides cropped."""
    line = (Z >= 108.8) | ((Y > 1.5) & (Z >= 102)) | ((Y > 4.5) & (Z >= 98)) | ((Y > -2.5) & (Z > 105))
    scalp(m, line & ~EAR, .9)
    knot = np.array((0, 6.8, 114.6))
    for i in range(17):
        a = math.radians(-150 + 300 * i / 16)
        p0 = np.array((math.sin(a) * 6.8, -math.cos(a) * 6.6 + .6, 109.2 + max(0, math.cos(a)) * 1.6 - (4 if abs(a) > 1.9 else 0)))
        mid = p0 * .45 + knot * .55 + np.array((math.sin(a) * 2.4, 0, 2.6))
        lock(m, (p0, mid, knot), 1.5, 1.2, [1.8, 3.8, 2.6, 4.4][i % 4])
    tie(m, knot + (0, .4, 1.0), (2.6, 2.6, 1.3), "#5a3a22")
    for a in range(0, 360, 60):
        r = math.radians(a)
        c = knot + (0, 1.0, 3.6)
        lock(m, (c + (math.cos(r) * 1.4, math.sin(r) * 1.4, -1.6), c + (math.cos(r) * 5.0, math.sin(r) * 5.0, .6), c + (math.cos(r + 1) * .8, math.sin(r + 1) * .8, 2.4)), 1.9, 1.2,
             [2.4, 4.2, 3.2][a // 60 % 3])


def _bangs(m, side=100):
    for x0, x2, z2, t in ((4.4, 8.4, side, 3.0), (-4.4, -8.4, side - 1, 2.6), (3.4, 6.2, 106.4, 4.0), (-3.0, -5.6, 106.2, 3.4), (1.6, 3.4, 107.4, 2.8),
                          (-.9, -2.6, 107.2, 4.2), (.4, .6, 108.2, 3.6)):
        y2 = -7.9 if abs(x2) < 5 else (-6.8 if abs(x2) < 7 else -4.4)
        lock(m, ((x0, -3.0, 112.4), (x0 * 1.25, y2 - .8, 112.0), (x2, y2, z2)), 1.9, .9, t)


def _cap(m, grow=1.2):
    line = (Z >= 108.5) | ((Y > 1.5) & (Z >= 101)) | ((Y > 4.0) & (Z >= 96)) | ((Y > -2.8) & (Z > 105.5))
    scalp(m, line & ~EAR, grow)


def bob_f(m):
    """Chin length, rounded under."""
    _cap(m)
    n = 19
    for i in range(n):
        a = math.radians(-125 + 250 * i / (n - 1) + 180)            # all round but the face
        x, y = math.sin(a), -math.cos(a)
        lock(m, ((x * 2, y * 2 + .8, 113.6), (x * 11.4, y * 11.0 + 1.0, 113.0), (x * 8.8, y * 8.6 + .8, 102.5)), 2.0, 1.7, [2.2, 3.8, 2.8, 4.2][i % 4])
        lock(m, ((x * 8.8, y * 8.6 + .8, 104), (x * 10.4, y * 10.2 + .8, 99), (x * 7.4, y * 7.2 + .8, 94.6 + (i % 2) * .8)), 1.9, 1.1, [3.0, 2.0, 3.6][i % 3])
    _bangs(m, 98)


def long_f(m):
    """Loose, to the middle of the back, two strands over the shoulders."""
    _cap(m)
    n = 17
    for i in range(n):
        a = math.radians(-118 + 236 * i / (n - 1) + 180)
        x, y = math.sin(a), -math.cos(a)
        lock(m, ((x * 2, y * 2 + .8, 113.6), (x * 11, y * 10.6 + 1.0, 113.0), (x * 8.4, y * 8.2 + 1.4, 102)), 2.0, 1.7, [2.2, 3.8, 2.8, 4.2][i % 4])
        lo = 73 + abs(x) * 10 + (i % 2) * 2
        lock(m, ((x * 8.4, y * 8.2 + 1.4, 103), (x * 9.4, y * 9 + 2.6, 92), (x * 7.6, max(y, .2) * 5.4 + 4.4, lo)), 2.1, .9, [3.2, 2.0, 3.8, 2.6][i % 4])
    for s in (-1, 1):
        lock(m, ((s * 7.6, -1.0, 104), (s * 10.0, -3.6, 95), (s * 6.2, -6.2, 84)), 1.8, .9, 3.2)
    _bangs(m, 99)


def braid_f(m):
    """Combed back into one long plait down the back."""
    _cap(m, 1.0)
    k0 = np.array((0, 8.6, 103.0))
    for i in range(17):
        a = math.radians(-128 + 256 * i / 16)
        p0 = np.array((math.sin(a) * 7.0, -math.cos(a) * 6.2 + .6, 109.4 + max(0, math.cos(a)) * 1.6 - (2.5 if abs(a) > 1.8 else 0)))
        mid = np.array((math.sin(a) * 7.6, 4.6 - math.cos(a) * 2.0, 114.2 - abs(math.sin(a)) * 4.0))
        lock(m, (p0, mid, k0), 1.6, 1.3, [1.8, 3.8, 2.6, 4.4][i % 4])
    z, y = 102.0, 9.2
    for i in range(10):                                            # the plait: crossing strands
        s = 1 if i % 2 else -1
        w = 1.0 - i * .045
        lock(m, ((s * 2.9 * w, y, z + 1.4), (s * 2.2 * w, y + 1.8, z - 1.6), (-s * 1.6 * w, y + .4, z - 3.6)), 2.1 * w, 1.4 * w, [4.2, 2.6][i % 2])
        z -= 2.7
        y = 9.2 - min(i, 5) * .25
    tie(m, (0, y + .4, z + .8), (2.2, 2.2, 1.1), "#8d2028")
    for s in (-1, 0, 1):
        lock(m, ((s * .6, y + .4, z), (s * 1.6, y + 1.0, z - 2), (s * 1.0, y + .4, z - 4.6)), 1.4, .9, 3.2 + s)
    _bangs(m, 99)


STYLES = {"tousled": (False, B.hair_m, False), "short": (False, short_m, False), "shoulder": (False, long_m, False), "topknot": (False, topknot_m, False),
          "ponytail": (True, B.hair_f, True), "bob": (True, bob_f, False), "long": (True, long_f, False), "braid": (True, braid_f, False)}
OF_SEX = {s: [k for k, v in STYLES.items() if v[0] == (s == "f")] for s in "mf"}
