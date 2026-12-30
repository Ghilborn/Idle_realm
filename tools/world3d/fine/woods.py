"""What lies and grows on the floor of a wood (S4-02, S4-03): a fallen trunk, an old stump, the stump of a tree that was just felled, a fallen bough and a bramble. All on the
tile 'woods'. The trunk is modelled 2.5 units long and set down a quarter longer."""
import math
import numpy as np
from shapes import *
import home
import small
import wild
import forage
from home import V, at, lay, poses
from small import sculpt, thin, ell, pill, block, blend, mixc, soft, TAU
from forage import ring, blade, GOLD, oval, spear

BARK_A, BARK_B, BARK_C = (.050, .036, .026, 1), (.135, .102, .076, 1), (.250, .205, .160, 1)
ROT_A, ROT_B = (.085, .046, .022, 1), (.300, .180, .090, 1)
MOSS_A, MOSS_B = (.045, .080, .014, 1), (.150, .215, .040, 1)


def bark_deep(a, s, r, seed):
    """How deep the furrows of an old oak's bark are at an angle and a place along it, 0..1 (1 = in a furrow)."""
    q = np.stack([np.cos(a) * r * 11, np.sin(a) * r * 11, s * 2.6 + seed], 1)
    return soft(-np.abs(noise(q + .35 * noise(q * 2.3)[:, None])), -.20, -.02)


def moss_skin(fn, cover, lo, hi, tris, step=.011, thick=.030):
    """Cushions of moss over a body: they come out of it where cover(points) is over .5."""
    def d(q):
        c = cover(q)
        return fn(q) - thick * (soft(c, .40, .80) - .35) * (1 + .35 * noise(q * 13)) - .006 * noise(q * 55) - .003 * noise(q * 110)
    sculpt(d, lo, hi, 'mossy', lambda v: mixc(soft(noise(v * 7) + .6 * noise(v * 26), -.55, .55), MOSS_A, MOSS_B), tris, step)


def shelf(p, out, r, tilt=.12, tone=0.0):
    """A bracket fungus on bark: a half disc, brown in rings, with a pale rim."""
    o = unit(V(out[0], out[1], 0))
    p = V(*p) - o * r * .30

    def fn(q):
        d = q - p
        z = d[:, 2] - tilt * (d @ o)
        far = np.linalg.norm(d[:, :2], axis=1)
        return np.maximum(np.sqrt(far ** 2 + (z * 3.6) ** 2) - r * (1 + .06 * noise(d * 14)), -(z + r * .13)) * .55

    def col(v):
        d = v - p
        far = np.linalg.norm(d[:, :2], axis=1) / r
        band = .5 + .5 * np.sin(far * 22 + noise(v * 12) * 2)
        c = mixc(band, (.16, .080, .034, 1), (.40, .225, .090, 1))
        c = mixc(soft(far, .84, .95), c, (.72, .60, .40, 1))
        return mixc(soft(-(d[:, 2] - tilt * (d @ o)), r * .02, r * .07), c, (.62, .52, .36, 1)) * V(1 + tone, 1 + tone, 1 + tone, 1)
    sculpt(fn, p - V(r, r, r * .4) * 1.15, p + V(r, r, r * .6) * 1.15, 'mushroom', col, 26, .0075)


