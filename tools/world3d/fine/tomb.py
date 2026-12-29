"""Crypt pieces sculpted after the owner's picture (3d assets/neon/crypt_ref_1.jpg), in place of the plain ones of pieces/crypt.py (his word of 28 December 2026). First the four samples:
a tomb with a knight lying on it, the hooded angel, a pillar of clustered shafts, a wall with a deep arch. Life size; the front to -y."""
import math
import numpy as np
from shapes import *
import shapes
from home import V, at, rot, lay, poses
from small import sculpt, ell, pill, block, blend, cut, mixc, soft

TAU = math.tau


class Stones:
    """Hewn blocks: each with its own size, set and tone, its edges broken; between them the joint lies back."""
    def __init__(self, seed):
        self.g, self.b = np.random.default_rng(seed), []

    def add(self, c, h, r=.018, m=None, tone=0.0, rough=1.0):
        g = self.g
        t = rot('z', g.normal(0, .9)) @ rot('x', g.normal(0, .7)) @ rot('y', g.normal(0, .5))
        self.b.append((V(*c) + g.normal(0, .004, 3), V(*h) - .005, r * g.uniform(.8, 1.5), t if m is None else m @ t, tone + g.uniform(-.28, .28), g.uniform(0, 50), rough))

    def row(self, x0, x1, z0, h, y, d, wide=.30):
        """A course from x0 to x1 of stones about so wide."""
        n = max(1, round((x1 - x0) / wide))
        w = self.g.uniform(.72, 1.3, n)
        e = x0 + np.concatenate([[0], np.cumsum(w / w.sum())]) * (x1 - x0)
        for a, b in zip(e, e[1:]):
            self.add(((a + b) / 2, y + self.g.normal(0, .006), z0 + h / 2), ((b - a) / 2, d / 2, h / 2))

    def far(self, q, which=False):
        best, who = np.full(len(q), 9.), np.zeros(len(q), int)
        for i, (c, h, r, m, _, s, k) in enumerate(self.b):
            near = np.abs((q - c) @ m)
            near = np.where((near < h + .06).all(1))[0]
            if not len(near):
                continue
            p = q[near]
            u = (p - c) @ m
            d = block(p, c, h, r, m)
            e = np.sort(np.abs(u) / h, 1)[:, 1]  # near an edge
            d += k * (.010 * noise(p * 9 + s) + .004 * noise(p * 31 + s)) + k * .040 * np.clip(noise(p * 11 + s * 2) - .30, 0, 1) * np.clip(e * 2 - 1.1, 0, 1)
            d += k * .010 * np.clip(noise(p * V(26, 26, 7) + s) - .35, 0, 1)
            w = d < best[near]
            best[near[w]], who[near[w]] = d[w], i
        return who if which else best

    def light(self, back=True):
        """Every stone as a block with broken upper edges; what lies on its bed or in the wall behind is left out."""
        for c, h, r, m, _, _, _ in self.b:
            e = min(.014, h.min() * .3)
            k = np.array([(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float)
            v = np.concatenate([k * h * (1, 1, 1) - k * (0, 0, 1) * (k[:, 2:] > 0) * e, (k[4:] * (h - (e, e, 0)))]) @ m.T + c
            f = [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)] + [[4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i] for i in range(4)] + [[8, 9, 10, 11]]
            if c[2] - h[2] > .12:
                f.append([3, 2, 1, 0])
            if not back:
                f = [q for q in f if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] < .6 * np.linalg.norm(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]))]
            low(v, f, False)

    def par(self, v, extra=0.0):
        t = np.array([b[4] for b in self.b])[self.far(v, True)]
        o = np.zeros((len(v), 4))
        o[:, 0], o[:, 3] = t + extra, .6
        return o


def plain(tone=0.0):
    return (tone, 0, 0, .5)


def skull(c, s, m=None):
    m = np.eye(3) if m is None else m

    def f(q):
        p = (q - V(*c)) @ m / s
        d = blend(ell(p, (0, .02, .02), (.078, .096, .078)), ell(p, (0, -.052, -.040), (.052, .046, .050)), k=.03)
        d = blend(d, ell(p, (.045, -.045, -.018), (.022, .030, .013)), ell(p, (-.045, -.045, -.018), (.022, .030, .013)), k=.012)
        for x in (-.030, .030):
            d = cut(d, ell(p, (x, -.088, -.006), (.021, .024, .019)), .008)
        d = cut(d, ell(p, (0, -.100, -.034), (.010, .018, .015)), .006)
        d = d + .003 * (np.abs(np.sin(p[:, 0] * 230)) < .25) * (p[:, 2] < -.060) * (p[:, 1] < -.05)
        return d * s
    return f


# ---- the tomb ---------------------------------------------------------------------------------------------------------------------
def chest(q):
    """The stone chest: a moulded foot, an arcade of pointed niches with little mourners along its sides, a moulded rim."""
    x, y, z = np.abs(q[:, 0]), np.abs(q[:, 1]), q[:, 2]
    prof = np.interp(z, [0, .055, .075, .10, .115, .135, .155, .475, .49, .515, .53, .565, .585, .60], [.115, .115, .098, .092, .070, .050, .030, .030, .042, .050, .085, .092, .080, .078])
    d = np.maximum(np.maximum(x - .52 - prof, y - .235 - prof), z - .60) * .75
    d = np.maximum(d, -z)

    def niches(u, out, n, w):
        p = (u / w + .5 * (n % 2 == 0)) % 1 - .5 if n % 2 == 0 else (u / w + .5) % 1 - .5
        p = p * w
        on = np.abs(u) < n * w / 2
        h = z - .175
        r = w * .40
        arch = np.maximum(np.hypot(np.abs(p) + r * .5, np.maximum(h - .165, 0)) - r * 1.5, np.where(h < .165, np.abs(p) - r, -9))
        arch = np.maximum(arch, -h)
        deep = .040 * soft(-arch, 0, .014) - .012 * np.exp(-((arch - .011) / .007) ** 2)
        man = np.min([np.hypot(p / .9, (h - .185)) - .021, np.maximum(np.abs(p) - .018 - .030 * soft(.17 - h, 0, .17), np.abs(h - .08) - .085)], axis=0)
        deep = deep - .030 * soft(-man, -.006, .008) * (1 + .25 * np.sin(p * 260))
        return deep * on * soft(-np.abs(out - .03), -.05, -.03)
    side = niches(q[:, 0], y - .235, 6, .168)
    end = niches(q[:, 1], x - .52, 3, .150)
    long_ = (y - .235) > (x - .52)
    return d + np.where(long_, side, end) + .004 * noise(q * 14) + .0025 * noise(q * 40) + .030 * np.clip(noise(q * 9 + 4) - .42, 0, 1)


