"""The leaves of the town trees: real leaves modelled one by one, set on twigs, and photographed from above with Cycles (S2-29).
Run:  w3cloud/venv/bin/python -I tools/world3d/pieces/leaves_town.py [--only=0,1] [--out=DIR]      (needs bpy, numpy, pillow)
Makes assets/world3d/pieces/tr_sprigs.png (colour in even light, cut out) and tr_sprigs_nrm.png (R, G the way the leaf faces, B how much
light it lets through, A how open to the sky). 4 x 4 cells; trees_town.py says which cell is what.
Also tr_strands.png and tr_strands_nrm.png (--strands): long thin twigs that hang, one to a column. And tr_bark.png and tr_bark_nrm.png (B: how open it lies): oak, pine, birch and willow one above the other, each repeating (leaf.gdshader: band)."""
import math
import os
import random
import sys

import bpy
import numpy as np
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.path.join(REPO, 'assets', 'world3d', 'pieces')
CELL, OVER, ROWS = 256, 3, 4  # pixels of a cell; rendered so many times finer; rows of cells


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------------------------ one leaf

def oak_leaf(q, L, wide=1.0, turning=.05, deep=.60):
    """Points (rows x columns x 3), colour and light-through of a leaf that lies along +x with its face up."""
    nu, nv = 72, 33
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
    side = np.where(v < 0, 0, 1)
    phase = np.array([q.uniform(-.09, .09), q.uniform(-.09, .09)])[side]  # the two sides are never quite alike
    k = 4.35
    wave = .5 - .5 * np.cos((u * k + phase - .10) * math.tau)  # 1 in the middle of a lobe
    body = np.sin(np.pi * np.clip(u, 0, 1) ** 1.38) ** .55 * (.42 + .58 * smooth(.05, .52, u)) * (1 - .34 * smooth(.70, 1, u))
    w = .262 * wide * body * (1 - deep * (1 - wave ** .42) * smooth(.06, .22, u) * (1 - .8 * smooth(.88, 1, u)))
    w = np.maximum(w, .013 * (1 - u) + .002)
    y = v * w
    x = u * .93 + .15 * np.abs(v) ** 1.4 * w / .24 * (1 - u * .6)  # lobes point forward
    a = np.abs(v)
    vein = np.exp(-(a / .045) ** 2) + .34 * np.exp(-(((u * k + phase - .10 - .5 + .5) % 1 - .5) / .045) ** 2) * (a < .80) * smooth(.08, .16, u)
    z = .46 * np.abs(y) - .020 * vein * body + .022 * np.sin(v * 7 + q.uniform(0, 6)) * np.sin(u * 13 + q.uniform(0, 6)) * a
    z = z - .10 * a ** 3 * w / .3 * q.uniform(.2, 1.2)  # rims roll down
    # bend the whole leaf
    droop, twist = q.uniform(.35, 1.05), q.uniform(-.5, .5)
    ang = -droop * u ** 1.5
    cx, cz = np.cumsum(np.cos(ang[:, :1]), 0) / nu, np.cumsum(np.sin(ang[:, :1]), 0) / nu
    s = x - u * .93
    px = cx * .93 + s * np.cos(ang) - z * np.sin(ang)
    pz = cz * .93 + s * np.sin(ang) + z * np.cos(ang)
    tw = twist * u
    p = np.stack([px, y * np.cos(tw) - pz * np.sin(tw) * .0, pz + y * np.sin(tw)], -1) * L
    # colour
    t = q.uniform(.22, .78)
    dark, light = np.array([.026, .098, .015]), np.array([.120, .275, .036])
    c = (dark + (light - dark) * t)[None, None] * (1 + .06 * np.sin(u * 9 + v * 4 + q.uniform(0, 6)) * a)[..., None]
    c = c * (1 + .30 * (.5 - a) * (1 - vein.clip(0, 1)))[..., None]
    c = c + (np.array([.17, .30, .07]) - c) * (.55 * vein.clip(0, 1))[..., None]
    c = c * ((.50 + .64 * smooth(.05, .65, u)) * (1 + .38 * smooth(.62, .98, a) * smooth(.15, .4, u) + .30 * smooth(.88, 1, u)))[..., None]  # dark at the foot, light at the rim: one leaf stands off from the next
    old = q.random()
    if old < turning:  # a leaf that turns
        rim = smooth(.35, 1.0, a + .35 * u)[..., None] * (.35 + .5 * q.random())
        c = c + (np.array([.42, .30, .035]) - c) * rim
        if turning > 1:  # fallen: brown all over
            c = c * .25 + np.array([.24, .125, .040]) * (.72 + .28 * vein.clip(0, 1) + .2 * a)[..., None] * .75
        elif old < turning * .3:
            c = c + (np.array([.17, .075, .02]) - c) * smooth(.75, 1.05, a * .7 + .5 * u + .1 * np.sin(u * 40))[..., None] * .8
    through = np.clip(.88 - .55 * vein, .15, 1)
    return p, c, through


