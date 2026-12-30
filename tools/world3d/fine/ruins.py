"""Ruins that the desert has half swallowed (S5-05), after the drawn ones of the old game (assets/rendered/desert_ruins.png): the gate, broken off on one side, its arch full of
sand, and beside it the head of a giant statue. On the tile 'ruins'. Three cells wide, two deep; front = -y."""
import math
import numpy as np
from shapes import *
import home
import small
import wild
import forage
from home import V, at, lay, poses
from small import sculpt, ell, pill, block, blend, mixc, soft, TAU
from forage import ring, GOLD, SAND

STONE_A, STONE_B, STONE_C = (.370, .215, .082, 1), (.610, .400, .170, 1), (.760, .555, .285, 1)
COURSE = .27


def cells_of(u, z, wide, seed):
    """Courses of blocks on a face: how far a point is from the next joint, and a number for its block."""
    k = np.floor(z / COURSE)
    shift = np.modf(np.abs(np.sin(k * 12.9 + seed) * 43.7))[0]
    w = wide * (.80 + .45 * np.modf(np.abs(np.sin(k * 7.3 + seed) * 91.1))[0])
    t = u / w + shift
    j = np.floor(t)
    gap = np.minimum(np.minimum((t - j), (1 - t + j)) * w, np.minimum(z / COURSE - k, 1 - z / COURSE + k) * COURSE)
    return gap, np.modf(np.abs(np.sin(j * 127.1 + k * 311.7 + seed) * 4375.85))[0]


def gate_body(q):
    x, y, z = q.T
    lean = .045 * np.clip(z, 0, 4)
    hx, hy = 1.42 - lean, .78 - lean * .8
    foot = soft(.62 - z, 0, .04) * .07
    d = np.maximum(np.abs(x) - hx - foot, np.abs(y) - hy - foot)
    for s in (-1, 1):  # pillars in the front and back wall
        for px in (.80, 1.22):
            d = np.minimum(d, np.maximum(np.abs(x - s * (px - lean * .5)) - .115, np.maximum(np.abs(y) - hy - .075, z - 2.42)))
    d = np.minimum(d, np.maximum(np.maximum(np.abs(x) - hx - .10, np.abs(y) - hy - .13), np.abs(z - 2.52) - .10))
    d = np.minimum(d, np.maximum(np.maximum(np.abs(x) - hx - .17, np.abs(y) - hy - .20), np.abs(z - 2.93) - .10))
    # what is left standing: whole on the left, broken down in steps on the right
    row = np.floor(z / COURSE)
    bx, by = (np.floor(x / .47 + .5 * (row % 2)) + .5 - .5 * (row % 2)) * .47, (np.floor(y / .52) + .5) * .52  # whole blocks are there or gone
    dice = np.modf(np.abs(np.sin(np.round(bx / .94) * 27.1 + np.round(by / .52) * 311.7) * 4375.85))[0]
    H = 3.52 - 2.15 * soft(bx, .45, 1.45) - .60 * soft(-bx, 1.0, 1.3) - .50 * dice * (1 + .6 * (np.abs(by) < .4))
    H = np.round(H / COURSE) * COURSE + .025 * noise(q * 8)
    d = np.maximum(d, (z - H) * .8)
    # the passage
    arch = np.maximum(np.where(z < 1.36, np.abs(x) - .52, np.hypot(x, z - 1.36) - .52), np.abs(y) - 2)
    d = np.maximum(d, -arch)
    ringed = np.abs(np.hypot(x, np.maximum(z - 1.36, 0)) - .64) - .10  # the ring of the arch stands out a little
    d = np.minimum(d, np.maximum(np.maximum(ringed, np.abs(y) - hy - .055), np.maximum(-arch, 1.1 - z)))
    # niches for statues beside the passage
    for s in (-1, 1):
        d = np.maximum(d, -np.maximum(np.where(z < 1.70, np.abs(x - s * 1.00) - .085, np.hypot(x - s * 1.00, z - 1.70) - .085), np.maximum(-y - hy - .2, y + hy - .10)))
    return d