def knight(q):
    """A knight in stone, hands folded over his sword, a cloak under him, a hound at his feet."""
    o = q - V(0, 0, .66)
    x, y, z = o.T
    a = np.abs(y)
    d = ell(o, (.02, 0, .045), (.21, .105, .080))  # chest in its coat
    d = blend(d, ell(o, (.20, 0, .03), (.17, .100, .062)), k=.05)
    skirt = np.maximum(np.abs(x - .26) - .13, (np.hypot(y / 1.35, z + .02) - (.075 + .10 * np.clip(x - .13, 0, .3)))) + .0075 * np.sin(np.arctan2(z + .02, y) * 15)
    d = blend(d, skirt, k=.03)
    for s in (-1, 1):
        d = blend(d, pill(o, (.30, .040 * s, .030), (.42, .046 * s, .040), .038, .036), pill(o, (.42, .046 * s, .040), (.545, .042 * s, .024), .038, .024), k=.018)
        d = blend(d, ell(o, (.415, .046 * s, .062), (.030, .030, .020)), ell(o, (.565, .050 * s, .050), (.026, .021, .046)), k=.012)
        d = blend(d, ell(o, (-.145, .112 * s, .050), (.062, .050, .052)), k=.02)  # shoulder plates
        d = blend(d, pill(o, (-.13, .125 * s, .040), (.03, .150 * s, .038), .034, .030), pill(o, (.03, .150 * s, .038), (.018, .020 * s, .128), .029, .022), k=.014)
        d = blend(d, ell(o, (.030, .150 * s, .042), (.032, .028, .030)), k=.010)
    d = blend(d, pill(o, (.005, 0, .128), (-.045, 0, .150), .024, .014), k=.012)
    head = blend(ell(o, (-.275, 0, .070), (.072, .055, .060)), ell(o, (-.232, 0, .078), (.034, .037, .048)), k=.02)
    head = blend(head, ell(o, (-.255, 0, .130), (.022, .009, .012)), ell(o, (-.212, 0, .112), (.022, .021, .018)), k=.010)  # nose, beard
    hood = np.maximum(ell(o, (-.265, 0, .052), (.102, .077, .080)), -ell(o, (-.245, 0, .118), (.062, .043, .060)))
    d = blend(d, head, k=.010)
    d = blend(d, hood + .0018 * np.sin(x * 420) * np.sin(y * 420), k=.012)
    d = blend(d, ell(o, (-.19, 0, .040), (.075, .115, .045)) + .0018 * np.sin(x * 420) * np.sin(y * 420), k=.02)
    d = d + .0030 * np.sin(x * 190) * soft(-np.abs(x - .02), -.10, -.05) * (a > .11)  # mail on the arms
    d = d - .006 * (np.abs(z - .10 + .0 * x) < 9) * np.exp(-((x - .125) / .010) ** 2) * (a < .13)  # belt
    sword = np.minimum(np.maximum(block(o, (.23, 0, .098), (.235, .017, .010), .004), -9), np.minimum(block(o, (.005, 0, .112), (.012, .068, .011), .006), np.minimum(pill(o, (-.005, 0, .118), (-.075, 0, .150), .010), ell(o, (-.088, 0, .156), (.017, .017, .017)))))
    sword = sword - .004 * np.exp(-(y / .004) ** 2) * (x > .02)
    d = np.minimum(d, sword)
    pillow = (np.maximum(np.abs(x + .285) / .095, np.abs(y) / .135) ** 1.0 - 1) * .09
    pillow = blend(np.maximum(pillow, np.abs(z + .012) - .034 * (1 - .35 * np.clip(np.abs(y) / .135, 0, 1) ** 2)), ell(o, (-.19, .128, -.01), (.018, .018, .018)), ell(o, (-.19, -.128, -.01), (.018, .018, .018)), ell(o, (-.375, .128, -.01), (.018, .018, .018)), ell(o, (-.375, -.128, -.01), (.018, .018, .018)), k=.012)
    d = blend(d, pillow, k=.008)
    dog = blend(ell(o, (.600, 0, .012), (.040, .085, .042)), ell(o, (.588, .085, .036), (.034, .034, .030)), ell(o, (.567, .108, .028), (.022, .016, .014)), ell(o, (.602, -.08, .020), (.034, .036, .036)), k=.02)
    d = blend(d, dog, k=.008)
    cloak = np.maximum(np.abs(x - .12) - .42, np.abs(y) - .165 + .012 * np.sin(x * 30)) + .0
    cloak = np.maximum(cloak, np.abs(z + .034) - .014 - .007 * np.sin(y * 85 + 2 * np.sin(x * 9)))
    return blend(d, cloak, k=.015)


def lid(q):
    p = q - V(0, 0, .625)
    s = np.abs(p[:, 2])
    grow = np.interp(p[:, 2], [-.028, -.015, .0, .012, .028], [.0, .012, .014, .004, -.012])
    d = np.maximum(np.maximum(np.abs(p[:, 0]) - .645 - grow, np.abs(p[:, 1]) - .340 - grow), s - .027) * .8
    e = np.minimum(.645 - np.abs(p[:, 0]), .340 - np.abs(p[:, 1]))
    d = d - .006 * np.exp(-((e - .070) / .009) ** 2) * (p[:, 2] > 0) + .004 * np.exp(-((e - .038) / .007) ** 2) * (p[:, 2] > 0)
    ink = (np.sin(q[:, 0] * 150) * np.sin(q[:, 0] * 61 + 1) + .8 * np.sin(q[:, 0] * 97)) > .35  # letters round the rim
    d = d + .004 * ink * (np.abs(e - .038) < .011) * (p[:, 2] > 0)
    return d + .004 * noise(q * 12) + .045 * np.clip(noise(q * 7 + 8) - .40, 0, 1) * soft(-e, -.06, .0)