def small_leaf(q, L, form):
    """birch: a pointed lozenge with teeth; willow: long and slim; hazel: broad and round; box, rose: small and oval. Lies along +x with its face up, as oak_leaf."""
    nu, nv = 40, 13
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
    a = np.abs(v)
    if form == 'willow':
        w = .060 * np.sin(np.pi * u ** .72) ** .90 + .003
        dark, light, rib, fold, droop = np.array([.078, .118, .040]), np.array([.215, .270, .102]), np.array([.32, .37, .19]), .30, q.uniform(.1, .7)
    elif form == 'hazel':
        w = .40 * np.clip(u * 7, 0, 1) ** .55 * np.clip(1 - u, 0, 1) ** .50 * (1 + .05 * np.cos(u * 70))
        dark, light, rib, fold, droop = np.array([.055, .130, .020]), np.array([.165, .290, .045]), np.array([.26, .38, .11]), .30, q.uniform(.2, .8)
    elif form in ('box', 'rose'):
        w = (.27 if form == 'box' else .30) * np.sin(np.pi * u ** .92) ** .70 * (1 + (.0 if form == 'box' else .05) * np.cos(u * 60))
        dark, light, rib, fold, droop = np.array([.030, .095, .016]), np.array([.105, .225, .036]), np.array([.20, .32, .08]), .35, q.uniform(.0, .5)
    else:
        w = .37 * np.clip(u * 3.2, 0, 1) ** .80 * np.clip((1 - u) * 1.12, 0, 1) ** .95 * (1 + .07 * np.cos(u * 62))
        dark, light, rib, fold, droop = np.array([.060, .112, .030]), np.array([.165, .245, .066]), np.array([.27, .34, .15]), .35, q.uniform(.1, .7)
    vein = np.exp(-(a / (.13 if form == 'willow' else .055)) ** 2) + .30 * np.exp(-((((u - a * .30) * 6.5) % 1 - .5) / .09) ** 2) * (a < .85) * (form != 'willow')
    y = v * w
    z = fold * np.abs(y) - .02 * vein * w / .3 + .03 * np.sin(u * 8 + q.uniform(0, 6)) * a * w
    ang = -droop * u ** 1.4
    cx, cz = np.cumsum(np.cos(ang[:, :1]), 0) / nu, np.cumsum(np.sin(ang[:, :1]), 0) / nu
    p = np.stack([cx - z * np.sin(ang), y, cz + z * np.cos(ang)], -1) * L
    c = (dark + (light - dark) * q.uniform(.15, .85))[None, None] * np.ones((nu, nv, 1))
    c = c + (rib - c) * (.50 * vein.clip(0, 1))[..., None]
    c = c * ((.58 + .52 * smooth(.0, .6, u)) * (1 + .22 * smooth(.6, .98, a)))[..., None]
    return p, c, np.clip(.92 - .5 * vein, .2, 1)


def turned(p, yaw, pitch, roll):
    cr, sr, cp, sp, cy, sy = math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    R = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, -sp], [0, 1, 0], [sp, 0, cp]]) @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    return p @ R.T


class Mesh:
    def __init__(self):
        self.p, self.f, self.c, self.t, self.n = [], [], [], [], 0

    def grid(self, p, c, t, ring=False):
        a, b = p.shape[:2]
        i = np.arange(a * b).reshape(a, b) + self.n
        if ring:
            i = np.concatenate([i, i[:, :1]], 1)
        self.f.append(np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4))
        self.p.append(p.reshape(-1, 3))
        self.c.append(np.broadcast_to(c, p.shape).reshape(-1, 3))
        self.t.append(np.broadcast_to(t, p.shape[:2]).reshape(-1))
        self.n += a * b

    def twig(self, line, r0, r1, colour=(.075, .068, .040)):
        line = np.asarray(line, float)
        n = 10
        a = np.arange(n) / n * math.tau
        go = np.gradient(line, axis=0)
        go /= np.linalg.norm(go, axis=1)[:, None]
        s = np.cross(go, [0, 0, 1.0]) + 1e-6
        s /= np.linalg.norm(s, axis=1)[:, None]
        o = np.cross(s, go)
        r = np.linspace(r0, r1, len(line))[:, None, None] * (1 + .12 * np.sin(np.arange(len(line)) * 2.1))[:, None, None]
        p = line[:, None] + (s[:, None] * np.cos(a)[None, :, None] + o[:, None] * np.sin(a)[None, :, None]) * r
        self.grid(p, np.array(colour), .02, ring=True)


