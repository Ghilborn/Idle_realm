"""Spell focus, tiers 1-4, after reference_art/weapons/tiers/spell_focus.png. Tiers 3 and 4 take the cut of the tier 2 crystal (their own is hidden behind the rings)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403



def spun(p, turn, lean, pitch):
    x, y, z = p
    y, z = y * math.cos(pitch) - z * math.sin(pitch), y * math.sin(pitch) + z * math.cos(pitch)
    x, z = x * math.cos(lean) - z * math.sin(lean), x * math.sin(lean) + z * math.cos(lean)
    return (x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn), z)


def hoop(w, r, wide, mat, turn, lean, pitch, thick=0.0022, n=36):
    """A flat gold hoop of radius r, tipped toward the viewer by `pitch`, leant sideways by `lean`, turned by `turn`."""
    R = []
    for a in np.linspace(0, TAU, n + 1):
        ring = []
        for q, h in ((r - thick, -wide / 2), (r + thick, -wide / 2), (r + thick, wide / 2), (r - thick, wide / 2)):
            ring.append(spun((q * math.cos(a), q * math.sin(a), h), turn, lean, pitch))
        R.append(ring)
    w.rings(R, mat, close=False)


def cut(w, rows, seg, mat, turn=0.0):
    """A cut crystal from [(z, r)], flat faced."""
    a = np.arange(seg) / seg * TAU + turn
    w.rings([np.stack([r * np.cos(a), r * np.sin(a), np.full(seg, z)], 1) for z, r in rows], mat, flat=True, axis=(0.0,))


def make(t):
    s = {1: 0.00088, 2: 0.00100, 3: 0.00072, 4: 0.00072}[t]
    w = Sheet(f"spell_focus_t{t}", s, 0, seed=t + 3)
    if t == 1:
        out = [(18, -83), (32, -70), (35, -56), (45, -44), (46, -6), (39, 20), (41, 46), (28, 74), (-10, 82), (-40, 70), (-56, 40), (-50, 0), (-40, -38), (-24, -62)]
        P = np.array([(w.X(x), -w.X(y)) for x, y in out])
        rows = []
        for f, d in ((0.45, -0.036), (0.82, -0.030), (1.0, -0.008), (0.97, 0.012), (0.78, 0.030), (0.40, 0.036)):
            j = 1 + 0.05 * w.rng.normal(size=len(P))
            rows.append([(x * f * k, d, z * f * k) for (x, z), k in zip(P, j if 0.5 < f < 1 else np.ones(len(P)))])
        w.rings(rows, "stone", flat=True, deep=-2.0)
        return w
    m = {2: "amethyst", 3: "amethyst", 4: "emerald"}[t]
    k = {2: 1.0, 3: 0.95, 4: 0.95}[t] * (0.001 if t == 2 else 0.00085)
    cut(w, [(-69 * k, 0.6 * k), (-40 * k, 21 * k), (-22 * k, 31 * k), (24 * k, 31 * k), (44 * k, 20 * k), (66 * k, 0.6 * k)], 6, m, 0.26)
    if t == 2:  # splinters that circle it
        for x, y, z, r in ((62, 12, 98, 9), (-60, -14, 98, 6), (-62, 10, -98, 9), (50, -12, -98, 7)):
            w.gem((0.8 * x * 0.001, y * 0.001, 0.8 * z * 0.001), r * 0.001, m, tall=2.0, seg=4)
        return w
    g = w.gold
    hoop(w, 0.064, 0.0085, g, 0, 0, math.pi / 2)
    hoop(w, 0.0745, 0.0095, g, 0, math.radians(24), 0.42)
    hoop(w, 0.0745, 0.0095, g, 0, math.radians(-24), 0.42)
    if t == 4:
        hoop(w, 0.058, 0.0070, g, math.radians(62), 0, math.pi / 2)
    for sz in (1, -1):  # finials
        w.slab([(0, sz * 0.092), (0.006, sz * 0.079), (0.017, sz * 0.071), (0.008, sz * 0.064), (0, sz * 0.058), (-0.008, sz * 0.064), (-0.017, sz * 0.071), (-0.006, sz * 0.079)][::sz], 0.007, g, bevel=0.0015)
        w.gem((0, 0, sz * 0.074), 0.0052, m, tall=1.5, seg=4)
        w.slab([(sz * 0.074, 0), (sz * 0.066, 0.008), (sz * 0.058, 0), (sz * 0.066, -0.008)][::sz], 0.007, g, bevel=0.0012)
    w.fine, w.keep_fines = True, True
    for lean in (24, -24):  # studs and signs cut round the hoops
        for q in range(20):
            a = q * TAU / 20
            w.gem(spun((0.0768 * math.cos(a), 0.0768 * math.sin(a), 0), 0, math.radians(lean), 0.42), 0.0016 if q % 5 else 0.0030, m if q % 5 == 0 or t == 4 else "gold_dark", seg=6)
    for q in range(24):
        a = q * TAU / 24
        for sy in (1, -1):
            w.gem((0.064 * math.cos(a), sy * 0.0042, 0.064 * math.sin(a)), 0.0014, "gold_dark" if t == 3 else "emerald", seg=6)
    w.fine = False
    return w


def picture(w):
    from paint import Picture
    t = w.t
    if t == 1:
        return Picture("spell_focus.png", 0, 1100, w.s, None, affine=[[1 / w.s, 0, 138], [0, -1 / w.s, 335]], trim=3, ink=0.16)
    k = {2: 0.001, 3: 0.95 * 0.00085, 4: 0.95 * 0.00085}[t]
    return Picture("spell_focus.png", 0, 1100, k, None, affine=[[1 / k, 0, 412.5], [0, -1 / k, 316]], glow="green" if t == 4 else None, swap=(1, 2, 0) if t == 4 else None, tint=(0.45, 1.05, 0.55) if t == 4 else (1, 1, 1), trim=1,
                   skip=("gold", "godgold", "gold_dark", "godgold_dark"))


run({str(t): (lambda t=t: make(t)) for t in (1, 2, 3, 4)}, picture=picture)
