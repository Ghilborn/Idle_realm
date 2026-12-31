"""The other four ruins of the desert (S5-05), in the style of the approved gate (ruins.py): a watchtower, a stepped pyramid, a colonnade and a small shrine with a fallen
obelisk. Each has sunk in its own way (owner, 30 December: "Vary angles, one should be an extreme angle"): the tower lies far over, the pyramid has tipped to one
corner, the colonnade leans all one way, the shrine has gone down on its face. The sand lies high on the low side. Tiles 'ruins_b' (tower, shrine) and 'ruins_c' (pyramid, colonnade); front = -y."""
import math
import numpy as np
from shapes import *
import home
import small
import wild
import ruins
from home import V, at, lay, poses
from small import sculpt, ell, pill, block, blend, mixc, soft, TAU
from forage import ring, GOLD, SAND
from ruins import STONE_A, STONE_B, STONE_C, COURSE, cells_of, carved, signs


def way(z, x, y, sunk):
    """How a thing has sunk: (from the world to its own upright place, that turn, that shift)."""
    m, s = home.rot('z', z) @ home.rot('x', x) @ home.rot('y', y), V(*sunk)
    return lambda q: (q - s) @ m, m, s


def box(m, s, lo, hi, out=.12):
    """The room that something of this size takes up in the world."""
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ m.T + s
    a, b = c.min(0) - out, c.max(0) + out
    return (a[0], a[1], -.05), tuple(b)


def dice_(*k):
    return np.modf(np.abs(np.sin(sum(np.round(c) * f for c, f in zip(k, (27.1, 311.7, 74.7)))) * 4375.85))[0]


def worn(d, q, gap, dice, deep=.024):
    d = d + deep * np.exp(-(gap / .013) ** 2) + .014 * (dice - .5) + .007 * noise(q * 6) + .005 * noise(q * 22)
    return d + .12 * np.maximum(0, np.maximum(0, noise(q * V(2.4, 2.4, 3.4) + 7)) - .30)


def stone(v, w, u, z, gap, dice, sand=.34):
    """The skin of the gate's stone: each block its own tone, streaks, dark joints, sand in its low parts. v: its own place, w: the world's."""
    c = mixc(np.clip(.25 + .60 * dice + .35 * noise(v * 5), 0, 1), STONE_A, STONE_B)
    c = mixc(soft(noise(v * 1.7 + 4), .05, .5) * .7, c, STONE_C)
    streak = soft(noise(np.stack([u * 9, z * .7, 0 * u + 2], 1)), .10, .5) * soft(z, .8, 2.4)
    c = mixc(streak * .42, c, (.130, .070, .032, 1))
    c = mixc(np.exp(-(gap / .012) ** 2) * .75, c, (.080, .042, .018, 1))
    return mixc(soft(sand - w[:, 2] + .18 * noise(v * 4), 0, .25) * .8, c, V(*SAND) * V(.95, .93, .90, 1))


def crumbs(list_, kind='sandstone'):
    for x, y, z, a, b, c, t, tilt in list_:
        o, m = V(x, y, z), home.rot('z', math.degrees(t)) @ home.rot('x', tilt)
        s = rnd(9)
        sculpt(lambda q, o=o, m=m, a=a, b=b, c=c, s=s: block(q, o, (a, b, c), .022, m) + .012 * noise(q * 7 + s) + .006 * noise(q * 24 + s), o - (a + .10), o + (a + .10), kind, lambda v, s=s: mixc(soft(noise(v * 9 + s), -.5, .5), STONE_A, STONE_C), 26, .012)