def carved(x, z):
    """The picture over the arch: a sun with wings, feathers in three rows; 1 where it is cut in."""
    r = np.hypot(x, (z - 2.18))
    sun = np.exp(-((r - .150) / .020) ** 2) + np.exp(-((r - .085) / .010) ** 2)
    a = np.abs(x)
    droop = .10 * (a / 1.1) ** 2
    w = z - 2.18 + droop
    wing = (a > .17) & (a < 1.05) & (np.abs(w) < .125 - .05 * a)
    row = np.exp(-(((w + .125) * 24 % 2 - 1) / .30) ** 2) * wing
    feather = np.exp(-(((a * 15 + w * 5) % 1 - .5) / .13) ** 2) * wing
    rim = np.exp(-((np.abs(w) - .125 + .05 * a) / .012) ** 2) * ((a > .17) & (a < 1.06))
    return np.clip(sun + np.maximum(row, feather) * .8 + rim, 0, 1)


def signs(u, z, seed):
    """Rows of cut signs, too worn to read."""
    i, j = np.floor(u / .12), np.floor(z / .15)
    a, b = u / .12 - i - .5, z / .15 - j - .5
    k = np.modf(np.abs(np.sin(i * 17.3 + j * 53.1 + seed) * 971.3))[0]
    stroke = np.where(k < .25, np.abs(np.hypot(a, b) - .24), np.where(k < .5, np.minimum(np.abs(a), np.abs(b - .15)), np.where(k < .75, np.abs(a - b * .7), np.minimum(np.abs(b + .22), np.abs(np.hypot(a, b - .1) - .16)))))
    return np.exp(-(stroke / .055) ** 2) * (np.abs(a) < .38) * (np.abs(b) < .40)


LEAN = home.rot('z', -5) @ home.rot('x', 9) @ home.rot('y', 17)  # one corner has sunk: it leans towards the camera's right and back, buried there to the spring of its arch
SUNK = V(.10, .10, -.55)


def ruin_gate():
    own = lambda q: (q - SUNK) @ LEAN  # a place as the gate has it that stood upright once

    def face(q):  # which wall a point belongs to, and its way along it
        x, y, z = q.T
        side = np.abs(x) - 1.42 + .045 * z > np.abs(y) - .78 + .036 * z
        return np.where(side, y + 5, x), z, side

    def body(w):
        q = own(w)
        u, z, side = face(q)
        d = gate_body(q)
        gap, dice = cells_of(u, z, .52, 3.0)
        d = d + .024 * np.exp(-(gap / .013) ** 2) + .014 * (dice - .5) + .007 * noise(q * 6) + .005 * noise(q * 22)
        worn = np.maximum(0, noise(q * V(2.4, 2.4, 3.4) + 7))
        d = d + .075 * np.maximum(0, worn - .30) * 1.6  # whole pieces have come off
        front = (~side) & (q[:, 1] < 0)
        d = d + .036 * carved(q[:, 0], z) * front * (np.abs(z - 2.18) < .30)
        d = d + .013 * signs(u, z, 2.0) * front * ((np.abs(np.abs(q[:, 0]) - .81) < .10) | (np.abs(z - 2.93) < .08))
        return d * .72

    def col(w):
        v = own(w)
        u, z, side = face(v)
        gap, dice = cells_of(u, z, .52, 3.0)
        c = mixc(np.clip(.25 + .60 * dice + .35 * noise(v * 5), 0, 1), STONE_A, STONE_B)
        c = mixc(soft(noise(v * 1.7 + 4), .05, .5) * .7, c, STONE_C)
        streak = soft(noise(np.stack([u * 9, z * .7, 0 * u + 2], 1)), .10, .5) * soft(z, .8, 2.4)
        c = mixc(streak * .45, c, (.130, .070, .032, 1))
        c = mixc(np.exp(-(gap / .012) ** 2) * .75, c, (.080, .042, .018, 1))
        front = (~side) & (v[:, 1] < 0)
        c = mixc(carved(v[:, 0], z) * front * (np.abs(z - 2.18) < .30) * .6, c, (.090, .046, .020, 1))
        blue = front * (np.hypot(v[:, 0], z - 2.18) < .125)
        c = mixc(blue * soft(noise(v * 14), -.35, .2) * .8, c, (.075, .200, .230, 1))  # a little of its paint is left
        red = front * (np.abs(np.abs(z - 2.52) - .0) < .05) * soft(noise(v * 7 + 1), .0, .3)
        c = mixc(red * .55, c, (.300, .065, .030, 1))
        return mixc(soft(.34 - w[:, 2] + .25 * soft(w[:, 0], .2, 1.8) + .18 * noise(v * 4), 0, .25) * .8, c, V(*SAND) * V(.95, .93, .90, 1))
    sculpt(body, (-1.75, -1.45, -.05), (2.75, 1.85, 3.75), 'sandstone', col, 3300, .0225)
    fallen = ((.62, -1.42, .10, .27, .19, .14, .5, 14), (1.05, -1.62, .06, .20, .16, .12, -.4, -22), (2.62, -.55, .10, .26, .17, .13, 1.0, 16), (.30, -1.62, .05, .16, .12, .10, .2, 30), (2.55, .55, .12, .25, .17, .13, 2.0, -12),
              (2.88, -.12, .04, .17, .14, .10, .9, 24), (1.45, -1.40, .16, .17, .13, .11, 1.4, 35), (.98, -1.30, .24, .15, .12, .09, .1, 48))
    for x, y, z, a, b, c, t, tilt in fallen:
        o, m = V(x, y, z), home.rot('z', math.degrees(t)) @ home.rot('x', tilt)
        s = rnd(9)
        sculpt(lambda q, o=o, m=m, a=a, b=b, c=c, s=s: block(q, o, (a, b, c), .022, m) + .012 * noise(q * 7 + s) + .006 * noise(q * 24 + s), o - (a + .10), o + (a + .10), 'sandstone', lambda v, s=s: mixc(soft(noise(v * 9 + s), -.5, .5), STONE_A, STONE_C), 26, .012)
    head(V(-1.34, -1.42, .43))
    drift()