def oak_sprig(q, leaves, L, turning=.05):
    """A twig from the lower edge of the picture; oak leaves stand together at its end. The picture is 1 wide, its middle (0, 0)."""
    m = Mesh()
    end = np.array([q.uniform(-.03, .03), .06 + q.uniform(-.03, .03), 0])
    start = np.array([q.uniform(-.08, .08), -.46, -.10])
    t = np.linspace(0, 1, 12)[:, None]
    line = start * (1 - t) + end * t + np.array([q.uniform(-.06, .06), 0, .04]) * np.sin(t * math.pi)
    m.twig(line, .008, .006)
    way = math.atan2(*(line[-1] - line[-4])[[1, 0]])
    side = q.choice((-1, 1))
    for i in range(leaves):  # one after the other along the twig, left and right in turn; the last three stand together at its tip
        k = i / (leaves - 1)
        tip = i >= leaves - 3
        at = line[-1] if tip else line[int(round(3 + 8 * (k * 1.25) ** .8))] if k * 1.25 < 1 else line[-2]
        a = way + ((i - leaves + 2) * .85 if tip else side * q.uniform(.75, 1.45)) + q.gauss(0, .14)
        side = -side
        pitch = q.uniform(-.55, .75)
        size = L * q.uniform(.80, 1.08) * (.80 + .20 * k)
        p, c, thr = oak_leaf(q, size, q.uniform(.92, 1.10), turning)
        p = turned(p, a, pitch, q.uniform(-.75, .75))
        stem = np.array([math.cos(a) * math.cos(pitch), math.sin(a) * math.cos(pitch), math.sin(pitch)])
        foot = at + stem * .035 + np.array([0, 0, .016 * i])
        m.twig([at, at + stem * .02, foot + stem * .01], .0045, .0035, (.10, .13, .04))
        m.grid(p + foot, c, thr)
    return m


def oak_branch(q, sprigs, L):
    """A branch with many leaves, for trees a little further off."""
    m = Mesh()
    line = np.array([[0, -.50, -.2], [.02, -.25, -.12], [-.01, 0, -.08], [.02, .2, -.05]])
    m.twig(line, .012, .006)
    for i in range(sprigs):
        a, r = i * 2.39996 + 1.2, .235 * math.sqrt((i + .3) / sprigs) * 1.35
        end = np.array([math.cos(a) * r, math.sin(a) * r + .02, .10 - .5 * r])
        m.twig([line[1 + i % 3], (line[1 + i % 3] + end) / 2 + [0, 0, .02], end], .007, .004)
        for j in range(5):
            b, pitch = a + (j * .618034 % 1 - .5) * 5.4, q.uniform(-.25, .55)
            p, c, t = oak_leaf(q, L * q.uniform(.85, 1.1), 1.05, 0)
            m.grid(turned(p, b, pitch, q.uniform(-.5, .5)) + end + [0, 0, .012 * (6 - j)], c, t)
    return m


def one_leaf(q, L, turning=.05):
    m = Mesh()
    p, c, t = oak_leaf(q, L, 1.05, turning)
    p = turned(p, math.pi / 2, .30, q.uniform(-.3, .3))
    m.grid(p + [0, -.47, 0], c, t)
    m.twig([[0, -.50, -.02], [0, -.485, -.01], [0, -.46, 0]], .010, .008, (.16, .19, .05))
    return m


def grass_tuft(q, blades=34):
    """Long grass that nobody mows: it stands round a trunk. Dark at its foot, so that the tree has a shadow where it meets the ground."""
    m = Mesh()
    for i in range(blades):
        x, tall, lean = float(np.clip(q.gauss(0, .17), -.38, .38)), q.uniform(.35, .80), q.gauss(0, .30)
        t = np.linspace(0, 1, 14)[:, None]
        mid = np.concatenate([x + (lean + x * .9) * t ** 1.8 * tall, -.49 + 1.5 * x * x + q.uniform(0, .10) + tall * t * (1 - .22 * abs(lean) * t), np.full_like(t, .02 * i) + .06 * t], 1)
        w = (.017 * q.uniform(.7, 1.3) * (1 - t ** 2.2) + .0015)
        side = np.concatenate([np.ones_like(t), -np.gradient(mid[:, 0])[:, None] / np.gradient(mid[:, 1])[:, None], np.full_like(t, q.uniform(-.6, .6))], 1)
        p = np.stack([mid - side * w, mid + side * w * .1 + [0, 0, .008], mid + side * w], 1)
        g = q.random()
        c = (np.array([.050, .135, .020]) * (1 - g) + np.array([.095, .205, .032]) * g) * (.42 + .66 * t ** .8)
        m.grid(p, np.repeat(c[:, None], 3, 1), .5)
    return m