def sand_(piles, mid, half, n=520):
    """What the wind has piled against it."""
    def fn(q):
        x, y, z = q.T
        top = -.075 + sum(h * np.exp(-((x - cx) / a) ** 2 - ((y - cy) / b) ** 2) for cx, cy, h, a, b in piles) - .34 * soft(np.hypot((x - mid[0]) / half[0], (y - mid[1]) / half[1]), .72, 1.0)
        top = top + .016 * np.sin((y * .9 + x * .35) * 30 + 2.2 * noise(np.stack([x * 1.4, y * 1.4, 0 * x], 1))) * soft(top, 0, .1) + .010 * noise(q * 5)
        return (z - top) * .7
    sculpt(fn, (mid[0] - half[0], mid[1] - half[1], -.04), (mid[0] + half[0], mid[1] + half[1], max(p[2] for p in piles) + .25), 'sandy',
           lambda v: mixc(soft(noise(v * 8) + .3 * noise(v * 40), -.45, .55), V(*SAND) * V(1.22, 1.08, .94, 1), V(*SAND) * V(1.52, 1.38, 1.26, 1)), n, .020)


def four(q, hx, hy):
    """Which of four walls a point belongs to: its way along it, and whether it looks aside."""
    side = np.abs(q[:, 0]) - hx > np.abs(q[:, 1]) - hy
    return np.where(side, q[:, 1] + 5, q[:, 0]), side


# ---- the watchtower --------------------------------------------------------------------------------------------------------------
def ruin_tower():
    own, m, s = way(-4, 5, 47, (-1.42, .10, -.50))

    def shape(q):
        x, y, z = q.T
        a, b = np.abs(x), np.abs(y)
        n = np.maximum(a, b)
        half = .98 - .040 * np.clip(z, 0, 5)
        d = n - half - .10 * soft(.62 - z, 0, .03)
        for k in (.72,):  # broad pilasters at the corners
            d = np.minimum(d, np.maximum(n - half - .055, k - np.minimum(a, b)))
        for zc, out, thick in ((3.02, .10, .075), (3.18, .17, .085)):
            d = np.minimum(d, np.maximum(n - half - out, np.abs(z - zc) - thick))
        d = np.where(z > 3.27, np.maximum(n - .76, 3.2 - z), d)  # the storey above steps back
        # it is broken off high on the left, low on the right
        row = np.floor(z / COURSE)
        bx, by = (np.floor(x / .40 + .5 * (row % 2)) + .5 - .5 * (row % 2)) * .40, (np.floor(y / .40) + .5) * .40
        H = 4.36 - 1.00 * soft(bx - by * .5, -.35, .95) - .62 * dice_(bx / .40, by / .40)
        H = np.round(H / COURSE) * COURSE + .025 * noise(q * 8)
        d = np.maximum(d, (z - H) * .8)
        d = np.maximum(d, -np.maximum(np.maximum(a, b) - .50, 3.05 - z))  # hollow
        # door, slits
        door = np.maximum(np.where(z < 1.78, np.abs(x) - .25, np.hypot(x, z - 1.78) - .25), np.maximum(y + .28, -y - 2))
        d = np.maximum(d, -door)
        frame_ = np.maximum(np.maximum(np.abs(np.where(z < 1.78, np.abs(x), np.hypot(x, z - 1.78)) - .345) - .085, -y - half - .06), np.maximum(y, z - 2.14))
        d = np.minimum(d, np.maximum(frame_, -door))
        for u, v in ((x, y), (y, -x), (y, x), (x, -y)):
            slit = np.maximum(np.maximum(np.abs(u) - .055, np.abs(z - 2.62) - .20), np.maximum(v + .45, -v - 2))
            d = np.maximum(d, -slit)
            d = np.maximum(d, -np.maximum(np.maximum(np.abs(u - .28) - .075, np.abs(z - 3.72) - .19), np.maximum(v + .3, -v - 2)))
        return d

    def body(w):
        q = own(w)
        u, side = four(q, .9, .9)
        gap, dice = cells_of(u, q[:, 2], .46, 8.0)
        d = worn(shape(q), q, gap, dice)
        return (d + .016 * signs(u, q[:, 2], 5.0) * (np.abs(q[:, 2] - 3.18) < .07)) * .72

    def col(w):
        v = own(w)
        u, side = four(v, .9, .9)
        gap, dice = cells_of(u, v[:, 2], .46, 8.0)
        c = stone(v, w, u, v[:, 2], gap, dice, .40)
        c = mixc((np.abs(v[:, 2] - 3.02) < .055) * soft(noise(v * 7 + 1), -.1, .3) * .6, c, (.300, .065, .030, 1))
        inside = (np.maximum(np.abs(v[:, 0]), np.abs(v[:, 1])) < .52) & (v[:, 2] > 3.0) | (np.abs(v[:, 0]) < .27) & (v[:, 1] > -.86) & (v[:, 1] < -.2) & (v[:, 2] < 2.1)
        return mixc(inside * .62, c, (.060, .032, .014, 1))
    sculpt(body, *box(m, s, (-1.15, -1.15, 0), (1.15, 1.15, 4.45)), 'sandstone', col, 4300, .0225)
    crumbs(((2.30, -1.05, .10, .24, .17, .14, .5, 14), (2.62, -.35, .12, .26, .18, .14, -.4, -22), (2.10, -1.55, .06, .18, .13, .10, 1.0, 26), (2.72, .55, .08, .21, .15, .12, 2.2, 18), (1.42, -1.72, .05, .17, .12, .09, .2, 30),
            (2.35, 1.12, .08, .20, .15, .11, 2.0, -12), (-2.30, .55, .05, .18, .13, .10, .9, 24), (.35, -1.62, .05, .16, .12, .09, 1.4, 35), (2.52, -.85, .30, .17, .13, .10, .8, 40)))
    sand_(((.95, .22, .98, .86, .95), (1.30, 1.10, .52, 1.00, .50), (1.15, -.98, .40, .85, .46), (-.55, -1.18, .24, .70, .34), (-2.02, .10, .42, .42, .95), (-1.10, 1.22, .34, .80, .36)), (.35, 0), (3.10, 2.25), 540)