def sarcophagus():
    S = Stones(4)
    for a, b in ((-.72, -.24), (-.24, .22), (.22, .72)):
        for y in (-.21, .21):
            S.add(((a + b) / 2, y, .035), ((b - a) / 2, .21, .035), r=.014)
    sculpt(S.far, (-.80, -.48, -.01), (.80, .48, .11), 'slate', S.par, 0, .009)
    S.light()
    with at((0, 0, .068)):
        sculpt(chest, (-.68, -.40, -.01), (.68, .40, .63), 'carved', plain(-.05), 520, .0065)
        sculpt(lid, (-.72, -.42, .58), (.72, .42, .68), 'carved', plain(.05), 130, .006)
        sculpt(knight, (-.42, -.24, .60), (.68, .24, .86), 'effigy', plain(.15), 900, .0048)


# ---- the angel --------------------------------------------------------------------------------------------------------------------
def angel():
    """The hooded angel: a robe in long folds, wide sleeves, open hands, great folded wings of real feathers, on a stepped stand with a carved band."""
    S = Stones(9)
    for x in (-.21, .21):
        for y in (-.21, .21):
            S.add((x, y, .055), (.205, .205, .055), r=.020)
    sculpt(S.far, (-.46, -.46, -.01), (.46, .46, .13), 'slate', S.par, 0, .010)
    S.light()

    def stand(q):
        z = q[:, 2]
        prof = np.interp(z, [.11, .15, .17, .19, .21, .35, .365, .38, .405, .42], [.300, .300, .280, .285, .245, .240, .262, .285, .290, .280])
        m = np.maximum(np.abs(q[:, 0]), np.abs(q[:, 1]))
        d = np.maximum(m - prof, np.abs(z - .265) - .155) * .8
        u = np.where(np.abs(q[:, 0]) > np.abs(q[:, 1]), q[:, 1], q[:, 0])
        quat = np.hypot(((u + .055) % .11) - .055, z - .28)
        d = d + .014 * soft(-np.abs(quat - .030), -.012, -.004) * (np.abs(u) < .205) * (np.abs(z - .28) < .05)
        return d + .004 * noise(q * 13) + .035 * np.clip(noise(q * 8 + 3) - .42, 0, 1)
    sculpt(stand, (-.34, -.34, .09), (.34, .34, .44), 'carved', plain(-.05), 170, .0075)

    def robe(q):
        o = q - V(0, 0, .42)
        x, y, z = o.T
        a = np.arctan2(y, x)
        t = np.clip(z / 1.0, 0, 1)
        rx = np.interp(t, [0, .06, .30, .55, .74, .86, .95], [.235, .215, .165, .125, .140, .150, .075])
        ry = np.interp(t, [0, .06, .30, .55, .74, .86, .95], [.200, .180, .135, .100, .100, .095, .070])
        r = np.hypot(x / rx, y / ry)
        fold_ = np.sin(a * 11 + 1.3 * np.sin(t * 5) + .7 * np.sin(a * 3)) * .5 + .28 * np.sin(a * 23 + 2 * t)
        amp = np.interp(t, [0, .3, .60, .74, 1], [.028, .020, .009, .004, 0])
        d = np.maximum((r - 1) * .11 + fold_ * amp, np.maximum(-z, z - .95))
        d = blend(d, ell(o, (0, .01, .85), (.165, .085, .075)), k=.04)
        for s in (-1, 1):  # sleeves, wide at the wrist and hanging
            d = blend(d, pill(o, (.145 * s, 0, .845), (.205 * s, -.050, .640), .056, .052), k=.03)
            d = blend(d, pill(o, (.205 * s, -.050, .640), (.190 * s, -.190, .600), .050, .055), k=.025)
            hang = np.maximum(np.abs(y + .125 - .10 * (z - .5)) - (.075 - .10 * np.clip(.60 - z, 0, .4)), np.maximum(z - .62, .385 - z))
            hang = np.maximum(hang, np.abs(x - .195 * s) - .020 - .008 * np.sin(y * 70 + z * 20))
            d = blend(d, hang, k=.022)
            d = cut(d, ell(o, (.188 * s, -.250, .592), (.032, .055, .036)), .012)
            palm = blend(ell(o, (.186 * s, -.262, .588), (.026, .040, .013)), pill(o, (.180 * s, -.285, .588), (.172 * s, -.345, .580), .0085, .006), pill(o, (.195 * s, -.285, .588), (.196 * s, -.345, .576), .0085, .006), pill(o, (.163 * s, -.262, .592), (.143 * s, -.300, .600), .0085, .006), k=.008)
            d = np.minimum(d, palm)
        d = d - .010 * np.exp(-((z - .555) / .016) ** 2) * (r < 1.4)  # girdle
        cord = np.min([pill(o, (.03, -.116, .55), (.045, -.150, .22), .009, .012), pill(o, (.012, -.116, .55), (.010, -.150, .28), .009, .012)], axis=0) - .002 * np.sin(z * 260)
        d = np.minimum(d, cord)
        hood = ell(o, (0, .020, 1.045), (.098, .108, .125))
        hood = blend(hood, ell(o, (0, .070, 1.075), (.060, .080, .070)), k=.09)
        hood = np.maximum(hood, -ell(o, (0, -.095, 1.028), (.056, .092, .080)))
        hood = blend(hood, ell(o, (0, -.01, .930), (.135, .105, .050)) + .004 * np.sin(a * 9), k=.04)
        d = blend(d, hood, k=.02)
        face = blend(ell(o, (0, -.030, 1.035), (.046, .052, .066)), ell(o, (0, -.050, .990), (.026, .030, .026)), k=.02)
        face = blend(face, ell(o, (0, -.086, 1.028), (.009, .014, .020)), k=.012)
        for s in (-1, 1):
            face = cut(face, ell(o, (.019 * s, -.084, 1.045), (.013, .012, .008)), .008)
        return np.minimum(d, face)
    sculpt(robe, (-.30, -.39, .41), (.30, .24, 1.62), 'effigy', plain(.10), 1300, .0062)

    def wing(q):
        """Folded behind him: the bend above his shoulder, three rows of feathers, the long ones down to the hem."""
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        best = np.full(len(q), 9.)
        plane = .135 + .20 * np.clip(x - .06, 0, 1) - .10 * np.clip(1.2 - z, 0, 1) * np.clip(x, 0, .3)
        for row, (n, L0, L1, w, off) in enumerate(((9, .80, .42, .030, .012), (8, .44, .30, .026, .0), (7, .22, .17, .023, -.012))):
            for i in range(n):
                k = i / (n - 1)
                p0 = V(.07 + .235 * k ** .85, 0, 1.36 + .16 * math.sin(k * 2.2) - .03 * row - .16 * k ** 3)
                L = L0 + (L1 - L0) * (1 - k) * .75
                e = V(-.10 + .10 * k, 0, -1)
                e = e / np.linalg.norm(e)
                s = V(-e[2], 0, e[0])
                u = (x - p0[0]) * e[0] + (z - p0[2]) * e[2]
                v = (x - p0[0]) * s[0] + (z - p0[2]) * s[2]
                t = np.clip(u / L, 0, 1)
                half = w * np.sqrt(np.clip(1 - np.clip(t * 1.15 - .15, 0, 1) ** 4, 0, 1)) + .002
                flat_ = np.maximum(np.abs(v) - half, np.maximum(-u - .02, u - L))
                rib = .0035 * np.exp(-(v / .004) ** 2) - .0016 * np.sin((u * 1.2 - np.abs(v)) * 330)
                dy = np.abs(y - plane - off - .004 * (i % 2) + .10 * (v / .1) ** 2) - .010 - rib
                best = np.minimum(best, np.maximum(flat_ * .8, dy))
        arm = np.min([pill(q * V(0, 1, 1) + np.outer(x, V(1, 0, 0)), a, b, r0, r1) for a, b, r0, r1 in (((.05, .10, 1.22), (.12, .15, 1.44), .040, .040), ((.12, .15, 1.44), (.235, .185, 1.475), .040, .034), ((.235, .185, 1.475), (.315, .20, 1.36), .034, .022))], axis=0)
        arm = arm + .004 * np.sin(z * 120) * np.sin(x * 120)
        return blend(best, arm, k=.014)
    sculpt(wing, (-.37, .05, .50), (.37, .27, 1.55), 'effigy', plain(.0), 620, .0060)


