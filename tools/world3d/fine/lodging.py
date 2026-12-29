"""What a tavern with beds for the night still lacked, after the owner's picture (29 December 2026): the frame and curtains of a four-poster (it stands round the
owner's bed), a hide before the fire, the board with the keys of the rooms. Life size, the front to -y; one tile, 'lodge_a'."""
import math
import numpy as np
from shapes import *
import home, small, wild, hall
from home import V, at, rot, P, lay, poses
from small import sculpt, ell, pill, block, blend, mixc, soft, BRASS, turned_

DW = (.10, .05, 0, .6)
RED_ = (.30, .028, .024, 1)


def four_poster():
    """Turned posts, rails between them, red curtains drawn back to each post and tied; open above, so that one sees who sleeps."""
    X, Y0, Y1, H = .84, -.92, .90, 2.02
    for x in (-X, X):
        for y in (Y0, Y1):
            with at((x, y, 0)):
                turned_([(.040, 0), (.056, .02), (.056, .16), (.040, .19), (.050, .24), (.050, .62), (.036, .66), (.048, .72), (.030, .84), (.034, 1.5), (.026, 1.80), (.044, 1.86), (.044, H + .03), (.026, H + .05), (.040, H + .10), (.030, H + .14), (0, H + .15)], 'dark', DW, 9, lo_rows=[0, 2, 5, 7, 8, 10, 12, 14, 16])
    for y in (Y0, Y1):
        P((-X, y, H - .03), (X, y, H - .03), .075, .045, kind='dark')
    for x in (-X, X):
        P((x, Y0, H - .03), (x, Y1, H - .03), .075, .045, up=(1, 0, 0), kind='dark')

    def red(v):
        k = .78 + .22 * np.sin(np.arctan2(v[:, 1] - np.round(v[:, 1]), v[:, 0]) * 3) * 0 + .12 * noise(v * (9, 9, 2))
        hem = (v[:, 2] < .34) & (v[:, 2] > .29)
        c = np.asarray(RED_) * np.clip(k, .5, 1.2)[:, None]
        c[:, 3] = 1
        return mixc(hem * .9, c, (.42, .24, .07, 1))
    for sx in (-1, 1):
        for y, out in ((Y0, 1), (Y1, -1)):
            c = V(sx * (X - .01), y + out * .13)

            def drape(q, c=c):
                z = q[:, 2]
                tie = np.exp(-((z - 1.02) / .10) ** 2)
                wide = .060 + .055 * soft(z, 1.1, 1.95) + .050 * soft(-z, -1.0, -.35) - .022 * tie
                d = q[:, :2] - c
                a = np.arctan2(d[:, 1], d[:, 0])
                fold = (.016 * (1 - .7 * tie)) * np.sin(a * 7 + 1.4 * np.sin(z * 2.2))
                body = np.hypot(d[:, 0] / .62, d[:, 1] / 1.25) - wide - fold
                return np.maximum(body * .6, np.abs(z - 1.13) - .85)
            sculpt(drape, (c[0] - .13, c[1] - .21, .26), (c[0] + .13, c[1] + .21, 2.0), 'gown', red, 90, .008)
            with at((c[0], c[1], 1.00)):
                turned_([(.052, 0), (.062, .012), (.062, .034), (.052, .046)], 'gown', (.45, .27, .08, 1), 8, lo_rows=[0, 1, 3])

    def head(q):  # the cloth behind the pillows
        y = Y1 - .03 + .014 * np.sin(q[:, 0] * 34 + .8 * np.sin(q[:, 2] * 3))
        return np.maximum(np.maximum(np.abs(q[:, 1] - y) - .010, np.abs(q[:, 0]) - .74), np.abs(q[:, 2] - 1.42) - .55)
    sculpt(head, (-.78, Y1 - .09, .84), (.78, Y1 + .04, 2.0), 'gown', red, 60, .008)