# ---- the shrine and its obelisk --------------------------------------------------------------------------------------------------
def ruin_fallen_shrine():
    own, m, s = way(-10, 13, -17, (.42, .36, -.40))

    def shape(q):
        x, y, z = q.T
        a, b = np.abs(x), np.abs(y)
        lean = .05 * np.clip(z, 0, 3)
        hx, hy = 1.04 - lean, .80 - lean
        flare = .22 * soft(z, 1.86, 2.20) ** 1.7  # the hollow moulding under the roof
        foot = .07 * soft(.30 - z, 0, .03)
        d = np.maximum(np.maximum(a - hx - flare - foot, b - hy - flare - foot), z - 2.22)
        d = np.minimum(d, np.maximum(np.maximum(a - hx - .035, b - hy - .035), np.abs(z - 1.82) - .045))  # a round moulding
        d = np.minimum(d, np.maximum(np.maximum(a - hx - .20, b - hy - .20), np.abs(z - 2.28) - .085))
        for sx in (-1, 1):  # engaged columns with bud capitals
            r = np.hypot(x - sx * .70, y + hy + .015)
            bud = .118 + .050 * np.exp(-((z - 1.50) / .13) ** 2) - .012 * np.exp(-((z - 1.30) / .03) ** 2) + .006 * np.cos(np.arctan2(y + hy, x - sx * .70) * 8)
            d = np.minimum(d, np.maximum(r - bud, np.maximum(z - 1.76, -z)))
        door = np.maximum(np.maximum(a - .34, z - 1.36), np.maximum(y - .18, -y - 2))
        frame_ = np.maximum(np.maximum(a - .455, z - 1.50), np.maximum(-y - hy - .055, y))
        d = np.maximum(np.minimum(d, frame_), -door)
        d = np.maximum(d, -(ell(q, (1.18, .55, 2.36), (.62, .60, .46)) + .05 * noise(q * 5) + .03 * dice_(x / .3, y / .3, z / COURSE)))  # one corner of the roof has gone
        return d

    def body(w):
        q = own(w)
        z = q[:, 2]
        u, side = four(q, 1.04, .80)
        gap, dice = cells_of(u, z, .50, 21.0)
        front = (~side) & (q[:, 1] < 0)
        d = worn(shape(q), q, gap, dice)
        d = d + .030 * carved(q[:, 0] * 1.15, (z - 1.66) * 1.35 + 2.18) * front * (np.abs(z - 1.66) < .20)
        d = d + .014 * signs(u, z, 4.0) * (((np.abs(np.abs(q[:, 0]) - .395) < .05) & front & (z < 1.4)) | (side & (z > .6) & (z < 1.72) & (np.abs(np.abs(q[:, 1]) - .30) < .10)) | (np.abs(z - 2.28) < .07))
        return d * .72

    def col(w):
        v = own(w)
        z = v[:, 2]
        u, side = four(v, 1.04, .80)
        gap, dice = cells_of(u, z, .50, 21.0)
        c = stone(v, w, u, z, gap, dice, .30)
        front = (~side) & (v[:, 1] < 0)
        c = mixc(carved(v[:, 0] * 1.15, (z - 1.66) * 1.35 + 2.18) * front * (np.abs(z - 1.66) < .20) * .6, c, (.090, .046, .020, 1))
        c = mixc(front * (np.hypot(v[:, 0], (z - 1.66) * 1.17) < .108) * soft(noise(v * 14), -.35, .2) * .8, c, (.300, .065, .030, 1))
        bands = (np.sin(u * 34) > 0) * soft(z, 1.90, 1.95) * (z < 2.19) * soft(noise(v * 6 + 3), -.35, .15)
        c = mixc(bands * .62, c, (.055, .155, .185, 1))  # the painted leaves of the moulding
        inside = (np.abs(v[:, 0]) < .335) & (v[:, 1] > -.72) & (z < 1.35)
        return mixc(inside * .80, c, (.045, .024, .010, 1))
    sculpt(body, *box(m, s, (-1.30, -1.10, 0), (1.30, 1.10, 2.42)), 'sandstone', col, 3400, .0205)
    # the obelisk: its foot still stands, leaning out over the sand; the upper half broke off; the tip still has some of its gilding
    for a, b, wa, wb, tip in ((V(-1.62, -.62, -.62), V(-2.02, -1.02, 1.34), .225, .175, False), (V(-1.52, -1.62, .13), V(-.02, -1.78, .10), .175, .110, True)):
        L = np.linalg.norm(b - a)
        e = (b - a) / L
        f = unit(np.cross(V(0, 0, 1), e))
        M = np.stack([e, f, np.cross(e, f)], 1) @ home.rot('x', 18 if tip else 8)

        def beam(q, a=a, M=M, L=L, wa=wa, wb=wb, tip=tip):
            o = (q - a) @ M
            t = np.clip(o[:, 0] / L, 0, 1)
            half = wa + (wb - wa) * t
            n = np.maximum(np.abs(o[:, 1]), np.abs(o[:, 2]))
            d = np.maximum(n - half, np.abs(o[:, 0] - L / 2) - L / 2)
            if tip:
                d = np.maximum(d, n - .62 * (L - o[:, 0]))
                d = np.maximum(d, -(o[:, 0] - .05 * np.sin(o[:, 1] * 22) - .04))
            else:
                d = np.maximum(d, o[:, 0] - L + .05 + .05 * np.sin(o[:, 1] * 22 + 2))
            u = np.where(np.abs(o[:, 1]) > np.abs(o[:, 2]), o[:, 2], o[:, 1])
            cut = signs(o[:, 0] * .8, u * .8 + .075, 9.0) * (np.abs(u) < half * .62) * (o[:, 0] < L - .30 * tip)
            return (d + .014 * cut + .005 * noise(q * 20) + .10 * np.maximum(0, noise(q * 3.2) - .42)) * .75

        def paint(v, a=a, M=M, L=L, wa=wa, wb=wb, tip=tip):
            o = (v - a) @ M
            u = np.where(np.abs(o[:, 1]) > np.abs(o[:, 2]), o[:, 2], o[:, 1])
            c = mixc(np.clip(.45 + .5 * noise(v * 4) + .25 * noise(v * 22), 0, 1), STONE_B, STONE_C)
            c = mixc(signs(o[:, 0] * .8, u * .8 + .075, 9.0) * (np.abs(u) < .11) * .6, c, (.090, .046, .020, 1))
            if tip:
                c = mixc((o[:, 0] > L - .19) * soft(noise(v * 9 + 4), -.45, .05) * .85, c, (.900, .560, .100, 1))
            return mixc(soft(.10 - v[:, 2] + .05 * noise(v * 6), 0, .08) * .8, c, V(*SAND) * V(.95, .93, .90, 1))
        lo, hi = np.minimum(a, b) - .34, np.maximum(a, b) + .34
        sculpt(beam, V(lo[0], lo[1], -.05), hi, 'sandstone', paint, 420, .0140)
    crumbs(((-.95, -.98, .08, .22, .16, .12, .5, 14), (-.40, -1.28, .05, .15, .12, .09, -.4, -22), (2.15, -.92, .09, .22, .16, .12, 1.0, 16), (2.35, .55, .08, .19, .15, .11, 2.0, -12), (1.62, -1.45, .05, .15, .11, .09, .2, 30), (-1.15, .55, .05, .18, .13, .10, .9, 24)))
    sand_(((.75, -.98, .32, 1.00, .40), (-.82, .15, .70, .46, .90), (1.62, -.45, .40, .46, .70), (1.10, 1.45, .22, .80, .40), (-1.72, -.55, .34, .46, .40), (-.75, -1.72, .14, .70, .30)), (.10, 0), (2.70, 2.25), 500)