def fallen_log():
    """An oak that a storm has torn out long ago: its roots stand up with the earth still between them, the trunk bends and forks, its limbs are broken off in splinters; furrowed
    grey bark, a strip of it gone, moss along its back, a few brackets."""
    runs = [((-1.30, .02, .30, .270), (-.85, .05, .255, .225), (-.30, -.03, .225, .205), (.25, -.08, .200, .185), (.75, -.02, .190, .160), (1.15, .10, .215, .125), (1.50, .16, .27, .095)),
            ((.55, -.05, .20, .120), (.86, -.27, .27, .105), (1.12, -.50, .40, .085), (1.30, -.62, .56, .070)),
            ((-.22, .02, .30, .085), (-.12, .16, .52, .070), (.02, .24, .70, .055)), ((.95, .06, .24, .070), (1.05, .30, .27, .058), (1.22, .52, .22, .045))]
    ends = [(V(1.50, .16, .27), unit(V(.35, .06, .055))), (V(1.30, -.62, .56), unit(V(.18, -.12, .16))), (V(.02, .24, .70), unit(V(.14, .08, .18))), (V(1.22, .52, .22), unit(V(.17, .22, -.05)))]
    roots = []
    for i in range(15):
        a = i * GOLD + .3 + rnd(.25)
        out = V(-.38 + .30 * ((i * .37) % 1), math.cos(a), math.sin(a))
        L = (.22, .78, .50, .34, .90, .42, .60)[i % 7] * (1.05 - .10 * (i > 9))
        o = V(-1.36, .02, .34)
        m = o + V(-.02, math.cos(a) * .30, math.sin(a) * .30)
        e = m + unit(out) * L * .55
        f = e + unit(out + V(.6 * math.sin(i * 3.), rnd(1.1), rnd(.9) - .35)) * L * .55
        roots += [(o, m, .095, .085), (m, e, .085, .050), (e, f, .050, .014)]

    def wood(q):
        d = np.full(len(q), 9.)
        for run in runs:
            for u, v in zip(run, run[1:]):
                d = blend(d, pill(q, V(*u[:3]), V(*v[:3]), u[3], v[3]), k=.035)
        return d

    def along(q):  # x along the trunk, an angle round it, and how far it is from its middle
        xs, ys, zs, _ = np.array(runs[0]).T
        cy, cz = np.interp(q[:, 0], xs, ys), np.interp(q[:, 0], xs, zs)
        return np.arctan2(q[:, 2] - cz, q[:, 1] - cy)

    def furrow(q):  # long ridges that run together and part again: 0 on a ridge, 1 in a furrow
        a = along(q)
        w = np.stack([np.cos(a) * 3.2, np.sin(a) * 3.2, q[:, 0] * 1.25], 1)
        w = w + .30 * np.stack([noise(q * 5 + 3), noise(q * 5 + 11), 0 * a], 1)
        return np.maximum(soft(-np.abs(noise(w * 1.55)), -.15, -.01), .62 * soft(-np.abs(noise(w * 3.3 + 5)), -.13, -.01)), noise(np.stack([w[:, 0], w[:, 1], q[:, 0] * 9], 1))
    peeled = lambda q: soft(noise(q * V(1.1, 3.2, 3.2) + 21.4) - .25 * soft(np.abs(q[:, 0] - .35), .55, .9), .13, .22) * (q[:, 0] > -.7)
    mossy = lambda q: np.clip(.62 * soft(q[:, 2] - .36 + .18 * soft(q[:, 0], .2, 1.2) + .10 * noise(q * 2.4 + 2), -.05, .13) + .85 * noise(q * V(1.7, 3, 3) + 9) - .30 * (q[:, 0] < -1.15), 0, 1) * soft(1.05 - q[:, 0], 0, .4)

    def body(q):
        d = wood(q)
        fu, cross = furrow(q)
        bare, m = peeled(q), soft(mossy(q), .45, .75)
        rough = .030 * fu + .008 * soft(cross, .10, .30) + .004 * noise(q * 45)
        d = d + rough * (1 - bare) * (1 - .75 * m) + bare * (.020 + .004 * np.sin(along(q) * 40 + 4 * noise(q * 3))) - m * (.020 + .010 * noise(q * 14) + .006 * noise(q * 48))
        for e, w in ends:  # broken: long splinters
            k = (q - e) @ w
            side = np.linalg.norm(q - e - k[:, None] * w, axis=1)
            fibre = np.abs(noise(np.stack([(q - e) @ unit(np.cross(w, V(.1, .2, 1))) * 34, (q - e) @ unit(np.cross(w, V(1, .2, .1))) * 34, k * 1.2], 1)))
            d = np.where(side < .24, np.maximum(d, (k + .10 - .42 * fibre * (1 - side * 2.2)) * .55), d)
        r = np.full(len(q), 9.)
        for u, v, ra, rb in roots:
            r = np.minimum(r, pill(q, u, v, ra, rb))
        r = r + .008 * noise(q * 22)
        clod = ell(q, (-1.42, .02, .34), (.150, .440, .410)) + .065 * noise(q * 5) + .022 * noise(q * 17)
        return blend(blend(d, r, k=.05), clod, k=.03) * .72

    def col(v):
        fu, cross = furrow(v)
        c = mixc(np.clip(1 - fu * 1.05 + .30 * noise(v * 24) + .1 * cross, 0, 1), (.030, .024, .019, 1), mixc(soft(noise(v * 3.1), -.4, .5), (.125, .105, .086, 1), (.205, .186, .160, 1)))
        c = mixc(soft(noise(v * 4.2 + 31) + .35 * noise(v * 19), .28, .42) * .55, c, (.265, .290, .225, 1))  # lichen
        w = np.sin(along(v) * 40 + 4 * noise(v * 3)) * .5 + .5
        c = mixc(peeled(v) * .95, c, mixc(np.clip(.6 * w + .5 * noise(v * V(4, 30, 30)), 0, 1), (.145, .112, .080, 1), (.300, .248, .185, 1)))
        for e, x in ends:
            k = (v - e) @ x
            near = np.linalg.norm(v - e, axis=1) < .32
            inner = near * soft(k + .07 + .05 * noise(v * 30), 0, .04) * soft(np.abs(noise(v * 60)), -.2, .1)
            c = mixc(inner * .9, c, mixc(soft(noise(v * V(30, 30, 30)), -.4, .4), (.170, .105, .052, 1), (.400, .275, .150, 1)))
        earth = soft(-1.20 - v[:, 0] + .05 * noise(v * 6), 0, .07) * soft(ell(v, (-1.42, .02, .34), (.150, .440, .410)), .07, .02)
        c = mixc(earth, c, mixc(soft(noise(v * 11) + .5 * noise(v * 40), -.5, .5), (.030, .018, .011, 1), (.095, .058, .034, 1)))
        m = soft(mossy(v), .42, .70)
        return mixc(m, c, mixc(np.clip(.5 + .6 * noise(v * 9) + .4 * noise(v * 33), 0, 1), (.032, .054, .011, 1), (.105, .142, .030, 1)))
    sculpt(body, (-2.15, -1.02, -.05), (1.86, 1.02, 1.30), 'barky', col, 2300, .0125)
    for x, z, r in ((-.62, .20, .085), (-.52, .29, .060), (.42, .16, .070)):
        c = np.interp(x, *np.array(runs[0]).T[:2])
        shelf((x, c - np.interp(x, np.array(runs[0]).T[0], np.array(runs[0]).T[3]) * .97, z), (0, -1), r, tone=rnd(.12))


