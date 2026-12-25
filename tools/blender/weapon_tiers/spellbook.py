"""Spellbook, tiers 1-4, after reference_art/weapons/tiers/spellbook.png: open, seen as the picture draws it from the front (-Y), its covers from the back views."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: E402,F403

RR, UU = np.array([0.288, -0.146, -0.088]), np.array([0.111, 0.130, 0.146])  # the book's width and height as it lies in the hand
FRONT = {1: ((18, 180), (222, 245), (268, 127), (106, 85)), 2: ((285, 180), (492, 243), (541, 127), (368, 87)), 3: ((557, 180), (765, 246), (811, 127), (640, 85)), 4: ((830, 180), (1037, 246), (1067, 123), (922, 93))}
BACK = {1: ((262, 535), (62, 545), (25, 440), (225, 420)), 2: ((533, 545), (330, 548), (297, 445), (490, 418)), 3: ((803, 540), (602, 550), (567, 440), (762, 412)), 4: ((1072, 545), (888, 551), (847, 444), (1035, 412))}
LR, LU = np.linalg.norm(RR), np.linalg.norm(UU)


def frame():
    r, u = RR / LR, UU / LU
    n = np.cross(r, u)  # toward the reader
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, -n, u, (0.012, 0.005, 0.0)
    return M


def make(t):
    w = Sheet(f"spellbook_t{t}", 0.001, 0, seed=t + 6)
    a, b = LR / 2, LU / 2
    # covers, a hair bent up, and the spine
    m = {1: "sack", 2: "leather", 3: "leather", 4: "night_leather"}[t]
    for s in (1, -1):
        w.rings([[(s * x, y, -b), (s * x, y, b), (s * x, y + 0.006, b), (s * x, y + 0.006, -b)] for x, y in ((0.012, 0.003), (a * 0.5, 0.000), (a, -0.006))], m, flat=True)
        # the pages: a swelling block, dipping into the fold
        prof = [(0.002, 0.012), (0.010, 0.021), (0.030, 0.030), (0.065, 0.033), (0.105, 0.030), (a * 0.94, 0.023)]
        top, side = (0.90, 0.95) if t == 4 else (0.95, 1.0)
        prof = [(x * side, h) for x, h in prof]
        rag = (lambda k: 0.0) if t > 1 else (lambda k: 0.004 * w.rng.normal())
        w.rings([[(s * x, -h, -b * 0.95 + rag(0)), (s * x, -h, -b * 0.3), (s * x, -h, b * 0.3), (s * x, -h, b * top + rag(1)), (s * x, 0.0, b * top), (s * x, 0.0, -b * 0.95)] for x, h in prof], "page")
    w.tube([(0, 0.004, -b), (0, 0.004, 0), (0, 0.004, b)], [(0, 0.015), (0.5, 0.015), (1, 0.015)], m, n=5, seg=8, squash=0.7)
    if t > 1:
        for z in (-0.75, -0.25, 0.25, 0.75):  # raised bands on the spine
            w.lathe([(b * z - 0.004, 0.013), (b * z - 0.002, 0.0175), (b * z + 0.002, 0.0175), (b * z + 0.004, 0.013)], m, seg=10, squash=0.75)
        for sx in (1, -1):  # corners
            for sz in (1, -1):
                w.slab([(sx * (a + 0.002), sz * (b + 0.002)), (sx * (a - 0.030), sz * (b + 0.002)), (sx * (a - 0.010), sz * (b - 0.010)), (sx * (a + 0.002), sz * (b - 0.030))][::sx * sz], 0.0085, "steel_mid" if t == 2 else w.gold, y=-0.0025, bevel=0.001)
    else:
        for z in (-0.6, 0.0, 0.55):
            w.lathe([(b * z - 0.004, 0.012), (b * z, 0.0180), (b * z + 0.004, 0.012)], "cord", seg=8, squash=0.75)
        for k in range(5):  # torn leaves sticking out
            s = 1 if k % 2 else -1
            z = b * (-0.7 + 0.33 * k)
            w.slab([(s * a * 0.8, z - 0.012), (s * (a + 0.006 + 0.003 * k), z - 0.007), (s * (a + 0.003), z + 0.009), (s * a * 0.8, z + 0.014)][::s], 0.0016, "page", y=-0.010 - 0.002 * k, bevel=0)
    if t > 2:  # marker ribbons and the clasp
        for x in (-0.17, 0.08):
            x *= LR
            w.slab([(x - 0.006, -b * 0.9), (x + 0.006, -b * 0.9), (x + 0.007, -b * 1.24), (x, -b * 1.17), (x - 0.005, -b * 1.24)], 0.0016, "night_leather" if t == 4 else "royal", y=-0.008, bevel=0)
        w.slab([(a - 0.01, -0.010), (a + 0.018, -0.008), (a + 0.028, 0.0), (a + 0.018, 0.008), (a - 0.01, 0.010)], 0.005, w.gold, y=-0.004, bevel=0.001)
        w.gem((a + 0.015, -0.008, 0), 0.006, w.stone, tall=1, seg=4)
    w.place(frame())
    return w


def picture(w):
    from paint import Picture, fit
    M = frame()

    def seen(cs):
        out = []
        for (sr, su), c in zip(((-1, -1), (1, -1), (1, 1), (-1, 1)), cs):
            p = M @ np.array([sr * LR / 2, 0.0, su * LU / 2, 1])
            out.append(((p[0], p[2]), c))
        return fit(out)
    return Picture("spellbook.png", 0, 1100, 0.001, None, affine=seen(FRONT[w.t]), back=seen(BACK[w.t]), trim=1, ink=0.14, glow="blue" if w.t == 4 else None, halo=2.4 if w.t == 4 else 1.0, hide=("sack", "leather", "night_leather", "steel_mid", "gold", "godgold"))


run({str(t): (lambda t=t: make(t)) for t in (1, 2, 3, 4)}, picture=picture)