def soil(q):
    """The ground under a tree from above: dark earth in the middle, short grass that grows out over it, ragged at the rim."""
    m = Mesh()
    a = np.linspace(0, math.tau, 40)
    r = np.linspace(0, 1, 9)[:, None] * (.15 + .03 * np.sin(a * 3 + 1) + .02 * np.sin(a * 7))[None]
    m.grid(np.stack([np.cos(a) * r, np.sin(a) * r, np.zeros_like(r)], -1), np.array([.055, .090, .020]) * (.30 + .80 * np.linspace(0, 1, 9)[:, None, None] ** 1.3) * np.ones((1, 40, 1)), .1)
    for i in range(520):
        b = q.uniform(0, math.tau)
        far = .07 + (.27 + .05 * math.sin(b * 3 + 1) + .03 * math.sin(b * 7)) * math.sqrt(q.random())
        out = np.array([math.cos(b), math.sin(b)])
        L, t = q.uniform(.05, .10), np.linspace(0, 1, 7)[:, None]
        way = unit2(out + np.array([q.gauss(0, .5), q.gauss(0, .5)]))
        mid = np.concatenate([out * far + way * t * L, .01 + .03 * np.sin(t * 2.4)], 1)
        side = np.array([-way[1], way[0], 0]) * (.0045 * (1 - t ** 2) + .0006)
        g = far / .40
        c = (np.array([.062, .110, .022]) * (1 - g) + np.array([.066, .160, .026]) * g) * (.6 + .5 * t) * q.uniform(.8, 1.15)
        m.grid(np.stack([mid - side, mid, mid + side], 1), np.repeat(c[:, None], 3, 1), .4)
    return m


def unit2(v):
    return v / np.linalg.norm(v)


PICTURES = {  # cell: how it is made. The leaf's size is the one the owner approved on 2026-12-25 ("Yes, looks right"): full twigs near by too
    0: lambda q: oak_branch(q, 8, .29), 1: lambda q: oak_branch(q, 9, .29), 2: lambda q: oak_branch(q, 7, .29), 3: lambda q: oak_sprig(q, 9, .42, .02),
    4: lambda q: oak_branch(q, 9, .29), 5: lambda q: oak_branch(q, 8, .29), 6: lambda q: oak_sprig(q, 10, .42, 0), 7: lambda q: oak_branch(q, 8, .29),
    8: lambda q: oak_branch(q, 9, .29), 9: lambda q: one_leaf(q, .92, 2.0), 10: lambda q: one_leaf(q, .92, 2.0), 11: lambda q: grass_tuft(q), 12: lambda q: grass_tuft(q, 24), 13: lambda q: soil(q),
}


# ------------------------------------------------------------------------------------------------------------ hanging strands
# tr_strands.png: 16 columns of 128 x 1024. Each is one thin twig that hangs, 2.56 units long and .32 wide, its tip at the lower edge.

TALL, SLIM = 2.56, .32


def strand(q, form):
    """One long twig of a willow (or birch) with single leaves on both sides, seen from the side as it hangs."""
    m = Mesh()
    t = np.linspace(0, 1, 70)[:, None]
    top, low = TALL / 2, -TALL / 2 + .10
    wave = .010 * np.sin(t * 17 + q.uniform(0, 6)) + .008 * np.sin(t * 31 + q.uniform(0, 6))
    line = np.concatenate([wave, top + (low - top) * t, .01 * np.sin(t * 23 + 1)], 1)
    m.twig(line, .0062 if form == 'willow' else .0044, .0020, (.155, .125, .045) if form == 'willow' else (.150, .105, .070))
    y, i = top - .01, 0
    while y > low:
        f = (top - y) / (top - low)
        at = np.array([np.interp(f, t[:, 0], line[:, 0]), y, 0])
        s = 1 if i % 2 else -1
        if form == 'willow':
            L = q.uniform(.130, .195) * (1 - .30 * f ** 3)
            open_ = q.uniform(.16, .50) if q.random() < .82 else q.uniform(.5, .90)  # away from the twig
            step = q.uniform(.015, .028)
            L = min(L, .142 / math.sin(open_))  # (it stays in the picture)
        else:
            L = q.uniform(.062, .104) * (1 - .2 * f ** 3)
            open_ = q.uniform(.15, 1.45)
            step = q.choice((q.uniform(.006, .016), q.uniform(.014, .030), q.uniform(.034, .058)))
            s = s if q.random() < .75 else -s
        p, c, th = small_leaf(q, L, form)
        if q.random() < .24:  # its pale side
            grey = c.mean(-1, keepdims=True)
            c = c * .35 + grey * np.array([1.02, 1.12, .78]) * .85
        roll = q.uniform(-1.0, 1.0)
        p = turned(p, -math.pi / 2 + s * open_, q.uniform(-.35, .35), roll)
        stalk = np.array([s * math.sin(open_), -math.cos(open_), 0]) * (.012 if form == 'willow' else q.uniform(.018, .055))
        if form == 'birch':
            m.twig([at, at + stalk * .6, at + stalk], .0022, .0016, (.16, .16, .05))
        m.grid(p + at + stalk + [0, 0, q.uniform(-.03, .05)], c * q.uniform(.72, 1.16), th)
        y -= step
        i += 1
    return m