# ---- the pyramid -----------------------------------------------------------------------------------------------------------------
STEP, BASE = .37, 1.92


def ruin_pyramid():
    own, m, s = way(-9, 9, -18, (.10, .02, -.62))

    def body(w):
        q = own(w)
        x, y, z = q.T
        a, b = np.abs(x), np.abs(y)
        n = np.maximum(a, b)
        d = 9 + 0 * x
        for kk in range(8):  # (every step goes down to the ground: no joint runs through the inside)
            lip = .030 * soft(z, (kk + 1) * STEP - .10, (kk + 1) * STEP - .08)
            d = np.minimum(d, np.maximum(n - (BASE - .235 * kk) - lip, z - (kk + 1) * STEP))
        d = np.maximum(d, z - 7.3 * STEP)
        # stones that have come down: the corner on the right in front, some along the edges, the top
        row = np.floor(z / STEP)
        bx, by = (np.floor(x / .46 + .5 * (row % 2)) + .5 - .5 * (row % 2)) * .46, (np.floor(y / .46) + .5) * .46
        half = BASE - .235 * np.clip(row, 0, 7)
        rim = np.maximum(np.abs(bx), np.abs(by)) > half - .40
        gone = rim * (dice_(bx / .46, by / .46, row) < .10 + .62 * soft(bx - by, 1.9, 3.1) + .55 * soft(z, 2.05, 2.6))
        d = np.maximum(d, np.where(gone > 0, .26 - np.maximum(0, half - n), -9))
        # the way in: jambs, a heavy lintel, a dark passage
        out = -y - 1.02
        porch = np.maximum(np.maximum(a - .52, z - 1.62), np.maximum(-y - 1.80, y + .6))
        lintel = np.maximum(np.maximum(a - .66, np.abs(z - 1.66) - .13), np.maximum(-y - 1.90, y + .6))
        d = np.minimum(d, np.minimum(porch, lintel))
        d = np.maximum(d, -np.maximum(np.maximum(a - .30, z - 1.38), np.maximum(y + .55, -y - 3)))
        u, side = four(q, BASE - .235 * z / STEP, BASE - .235 * z / STEP)
        gap, dice = cells_of(u * .73 / .73, z * COURSE / STEP, .50, 13.0)
        d = worn(d, q, gap, dice, .026)
        cut = signs(x, z, 3.0) * (a < .62) * (np.abs(z - 1.66) < .10) * (y < -1.6) + signs(x, z, 6.0) * (np.abs(a - .41) < .07) * (z < 1.5) * (y < -1.6)
        return (d + .014 * cut) * .70

    def col(w):
        v = own(w)
        x, y, z = v.T
        u, side = four(v, BASE - .235 * z / STEP, BASE - .235 * z / STEP)
        gap, dice = cells_of(u, z * COURSE / STEP, .50, 13.0)
        c = stone(v, w, u, z, gap, dice, .36)
        c = mixc(soft(z / STEP % 1, .10, .0) * .45, c, V(*SAND) * V(.95, .93, .90, 1))  # sand lies on every step
        blue = (np.abs(z - 1.66) < .05) * (np.abs(x) < .60) * (y < -1.6) * soft(noise(v * 8), -.3, .2)
        c = mixc(blue * .55, c, (.055, .155, .185, 1))
        return mixc((np.abs(x) < .295) * (z < 1.37) * (y > -1.70) * (y < -.4) * .85, c, (.040, .021, .009, 1))
    sculpt(body, *box(m, s, (-1.95, -1.95, 0), (1.95, 1.95, 2.72)), 'sandstone', col, 4800, .0240)
    crumbs(((1.55, -1.95, .10, .25, .18, .14, .5, 14), (2.05, -1.55, .08, .22, .17, .13, -.4, -22), (1.95, -2.05, .05, .17, .13, .10, 1.0, 26), (1.15, -2.22, .05, .16, .12, .10, .2, 30), (2.35, -.95, .08, .20, .15, .12, 2.0, -12), (-1.05, -2.15, .06, .20, .14, .11, .9, 24),
            (1.35, -1.55, .30, .20, .15, .12, 1.4, 35)))
    sand_(((-1.62, .30, 1.00, .62, 1.10), (-1.45, -1.35, .72, .62, .52), (-.35, 1.72, .46, 1.20, .46), (-.60, -2.0, .44, .60, .40), (1.95, .55, .24, .46, 1.05), (1.75, -1.60, .20, .60, .45), (.35, -2.12, .24, .6, .36)), (0, -.08), (2.80, 2.70), 560)


