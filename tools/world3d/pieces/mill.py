"""The windmill of a village, made new (the owner, 28 December 2026: the one from the Colab folder "isn't great, needs better details and polishing"):
a round foot of dressed stone with its door, a walk with a rail round it, eight sides of overlapping boards between posts, a cap of shingles that
the shaft comes out of; and the sails, lattices with canvas on them, as a piece of their own that turns about 0, 0, 0 (things.json: sails).
street.py bakes both. x to the east, y to the NORTH, z up; the front is -y.
"""
import math
import numpy as np
import old_kit as old
import street_tools as T
from kit4_solid import box, rod
from setkit.core import PARTS, R, add
from street_tools import LOW, PANE, STONE, WOOD, c, chip, dice, disc, sector, surface, turned

FOOT, EAVE = 1.72, 5.20  # where the boards begin and end
HUB = (2.36, 5.86)  # the middle of the sails: before the axis, over the ground


def wide(z):
    """How far the middle of a side stands from the axis at this height."""
    return 1.52 + (1.06 - 1.52) * (z - FOOT) / (EAVE - FOOT)


def frame(along, normal):
    along, normal = np.array(along, float), np.array(normal, float)
    along /= np.linalg.norm(along)
    normal /= np.linalg.norm(normal)
    return np.stack([along, np.cross(normal, along), normal])