def brush(q):
    """A twig of a Scots pine: needles in pairs all round it, stiff, a little forward, the bare reddish wood seen between them; a tuft at its tip."""
    m = Mesh()
    top, low = TALL / 2, -TALL / 2 + .135
    t = np.linspace(0, 1, 60)[:, None]
    line = np.concatenate([.006 * np.sin(t * 15 + q.uniform(0, 6)), top + (low - top) * t, .006 * np.sin(t * 21)], 1)
    m.twig(line, .0085, .0050, (.165, .092, .050))
    def needle(at, way, size, k):
        g = np.linspace(0, 1, 5)[:, None]
        mid = at + way * g * size + np.array([0, -.004, 0]) * g ** 2
        side = np.array([-way[1], way[0], 0]) / max(math.hypot(way[0], way[1]), .3)
        wide = side * (.0027 * (1 - g ** 5) + .0009)
        young = smooth(.80, 1, k) * q.uniform(0, .6)
        c = np.array([.105, .142, .044]) * (1 - young) + np.array([.180, .215, .062]) * young
        c = c * q.uniform(.60, 1.45) * (.62 + .48 * g)
        m.grid(np.stack([mid - wide, mid + [0, 0, .0015], mid + wide], 1), np.repeat(c[:, None], 3, 1), .34)
    end, i = low, 0
    while end < top:  # tuft after tuft: a ball of needles that open wide at the end of each year's wood, bare twig between them
        for j in range(230):
            y = end + .27 * q.random() ** 1.25
            a = i * 2.39996
            open_ = q.uniform(.0, 1.0) if y < end + .03 else q.uniform(.60, 1.35)
            way = np.array([math.sin(open_) * math.cos(a), -math.cos(open_), math.sin(open_) * math.sin(a)])
            k = np.clip((top - y) / (top - low), 0, 1)
            needle(np.array([np.interp(k, t[:, 0], line[:, 0]), y, 0]), way, min(q.uniform(.105, .160), .154 / max(abs(way[0]), .1)), 1 - (end - low) / 2.6)
            i += 1
        for j in range(14):  # a few old ones on the wood above it
            y, a, open_ = end + q.uniform(.14, .30), q.uniform(0, math.tau), q.uniform(.7, 1.2)
            way = np.array([math.sin(open_) * math.cos(a), -math.cos(open_), math.sin(open_) * math.sin(a)])
            k = np.clip((top - y) / (top - low), 0, 1)
            needle(np.array([np.interp(k, t[:, 0], line[:, 0]), y, 0]), way, q.uniform(.08, .12), 0)
        end += q.uniform(.33, .43)
    return m


def oak_twig(q):
    """A twig of an oak: small lobed leaves on short stalks, in bunches with a bit of bare wood between them."""
    m = Mesh()
    top, low = TALL / 2, -TALL / 2 + .12
    t = np.linspace(0, 1, 60)[:, None]
    line = np.concatenate([.012 * np.sin(t * 13 + q.uniform(0, 6)), top + (low - top) * t, .01 * np.sin(t * 19)], 1)
    m.twig(line, .0085, .0045, (.120, .098, .066))
    y, i = top, 0
    while y > low - .001:
        k = (top - y) / (top - low)
        at = np.array([np.interp(k, t[:, 0], line[:, 0]), y, 0])
        many = q.choice((1, 2, 2, 3)) if y - low > .03 else 6
        for j in range(many):
            s = 1 if (i + j) % 2 else -1
            a = -math.pi / 2 + s * (q.uniform(.35, 1.25) if y - low > .03 else q.uniform(.0, 1.25))
            L = min(q.uniform(.140, .205), .152 / max(abs(math.cos(a)), .3))
            p, c, th = oak_leaf(q, L, q.uniform(.92, 1.10), 0, .78)
            pitch = q.uniform(-.35, .45)
            p = turned(p, a, pitch, q.uniform(-.7, .7))
            stem = np.array([math.cos(a), math.sin(a), 0]) * .016
            m.twig([at, at + stem], .0028, .0020, (.12, .14, .05))
            m.grid(p + at + stem + [0, 0, q.uniform(-.03, .06)], (c * .72 + c.mean(-1, keepdims=True) * [.32, .34, .20]) * q.uniform(.62, 1.15), th)
        y -= q.uniform(.045, .100)
        i += many
    return m


STRANDS = {k: (lambda q: strand(q, 'willow')) if k < 5 else (lambda q: strand(q, 'birch')) if k < 9 else brush if k < 13 else oak_twig for k in range(16)}