# ---- pillar and wall --------------------------------------------------------------------------------------------------------------
def pillar():
    """Four shafts bound together, in drums, on a moulded foot; a capital with stiff leaves under a square slab."""
    S = Stones(21)
    for x in (-.155, .155):
        for y in (-.155, .155):
            S.add((x, y, .06), (.155, .155, .06), r=.018)
    sculpt(S.far, (-.36, -.36, -.01), (.36, .36, .14), 'slate', S.par, 0, .009)
    S.light()
    Z = [.115, .135, .165, .18, .20, .225, .245, .26]
    g = np.random.default_rng(3)
    cuts_ = [.265, .50, .72, .95, 1.17]
    tones = g.uniform(-.25, .25, 8)

    def shaft(q):
        x, y, z = q.T
        a = np.arctan2(y, x)
        four = np.min([np.hypot(np.abs(x) - .092, np.abs(y) - .092) - .078, np.maximum(np.abs(x), np.abs(y)) - .125], axis=0)
        wide = np.interp(z, Z, [.105, .105, .080, .085, .045, .055, .030, .0]) * (z < .27)
        neck = .020 * np.exp(-((z - 1.185) / .012) ** 2)
        d = four - wide - neck
        t = np.clip((z - 1.20) / .16, 0, 1)
        bell = np.maximum(np.maximum(np.abs(x), np.abs(y)) - (.150 + .100 * t ** 1.6), np.abs(z - 1.285) - .090)
        for lift, n, ph, hi in ((.0, 8, 0, .085), (.06, 8, math.pi / 8, .150)):  # two rows of leaves that curl at the tip
            u = ((a + ph) / TAU * n + .5) % 1 - .5
            s = np.clip((z - 1.20) / hi, 0, 1.1)
            w = .36 * np.sqrt(np.clip(1 - s ** 3, 0, 1))
            leaf = (np.abs(u) < w) * (s < 1.02) * (z > 1.195)
            bell = bell - leaf * (.012 + .034 * s ** 2.4) * soft(w - np.abs(u), 0, .10) + leaf * .010 * np.exp(-(u / .035) ** 2)
        d = np.minimum(np.where(z < 1.205, d, 9), bell)
        slab = np.maximum(np.maximum(np.abs(x), np.abs(y)) - np.interp(z, [1.355, 1.375, 1.39, 1.41, 1.46, 1.475], [.250, .262, .250, .278, .278, .266]), np.abs(z - 1.418) - .060)
        d = np.minimum(d, slab)
        for c in cuts_:
            d = d + .013 * np.exp(-((z - c + .003 * np.sin(a * 3)) / .006) ** 2)
        d = np.maximum(d, .11 - z)
        return d * .85 + .005 * noise(q * 11) + .002 * noise(q * 38) + .060 * np.clip(noise(q * 7 + 1) - .38, 0, 1)

    def par(v):
        o = np.zeros((len(v), 4))
        o[:, 0], o[:, 3] = tones[np.searchsorted(cuts_, v[:, 2])], .5
        return o
    sculpt(shaft, (-.34, -.34, .09), (.34, .34, 1.50), 'carved', par, 900, .0075)