def flare(a, z, seed, r, many=5, far=.36, tall=.13):
    """The radius of a stump: its roots run out at the foot."""
    k = np.zeros_like(a)
    for i in range(many):
        w = i * TAU / many + .45 * math.sin(i * 7.7 + seed)
        off = np.abs((a - w + np.pi) % TAU - np.pi)
        k = np.maximum(k, np.exp(-(off / (.30 + .05 * math.sin(i * 3 + seed))) ** 2) * (1 + .25 * math.sin(i * 5.1 + seed)))
    out = np.exp(-np.clip(z, 0, None) / tall)
    return r * (1 + .05 * np.sin(a * 3 + seed)) + k * far * out ** 1.3 + .05 * out


def old_stump():
    """A stump that has stood for years: its middle rotted out, its rim in splinters, moss and small brown mushrooms."""
    r = .30

    def polar(q):
        return np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])
    top = lambda a, d: .36 + .10 * np.sin(a + 2.2) + .20 * np.abs(noise(np.stack([np.cos(a) * 7, np.sin(a) * 7, d * 10 + 5], 1))) * 1.4

    def body(q):
        d, a = polar(q)
        R = flare(a, q[:, 2], 1.3, r)
        s = (d - R + .022 * bark_deep(a, q[:, 2], r, 4.0) * soft(d, .2, .28)) * .60
        s = np.maximum(s, (q[:, 2] - top(a, d)) * .55)
        s = np.maximum(s, (R * .55 - q[:, 2] * 1.2 - .05) * 0 - q[:, 2] - .03)
        core = np.maximum(d - .185 - .035 * noise(np.stack([np.cos(a) * 3, np.sin(a) * 3, q[:, 2] * 3], 1)), .13 - q[:, 2])
        return np.maximum(s, -core * .7)

    def col(v):
        d, a = polar(v)
        dk = bark_deep(a, v[:, 2], r, 4.0)
        c = mixc(np.clip(1 - dk + .5 * noise(v * 21), 0, 1), BARK_A, mixc(soft(noise(v * 6), -.4, .5), BARK_B, BARK_C))
        wood = mixc(soft(noise(v * V(60, 60, 5)) + .4 * noise(v * 6), -.5, .5), ROT_A, ROT_B)
        c = mixc(soft(flare(a, v[:, 2], 1.3, r) - d, .030, .05), c, wood)
        return mixc(soft(.22 - v[:, 2], 0, .1) * (d < .22), c, (.022, .014, .009, 1))
    sculpt(body, (-.80, -.80, -.04), (.80, .80, .74), 'barky', col, 520, .0100)
    moss_skin(body, lambda q: .10 + .60 * soft(q[:, 0] * .8 + q[:, 1] * .3, -.3, .3) + .7 * noise(q * 3.2 + 2) + .30 * soft(.30 - q[:, 2], 0, .3) - .8 * (np.hypot(q[:, 0], q[:, 1]) < .20), (-.80, -.80, -.02), (.80, .80, .62), 360, .0125, .034)
    for i, (a, d, h, s) in enumerate(((-1.15, .47, .17, .058), (-.95, .53, .13, .048), (-1.35, .55, .11, .042), (-1.05, .42, .23, .064), (-1.45, .45, .15, .046), (-.78, .45, .16, .050), (-1.18, .60, .08, .036))):
        cap((ring(a) * d + V(0, 0, .04)), h, s, ring(a) * .10 + V(rnd(.03), rnd(.03), 0), i)