def head(o):
    """The head of a giant king, sunk to its chin and tipped back: a wide striped headcloth with a snake over the brow, long eyes, a broken nose."""
    m = home.rot('z', 41) @ home.rot('x', -15) @ home.rot('y', 20)
    K = 2.75

    def local(q):
        return ((q - o) @ m) / K  # face to -y, crown up

    def fn(q):
        p = local(q)
        x, y, z = p.T
        P = np.stack([np.abs(x), y, z], 1)
        a = P[:, 0]
        face = blend(ell(p, (0, -.03, .02), (.125, .150, .185)), ell(p, (0, -.085, -.110), (.082, .085, .075)), k=.05)
        face = blend(face, ell(P, (.062, -.135, -.040), (.048, .042, .050)), k=.04)  # cheeks
        face = blend(face, pill(p, (0, -.172, .062), (0, -.215, -.028), .015, .025), k=.020)  # nose
        face = blend(face, ell(P, (.020, -.196, -.036), (.017, .017, .013)), k=.010)
        face = blend(face, pill(P, (.018, -.178, .072), (.108, -.128, .066), .012, .008), k=.012)  # brows
        face = np.maximum(face, -(ell(P, (.056, -.172, .036), (.036, .030, .017))))  # the hollows of the eyes, and the eyes with their lids
        face = np.minimum(face, ell(P, (.056, -.138, .035), (.029, .026, .0125)))
        for q0, q1 in (((.024, -.158, .040), (.056, -.170, .052)), ((.056, -.170, .052), (.094, -.146, .036))):  # the upper lids
            face = np.minimum(face, pill(P, q0, q1, .0052, .0052))
        face = blend(face, ell(p, (0, -.172, -.083), (.044, .024, .0095)), k=.007)  # lips
        face = blend(face, ell(p, (0, -.168, -.106), (.037, .024, .0105)), k=.007)
        face = face + .007 * np.exp(-((z + .0945) / .0045) ** 2) * (a < .044) * (y < -.14)
        ear = np.maximum(ell(P, (.140, -.040, .025), (.018, .032, .048)), -ell(P, (.156, -.050, .028), (.012, .018, .032)))
        face = np.minimum(face, ear)
        # the cloth: smooth over the skull, then flaring out behind the ears and falling to the shoulders
        dome = np.maximum(ell(p, (0, .035, .055), (.170, .185, .185)), -(z - .085 + .55 * np.maximum(y + .06, 0)))
        flare = .150 + .095 * soft(.17 - z, 0, .20) + .020 * soft(-.05 - z, 0, .2)
        wing = np.maximum(np.maximum(a - flare, np.abs(y - .035) - .062 - .02 * soft(.1 - z, 0, .2)), np.maximum(z - .165, -.34 - z))
        wing = np.maximum(wing, .092 - a + .35 * np.maximum(z, 0))
        stripe = .0052 * np.sin(z * 118)
        cloth = np.minimum(blend(dome, wing, k=.03) + stripe * (a > .10), ell(p, (0, .09, -.10), (.15, .09, .22)))
        band = np.maximum(np.abs(ell(p, (0, .020, .050), (.158, .182, .180))) - .013, np.abs(z - .098 - .20 * (y + .13)) - .016)
        snake = np.minimum(pill(p, (0, -.150, .095), (0, -.186, .170), .013, .017), ell(p, (0, -.192, .183), (.018, .024, .015)))
        snake = np.minimum(snake, ell(p, (0, -.172, .142), (.032, .010, .030)))
        d = np.minimum(np.minimum(face, cloth), np.minimum(band, snake))
        d = np.maximum(d, -(ell(p, (-.225, -.03, .10), (.085, .13, .10)) + .010 * noise(p * 20)))  # a shoulder of the cloth has come off
        d = np.maximum(d, -(ell(p, (.030, -.232, -.030), (.030, .022, .020)) + .006 * noise(p * 40)))  # and the tip of the nose
        crack = np.abs(x * .9 - z * .30 + .105 + .022 * noise(p * 9))
        return (d + .008 * np.exp(-(crack / .0035) ** 2) + .0032 * noise(p * 20) + .0020 * noise(p * 60)) * K * .72

    def col(v):
        p = local(v)
        a = np.abs(p[:, 0])
        c = mixc(np.clip(.55 + .45 * noise(v * 5) + .25 * noise(v * 22), 0, 1), STONE_A, STONE_C)
        eye = np.exp(-((np.hypot((a - .056) / 1.6, p[:, 2] - .035)) / .021) ** 4) * (p[:, 1] < -.10)
        c = mixc(eye * .75, c, (.085, .045, .020, 1))
        lid = (np.hypot((a - .056) / 1.9, (p[:, 2] - .035)) < .0135) & (p[:, 1] < -.148)
        c = mixc(lid * .85, c, (.800, .640, .400, 1))
        cloth = (a > .098) & (p[:, 1] > -.145) & ((a > .150) | (p[:, 2] > .085)) | (p[:, 2] > .118)
        k = soft(np.sin(p[:, 2] * 118), -.25, .25)
        c = mixc((cloth * (1 - k)) * soft(noise(v * 5 + 2), -.55, .1) * .80, c, (.050, .150, .185, 1))
        c = mixc((cloth * k) * soft(noise(v * 5 + 9), -.1, .4) * .45, c, (.780, .480, .110, 1))
        return mixc(soft(.17 - v[:, 2] + .06 * noise(v * 6), 0, .12) * .85, c, V(*SAND) * V(.95, .93, .90, 1))
    sculpt(fn, V(o[0] - .86, o[1] - .86, -.05), V(o[0] + .86, o[1] + .86, 1.36), 'sandstone', col, 1500, .0125)