def alcove(inside='shrine'):
    """A pier on each side with moulded foot and capital, an arch of two rings with a carved keystone, a deep niche with a step, a skull and burnt-down candles; rough courses above."""
    S = Stones(33)
    T_ = 1.72
    for s in (-1, 1):
        S.add((s * .425, -.045, .075), (.120, .250, .075), r=.020)
        S.add((s * .425, -.040, .185), (.105, .232, .035), r=.012)
        z = .22
        for h in (.20, .235, .19, .215):
            S.add((s * .425, -.030, z + h / 2), (.090, .210, h / 2), r=.014)
            z += h
        S.add((s * .425, -.042, z + .025), (.105, .228, .025), r=.010)
        S.add((s * .425, -.052, z + .075), (.122, .245, .028), r=.012)
    z0 = 1.165
    n = 11
    for i in range(n):  # the outer ring
        a = math.pi * (i + .5) / n
        key = i == n // 2
        r = .400 + (.025 if key else 0)
        m = rot('y', 90 - math.degrees(a))
        S.add((math.cos(a) * r, -.035 - .03 * key, z0 - .02 + math.sin(a) * r * .92), (.056 if not key else .066, .205 + .03 * key, .068 + .03 * key), r=.012, m=m)
    for row, (z, h) in enumerate(((.0, .15), (.15, .17), (.32, .16), (.48, .18), (.66, .17), (.83, .16), (.99, .17), (1.16, .17), (1.33, .16))):  # the back of the niche
        S.row(-.36, .36, z, h, .175, .09, .24)
    for z, h, x0 in ((1.27, .15, .36), (1.42, .13, .24)):
        for s in (-1, 1):
            a, b = sorted((s * x0, s * .525))
            S.row(a, b, z, h, .0, .40, .20)
    S.row(-.525, .525, 1.585, .115, -.005, .43, .27)
    for x, w, h in ((-.36, .15, .055), (.10, .13, .045), (.40, .11, .070)):
        S.add((x, .02, T_ + h - .01), (w, .19, h), r=.020)
    S.add((-.145, -.02, .055), (.140, .185, .055), r=.018), S.add((.150, -.02, .055), (.140, .185, .055), r=.018)
    if inside == 'shrine':
        S.add((0, .02, .150), (.255, .135, .040), r=.014)
    if inside == 'bones':  # three shelves
        for z in (.46, .80, 1.12):
            S.add((0, .02, z), (.300, .150, .026), r=.010, tone=.1)
    S.add((0, .135, .80), (.36, .02, .70), r=.01, tone=-.5)
    face = lambda q: np.maximum(S.far(q), .0 - q[:, 2])

    def ring(q):
        """The moulded inner arch: a round, a hollow, a round."""
        r = np.hypot(q[:, 0], (q[:, 2] - z0 + .02) / .92)
        up = q[:, 2] > z0 - .02
        r = np.where(up, r, np.abs(q[:, 0]))
        d = np.minimum(np.hypot(r - .318, q[:, 1] + .185) - .026, np.hypot(r - .302, q[:, 1] + .120) - .022)
        d = np.minimum(d, np.maximum(np.abs(r - .325) - .016, np.abs(q[:, 1] + .02) - .16))
        d = np.maximum(d, .22 - q[:, 2])
        d = d + .010 * np.exp(-((((np.arctan2(q[:, 2] - z0, q[:, 0]) / math.pi * 7) % 1) - .5) / .035) ** 2) * up
        return d + .004 * noise(q * 15) + .04 * np.clip(noise(q * 9 + 2) - .40, 0, 1)
    sculpt(face, (-.58, -.32, -.01), (.58, .25, 1.88), 'slate', S.par, 0, .0095)
    S.light()
    sculpt(ring, (-.36, -.22, .20), (.36, .16, 1.52), 'carved', plain(.1), 330, .0075)
    if inside != 'shrine':
        return
    sculpt(skull((.095, -.02, .268), 1.0, rot('z', 24)), (-.02, -.14, .18), (.21, .11, .37), 'bone', lambda v: mixc(soft(noise(v * 12), -.3, .4), (.40, .30, .165, 1), (.58, .47, .29, 1)), 130, .0045)
    import small
    for i, (x, y, r, h) in enumerate(((-.135, -.01, .026, .15), (-.075, .045, .023, .21), (-.055, -.045, .021, .085), (-.185, .040, .020, .10))):
        with at((x, y, .186), np.eye(3) * .25):
            small.waxen(0, 0, 0, r * 4, h * 4, 40 + i, 44)
    sculpt(lambda q: ell(q, (-.11, 0, .188), (.115, .085, .010)) + .006 * noise(q * 22), (-.25, -.11, .17), (.03, .11, .21), 'wax', (.62, .50, .29, 1), 24, .006)


def long_bone(q, a, b, r):
    a, b = V(*a), V(*b)
    e = unit(b - a)
    s = unit(np.cross(e, V(.3, .2, 1))) * r * .85
    return blend(pill(q, a, b, r * .72), ell(q, a + s, (r * 1.15,) * 3), ell(q, a - s, (r * 1.15,) * 3), ell(q, b + s, (r * 1.1,) * 3), ell(q, b - s, (r * 1.1,) * 3), k=r * .8)


OLD_BONE = lambda v: mixc(soft(noise(v * 12), -.3, .4), (.34, .25, .135, 1), (.56, .45, .28, 1))
IRON_ = (-.55, .35, 0, .6)


def bone_niche():
    """The wall with the arch, and in it the dead of the house: skulls in rows on three shelves, their long bones stacked under them."""
    alcove('bones')
    g = np.random.default_rng(12)
    for k, z in enumerate((.486, .826, 1.146)):
        n = 3 if k < 2 else 2
        for i in range(n):
            x = (i - (n - 1) / 2) * .178 + g.normal(0, .010)
            sculpt(skull((x, -.035 + g.normal(0, .012), z + .080), 1.02, rot('z', g.normal(0, 22)) @ rot('x', g.normal(0, 7))), (x - .11, -.17, z - .01), (x + .11, .09, z + .19), 'bone', OLD_BONE, 105, .0055)
    ends = [(g.uniform(-.25, .25), .115 + .046 * r_, .020 + .006 * g.random()) for r_ in range(6) for _ in range(6)]

    def stack(q):
        d = np.full(len(q), 9.)
        for x, z, r in ends:
            d = np.minimum(d, blend(pill(q, (x, .05, z), (x + .01, -.10, z), r * .8), ell(q, (x - r * .55, -.112, z), (r * .85, r * .9, r * .8)), ell(q, (x + r * .55, -.112, z), (r * .85, r * .9, r * .8)), k=.010))
        return d
    sculpt(stack, (-.31, -.16, .08), (.31, .08, .42), 'bone', OLD_BONE, 330, .0060)


def grille():
    """The wall with the arch, shut by a grille of forged bars; behind it nothing but dark."""
    alcove('dark')
    rust = dict(kind='iron', sides=5, dense=9, par=IRON_, rough=.003)
    for i in range(5):
        x = (i - 2) * .112
        top = 1.145 + .92 * math.sqrt(max(0, .318 ** 2 - x ** 2))
        sweep([(x, -.085, .10), (x, -.085, .62), (x, -.085, top)], .0155, low_every=1, **rust)
    for z in (.36, .74, 1.12):
        sweep([(-.33, -.085, z), (0, -.088, z), (.33, -.085, z)], .0135, **rust)
        for i in range(5):
            sculpt(lambda q, x=(i - 2) * .112: block(q, (x, -.090, z), (.024, .021, .024), .008) + .003 * noise(q * 30), ((i - 2) * .112 - .04, -.13, z - .04), ((i - 2) * .112 + .04, -.05, z + .04), 'iron', IRON_, 12, .006)
    sculpt(lambda q: np.minimum(block(q, (.0, -.108, .88), (.060, .024, .075), .010), np.maximum(np.abs(np.hypot(q[:, 0], q[:, 2] - .965) - .042) - .010, np.abs(q[:, 1] + .108) - .010)) + .010 * np.exp(-((q[:, 0] / .010) ** 2 + ((q[:, 2] - .87) / .022) ** 2)) * (q[:, 1] < -.12), (-.09, -.15, .78), (.09, -.07, 1.04), 'iron', (-.3, .3, 0, .6), 70, .0055)