def cap(p, h, r, lean, seed):
    """A small brown mushroom."""
    e = V(*p) + V(lean[0], lean[1], 0) + V(0, 0, h)
    sweep(np.stack([V(*p), (V(*p) + e) / 2 + V(lean[0], lean[1], 0) * .15, e]), (r * .22, r * .17, r * .15), 'mushroom', sides=4, dense=8, par=(.52, .38, .22, 1), rough=.001, low_every=2)

    def fn(q):
        o = q - e
        d = np.hypot(o[:, 0], o[:, 1]) / r
        dome = r * .62 * np.sqrt(np.clip(1 - d ** 2, 0, 1)) + r * .10 * np.exp(-(d / .2) ** 2)
        return np.maximum(np.maximum((o[:, 2] - dome) * .55, (d - 1) * r), (-o[:, 2] - r * .02 + r * .28 * np.clip(1 - d, 0, 1)) * .6 - r * .06)
    sculpt(fn, e - r * 1.2, e + r * 1.2, 'mushroom', lambda v: mixc(soft(np.hypot(*(v - e)[:, :2].T) / r + .2 * noise(v * 40), .1, .95), (.30, .135, .042, 1), (.60, .37, .15, 1)), 30, r * .12)


def cut_stump():
    """What is left of a tree somebody has just felled: a pale face with its rings, the step where it broke, and chips."""
    r = .235

    def polar(q):
        return np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])

    def top(q):
        x = q[:, 0] * .8 + q[:, 1] * .6
        low_, high = .30 - .10 * (x + .2), .36 + .05 * x
        rip = np.abs(x - .045 - .02 * noise(np.stack([q[:, 1] * 9 - q[:, 0] * 9, 0 * x, 0 * x], 1)))
        z = np.where(x < .045, high, low_)
        return z + .10 * np.exp(-(rip / .016) ** 2) * (.4 + 1.2 * np.abs(noise(np.stack([q[:, 0] * 60, q[:, 1] * 60, 0 * x], 1)))) + .004 * np.sin(x * 60 + noise(q * 12))

    def body(q):
        d, a = polar(q)
        R = flare(a, q[:, 2], 4.4, r, 5, .27, .10)
        s = (d - R + .018 * bark_deep(a, q[:, 2], r, 7.0) * soft(d, .15, .2)) * .60
        return np.maximum(np.maximum(s, (q[:, 2] - top(q)) * .6), -q[:, 2] - .03)

    def col(v):
        d, a = polar(v)
        dk = bark_deep(a, v[:, 2], r, 7.0)
        c = mixc(np.clip(1 - dk + .5 * noise(v * 21), 0, 1), BARK_A, mixc(soft(noise(v * 6), -.4, .5), BARK_B, BARK_C))
        R = flare(a, v[:, 2], 4.4, r, 5, .27, .10)
        k = d / R
        rings = .5 + .5 * np.sin(d * 330 + 3 * noise(v * 7))
        wood = mixc(.45 * rings + .55 * soft(noise(v * 9), -.5, .5), (.40, .225, .098, 1), (.70, .49, .27, 1))
        wood = mixc(soft(.58 - k + .06 * noise(v * 11), .0, .10), wood, wood * V(.72, .60, .50, 1))  # its heart is darker
        face = soft(v[:, 2] - top(v), -.028, -.010)
        return mixc(face * soft(R - d, .016, .026), c, wood)
    sculpt(body, (-.66, -.66, -.04), (.66, .66, .56), 'barky', col, 420, .0090)
    for i in range(13):
        a, d = i * GOLD + .4, .40 + .30 * ((i * .618) % 1)
        c, s = ring(a) * d + V(0, 0, .018), .030 + abs(rnd(.022))
        w = ring(rnd(3.1))
        F = np.stack([w, V(-w[1], w[0], 0), V(0, 0, 1)], 1)
        sculpt(lambda q, c=c, s=s, F=F: block((q - c) @ F, (0, 0, 0), (s, s * .62, .011), .004) + .004 * noise(q * 60), c - s * 1.5, c + s * 1.5, 'chip', (.62, .42, .22, 1), 10, .007)