# ---- the colonnade ---------------------------------------------------------------------------------------------------------------
def column(q, x, y, h, top):
    """A column like a bundle of reeds: a round foot, a swelling shaft tied under its head, an open flower that carries a slab; broken off at `h` if it has lost its head."""
    r, a, z = np.hypot(q[:, 0] - x, q[:, 1] - y), np.arctan2(q[:, 1] - y, q[:, 0] - x), q[:, 2]
    shaft = .205 - .018 * z + .012 * np.sin(np.clip(z, 0, 1.2) * 2.6) + .010 * np.abs(np.cos(a * 6))
    d = np.maximum(r - shaft, z - h)
    d = np.minimum(d, np.maximum(r - .285, np.abs(z - .13) - .09))
    if top:
        for k in range(4):
            d = np.minimum(d, np.maximum(r - shaft - .014, np.abs(z - (h - .62) + k * .042) - .015))
        t = np.clip((z - h + .50) / .44, 0, 1)
        bell = .165 + .175 * t ** 2.2 + .014 * np.abs(np.cos(a * 8)) * t
        d = np.minimum(d, np.maximum(r - bell, np.maximum(z - h + .05, h - .50 - z)))
        d = np.minimum(d, np.maximum(np.maximum(np.abs(q[:, 0] - x), np.abs(q[:, 1] - y)) - .205, np.abs(z - h - .02) - .07))
    return d


