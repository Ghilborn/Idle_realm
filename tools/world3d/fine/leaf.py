"""A single leaf, petal or blade of grass for the fine models."""
import math
import numpy as np
from shapes import *
from home import V
from small import mixc, soft, TAU
from wild import frame_

GOLD = 2.39996


def ring(a):
    return V(math.cos(a), math.sin(a), 0)


def blade(p, way, long, wide, form, cols, kind='leafy', droop=.25, fold=.22, vein=(7, 1.1, .030), wave=0.0, waves=5, turn=0.0, tone=0.0, n=26, m=13, lows=(4, 3), both=False, edge=None, face=None, tip=0.0):
    """A leaf or petal. form(t): its width along the way, 0..1; cols: colour at the foot, further out, of the midrib. vein: how many, how steep, how deep. wave: how much its rim
    goes up and down; edge: colour of its rim; tip: how much the last bit hangs. both: the light mesh has an underside too."""
    F = frame_(way) if face is None else face
    if turn:
        c, s = math.cos(turn), math.sin(turn)
        F = np.stack([F[:, 0] * c + F[:, 2] * s, F[:, 1], F[:, 2] * c - F[:, 0] * s], 1)
    twist, ph = rnd(.10), rnd(3)

    def sheet(n, m, fine):
        t, w = np.repeat(np.linspace(0, 1, n), m), np.tile(np.linspace(-1, 1, m), n)
        half = wide / 2 * form(t)
        z = -droop * long * t ** 2 - tip * long * t ** 6 + fold * np.abs(w) * half + twist * long * t * w * .4 + wave * wide * np.abs(w) ** 2 * np.sin(t * waves * TAU + ph + (w > 0) * 1.7) * soft(t, .05, .3)
        if fine:
            many, steep, deep = vein
            q = np.exp(-(((t * many - np.abs(w) * steep) % 1 - .5) / .16) ** 2)
            z = z + deep * wide * (1 - q) * np.abs(w) * (1 - np.abs(w)) * 1.4 - deep * .5 * wide * np.exp(-(w / .09) ** 2)
        return V(*p) + F[:, 0] * (w * half)[:, None] + F[:, 1] * (t * long)[:, None] + F[:, 2] * z[:, None], t, w

    def turned(v, f):
        return f if (normals(v, f) @ F[:, 2]).mean() > 0 else [q[::-1] for q in f]
    v, t, w = sheet(n, m, True)
    f = turned(v, grid(n, m))
    N = normals(v, f)
    a, b, rib = cols
    col = mixc(soft(t * .55 + np.abs(w) * .4 + tone, .0, 1.0), a, b)
    q = np.exp(-(((t * vein[0] - np.abs(w) * vein[1]) % 1 - .5) / .13) ** 2) * (np.abs(w) < .92)
    col = col + (V(*rib) - col) * np.clip(np.exp(-(w / .07) ** 2) * .60 + q * .22, 0, 1)[:, None]
    if edge is not None:
        col = col + (V(*edge) - col) * (soft(np.abs(w), .72, 1.0) * .6)[:, None]
    put(kind, v, f, v, col)
    put(kind, v - N * .006, [g[::-1] for g in f], v, col * V(.74, .82, .74, 1))
    v, _, _ = sheet(*lows, False)
    f = turned(v, grid(*lows))
    low(v, f, True)
    if both:
        low(v - normals(v, f) * .008, [g[::-1] for g in f], True)