def strand_sheet(out, only):
    names = [os.path.join(out, f) for f in ('tr_strands.png', 'tr_strands_nrm.png')]
    sheets = [np.array(Image.open(f).convert('RGBA')) if os.path.exists(f) else np.zeros((1024, 2048, 4), np.uint8) for f in names]
    for k in only:
        s = scene(1024 * 2, 40)
        s.render.resolution_x = 128 * 2
        s.camera.data.ortho_scale = TALL
        c, o, face, t, a = shot(s, STRANDS[k](random.Random('strand%d' % k)), out, 'strand%d' % k, 2)
        c, rest = spill(c, a), spill(np.concatenate([face[..., :2], t, o], -1), a)
        sheets[0][:, k * 128:k * 128 + 128] = np.clip(np.concatenate([srgb(c), a], -1) * 255 + .5, 0, 255)
        sheets[1][:, k * 128:k * 128 + 128] = np.clip(rest * 255 + .5, 0, 255)
        print('STRAND', k, 'covers %.2f' % a.mean(), flush=True)
    for f, sheet in zip(names, sheets):
        Image.fromarray(sheet).save(f)


# --------------------------------------------------------------------------------------------------------------- the camera

def scene(n, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.use_denoising, s.cycles.seed, s.cycles.max_bounces = samples, False, 7, 4
    s.render.resolution_x = s.render.resolution_y = n
    s.render.film_transparent = True
    s.view_settings.view_transform = 'Raw'
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'OPEN_EXR', 'RGBA'
    c = bpy.data.cameras.new('c')
    c.type, c.ortho_scale = 'ORTHO', 1.0
    o = bpy.data.objects.new('c', c)
    o.location = (0, 0, 5)
    s.collection.objects.link(o)
    s.camera = o
    w = bpy.data.worlds.new('w')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    s.world = w
    return s


def shoot(s, path):
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    a = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)[::-1]
    bpy.data.images.remove(im)
    os.remove(path)
    return a


def material(kind):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new('ShaderNodeOutputMaterial')
    if kind == 'colour':
        at, d = t.nodes.new('ShaderNodeAttribute'), t.nodes.new('ShaderNodeBsdfDiffuse')
        at.attribute_name = 'c'
        t.links.new(at.outputs['Color'], d.inputs['Color'])
        t.links.new(d.outputs[0], out.inputs['Surface'])
    elif kind == 'open':
        d = t.nodes.new('ShaderNodeBsdfDiffuse')
        d.inputs['Color'].default_value = (.5, .5, .5, 1)
        t.links.new(d.outputs[0], out.inputs['Surface'])
    else:
        e = t.nodes.new('ShaderNodeEmission')
        if kind == 'facing':
            g = t.nodes.new('ShaderNodeNewGeometry')
            v = t.nodes.new('ShaderNodeVectorMath')
            v.operation, v.inputs[1].default_value, v.inputs[2].default_value = 'MULTIPLY_ADD', (.5, .5, .5), (.5, .5, .5)
            t.links.new(g.outputs['Normal'], v.inputs[0])
            t.links.new(v.outputs[0], e.inputs['Color'])
        else:
            at = t.nodes.new('ShaderNodeAttribute')
            at.attribute_name = 't'
            t.links.new(at.outputs['Fac'], e.inputs['Color'])
        t.links.new(e.outputs[0], out.inputs['Surface'])
    return m


def smaller(a, k):
    return a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))


def picture(cell, tmp):
    return shot(scene(CELL * OVER, 48), PICTURES[cell](random.Random('leaf%d' % cell)), tmp, 'leaf_%d' % cell, OVER, .485)


def shot(s, m, tmp, name, over, room=None):
    """Colour, openness, facing, light-through and shape of what was modelled, each `over` times finer than needed and then made small."""
    p, f, c, t = np.concatenate(m.p), np.concatenate(m.f), np.concatenate(m.c), np.concatenate(m.t)
    if room and len(m.p) > 2:  # keep everything inside the picture
        p = p * min(1, room / np.abs(p[:, :2]).max())
    me = bpy.data.meshes.new('m')
    me.from_pydata(p.tolist(), [], f.tolist())
    a = me.attributes.new('c', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(np.float32).reshape(-1))
    a = me.attributes.new('t', 'FLOAT', 'POINT')
    a.data.foreach_set('value', t.astype(np.float32))
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new('m', me)
    s.collection.objects.link(o)
    got = {}
    for kind in ('colour', 'open', 'facing', 'through'):
        me.materials.clear()
        me.materials.append(material(kind))
        s.cycles.samples = 48 if kind in ('colour', 'open') else 8
        got[kind] = shoot(s, os.path.join(tmp, '%s_%s.exr' % (name, kind)))
    al = got['colour'][..., 3:]
    A = smaller(al, over)
    mean = lambda x: smaller(x[..., :3], over) / np.maximum(A, 1e-4)  # (the pictures come with their colour already times what they cover)
    return mean(got['colour']), mean(got['open'])[..., :1] * 2, mean(got['facing']), mean(got['through'])[..., :1], A