def ruin_colonnade():
    own, m, s = way(6, 7, -21, (.42, .10, -.52))
    HIGH = 2.62
    STAND = ((-1.30, .55, HIGH, True), (-.43, .55, HIGH, True), (.43, .55, HIGH, True), (1.30, .55, 1.55, False), (-1.30, -.55, HIGH, True), (-.43, -.55, 1.22, False), (1.30, -.55, .78, False))

    def skin(v, w, z):
        c = mixc(np.clip(.35 + .5 * noise(v * 4) + .3 * dice_(np.floor(z / .42) + np.floor(v[:, 0]) * 7, np.floor(v[:, 1])), 0, 1), STONE_A, STONE_C)
        c = mixc(soft(noise(v * V(9, 9, .8) + 2), .10, .5) * .4, c, (.130, .070, .032, 1))
        return c
    for i, (x, y, h, top) in enumerate(STAND):
        lean = home.rot('x', (0, 0, 0, 4, 0, -5, 3)[i]) @ home.rot('y', (0, 0, 0, 6, 0, 4, -4)[i])
        o = V(x, y, 0)

        def loc(w, o=o, lean=lean):
            return (own(w) - o) @ lean + o

        def fn(w, x=x, y=y, h=h, top=top, i=i, loc=loc):
            q = loc(w)
            d = column(q, x, y, h if top else h + .10 * noise(q * 7 + i) + .16 * (q[:, 0] - x), top)
            z = q[:, 2]
            joint = np.abs((z / .52 + .3 * i) % 1 - .5) * .52
            d = d + .016 * np.exp(-((joint - .26) / .010) ** 2) + .006 * noise(q * 7) + .004 * noise(q * 24) + .10 * np.maximum(0, noise(q * 2.6 + i) - .36)
            return (d + .011 * signs(np.arctan2(q[:, 1] - y, q[:, 0] - x) * .22, z, i) * (np.abs(z - 1.35) < .30)) * .72

        def col(w, h=h, top=top, loc=loc, x=x, y=y):
            v = loc(w)
            z = v[:, 2]
            c = skin(v, w, z)
            if top:
                a = np.arctan2(v[:, 1] - y, v[:, 0] - x)
                petal = (np.cos(a * 8) > .1) * soft(z, h - .46, h - .42) * (z < h - .06)
                c = mixc(petal * soft(noise(v * 7), -.4, .1) * .62, c, (.055, .165, .175, 1))
                c = mixc((np.abs(z - (h - .68)) < .09) * soft(noise(v * 7 + 3), -.4, .1) * .55, c, (.320, .070, .030, 1))
            return mixc(soft(.24 - w[:, 2] + .10 * noise(v * 5), 0, .16) * .85, c, V(*SAND) * V(.95, .93, .90, 1))
        c0 = V(x, y, 0) @ m.T + s
        c1 = V(x, y, h) @ m.T + s
        lo, hi = np.minimum(c0, c1) - .48, np.maximum(c0, c1) + .48
        sculpt(fn, V(lo[0], lo[1], -.05), V(hi[0], hi[1], max(.3, hi[2] - .20)), 'sandstone', col, 920 if top else 480 if h > 1 else 300, .0150)
    # beams that still lie on them, and one that hangs from the last column to the sand
    beams = [((-.87, .55, HIGH + .24), (.68, .225, .165), 0, 0, 0), ((.10, .55, HIGH + .24), (.33, .225, .165), 0, 0, 2), ((-1.30, 0, HIGH + .24), (.225, .72, .165), 0, 0, 0)]
    for i, (c, half, rz, rx, ry) in enumerate(beams):
        M = home.rot('z', rz) @ home.rot('x', rx) @ home.rot('y', ry)
        C = V(*c)

        def fn(w, C=C, half=half, M=M, i=i):
            q = own(w)
            d = block(q, C, half, .020, M)
            u = q[:, 0] + q[:, 1]
            if i == 1:
                d = np.maximum(d, q[:, 0] - .30 + .10 * noise(q * 6) + .4 * (q[:, 2] - C[2]))
            return (d + .014 * signs(u, q[:, 2] - C[2] + .075, i + 2.0) * (np.abs(q[:, 2] - C[2]) < .085) + .007 * noise(q * 8) + .10 * np.maximum(0, noise(q * 3 + i) - .38)) * .75

        def col(w, C=C):
            v = own(w)
            c = skin(v, w, v[:, 2])
            return mixc((np.abs(np.abs(v[:, 2] - C[2]) - .125) < .022) * soft(noise(v * 8), -.35, .1) * .6, c, (.055, .165, .175, 1))
        P = C @ m.T + s
        r = max(half) + .25
        sculpt(fn, P - V(r, r, .42), P + V(r, r, .42), 'sandstone', col, 150, .0165)
    C, M = V(1.30, -.10, .56), home.rot('z', 32) @ home.rot('y', 38)  # fallen: one end in the sand

    def fell(q):
        d = block(q, C, (.78, .20, .165), .020, M)
        o = (q - C) @ M
        return (d + .014 * signs(o[:, 0], o[:, 2] + .075, 7.0) * (np.abs(o[:, 2]) < .085) + .008 * noise(q * 8) + .10 * np.maximum(0, noise(q * 3 + 5) - .34)) * .75
    sculpt(fell, C - .98, C + .98, 'sandstone', lambda v: mixc(soft(.2 - v[:, 2], 0, .1) * .8, skin(v, v, v[:, 2]), V(*SAND)), 190, .0165)
    # drums and a head of the columns that came down
    for x, y, z, r, L, rz, tilt, head_ in ((.10, -1.28, .15, .205, .27, 24, 90, False), (.68, -1.42, .13, .200, .24, 38, 84, False), (-.62, -1.45, .20, .33, .25, -25, 118, True), (1.86, -.55, .12, .20, .25, 80, 76, False)):
        o, M = V(x, y, z), home.rot('z', rz) @ home.rot('y', tilt)

        def drum(q, o=o, M=M, r=r, L=L, head_=head_):
            p = (q - o) @ M
            a, rr = np.arctan2(p[:, 1], p[:, 0]), np.hypot(p[:, 0], p[:, 1])
            wide = r + .010 * np.abs(np.cos(a * 6)) if not head_ else r * (.50 + .55 * np.clip((p[:, 2] + L) / (2 * L), 0, 1) ** 2) + .014 * np.abs(np.cos(a * 8))
            return (np.maximum(rr - wide, np.abs(p[:, 2]) - L) + .008 * noise(q * 9) + .10 * np.maximum(0, noise(q * 3.4) - .36)) * .75

        def col(v, o=o, M=M, L=L, head_=head_):
            c = skin(v, v, v[:, 2])
            if head_:
                p = (v - o) @ M
                c = mixc((np.cos(np.arctan2(p[:, 1], p[:, 0]) * 8) > .1) * (np.abs(p[:, 2]) < L - .02) * soft(noise(v * 7), -.4, .1) * .6, c, (.055, .165, .175, 1))
            return mixc(soft(.10 - v[:, 2] + .05 * noise(v * 6), 0, .08) * .8, c, V(*SAND) * V(.95, .93, .90, 1))
        sculpt(drum, o - .44, o + .44, 'sandstone', col, 190, .0135)

    crumbs(((-1.75, -1.10, .06, .19, .14, .11, .5, 14), (1.35, -1.42, .06, .19, .14, .11, -.4, -22), (2.02, .35, .08, .21, .16, .12, 1.0, 16), (-.08, -.20, .12, .17, .12, .10, .2, 30)))
    sand_(((-1.55, .55, .80, .60, .85), (-.35, 1.22, .50, 1.05, .42), (-1.45, -.85, .46, .60, .50), (1.75, .35, .30, .55, .85), (.60, -.95, .22, .90, .42), (1.75, -.85, .26, .50, .40)), (0, -.05), (2.75, 2.15), 520)


ALL = {'ruins_b': ['ruin_tower', 'ruin_fallen_shrine'], 'ruins_c': ['ruin_pyramid', 'ruin_colonnade']}
home.OTHER.update({n: globals()[n] for l in ALL.values() for n in l})


def make_(names):
    def make():
        home.GRID = 7.0
        lay(names)
    return make


THINGS = {tile: {'make': make_(names), 'poses': poses(names), 'seed': 197 + i, **{**wild._all, 'paint': ruins.PAINT, 'tile': 2048, 'half': True, 'reach': .10, 'cage': .05}} for i, (tile, names) in enumerate(ALL.items())}