def tomb_open():
    """A robbed tomb: the chest stands open, its lid broken in two against its side; the dead man still lies in it."""
    S = Stones(6)
    for a, b in ((-.72, -.24), (-.24, .22), (.22, .72)):
        for y in (-.21, .21):
            S.add(((a + b) / 2, y, .035), ((b - a) / 2, .21, .035), r=.014)
    sculpt(S.far, (-.80, -.48, -.01), (.80, .48, .11), 'slate', S.par, 0, .009)
    S.light()

    def bare(q):
        hole = block(q, (0, 0, .52), (.485, .190, .38), .03) + .006 * noise(q * 10)
        broken = ell(q, (.52, -.30, .63), (.17, .15, .09)) + .035 * noise(q * 14)
        return np.maximum(np.maximum(chest(q), -hole), -broken)
    with at((0, 0, .068)):
        sculpt(bare, (-.68, -.40, -.01), (.68, .40, .63), 'carved', plain(-.05), 640, .0065)
        O = V(-.02, .01, .20)

        def dead(q):
            o = q - O
            d = long_bone(o, (.06, .055, .02), (.29, .075, .02), .019)
            for a_, b_, r in (((.06, -.055, .02), (.29, -.070, .02), .019), ((.31, .075, .02), (.50, .060, .015), .016), ((.31, -.070, .02), (.50, -.050, .015), .016), ((-.21, .12, .03), (-.05, .165, .02), .014), ((-.21, -.12, .03), (-.05, -.165, .02), .014), ((-.05, .165, .02), (.06, .05, .075), .012), ((-.05, -.165, .02), (.06, -.05, .075), .012)):
                d = np.minimum(d, long_bone(o, a_, b_, r))
            d = np.minimum(d, pill(o, (-.25, 0, .02), (.05, 0, .015), .014) - .006 * np.sin(o[:, 0] * 190))
            for i in range(6):
                x = -.215 + .034 * i
                w = .088 - .004 * abs(i - 2)
                ring_ = np.hypot(np.hypot(o[:, 1] / w, (o[:, 2] - .035) / .062) * .075 - .075, o[:, 0] - x - .10 * np.abs(o[:, 1]) * .5) - .0085
                d = np.minimum(d, np.maximum(ring_, -.01 - o[:, 2]))
            d = blend(d, blend(ell(o, (.055, .05, .025), (.040, .045, .030)), ell(o, (.055, -.05, .025), (.040, .045, .030)), k=.02), k=.01)
            return d
        sculpt(dead, (-.30, -.21, .15), (.55, .22, .32), 'bone', OLD_BONE, 620, .0050)
        sculpt(skull(O + V(-.355, .01, .085), 1.0, rot('z', -78) @ rot('x', -62)), O + V(-.49, -.13, -.03), O + V(-.24, .14, .20), 'bone', OLD_BONE, 130, .0048)
        rags = lambda q: np.maximum(np.maximum(np.abs(q[:, 0]) - .475, np.abs(q[:, 1]) - .182), np.abs(q[:, 2] - .165 - .012 * np.sin(q[:, 0] * 18 + 3 * noise(q * 5)) - .010 * np.sin(q[:, 1] * 31)) - .010)
        sculpt(rags, (-.54, -.24, .12), (.54, .24, .21), 'towel', (0, 0, 0, .5), 90, .009)
    # the lid in two, on edge against the side that looks at us
    for x0, x1, lean, dx, cut_ in ((-.72, .06, 62, -.02, 1), (.06, .72, 52, .10, -1)):
        R = rot('x', lean)
        mid = V(dx, -.545 - (.03 if cut_ < 0 else 0), .315 - (.035 if cut_ < 0 else 0))

        def half(q, R=R, mid=mid, cut_=cut_):
            p = (q - mid) @ R + V(0, 0, .625)
            jag = .06 + .035 * np.sin(p[:, 1] * 17) + .03 * noise(p * 9)
            return np.maximum(lid(p), (p[:, 0] - jag) * cut_)
        c = [mid + R @ (V(x, y, z)) for x in (x0, x1) for y in (-.40, .40) for z in (-.05, .05)]
        sculpt(half, np.min(c, 0) - .02, np.max(c, 0) + .02, 'carved', plain(.05), 130, .0065)


def pots():
    """Three burial jars: one tall with a lid, one round, one broken with ash run out."""
    def jar(x, y, h, w, seed, tone, broken=False):
        prof = [(.0, .0), (.42, .0), (.46, .03), (.50, .06), (.80, .28), (1.0, .52), (.97, .66), (.72, .82), (.50, .88), (.48, .93), (.62, .98), (.60, 1.0)]
        z_, r_ = np.array([p[1] for p in prof]) * h, np.array([p[0] for p in prof]) * w

        def fn(q):
            p = q - V(x, y, 0)
            r = np.interp(p[:, 2], z_[1:], r_[1:])
            s = np.hypot(p[:, 0], p[:, 1])
            a = np.arctan2(p[:, 1], p[:, 0])
            d = np.maximum(s - r, np.abs(p[:, 2] - h / 2) - h / 2) * .8
            d = np.maximum(d, -(np.maximum(s - r + .016, .03 - p[:, 2]) * .8))
            t = p[:, 2] / h
            d = d - .006 * np.exp(-((t - .70) / .014) ** 2) - .006 * np.exp(-((t - .44) / .014) ** 2)
            key = (np.abs(t - .57) < .085) * (np.sin(a * 11 + np.sign(np.sin(t * 74)) * .7) > .2)
            d = d - .0045 * key
            if broken:
                d = np.maximum(d, -(ell(q, (x - .06, y - w * .9, h * .72), (w * .85, w * .8, h * .36)) + .045 * noise(q * 15)))
            return d + .003 * noise(q * 20)

        def par(v):
            t = v[:, 2] / h
            c = mixc(np.clip(.5 + .8 * noise(v * 8 + seed), 0, 1), tone[0], tone[1])
            return mixc(soft(noise(v * 5 + seed) + t * .4, .25, .55) * .6, c, (.50, .47, .42, .9))
        m = w * 1.12
        sculpt(fn, (x - m, y - m, -.01), (x + m, y + m, h + .02), 'paper', par, 210, .0062)
    jar(-.135, .03, .44, .125, 1, ((.115, .050, .030, .7), (.30, .150, .085, .7)))
    jar(.125, .055, .32, .135, 5, ((.070, .062, .056, .7), (.21, .185, .155, .7)))
    jar(.01, -.145, .235, .100, 9, ((.13, .066, .036, .7), (.34, .19, .11, .7)), True)
    top = lambda q: np.minimum(ell(q, (-.135, .03, .452), (.082, .082, .020)), ell(q, (-.135, .03, .482), (.020, .020, .024)))
    sculpt(top, (-.23, -.07, .42), (-.04, .13, .52), 'paper', (.19, .095, .055, .7), 40, .006)
    ash_ = lambda q: np.maximum(ell(q, (-.02, -.245, -.02), (.130, .090, .050)) + .008 * noise(q * 18), -q[:, 2])
    sculpt(ash_, (-.17, -.35, -.02), (.13, -.14, .05), 'paper', (.24, .225, .21, .95), 40, .007)