def drift():
    """The sand that the wind has piled against it and into its arch."""
    piles = ((1.95, .25, .74, .72, 1.05), (.35, -.10, .52, .62, .95), (1.25, 1.25, .52, 1.0, .55), (2.05, -.75, .46, .60, .55), (-1.25, .85, .26, .70, .60), (-1.62, -1.72, .26, .62, .42), (-.75, -1.70, .16, .50, .40), (.55, -1.35, .20, .80, .38))

    def fn(q):
        x, y, z = q.T
        top = -.075 + sum(h * np.exp(-((x - cx) / a) ** 2 - ((y - cy) / b) ** 2) for cx, cy, h, a, b in piles) - .30 * soft(np.maximum(np.abs(x - .35) / 3.05, np.abs(y + .05) / 2.25), .78, 1.0)
        top = top + .016 * np.sin((y * .9 + x * .35) * 30 + 2.2 * noise(np.stack([x * 1.4, y * 1.4, 0 * x], 1))) * soft(top, 0, .1) + .010 * noise(q * 5)
        return (z - top) * .7
    sculpt(fn, (-2.75, -2.35, -.04), (3.45, 2.25, 1.0), 'sandy', lambda v: mixc(soft(noise(v * 8) + .3 * noise(v * 40), -.45, .55), V(*SAND) * V(1.22, 1.08, .94, 1), V(*SAND) * V(1.52, 1.38, 1.26, 1)), 520, .020)


RUINS = ['ruin_gate']
home.OTHER.update({n: globals()[n] for n in RUINS})
_t = small._t
PAINT = {**forage.PAINT, 'sandstone': _t(rough=.93, mottle=.42, grain=(46, 46, 90), bump=.004, dark='#3b1f0c', rub=.42, soil=.60)}


def wide():
    home.GRID = 7.0
    lay(RUINS)


THINGS = {'ruins': {'make': wide, 'poses': poses(RUINS), 'seed': 191, **{**wild._all, 'paint': PAINT, 'tile': 2048, 'half': True, 'reach': .10, 'cage': .05}}}
