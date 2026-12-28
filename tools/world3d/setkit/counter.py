"""Counters in one piece (the owner, 27 December: "Make sure counter looks like one continuous piece. This goes for all uses of counters").

One body, one foot, one row of pointed arches with even posts and one top, however long it is and round its corner too: no joints between cells.
Used by the taverns' and inns' sets (furniture.bar_counter) and by the pieces of the houses from the kit (pieces/stations.py).
"""
import math
import numpy as np
from .build import beam, box

ARCH = .47  # how far apart the posts stand, about


def front(p0, p1, high, post, panel, h=0.0, arches=True):
    """The dressed face from p0 to p1 (x, z on its plane), seen from outside with p0 on the left: foot, posts, arches, rail."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    long = np.linalg.norm(p1 - p0)
    way = (p1 - p0) / long
    out = np.array((-way[1], way[0]))  # (to the south for a face that runs to the east)
    at = lambda u, y, d=0.0: (p0[0] + way[0] * u + out[0] * d, h + y, p0[1] + way[1] * u + out[1] * d)
    up = (out[0], 0, out[1])
    beam(at(-.03, .065, .012), at(long + .03, .065, .012), .13, .07, post, sag=0, up=up)
    beam(at(-.03, high - .05, .012), at(long + .03, high - .05, .012), .10, .07, post, sag=0, up=up)
    n = max(1, round(long / ARCH))
    a = long / n
    foot, spring, tip = .13, high * .60, high - .15
    for i in range(n + 1):
        u = min(max(a * i, .03), long - .03)
        beam(at(u, foot - .02, .014), at(u, high - .09, .014), .062, .056, post, sag=0, up=up)
    if not arches:
        return
    for i in range(n):
        half = a / 2 - .035
        c = a * (i + .5)
        for sg in (-1, 1):  # each side of the arch is a quarter of a wider circle
            line = [(c + sg * half * math.cos(t) ** .8, spring + (tip - spring) * math.sin(t)) for t in (0, .55, 1.05, math.pi / 2)]
            for (u0, y0), (u1, y1) in zip(line, line[1:]):
                beam(at(u0, y0, .008), at(u1, y1, .008), .036, .036, post, sag=0, up=up)
        beam(at(c, foot, .002), at(c, tip - .02, .002), .022, .022, post, sag=0, up=up)  # the joint of the two boards behind it
        beam(at(c, foot + .035, .004), at(c, foot + .055, .004), a - .10, .02, panel, sag=0, up=up)


def straight(x0, x1, z0, z1, high, post, panel, boards, h=0.0, over=.10, ends=(True, True), thick=.07):
    """A counter from x0 to x1 with its front at z1."""
    box(x0 + .02, h, z0, x1 - .02, h + high, z1 - .02, panel, 'h')
    front((x0, z1 - .02), (x1, z1 - .02), high, post, panel, h)
    if ends[0]:
        front((x0 + .02, z0), (x0 + .02, z1 - .02), high, post, panel, h)
    if ends[1]:
        front((x1 - .02, z1 - .02), (x1 - .02, z0), high, post, panel, h)
    top(x0 - (over * .6 if ends[0] else 0), x1 + (over * .6 if ends[1] else 0), z0 - .04, z1 + over, high, boards, h, thick)


def top(x0, x1, z0, z1, high, boards, h=0.0, thick=.07):
    """Boards as long as the counter."""
    n = max(2, round((z1 - z0) / .28))
    w = (z1 - z0) / n
    for i in range(n):
        c = z1 - (i + .5) * w
        beam((x0, h + high + thick / 2, c), (x1, h + high + thick / 2, c), w - .003, thick, boards[i % len(boards)], sag=0, chamfer=.010, segs=1)


def corner(x0, x1, z0, z1, back, high, post, panel, boards, h=0.0, side='W', deep=.56, over=.10):
    """A counter whose end turns north and runs to `back`, one foot, one row of arches and one top round the corner."""
    west = side == 'W'
    straight(x0, x1, z0, z1, high, post, panel, boards, h, over, (False, True) if west else (True, False))
    a, b = (x0, x0 + deep) if west else (x1 - deep, x1)
    box(a + .02, h, back, b - .02, h + high, z0 + .01, panel, 'h')
    face = a + .02 if west else b - .02
    if west:
        front((face, back), (face, z1 - .02), high, post, panel, h)
    else:
        front((face, z1 - .02), (face, back), high, post, panel, h)
    lip = over * .6
    u0, u1 = (a - lip, b + .03) if west else (a - .03, b + lip)
    e = x0 - lip if west else x1 + lip
    n = max(2, round((u1 - u0) / .28))
    w = (u1 - u0) / n
    for i in range(n):  # the boards of the return lie at the same height and end against the long ones
        c = u0 + (i + .5) * w
        beam((c, h + high + .035, back - .01), (c, h + high + .035, z0 - .04), w - .003, .07, boards[i % len(boards)], sag=0, chamfer=.010, segs=1)
    box(min(e, a), h + high, z0 - .05, min(e, a) + .012, h + high + .069, z1 + over, boards[0], 'z') if west else box(max(e, b) - .012, h + high, z0 - .05, max(e, b), h + high + .069, z1 + over, boards[0], 'z')