def candles():
    """Seven candles of the night watch, burnt down unevenly, their wax run together on the floor."""
    import small
    g = np.random.default_rng(5)
    for i, (x, y, r, h) in enumerate(((0, 0, .030, .245), (-.070, .025, .026, .175), (.068, .030, .027, .200), (.030, -.062, .025, .120), (-.045, -.055, .024, .085), (.100, -.040, .022, .070), (-.015, .078, .024, .145))):
        with at((x, y, .008), np.eye(3) * .25):
            small.waxen(0, 0, 0, r * 4, h * 4, 60 + i, 60)
    pool = lambda q: np.maximum(ell(q, (.01, 0, -.02), (.175, .150, .048)) + .012 * noise(q * 13), -q[:, 2])
    sculpt(pool, (-.19, -.17, -.01), (.21, .17, .035), 'wax', (.60, .48, .28, 1), 70, .006)


def ring_down():
    """A wheel chandelier that has come down with its chains: a hoop of flat iron on four spokes, bent, half its candles gone."""
    import small
    T = rot('x', 9) @ rot('y', 6)
    rust = dict(kind='iron', sides=5, par=IRON_, rough=.003)
    a = np.linspace(0, TAU, 40, endpoint=False)
    for R, r in ((.40, .019), (.20, .014)):
        hoop = np.stack([np.cos(a) * R, np.sin(a) * R * (1 - .06 * np.cos(a)), .075 + .012 * np.sin(a * 2)], 1) @ T.T
        sweep(hoop, r, closed=True, dense=8, low_every=2 if R > .3 else 4, **rust)
    for i in range(4):
        e = V(math.cos(i * TAU / 4 + .4), math.sin(i * TAU / 4 + .4), 0)
        sweep(np.array([e * -.0, e * .2, e * .40]) @ T.T + V(0, 0, .075), .012, dense=8, **rust)
    for i in range(8):
        e = V(math.cos(i * TAU / 8 + .4), math.sin(i * TAU / 8 + .4), 0)
        c = T @ (e * .405) + V(0, 0, .092)
        sculpt(lambda q, c=c: np.maximum(np.hypot(q[:, 0] - c[0], q[:, 1] - c[1]) - .034 - .30 * (q[:, 2] - c[2]), np.abs(q[:, 2] - c[2] - .012) - .014), c - .05, c + .05, 'iron', IRON_, 16, .006)
        if i in (0, 1, 3, 6):
            with at(c + V(0, 0, .015), np.eye(3) * .25):
                small.waxen(0, 0, 0, .072, (.30, .20, .36, .14)[(0, 1, 3, 6).index(i)], 80 + i, 34)
    # what is left of the chain, in loops on the floor
    p = np.array([(0, 0, .09), (.10, .05, .06), (.22, -.02, .025), (.33, .10, .018), (.47, .05, .016), (.52, -.10, .016), (.44, -.20, .016)])
    t = np.linspace(0, len(p) - 1, 27)
    line = np.stack([np.interp(t, np.arange(len(p)), p[:, k]) for k in range(3)], 1)
    for i in range(26):
        a_, b_ = line[i], line[i + 1]
        e = unit(b_ - a_)
        s = unit(np.cross(e, V(0, 0, 1))) if i % 2 else V(0, 0, 1)
        k = np.linspace(0, TAU, 9)[:-1]
        link = (a_ + b_) / 2 + np.cos(k)[:, None] * e * .021 + np.sin(k)[:, None] * s * .011
        link[:, 2] = np.maximum(link[:, 2], .006)
        sweep(link, .0050, kind='iron', sides=3, dense=5, closed=True, par=IRON_, low_every=2)


def grate():
    """A drain in the floor: a kerb of worn stones, a crossed grate of flat bars, dark under it."""
    S = Stones(17)
    for i in range(4):
        R = rot('z', 90 * i)
        for x, w in ((-.29, .19), (.09, .185)):
            S.add(tuple(R @ V(x, -.435, .012)), (w, .062, .028), r=.012, m=R)
    sculpt(lambda q: np.maximum(S.far(q), -q[:, 2] - .004), (-.53, -.53, -.01), (.53, .53, .07), 'slate', S.par, 0, .010)
    S.light()
    v = np.array([(-.38, -.38, .003), (.38, -.38, .003), (.38, .38, .003), (-.38, .38, .003)], float)
    sculpt(lambda q: np.maximum(np.maximum(np.abs(q[:, 0]), np.abs(q[:, 1])) - .385, np.abs(q[:, 2]) - .004), (-.40, -.40, -.01), (.40, .40, .012), 'paper', (.004, .004, .005, .95), 12, .010)
    for i in range(6):
        x = (i - 2.5) * .132
        for flip in (0, 1):
            m = rot('z', 90 * flip)
            sculpt(lambda q, x=x, m=m, flip=flip: block(q @ m, (x, 0, .026 - .006 * flip), (.017, .385, .008), .005) + .003 * noise(q * 24), np.min([m @ V(x - .03, -.40, 0), m @ V(x + .03, .40, 0)], 0) - V(0, 0, .005), np.max([m @ V(x - .03, -.40, .045), m @ V(x + .03, .40, .045)], 0), 'iron', IRON_, 14, .0065)