def spill(c, a, times=24):
    """Colour under the cut-out edge, so that small pictures have no dark rims."""
    c, w = c * (a > .35), (a > .35).astype(float)
    for _ in range(times):
        s, k = np.zeros_like(c), np.zeros_like(w)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s += np.roll(c * w, (dy, dx), (0, 1))
            k += np.roll(w, (dy, dx), (0, 1))
        new = (w < .5) & (k > 0)
        c = np.where(new, s / np.maximum(k, 1e-6), c)
        w = np.where(new, 1, w)
    mid = (c * w).sum((0, 1)) / max(w.sum(), 1)
    return np.where(w > .5, c, mid)


def bark(kind='oak', n=512):
    """Bark that repeats: long plates with deep, crooked furrows between them (pine: broad reddish plates; birch: white skin with dark dashes and
    old scars). Colour; the way it faces + how open it lies."""
    r = np.random.default_rng({'oak': 5, 'pine': 8, 'birch': 11, 'willow': 14}[kind])
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f, f)

    def cloud(low, high, stretch=1.0, power=1.6):  # noise that repeats
        k = np.hypot(fx, fy * stretch)
        a = np.where((k >= low) & (k <= high), 1 / np.maximum(k, 1) ** power, 0) * np.exp(2j * np.pi * r.random((n, n)))
        v = np.fft.ifft2(a).real
        return v / v.std()
    gx, gy = (np.arange(n) + .5) / n, (np.arange(n) + .5) / n
    X, Y = np.meshgrid(gx, gy)
    X, Y = X + .012 * cloud(2, 9) + .008 * cloud(9, 40), Y + .02 * cloud(1, 6)
    wide, high = {'oak': (13, 2), 'pine': (8, 4), 'birch': (5, 2), 'willow': (17, 2)}[kind]  # plates in one picture
    pts = [((i + r.uniform(.1, .9)) / wide, (j + (i % 2) * .5 + r.uniform(-.3, .3)) / high) for i in range(wide) for j in range(high)]
    d = np.full((2, n, n), 9.0)
    for x, y in pts:
        dx, dy = (X - x + .5) % 1 - .5, (Y - y + .5) % 1 - .5
        e = np.hypot(dx * wide, dy * high * .92)
        d[1] = np.minimum(np.maximum(d[0], e), d[1])
        d[0] = np.minimum(d[0], e)
    gap = d[1] - d[0] + .05 * cloud(8, 60, 1.8)
    h = smooth(.02, .42, gap) ** .7
    h = h * (.80 + .07 * cloud(2, 14, 2.2)) + .055 * cloud(12, 130, 4.5, 1.1) * h + .02 * cloud(40, 200, 1, .8)
    crack = smooth(1.5, 2.3, cloud(6, 40, .35, 1.2)) * .14  # short cracks across a plate
    h = np.clip(h - crack, 0, 1.2)
    b = lambda v, w: np.fft.ifft2(np.fft.fft2(v) * np.exp(-2 * (np.pi * np.hypot(fx, fy) * w / n) ** 2)).real
    deep = .058 * n
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * deep, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * deep
    nr = np.stack([-gx, gy, np.ones_like(h)], -1)
    nr /= np.linalg.norm(nr, axis=-1, keepdims=True)
    o = np.clip(.62 + 1.1 * (h - b(h, 14)) + .5 * (h - b(h, 4)), .55, 1)
    t = np.clip(h, 0, 1)[..., None]
    c = np.array([.185, .136, .094]) * (1 - t) + np.array([.330, .258, .182]) * t
    c = c * (1 + .07 * cloud(2, 12))[..., None] * (1 + .10 * cloud(20, 160, 4.0, .8))[..., None]
    if kind == 'pine':  # brown grey below its flakes, red where they have come off
        c = (np.array([.072, .048, .034]) * (1 - t) + np.array([.250, .172, .118]) * t) * (1 + .13 * cloud(3, 16))[..., None] * (1 + .10 * cloud(20, 160, 3.0, .8))[..., None]
    if kind == 'willow':  # thick cords with deep, dark furrows that part and meet again
        t = smooth(.10, .85, np.clip(h, 0, 1))[..., None]
        c = (np.array([.092, .071, .052]) * (1 - t) + np.array([.290, .232, .172]) * t) * (1 + .12 * cloud(3, 20, 3.0))[..., None] * (1 + .14 * cloud(20, 160, 4.0, .8))[..., None]
        nr = np.stack([-gx * 1.25, gy * 1.25, np.ones_like(h)], -1)
        nr /= np.linalg.norm(nr, axis=-1, keepdims=True)
    if kind == 'birch':
        dash = np.zeros((n, n))
        for i in range(80):
            x, y, w, e = r.random(), r.random(), r.uniform(.04, .17), r.uniform(.0045, .0125)
            dx, dy = (X - x + .5) % 1 - .5, (Y - y + .5) % 1 - .5
            dash = np.maximum(dash, np.exp(-(dx / w) ** 4 - (dy / e) ** 2) * r.uniform(.5, 1))
        scar = np.zeros((n, n))
        for i in range(7):  # where a bough was: a dark bow with a wide foot
            x, y, w, e = r.random(), r.random(), r.uniform(.08, .16), r.uniform(.030, .055)
            dx, dy = (X - x + .5) % 1 - .5, (Y - y + .5) % 1 - .5
            scar = np.maximum(scar, np.exp(-((dx / w) ** 2 + ((dy + 1.6 * dx * dx / w) / e) ** 2) ** 1.5))
        rough = smooth(1.0, 2.0, cloud(3, 14, .8))
        black = np.clip(np.maximum(np.maximum(dash, scar), rough * .55) * (1 + .25 * cloud(10, 80)), 0, 1)
        h = .75 + .035 * cloud(3, 40, 1 / 3.0, 1.2) - .30 * black
        c = np.array([.600, .575, .520]) * (1 + .06 * cloud(2, 12) + .05 * cloud(20, 120, .25, .9))[..., None]
        c = c * (1 - .93 * black[..., None]) + np.array([.030, .024, .020]) * black[..., None]
        d = .035 * n
        gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * d, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * d
        nr = np.stack([-gx, gy, np.ones_like(h)], -1)
        nr /= np.linalg.norm(nr, axis=-1, keepdims=True)
        o = np.clip(1 - .35 * black, .6, 1)
    moss = (smooth(.7, 1.8, cloud(2, 10)) * smooth(.45, .9, h) * {'oak': .55, 'pine': .25, 'birch': .0, 'willow': .30}[kind])[..., None]
    c = c * (1 - moss) + np.array([.085, .115, .035]) * moss
    return np.concatenate([srgb(c), h[..., None]], -1), np.concatenate([nr[..., :2] * .5 + .5, o[..., None], np.ones((n, n, 1))], -1)