def bough():
    """A dead limb that a storm has thrown down: dark bark, forked and forked again down to thin twigs, a few curled brown leaves."""
    q0 = [0]

    def limb(p, w, L, r, deep):
        q0[0] += 1
        n = 7 if deep == 0 else 5
        line, at_ = [p], p
        for i in range(n):
            w = unit(w + V(rnd(.24), rnd(.24), rnd(.16) - .03 * deep + (.25 * (.10 + .05 * deep - at_[2])) * 1.5))
            at_ = at_ + w * L / n
            at_ = V(at_[0], at_[1], max(at_[2], r * .75))
            line.append(at_)
        line = np.array(line)
        k = np.linspace(0, n, n * 4 + 1)
        fine = np.stack([np.interp(k, np.arange(n + 1), line[:, d]) for d in range(3)], 1)
        for _ in range(2):
            fine[1:-1] = (fine[:-2] + 2 * fine[1:-1] + fine[2:]) / 4
        g = r * (.24 if deep < 2 else .30)
        sweep(fine, np.linspace(r, g, len(fine)), 'barkish', sides=(7, 4, 3)[deep], dense=(18, 10, 7)[deep], low_every=(3, 4, 5)[deep], par=((.088, .070, .054, 1), (.080, .060, .045, 1), (.075, .050, .036, 1))[deep], rough=.016 if deep == 0 else .003)
        if deep < 2:
            many = (7, 4)[deep]
            for i in range(many):
                x = .14 + .82 * (i + .5) / many
                j = int(x * (len(fine) - 1))
                f = unit(fine[min(j + 2, len(fine) - 1)] - fine[j - 1])
                side = unit(np.cross(f, V(0, 0, 1))) * (1 if (i + deep) % 2 else -1)
                limb(fine[j], f * .80 + side * (.75 + rnd(.2)) + V(0, 0, .28 + rnd(.35)), L * (.50 - .22 * x) * (1.0 if deep == 0 else 1.05), r * (.50 - .12 * x), deep + 1)
        elif q0[0] % 3 == 0:  # a dry leaf or two at its end
            for i in range(2):
                blade(fine[-1 - 3 * i], unit(w + V(rnd(1.), rnd(1.), rnd(.5))), .135 + rnd(.02), .085, lobed, ((.120, .062, .026, 1), (.215, .118, .044, 1), (.285, .175, .070, 1)), droop=.45, fold=.45, vein=(4, .8, .03), tone=rnd(.4), n=14, m=9, lows=(2, 2), turn=rnd(.8))
    limb(V(-1.05, -.10, .085), V(1, .10, .02), 2.15, .060, 0)