def hide_rug():
    """The hide of a deer: neck, four legs and a tail, the back dark, the flanks fawn, a pale rim."""
    legs = [((.42, .28), (.80, .56)), ((.42, -.28), (.80, -.58)), ((-.44, .28), (-.84, .56)), ((-.44, -.28), (-.82, -.60))]

    def flat(p):
        d = blend(*[np.hypot(p[:, 0] / rx, p[:, 1] / ry) * min(rx, ry) - min(rx, ry) for rx, ry in ((.72, .42),)], np.hypot(np.maximum(np.abs(p[:, 0] - .74) - .16, 0), p[:, 1]) - .15, k=.16)
        for a, b in legs:
            a, b = V(*a), V(*b)
            t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            d = blend(d, np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - (.155 - .085 * t), k=.10)
        tail = np.hypot(np.maximum(np.abs(p[:, 0] + .84) - .10, 0), p[:, 1]) - .045
        return blend(d, tail, k=.05) + .020 * noise(np.stack([p[:, 0] * 9, p[:, 1] * 9, 0 * p[:, 0]], 1)) + .008 * noise(np.stack([p[:, 0] * 34, p[:, 1] * 34, 0 * p[:, 0]], 1))

    def body(q):
        rim = flat(q[:, :2])
        wave = .012 * np.sin(q[:, 0] * 5 + 2 * q[:, 1]) * soft(rim, -.35, 0) + .010
        thick = .014 * soft(-rim, 0, .10) + .010
        return np.maximum(rim, np.abs(q[:, 2] - .014 - wave) - thick)

    def fur(v):
        r = flat(v[:, :2])
        n = noise(v * (5, 5, 0)) + .5 * noise(v * (16, 16, 0))
        hair = noise(np.stack([v[:, 0] * 26 + 5 * np.abs(v[:, 1]), v[:, 1] * 110, 0 * v[:, 0]], 1))
        k = mixc(soft(np.abs(v[:, 1]) + .07 * n, .05, .30), (.120, .058, .026, 1), (.34, .185, .085, 1))
        k = mixc(soft(r + .03 * n, -.11, -.01), k, (.60, .47, .32, 1))
        return np.clip(k * (1 + .28 * hair)[:, None], 0, 1) * (1, 1, 1, 0) + (0, 0, 0, 1)
    sculpt(body, (-1.06, -.80, -.02), (1.06, .80, .07), 'fur_', fur, 190, .0075)


def key_board():
    """An oak board on the wall with eight keys on brass hooks, a number plate over each, a shelf with a bell. Its back at y = .5."""
    z0, z1 = 1.30, 1.98
    for i in range(4):
        z = z0 + (z1 - z0) * (i + .5) / 4
        P((-.47, .478, z), (.47, .478, z), (z1 - z0) / 4 - .004, .034, kind='oak')
    for x in (-.49, .49):
        P((x, .462, z0 - .03), (x, .462, z1 + .03), .055, .056, kind='dark')
    P((-.54, .452, z1 + .045), (.54, .452, z1 + .045), .060, .080, kind='dark')
    P((-.54, .400, z0 - .045), (.54, .400, z0 - .045), .200, .034, up=(0, 0, 1), kind='dark')
    for r in range(2):
        for i in range(4):
            x, z = -.33 + .22 * i, z1 - .10 - .32 * r
            sculpt(lambda q, x=x, z=z: block(q, (x, .456, z), (.045, .008, .024), .006), (x - .06, .44, z - .04), (x + .06, .47, z + .04), 'brass', BRASS, 8, .003)
            sweep(np.array([(x, .46, z - .055), (x, .425, z - .062), (x, .418, z - .045)]), .007, 'brass', sides=5, dense=8, par=BRASS)
            if (r, i) in ((0, 2), (1, 0)):
                continue  # (two rooms are let)
            ring_ = np.array([(x + .030 * math.cos(a), .422, z - .092 + .034 * math.sin(a)) for a in np.linspace(0, math.tau, 8)[:-1]])
            sweep(ring_, .0085, 'iron', sides=3, dense=6, par=(0, 0, 0, .7), closed=True)
            sweep(np.array([(x, .422, z - .126), (x, .422, z - .235)]), .0095, 'iron', sides=3, dense=6, par=(0, 0, 0, .7))
            sculpt(lambda q, x=x, z=z: np.minimum(block(q, (x + .024, .422, z - .222), (.020, .006, .010), .003), block(q, (x + .020, .422, z - .192), (.016, .006, .008), .003)), (x - .01, .40, z - .25), (x + .06, .44, z - .17), 'iron', (0, 0, 0, .7), 8, .003)
    with at((.36, .39, z0 - .028)):
        turned_([(.062, 0), (.058, .010), (.050, .020), (.040, .062), (.016, .080), (.010, .096), (.016, .104), (0, .112)], 'brass', BRASS, 9, lo_rows=[0, 2, 3, 4, 7])


LODGE = ['four_poster', 'hide_rug', 'key_board']
home.OTHER.update({n: globals()[n] for n in LODGE})
PAINT = {**wild.PAINT, **hall.PAINT, 'fur_': small._t(rough=.92, mottle=.35, grain=(30, 160, 30), bump=.0030)}
THINGS = {'lodge_a': {'make': lambda: lay(LODGE), 'poses': poses(LODGE), 'seed': 151, **{**hall._all, 'paint': PAINT}}}