def beam(a, b, w, t, col, up=(0, 0, 1), tone=.1, bev=.010):
    """A squared timber from a to b, w wide and t thick towards `up`."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array(up, float) - d * np.dot(up, d)
    return box((a + b) / 2, (float(np.linalg.norm(b - a)), w, t), c(col, dice(tone)), WOOD, R=frame(d, n), bev=chip(bev))


def turn_to(solid, a):
    m = np.array([(math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1)])
    solid.o, solid.R = m @ solid.o, solid.R @ m.T
    return solid


def foot():
    items, low = [], LOW[0]
    rows, n = (4, 10) if low else (7, 23)
    for j in range(rows):
        z0, z1 = FOOT * j / rows, FOOT * (j + 1) / rows - .012
        for k in range(n):
            a0 = (k + (j % 2) * .5 + dice(.10)) * math.tau / n
            a1 = (k + 1 + (j % 2) * .5 + dice(.10)) * math.tau / n
            mid = (a0 + a1) / 2
            if z0 < 1.30 and min(abs((mid - q * math.pi + math.pi) % math.tau - math.pi) for q in (1.25, 1.75)) < .30:
                continue  # (the door)
            r = 1.80 - .16 * (z0 + z1) / 2 / FOOT + (.10 if j == 0 else 0)
            items.append(sector(r - .22, r + dice(.035), a0 + .008, a1 - .008, z0, z1, c(R.choice(('stoned', 'stone', 'stone', 'greyd', 'stonel')), dice(.16) - .06), chip(.024), 1))
    old.solids(items, bevel=.008, near=.012)
    dark = surface('stoned', -.45)
    turned([(1.70, 0), (1.60, FOOT)], 0, 0, lambda i, k: dark, 12 if low else 24)
    door(math.pi / 4), door(-math.pi / 4)


def door(way):
    """One on each side of the sails, as mills have them: a way out that they do not sweep."""
    low = LOW[0]
    here = lambda items: [turn_to(i, way) for i in items]
    # planks in a heavy frame, two straps, a ring, a lamp's bracket, two steps
    items = [box((0, -1.63, .74), (.74, .10, 1.22), c('woodd', -.3), WOOD, bev=0)]
    for k in range(3 if low else 5):
        w = .72 / (3 if low else 5)
        items.append(box((-.36 + w * (k + .5), -1.70, .74), (1.20, w - .008, .06), c('plank', dice(.14)), WOOD, R=frame((0, 0, 1), (0, -1, 0)), bev=0))
    for s in (-1, 1):
        items.append(box((s * .43, -1.70, .76), (1.32, .13, .20), c('woodd', .16 + dice(.05)), WOOD, R=frame((0, 0, 1), (0, -1, 0)), bev=chip(.014)))
    items.append(box((0, -1.72, 1.43), (1.12, .16, .24), c('woodd', .20), WOOD, R=frame((1, 0, 0), (0, -1, 0)), bev=chip(.018)))
    if not low:
        for z in (.42, 1.06):
            items.append(box((-.06, -1.737, z), (.56, .055, .014), c('iron', .5), 0, R=frame((1, 0, 0), (0, -1, 0)), bev=0))
    old.solids(here(items), near=.004)
    old.solids(here([box((0, -1.98, .11), (1.02, .46, .22), c('stonel', dice(.05)), STONE, bev=chip(.02)), box((0, -2.30, .05), (1.22, .38, .10), c('stone', .1), STONE, bev=chip(.02))]), near=.004)


def walk():
    """The walk that the miller sets the sails from: boards on brackets, a rail."""
    items, low, r0, r1, z = [], LOW[0], 1.46, 2.08, FOOT
    at = lambda a, r, h: np.array((r * math.cos(a), r * math.sin(a), h))
    for k in range(8):
        a, b = (k - .5) * math.tau / 8, (k + .5) * math.tau / 8
        m = 3 if low else 7
        for i in range(m):  # the boards run outward, cut to the eight sides
            u0, u1 = i / m, (i + 1) / m
            p = lambda r, u: at(a, r, z) * (1 - u) + at(b, r, z) * u
            mid0, mid1 = p(r0, (u0 + u1) / 2), p(r1 + .05, (u0 + u1) / 2)
            w = float(np.linalg.norm(p(r1, u1) - p(r1, u0)))
            items.append(box((mid0 + mid1) / 2 + (0, 0, .03 + dice(.004)), (float(np.linalg.norm(mid1 - mid0)), w - .010, .05), c('grey', dice(.18)), WOOD, R=frame(mid1 - mid0, (0, 0, 1)), bev=0))
        items.append(beam(at(a, r1 - .05, z - .05), at(b, r1 - .05, z - .05), .10, .12, 'woodd'))
        items.append(beam(at(a, 1.60, z - .60), at(a, r1 - .06, z - .08), .08, .10, 'woodd', bev=0))
        items.append(beam(at(a, 1.46, z - .06), at(a, r1 + .04, z - .06), .10, .10, 'woodd'))
        items.append(beam(at(a, r1 - .04, z), at(a, r1 - .04, z + .74), .085, .085, 'wood', up=at(a, 1, 0)))
        for h, t in ((.72, .07), (.38, .05)):
            items.append(beam(at(a, r1 - .04, z + h), at(b, r1 - .04, z + h), t, t, 'wood', bev=.008))
    old.solids(items, near=.004)


def boards():
    items, low = [], LOW[0]
    rows = 6 if low else 14
    for k in range(8):
        a = k * math.tau / 8
        out, side = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
        lean = math.atan2(1.52 - 1.06, EAVE - FOOT)
        up = np.array((0, 0, 1)) * math.cos(lean) - out * math.sin(lean)
        nor = out * math.cos(lean) + np.array((0, 0, 1)) * math.sin(lean)
        for j in range(rows):
            h = (EAVE - FOOT) / rows
            z = FOOT + h * (j + .5)
            half = wide(z) * math.tan(math.pi / 8)
            cuts = [-half, half] if low or R.random() < .45 else [-half, half * R.uniform(-.55, .55), half]
            for u0, u1 in zip(cuts, cuts[1:]):
                n = nor * math.cos(.10) - up * math.sin(.10)  # (each lies over the one under it)
                mid = out * (wide(z) + .012) + np.array((0, 0, z)) + side * (u0 + u1) / 2
                items.append(box(mid, (u1 - u0 - .006, h + .035, .034), c('barrel' if R.random() < .8 else 'plank', dice(.22) + .42), WOOD, R=frame(side, n), bev=0))
        e = a + math.pi / 8  # the post at the corner
        k0, k1 = (np.array((math.cos(e), math.sin(e), 0)) * (wide(z) / math.cos(math.pi / 8) + .015) + np.array((0, 0, z)) for z in (FOOT, EAVE + .04))
        items.append(beam(k0, k1, .15, .15, 'woodd', up=(math.cos(e), math.sin(e), 0), tone=.05, bev=.014))
        for z, t in ((FOOT + .10, .14), (EAVE - .02, .17)):
            half = wide(z) * math.tan(math.pi / 8)
            mid = out * (wide(z) + .045) + np.array((0, 0, z))
            items.append(beam(mid - side * half, mid + side * half, t, .11, 'woodd', up=nor))
        # windows: a small one low on two sides, one high to the front
        for z, w, tall in {6: ((4.28, .30, .40),), 7: ((2.95, .36, .50),), 0: ((3.95, .32, .44),), 5: ((2.95, .36, .50),)}.get(k, ()):
            mid = out * (wide(z) + .055) + np.array((0, 0, z))
            f = frame(side, nor)
            items.append(box(mid, (w + .20, tall + .20, .07), c('woodd', .10), WOOD, R=f, bev=chip(.012)))
            items.append(box(mid - up * (tall / 2 + .12) + nor * .05, (w + .30, .06, .14), c('wood', .15), WOOD, R=f, bev=0))
            q = [mid + nor * .038 + side * s * w / 2 + up * t * tall / 2 for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            add([(p[0], p[2], -p[1]) for p in q], [[0, 1, 2, 3]], [T.CALM] * 4, PANE)
            if not low:
                items.append(box(mid + nor * .045, (w, .028, .02), c('woodd', .25), WOOD, R=f, bev=0))
                items.append(box(mid + nor * .045, (.028, tall, .02), c('woodd', .25), WOOD, R=f, bev=0))
    old.solids(items, near=.004)


def cap():
    """Rows of shingles on a curved cone, their butts proud of each other; the shaft's gable to the front; a knob and a vane."""
    items, low = [], LOW[0]
    rows, n = (4, 10) if low else (9, 24)
    # the outline: (radius, height), a little bell-shaped
    line = lambda t: np.array((1.50 * (1 - t) ** 1.12 + .05, EAVE + .02 + 1.92 * t ** .94))
    for j in range(rows):
        t0, t1 = j / rows, (j + 1) / rows
        p0, p1 = line(t0), line(t1)
        many = max(6, round(n * (1 - t0 * .78)))
        for k in range(many):
            a = (k + (j % 2) * .5 + dice(.08)) * math.tau / many
            out, side = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
            lo, hi = out * p0[0] + (0, 0, p0[1]), out * p1[0] + (0, 0, p1[1])
            d = hi - lo
            long = float(np.linalg.norm(d))
            d /= long
            nor = np.cross(side, d)
            nor = nor if np.dot(nor, out) > 0 else -nor
            tilt = nor * math.cos(.09) - d * math.sin(.09) * -1
            w = math.tau * p0[0] / many
            items.append(box((lo + hi) / 2 - d * .03 + nor * (.012 + dice(.006)), (w * .985, long + .08 + dice(.02), .030), c('rust', dice(.24) - .05), WOOD, R=frame(side, tilt), bev=0))
    turned([(line(0)[0] - .05, line(0)[1] - .02), *[(line(t)[0] - .03, line(t)[1] - .01) for t in (.25, .5, .75, 1)]], 0, 0, lambda i, k: surface('woodd', -.3), 10 if low else 16)
    turned([(1.0, EAVE - .02), (line(0)[0] - .04, line(0)[1] - .02)], 0, 0, lambda i, k: surface('woodd', -.2), 10 if low else 16)
    # the gable the shaft comes out of
    y0, y1, z0 = -.30, -1.62, HUB[1]
    for i in range(3 if low else 5):
        m = 3 if low else 5
        z = z0 - .42 + .80 * (i + .5) / m
        w = .84 if z < z0 + .10 else .84 * (1 - (z - z0 - .10) / .52)
        items.append(box((0, (y0 + y1) / 2, z), (y0 - y1, max(w, .1), .80 / m + .004), c('plank', dice(.14) + .06), WOOD, R=frame((0, 1, 0), (0, 0, 1)), bev=0))
    for s in (-1, 1):
        lean = math.radians(47)
        d, nor = np.array((s * math.cos(lean), 0, -math.sin(lean))), np.array((s * math.sin(lean), 0, math.cos(lean)))
        top = np.array((0, 0, z0 + .62))
        m, cut = (2, 2) if low else (4, 6)
        for j in range(m):
            for i in range(cut):
                l, w = .70 / m, (y0 - y1 + .16) / cut
                items.append(box(top + d * l * (j + .5) + nor * (.03 + dice(.004)) + (0, y0 - w * (i + .5), 0), (w - .008, l + .05, .028), c('rust', dice(.24) - .02), WOOD, R=frame((0, 1, 0), nor + d * .10), bev=0))
        items.append(beam(top + (0, y1 - .07, .02), top + d * .74 + (0, y1 - .07, .02), .05, .13, 'woodd', up=nor))
        items.append(beam((s * .40, y1, z0 - .44), (s * .40, y1, z0 + .20), .10, .10, 'woodd', up=(0, -1, 0)))
    items.append(beam((-.48, y1 - .02, z0 - .42), (.48, y1 - .02, z0 - .42), .13, .13, 'woodd', up=(0, -1, 0)))
    old.solids(items, near=.004)
    old.solids([rod((0, y1 + .2, z0), (0, -HUB[0] + .10, z0), .125, c('woodd', .25), WOOD, n=6 if low else 10), rod((0, y1 - .06, z0), (0, y1 - .16, z0), .165, c('iron', .5), 0, n=6 if low else 10)], near=.004)
    z = line(1)[1]
    turned([(.10, z - .06), (.12, z + .02), (.05, z + .08), (.09, z + .15), (.085, z + .21), (.0, z + .27)], 0, 0, lambda i, k: surface('iron', .6), 6 if low else 9)
    if not low:
        old.solids([rod((0, 0, z + .2), (0, 0, z + .74), .014, c('iron', .5), 0, n=5), box((.05, 0, z + .60), (.52, .012, .030), c('iron', .6), 0, bev=0),
                    box((-.18, 0, z + .60), (.12, .014, .13), c('iron', .6), 0, bev=0), box((.30, 0, z + .60), (.07, .014, .09), c('iron', .6), 0, bev=0)], near=.002)