lobed = lambda t: np.clip(np.sin(np.pi * np.clip(t * .92 + .05, 0, 1) ** .85), 0, 1) ** .6 * (.80 + .22 * np.cos(t * 5 * TAU))
toothed = lambda t: np.clip(np.sin(np.pi * np.clip(t * .94 + .03, 0, 1) ** .75), 0, 1) ** .8 * (1 + .09 * np.abs(np.sin(t * 24)))


def bramble():
    """Long canes that arch over and root again, their leaves in threes, berries red and black."""
    green = ((.060, .110, .022, 1), (.110, .190, .036, 1), (.200, .280, .080, 1))
    turned = ((.20, .055, .025, 1), (.33, .120, .035, 1), (.40, .24, .10, 1))
    for i in range(13):
        a = i * GOLD + rnd(.2)
        far, high = .66 + .34 * ((i * .618) % 1), .42 + .34 * ((i * .37) % 1)
        t = np.linspace(0, .90, 15)
        e, x = ring(a), ring(a + 1.57)
        line = np.stack([e * (.04 + far * s ** .85) + x * (.10 * math.sin(s * 3 + i)) + V(0, 0, high * math.sin(math.pi * min(1, .06 + s * .90)) ** .9) for s in t])
        sweep(line, np.linspace(.0135, .006, 15), 'cane', sides=3, dense=8, low_every=3, par=(.165, .080, .045, 1) if i % 3 else (.095, .115, .040, 1), rough=.001)
        for k in range(2, 14):  # thorns: only baked
            sweep(np.stack([line[k], line[k] + ring(k * 2.4) * .022 + V(0, 0, .010 * math.cos(k))]), (.005, .0008), 'cane', sides=3, dense=4, par=(.24, .10, .05, 1), make_low=False)
        for k in (*range(2 + i % 2, 13, 2), 14):
            p, w = line[k], unit(line[min(14, k + 1)] - line[k - 1])
            side = unit(np.cross(w, V(0, 0, 1))) * (1 if k % 4 < 2 else -1)
            o = unit(side * .8 + w * .35 + V(0, 0, .55))
            q = p + o * .055
            sweep(np.stack([p, q]), (.005, .004), 'cane', sides=3, dense=4, par=(.13, .13, .045, 1), make_low=False)
            cols = turned if (i * 5 + k) % 9 == 0 else green
            for b, L in ((0, .215), (1.15, .175), (-1.15, .175)):
                c, s_ = math.cos(b), math.sin(b)
                d = o * c + np.cross(V(0, 0, 1), o) * s_
                blade(q, unit(d + V(0, 0, .08)), L + rnd(.02), L * .70, toothed, cols, droop=.30, fold=.20, vein=(6, .9, .05), tone=rnd(.35), n=16, m=9, lows=(3, 3), turn=rnd(.25))
        if i % 2 == 0:  # berries at its end
            p = line[11]
            for j in range(4):
                c = p + V(rnd(.07), rnd(.07), .03 + rnd(.04))
                ripe = (i + j) % 3
                sculpt(lambda q, c=c: ell(q, c, (.026, .026, .031)) - .006 * np.maximum(0, noise((q - c) * 62)) * 1.6, c - .045, c + .045, 'berry', ((.016, .008, .020, 1), (.020, .010, .024, 1), (.34, .030, .030, 1))[ripe], 14, .005)


WOODS = ['fallen_log', 'old_stump', 'cut_stump', 'bough', 'bramble']
home.OTHER.update({n: globals()[n] for n in WOODS})
_t = small._t
PAINT = {**forage.PAINT, 'barky': _t(rough=.92, mottle=.45, grain=(70, 70, 70), bump=.004, dark='#120c08', rub=.25, soil=.6), 'barkish': _t(rough=.92, mottle=.55, grain=(60, 60, 60), bump=.005, dark='#0d0907', rub=.18, soil=.45), 'lichen': _t(rough=.92, mottle=.75, grain=(50, 50, 50), bump=.004, dark='#1c1712', rub=.45, soil=.5),
         'chip': _t(rough=.75, mottle=.30, grain=(20, 90, 20), bump=.002, dark='#3a2110', soil=.3)}


def wide():
    home.GRID = 5.0
    lay(WOODS)


THINGS = {'woods': {'make': wide, 'poses': poses(WOODS), 'seed': 131, **{**wild._all, 'paint': PAINT, 'tile': 2048, 'half': True}}}