def rubble():
    """What fell from the vault: hewn stones that broke, chips and dust."""
    g = np.random.default_rng(31)
    S = Stones(31)
    for x, y, z, w, d, h in ((-.10, .08, .085, .135, .100, .085), (.17, .03, .065, .100, .085, .065), (-.02, -.17, .055, .110, .070, .052), (.02, .06, .205, .095, .080, .052), (-.24, -.07, .042, .062, .056, .042), (.23, -.17, .036, .055, .050, .035), (-.16, .27, .035, .060, .045, .034), (.12, .24, .040, .060, .052, .040), (.29, .13, .026, .036, .030, .026), (-.28, .13, .024, .034, .036, .024)):
        S.add((x, y, z), (w, d, h), r=.016, m=rot('z', g.uniform(0, 360)) @ rot('x', g.normal(0, 13)) @ rot('y', g.normal(0, 11)), rough=1.7)
    sculpt(lambda q: np.maximum(S.far(q), -q[:, 2]), (-.42, -.38, -.01), (.42, .42, .32), 'slate', S.par, 0, .0095)
    S.light()
    chips = [(g.normal(0, .19), g.normal(0, .18), g.uniform(.010, .021)) for _ in range(34)]

    def dust(q):
        d = np.maximum(ell(q, (0, .02, -.04), (.37, .33, .080)) + .018 * noise(q * 8), -q[:, 2])
        for x, y, r in chips:
            d = np.minimum(d, block(q, (x, y, r * .7), (r, r * .8, r * .7), .004, rot('z', x * 900)))
        return d
    sculpt(dust, (-.42, -.38, -.01), (.42, .40, .06), 'carved', plain(-.1), 110, .0075)


def bones():
    """The scattered bones of one man."""
    def heap(q):
        d = np.full(len(q), 9.)
        for a, b, r in (((-.20, -.06, .022), (.08, .05, .024), .019), ((-.05, .14, .019), (.21, .02, .021), .018), ((.02, -.14, .018), (.20, -.06, .018), .014), ((-.18, .10, .016), (-.03, .02, .046), .013), ((.10, .13, .014), (.22, .15, .014), .011)):
            d = np.minimum(d, long_bone(q, a, b, r))
        for i in range(4):
            x = -.02 + .035 * i
            arc = np.hypot(np.hypot((q[:, 1] + .02) / .085, (q[:, 2] - .005) / .072) * .08 - .08, q[:, 0] - x - .25 * (q[:, 1] + .02)) - .0075
            d = np.minimum(d, np.maximum(arc, -q[:, 2]))
        return d
    sculpt(heap, (-.25, -.19, -.005), (.26, .20, .11), 'bone', OLD_BONE, 420, .0048)
    sculpt(skull((-.135, -.135, .082), 1.0, rot('z', -28) @ rot('x', 9)), (-.26, -.27, -.01), (-.02, -.01, .19), 'bone', OLD_BONE, 150, .0045)


def cage():
    """A cage for the living, as high as a man's chest: a floor of planks, bars bent to a crown, three hoops, a door with a lock; a skull was left in it."""
    rust = dict(kind='iron', par=IRON_, rough=.003)
    R = lambda z: .36 * (1 if z < 1.02 else math.sqrt(max(0, 1 - ((z - 1.02) / .40) ** 2)))
    for i in range(12):
        a = i * TAU / 12
        zs = [.05, .5, 1.02, 1.16, 1.28, 1.36, 1.405]
        sweep([(R(z) * math.cos(a), R(z) * math.sin(a), z) for z in zs], .0125, sides=4, dense=8, **rust)
    k = np.linspace(0, TAU, 24, endpoint=False)
    for z, r in ((.10, .018), (.58, .014), (1.02, .016)):
        sweep(np.stack([np.cos(k) * (R(z) + .010), np.sin(k) * (R(z) + .010), 0 * k + z], 1), r, sides=4, dense=8, closed=True, low_every=2, **rust)
    sweep(np.stack([np.cos(k) * .05, 0 * k, 1.455 + np.sin(k) * .05], 1), .012, sides=4, dense=8, closed=True, low_every=3, **rust)
    floor = lambda q: np.maximum(np.maximum(np.hypot(q[:, 0], q[:, 1]) - .37, np.abs(q[:, 2] - .050) - .030), .012 - np.abs((q[:, 0] / .145 + .5) % 1 - .5) * .145 - .008 * 0) + .004 * noise(q * V(20, 5, 20))
    sculpt(floor, (-.40, -.40, .0), (.40, .40, .10), 'maple', (0, .5, 0, .5), 60, .008)
    m = rot('z', 45)
    sculpt(lambda q: block(q @ m, (0, -.385, .60), (.055, .026, .070), .010), m @ V(-.09, -.42, .5) - .06, m @ V(.09, -.34, .7) + .06, 'iron', (-.3, .3, 0, .6), 30, .007)
    sculpt(skull((.09, -.06, .160), 1.0, rot('z', 35)), (-.04, -.19, .07), (.22, .07, .27), 'bone', OLD_BONE, 110, .005)


CRYPT_B = ['bone_niche', 'grille', 'tomb_open', 'pots', 'candles', 'ring_down', 'grate', 'rubble', 'bones', 'cage']
CRYPT = ['sarcophagus', 'angel', 'pillar', 'alcove']
import home
home.OTHER.update({n: globals()[n] for n in CRYPT + CRYPT_B})
_slate = lambda *t: ('stone', {'moss': -.9, 'tones': t})


def _paint():
    import small
    return {**small.PAINT, 'slate': _slate('#2b2c2f', '#54555a', '#7f7f80'), 'carved': _slate('#3a3937', '#69665f', '#96918a'), 'effigy': _slate('#45423c', '#7d776b', '#aca596')}


_all = {**home._all, 'half': False, 'paint': _paint(), 'reach': .035, 'cage': .016, 'shade': .16, 'step': .010, 'floor': True}
THINGS = {'crypt_a': {'make': lambda: lay(CRYPT), 'poses': poses(CRYPT), 'seed': 81, **_all},
          'crypt_b': {'make': lambda: lay(CRYPT_B), 'poses': poses(CRYPT_B), 'seed': 82, **_all}}