def millstone(x, y, lean, turn):
    """A worn stone that leans against the foot."""
    r, t, n = .46, .13, 10 if LOW[0] else 18
    a, b = math.radians(lean), math.radians(turn)
    out = np.array((math.cos(b) * math.cos(a), math.sin(b) * math.cos(a), math.sin(a)))
    u = np.array((-math.sin(b), math.cos(b), 0))
    v = np.cross(out, u)
    mid = np.array((x, y, .45))
    at = lambda q, w, h: mid + u * q * math.cos(w) + v * q * math.sin(w) + out * h
    ways = [k * math.tau / n for k in range(n)]
    P = [at(q, w, h) for q, h in ((r, -t / 2), (r, t / 2 - .015), (r - .03, t / 2), (.10, t / 2), (.10, t / 2 - .05), (0.001, t / 2 - .05)) for w in ways]
    F = [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for i in range(5) for k in range(n)]
    m = [surface('stoned', -.5) if i // n >= 3 else surface('stonel', dice(.05)) for i in range(5 * n)]
    add([(p[0], p[2], -p[1]) for p in P], F, [T.CALM] * (4 * len(F)), m)


def tower():
    foot(), walk(), boards(), cap()
    from street import barrel, crate
    barrel(2.12, -.42, 0, .25, .62)
    crate(2.16, .16, 0, .46, .40, 8)
    millstone(0, -2.02, 16, -90)
    p = PARTS['in_st_mill_tower' + ('_lo' if LOW[0] else '')]  # (its front looks to the east, as things.json has the sails)
    p.v = [np.stack([np.asarray(v)[:, 2], np.asarray(v)[:, 1], -np.asarray(v)[:, 0]], 1) for v in p.v]


def sails():
    items, low = [], LOW[0]
    pitch = math.radians(11)
    for q in range(4):
        a = q * math.pi / 2
        d, s = np.array((math.sin(a), 0, math.cos(a))), np.array((math.cos(a), 0, -math.sin(a)))
        s = s * math.cos(pitch) + np.array((0, 1, 0)) * math.sin(pitch)  # (a sail stands a little across the wind)
        f = np.cross(s, d)
        f = f if f[1] < 0 else -f  # to the front
        at = lambda r, w, o=0.0: d * r + s * w + f * o
        for r0, r1, w in ((.0, 1.15, .17), (1.05, 2.25, .135), (2.15, 3.24, .10)):  # the stock, thinner outward
            items.append(beam(at(r0, 0), at(r1, 0), w, w, 'wood', up=f, bev=.012))
        items += [box(at(r, 0), (.05, .185, .185), c('iron', .5), 0, R=frame(d, f), bev=0) for r in ((.42,) if low else (.42, 1.10))]
        lead, trail = -.20, .72
        for w, t in ((trail, .042), (.36, .030), (lead, .042)):
            items.append(beam(at(.72, w, -.03), at(3.16, w, -.03), t, t, 'wood', up=f, bev=0))
        n = 5 if low else 12
        for k in range(n):
            r = .74 + 2.40 * k / (n - 1)
            items.append(beam(at(r, lead - .03, -.055), at(r, trail + .03, -.055), .036, .030, 'grey', up=f, bev=0))
        # the canvas: a bay between every second bar, blown a little full, sewn, laced to the frame, one with a patch
        m, across = (2, 2) if low else (6, 4)
        V, F, M, r0, r1 = [], [], [], .84, 2.90 - (.0, .22, .0, .10)[q]
        for i in range(m * 2 + 1):
            for j in range(across + 1):
                u, v = i / (m * 2), j / across
                full = .135 * math.sin(math.pi * v) ** .8 * (.45 + .55 * abs(math.sin(math.pi * u * m))) + .012
                edge = .020 * math.sin(9.0 * u + q * 2) * (v == 1)
                V.append(at(r0 + (r1 - r0) * u + (.03 * math.sin(math.pi * v) if i == m * 2 else 0), .03 + (trail - .05) * v + edge, full))
        w = across + 1
        for i in range(m * 2):
            for j in range(across):
                F.append([i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j])
                M.append(surface('linen', -.16 + .15 * ((i // 2 * 7 + q * 3) % 5 - 2) / 2 - (.10 if j == across - 1 else 0) - (.13 if (i // 2, q) in ((4, 0), (1, 2)) else 0)))
        n0 = np.cross(V[1] - V[0], V[w] - V[0])
        front = [x if np.dot(n0, f) > 0 else x[::-1] for x in F]
        P = lambda o: [(p[0], p[2], -p[1]) for p in (v + f * o for v in V)]
        add(P(0), front, [T.CALM] * (4 * len(F)), M, True)
        add(P(-.012), [x[::-1] for x in front], [T.CALM] * (4 * len(F)), [surface('linen', -.18)] * len(F), True)
        if not low:
            for i in range(0, m * 2 + 1, 2):  # the seams, and the cords round the outer lath
                p0, p1 = V[i * w] + f * .010, V[i * w + across] + f * .010
                items.append(beam(p0, p1, .040, .010, 'sack', up=f, bev=0))
                items.append(box(at(r0 + (r1 - r0) * i / (m * 2), trail, -.01), (.024, .070, .075), c('rope', .1), 0, R=frame(d, f), bev=0))
    items.append(box((0, .02, 0), (.44, .44, .34), c('woodd', .22), WOOD, bev=chip(.03)))
    items.append(box((0, -.10, 0), (.48, .05, .38), c('iron', .5), 0, bev=chip(.008)))
    items.append(rod((0, -.17, 0), (0, -.30, 0), .13, c('iron', .6), 0, n=6 if low else 10))
    old.solids(items, near=.004)


MADE = {'mill_tower': tower, 'mill_blades': sails}