def banded(kinds=('oak', 'pine', 'birch', 'willow'), n=512, rim=16):
    """The barks one above the other. Each repeats on 480 of its 512 rows, with 16 more of itself above and below, so that none bleeds into the next."""
    out = [[], []]
    for kind in kinds:
        for k, a in enumerate(bark(kind)):
            im = np.stack([at_rows(a[..., i], n - 2 * rim) for i in range(3)], -1)
            out[k].append(np.concatenate([im[-rim:], im, im[:rim]]))
    return [np.concatenate(o) for o in out]


def at_rows(a, rows):
    """The same repeating picture with fewer rows."""
    n = len(a)
    f = np.fft.fft(a, axis=0)
    keep = np.concatenate([f[:rows // 2], f[n - rows // 2:]])
    return np.fft.ifft(keep, axis=0).real * rows / n


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a < .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def main():
    only = [int(c) for a in sys.argv[1:] if a.startswith('--only=') for c in a[7:].split(',')] or list(PICTURES)
    out = next((a[6:] for a in sys.argv[1:] if a.startswith('--out=')), OUT)
    hang = next((a[10:] for a in sys.argv[1:] if a.startswith('--strands')), None)
    if hang is not None:
        return strand_sheet(out, [int(c) for c in hang.split(',')] if hang else list(STRANDS))
    names = [os.path.join(out, f) for f in ('tr_sprigs.png', 'tr_sprigs_nrm.png')]
    sheets = [np.zeros((CELL * ROWS, CELL * 4, 4), np.uint8) for _ in names]
    for f, sheet in zip(names, sheets):
        if len(only) < len(PICTURES) and os.path.exists(f):
            old = np.array(Image.open(f).convert('RGBA'))
            sheet[:len(old)] = old
    for cell in only:
        c, o, face, t, a = picture(cell, out)
        c, rest = spill(c, a), spill(np.concatenate([face[..., :2], t, o], -1), a)
        y, x = cell // 4 * CELL, cell % 4 * CELL
        sheets[0][y:y + CELL, x:x + CELL] = np.clip(np.concatenate([srgb(c), a], -1) * 255 + .5, 0, 255)
        sheets[1][y:y + CELL, x:x + CELL] = np.clip(rest * 255 + .5, 0, 255)
        print('LEAVES', cell, 'covers %.2f' % a.mean(), flush=True)
    for f, s in zip(names, sheets):
        Image.fromarray(s).save(f)
    for f, a in zip(('tr_bark.png', 'tr_bark_nrm.png'), banded()):
        Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8)[..., :3]).save(os.path.join(out, f))


main()
