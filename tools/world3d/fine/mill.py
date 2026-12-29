"""The windmill made anew (the owner, 28 December: "needs some love, it looks low quality"): the idea, the size and the hub of pieces/mill.py, in the
manner of the other fine models. A foot of field stones in lime, a walk on brackets with a rail, eight sides of lapped boards between posts, small
leaded windows, a cap of shakes with the gable the shaft comes out of; the sails, canvas laced on lattices, are a model of their own (0, 0, 0 is their
hub). Front and sails look to -y, the camera stands towards +x, -y and never goes round: so only that half is made and painted (the sides about -90,
-45, 0 and 45 degrees), and poses() sets a turned copy of it at the back, for the shadow and the outline. x to the east, y north, z up."""
import math
import numpy as np
from functools import partial
import shapes
from last import block, melt
from shapes import RNG, at, fbm, grid, lathe, low, nail, noise, plank, put, rnd, sweep, unit
from yard import wrap

V = lambda *a: np.array(a, float)
FOOT, EAVE = 1.72, 5.20  # where the boards begin and end
HUB = 5.86
SIDES = (-90, -45, 0, 45)
A0, A1 = math.radians(-112.5), math.radians(67.5)
HALF = [0]  # faces of the light mesh that get a copy at the back

DARK = {'kind': 'wood_dark'}
plank = partial(plank, plain=True)


def outward(v, f, way=lambda c: c * (1, 1, 0)):
    """The faces turned so that they are seen from outside (the game draws one side only, Blender's pictures both)."""
    f = [list(q) for q in f]
    k = np.array([q[:3] for q in f])
    n = np.cross(v[k[:, 1]] - v[k[:, 0]], v[k[:, 2]] - v[k[:, 0]])
    c = np.array([v[q].mean(0) for q in f])
    return [q if a >= 0 else q[::-1] for q, a in zip(f, (n * way(c)).sum(1))]


def polar(a, r, z):
    return V(r * math.cos(a), r * math.sin(a), z)


def wide(z):
    """How far the middle of a side stands from the axis at this height."""
    return 1.52 + (1.06 - 1.52) * (z - FOOT) / (EAVE - FOOT)


# ---- the foot ---------------------------------------------------------------------------------------------------------------
def round_(z):
    return 1.84 - .20 * (z / FOOT) ** .8


def masonry():
    """Field stones in courses that wander, each with its own face, tone and lean, lime between them."""
    d = shapes.STEP[0] * .9
    a = np.linspace(A0 - .02, A1 + .02, int((A1 - A0) * 1.8 / d))
    z = np.linspace(0, FOOT + .01, int(FOOT / d))
    A, Z = np.repeat(a, len(z)), np.tile(z, len(a))
    U = A * 1.75
    q = np.stack([U, Z, 0 * U], 1)
    u, w = U + .030 * noise(q * 3.1 + 4) + .010 * noise(q * 11), Z + .045 * noise(q * (1.7, 2.2, 1) + 9) + .010 * noise(q * 10 + 3)
    rows = np.array([-.2, .27, .50, .76, .97, 1.20, 1.40, 1.60, 1.95])
    j = np.clip(np.searchsorted(rows, w) - 1, 0, len(rows) - 2)
    gap = np.minimum(w - rows[j], rows[j + 1] - w)
    out, tone = np.zeros(len(U)), np.zeros(len(U))
    for r in range(len(rows) - 1):
        cuts = [-4.0 + rnd(.2)]
        while cuts[-1] < 3:
            cuts.append(cuts[-1] + rnd(.20, .50) * (1.25 if r < 2 else 1))
        cuts = np.array(cuts)
        m = j == r
        k = np.clip(np.searchsorted(cuts, u[m]) - 1, 0, len(cuts) - 2)
        side = np.minimum(u[m] - cuts[k], cuts[k + 1] - u[m])
        e = np.minimum(side, gap[m])
        corner = np.hypot(np.clip(.07 - side, 0, 1), np.clip(.07 - gap[m], 0, 1))  # (worn corners)
        e = np.minimum(e, .07 - corner)
        t, lift, lx, lz = (RNG[0].uniform(-1, 1, len(cuts)) for _ in range(4))
        mid = (cuts[k] + cuts[k + 1]) / 2
        body = np.clip((e - .010) / .050, 0, 1)
        body = 1 - (1 - body) ** 2.2
        out[m] = body * (.052 + .016 * lift[k] + .06 * lx[k] * (u[m] - mid) + .08 * lz[k] * (w[m] - (rows[r] + rows[r + 1]) / 2))
        tone[m] = np.where(e < .010, .35, t[k] * .75)
    rough = .010 * fbm(q * 9 + tone[:, None] * 5, 3) + .003 * noise(q * 50)
    out = out + rough * np.clip(out / .03, .3, 1)
    R_ = round_(Z) - .030 + out
    v = np.stack([R_ * np.cos(A), R_ * np.sin(A), Z], 1)
    par = np.stack([tone, 0 * tone, 0 * tone, np.full(len(U), .9)], 1)
    put('stone', v, outward(v, grid(len(a), len(z))), v + tone[:, None] * 3, par)
    k, zs = 12, (0, .5, 1.1, FOOT)
    la = np.linspace(A0, A1, k + 1)
    v = np.array([polar(t, round_(h) + .018, h) for t in la for h in zs])
    low(v, outward(v, grid(k + 1, len(zs))), True)


def door():
    """Between the sails and the side, towards the camera: thick boards on straps, posts and a lintel, a worn sill, a horseshoe."""
    with at((0, 0, 0), 45):
        y = -1.80
        for i in range(5):
            x = -.300 + .150 * i
            plank((x, y, .17), (x + rnd(.002), y + .015, 1.36), .146, .045, up=(0, -1, 0), tone=rnd(.4) + .15, age=.35 + rnd(.25), wear=.9, chips=.4, split=.7, bend=(0, rnd(.003)), make_low=False, cuts=(rnd(.03), 0))
        low(V(-.38, y - .022, .15, .38, y - .022, .15, .38, y - .010, 1.37, -.38, y - .010, 1.37).reshape(4, 3), [[0, 1, 2, 3]])
        for s in (-1, 1):
            plank((s * .455, y - .01, .10), (s * .440, y + .03, 1.42), .155, .190, up=(0, -1, 0), tone=rnd(.2), age=.55, wear=1.1, chips=.6, split=.8, segs=2, r=.018, **DARK)
        plank((-.63, y + .01, 1.475), (.63, y + .01, 1.482), .185, .230, up=(0, -1, 0), tone=.1, age=.6, wear=1.1, chips=.7, split=.9, segs=2, r=.022, **DARK)
        for z in (.40, 1.10):  # the straps, with their nails
            t = np.linspace(0, 1, 26)
            half = .030 * (1 - .45 * t) + .030 * np.exp(-((t - .97) / .05) ** 2)
            v = np.concatenate([np.stack([-.36 + .60 * t, 0 * t + y - .024 - h, z + s * half], 1) for s, h in ((-1, 0), (-1, .012), (1, .012), (1, 0))])
            f = [[a * 26 + i, a * 26 + i + 1, (a + 1) * 26 + i + 1, (a + 1) * 26 + i] for a in range(3) for i in range(25)]
            put('nail', v, f, v, (rnd(.2), .5, 0, .8), False)
            for x in (-.30, -.15, .0, .15):
                nail((x, y - .036, z), (0, -1, 0), .012)
        t = np.linspace(0, math.tau, 26, endpoint=False)
        sweep(np.stack([.255 + .040 * np.cos(t), 0 * t + y - .036, .74 + .040 * np.sin(t)], 1), .0075, 'nail', dense=8, closed=True, make_low=False, rough=0)
        t = np.linspace(math.radians(-60), math.radians(240), 26)
        sweep(np.stack([.062 * np.cos(t), 0 * t + y - .112, 1.475 + .066 * np.sin(t)], 1), .0095, 'nail', dense=8, make_low=False, rough=0)
        own = rnd(9)
        push = lambda v, n, fine: n * ((.005 * fbm(v * 9 + own, 3)) if fine else .006 * noise(v * 5 + own))[:, None]
        tone = lambda v, n: np.stack([.25 + .10 * n[:, 2], 0 * v[:, 0], 0 * v[:, 0], np.full(len(v), 1.0)], 1)
        for c, s in (((0, -1.98, .075), (.56, .20, .080)), ((.02, -2.26, .020), (.66, .20, .062))):
            melt('stone', [block(c, s, blunt=.16, m=30)], .010, 50, tone, soft=2, push=push, keep=lambda c_, n: n[:, 2] > -.5)


# ---- the walk ---------------------------------------------------------------------------------------------------------------
def walk():
    r0, r1, z = 1.44, 2.12, FOOT + .02
    c = 1 / math.cos(math.radians(22.5))
    for deg in SIDES:
        m = math.radians(deg)
        a, b = m - math.pi / 8, m + math.pi / 8
        n = 8
        for i in range(n):  # the boards run outward
            p = lambda r, u: polar(a, r, z) * (1 - u) + polar(b, r, z) * u
            e = rnd(.022)
            u0, u1 = i / n, (i + 1) / n
            w = float(np.linalg.norm(p(r1, u1) - p(r1, u0)))
            inner = float(np.linalg.norm(p(r0, u1) - p(r0, u0))) / w
            plank(p(r0, (u0 + u1) / 2) + V(0, 0, rnd(.004)), p(r1 + .035 + e, (u0 + u1) / 2) + V(0, 0, rnd(.004)), w - .010, .050, tone=rnd(.55), age=.85 + rnd(.3), wear=1.0, chips=.5, split=.9, make_low=False, bend=(0, 0), shape=lambda t, k=inner: k + (1 - k) * t, kind='board')
        q = [polar(a, r0, z + .026), polar(b, r0, z + .026), polar(b, r1 + .045, z + .026), polar(a, r1 + .045, z + .026), polar(b, r1 + .045, z - .030), polar(a, r1 + .045, z - .030)]
        low(np.array(q), [[0, 3, 2, 1], [3, 5, 4, 2]])
        plank(polar(a, r1 - .03, z - .085), polar(b, r1 - .03, z - .085), .105, .125, up=(0, 0, 1), tone=rnd(.2), age=.6, wear=.9, chips=.5, split=.7, segs=1, r=.014, **DARK)
        for h, t in ((.76, .070), (.40, .046)):
            plank(polar(a, r1 - .035, z + h + rnd(.006)), polar(b, r1 - .035, z + h + rnd(.006)), t * 1.25 if h > .5 else t, t, up=(0, 0, 1), tone=.25 + rnd(.2), age=.55, wear=1.2, chips=.5, split=.6, segs=1, kind='board', bend=(0, rnd(.006)))
        for s in (-1, 1):  # a crossed brace under the rail
            p0, p1 = (polar(a, r1 - .035, z + .06), polar(b, r1 - .035, z + .38)) if s > 0 else (polar(b, r1 - .035, z + .06), polar(a, r1 - .035, z + .38))
            o = polar(m, 1, 0) * .014 * s
            plank(p0 + o, p1 + o, .042, .024, up=polar(m, 1, 0), tone=rnd(.4), age=.75, wear=.9, chips=.3, split=.4, segs=1, kind='board', bend=(0, 0))
        for e in ((a, b) if deg == SIDES[-1] else (a,)):  # posts with a knob, and the bracket under each
            plank(polar(e, r1 - .035, z - .02), polar(e, r1 - .035, z + .86), .092, .092, up=polar(e, 1, 0), tone=rnd(.2) + .1, age=.6, wear=1.1, chips=.6, split=.6, segs=1, r=.013, **DARK)
            lathe([(.040, z + .855), (.052, z + .872), (.036, z + .890), (.058, z + .920), (.054, z + .955), (.0, z + .980)], 'wood_dark', (.15, .5, 0, .8), center=polar(e, r1 - .035, 0)[:2], dense=.006, lo_segs=6, lo_rows=[0, 3, 5], shake=.001, chips=0, worn=0)
            plank(polar(e, 1.40, z - .085), polar(e, r1 + .070, z - .085), .115, .125, up=(0, 0, 1), tone=rnd(.2), age=.6, wear=1.0, chips=.6, split=.8, segs=1, r=.016, **DARK)
            t = np.linspace(0, 1, 2)
            plank(polar(e, 1.64, z - .72), polar(e, r1 - .07, z - .13), .095, .110, up=polar(e, .75, .75), tone=rnd(.2), age=.6, wear=.9, chips=.4, split=.6, segs=2, r=.014, bend=(0, -.045), **DARK)


# ---- the sides --------------------------------------------------------------------------------------------------------------
def sides():
    lean = math.atan2(1.52 - 1.06, EAVE - FOOT)
    k8 = math.tan(math.pi / 8)
    for deg in SIDES:
        m = math.radians(deg)
        out, side = polar(m, 1, 0), V(-math.sin(m), math.cos(m), 0)
        nor = out * math.cos(lean) + V(0, 0, 1) * math.sin(lean)
        up = V(0, 0, 1) * math.cos(lean) - out * math.sin(lean)
        rows = 17
        h = (EAVE - FOOT) / rows
        for j in range(rows):  # each board lies over the one under it
            z = FOOT + h * (j + .5)
            half = wide(z) * k8 - .02
            cuts = [-half, half] if RNG[0].random() < .35 else [-half, half * rnd(.6), half]
            for a, b in zip(cuts, cuts[1:]):
                mid = out * (wide(z) + .012) + V(0, 0, z)
                n = nor - up * .20
                drop = rnd(.010) if RNG[0].random() < .25 else 0
                plank(mid + side * (a + .003) + up * drop, mid + side * (b - .003), h + .055, .036, up=n, tone=rnd(.75), age=.42 + rnd(.42), wear=.9, chips=.45, split=.9, make_low=False, bend=(rnd(.004), rnd(.004)), cuts=(rnd(.03), rnd(.03)), kind='board')
                for s, e in ((a, 1), (b, -1)):
                    for g in (-.05, .05):
                        nail(mid + side * (s + e * .035) + up * g + nor * (.022 - g * .13), nor, .0085)
        zs = (FOOT, (FOOT + EAVE) / 2, EAVE)
        v = np.array([out * (wide(z) + .030) + V(0, 0, z) + side * s * (wide(z) + .030) * k8 for z in zs for s in (-1, 1)])
        low(v, outward(v, grid(3, 2)))
        z = FOOT + .115  # the sill beam, the plate under the cap
        half = wide(z) * k8
        plank(out * (wide(z) + .045) - side * half + V(0, 0, z), out * (wide(z) + .045) + side * half + V(0, 0, z), .175, .110, up=nor, tone=.05, age=.6, wear=1.0, chips=.5, split=.8, segs=1, r=.014, **DARK)
        z = EAVE - .050
        half = wide(z) * k8
        plank(out * (wide(z) + .055) - side * half + V(0, 0, z), out * (wide(z) + .055) + side * half + V(0, 0, z), .190, .120, up=nor, tone=.05, age=.4, wear=.8, chips=.4, split=.7, segs=1, r=.014, **DARK)
        for e in ((m - math.pi / 8, m + math.pi / 8) if deg == SIDES[-1] else (m - math.pi / 8,)):
            p0, p1 = (polar(e, wide(z) / math.cos(math.pi / 8) + .012, z) for z in (FOOT + .02, EAVE + .03))
            plank(p0, p1, .185, .135, up=polar(e, 1, .13), tone=rnd(.2) + .1, age=.5, wear=1.1, chips=.6, split=.9, segs=2, r=.018, bend=(rnd(.006), 0), **DARK)
    window(-90, 3.10, .40, .56, True)
    window(-45, 3.98, .36, .48)
    window(0, 2.98, .40, .56, True)
    window(45, 3.98, .34, .46)


def window(deg, z, w, tall, shutters=False):
    """Leaded panes in a deep frame, a hood of two boards, a sill; one leaf of the shutters hangs a little askew."""
    m = math.radians(deg)
    lean = math.atan2(1.52 - 1.06, EAVE - FOOT)
    out, side = polar(m, 1, 0), V(-math.sin(m), math.cos(m), 0)
    M = np.stack([side, -(out * math.cos(lean) + V(0, 0, 1) * math.sin(lean)), V(0, 0, 1) * math.cos(lean) - out * math.sin(lean)], 1)  # x along, -y out, z up
    with at(out * (wide(z) + .080) + V(0, 0, z), M):
        n, k = 40, 56
        g = np.stack([np.repeat(np.linspace(-w / 2, w / 2, n), k), np.zeros(n * k), np.tile(np.linspace(-tall / 2, tall / 2, k), n)], 1)
        cell = np.floor((g[:, 0] / w + .5) * 2.999) * 7 + np.floor((g[:, 2] / tall + .5) * 3.999) * 3
        glow = .5 + .5 * np.sin(cell * 12.9898) * .9
        g[:, 1] += .002 * noise(g * 14 + cell[:, None])
        col = V(.030, .042, .052) * (1 - glow[:, None]) + V(.120, .145, .150) * glow[:, None]
        put('glass', g, grid(n, k, flip=True), g, np.concatenate([col, np.full((len(g), 1), .3)], 1))
        low(V(-w / 2, 0, -tall / 2, w / 2, 0, -tall / 2, w / 2, 0, tall / 2, -w / 2, 0, tall / 2).reshape(4, 3), [[0, 1, 2, 3]])
        for i in (1, 2):
            sweep(V(-w / 2 + w * i / 3, -.004, 0) + np.outer(np.linspace(-.5, .5, 6), (0, 0, tall)), .0075, 'nail', dense=8, make_low=False)
        for i in (1, 2, 3):
            sweep(V(0, -.004, -tall / 2 + tall * i / 4) + np.outer(np.linspace(-.5, .5, 6), (w, 0, 0)), .0075, 'nail', dense=8, make_low=False)
        for s in (-1, 1):
            plank((s * (w / 2 + .040), -.030, -tall / 2 - .05), (s * (w / 2 + .040), -.030, tall / 2 + .05), .090, .095, up=(0, -1, 0), tone=.2, age=.45, wear=1.0, chips=.5, split=.6, segs=1, r=.012, bend=(0, 0), **DARK)
        plank((-w / 2 - .115, -.036, tall / 2 + .045), (w / 2 + .115, -.036, tall / 2 + .048), .100, .110, up=(0, -1, 0), tone=.2, age=.45, wear=1.0, chips=.5, split=.6, segs=1, r=.012, bend=(0, 0), **DARK)
        plank((-w / 2 - .130, -.060, -tall / 2 - .050), (w / 2 + .130, -.060, -tall / 2 - .050), .175, .055, up=(0, -.2, 1), tone=.3, age=.6, wear=1.2, chips=.6, split=.7, segs=1, r=.012, bend=(0, 0), kind='board')
        plank((-w / 2 - .165, -.095, tall / 2 + .118), (w / 2 + .165, -.095, tall / 2 + .122), .210, .028, up=(0, -.55, 1), tone=0, age=.62, wear=1.0, chips=.6, split=.9, segs=1, bend=(0, 0), kind='shake')
        if shutters:
            for s in (-1, 1):
                with at((s * (w / 2 + .095), -.030, rnd(.004)), np.array([(1, 0, s * .012), (0, 1, 0), (-s * .012, 0, 1.)])):
                    for i in range(2):
                        x = s * (.052 + .104 * i)
                        plank((x, -.020, -tall / 2 - .03), (x, -.020 - rnd(0, .006), tall / 2 + .03), .100, .026, up=(0, -1, 0), tone=rnd(.3), age=.5, wear=1.0, chips=.4, split=.7, kind='shutter', make_low=False, bend=(0, 0))
                    q = V(0, -.033, -tall / 2 - .03, .208, -.033, -tall / 2 - .03, .208, -.033, tall / 2 + .03, 0, -.033, tall / 2 + .03, .208, .02, -tall / 2 - .03, .208, .02, tall / 2 + .03).reshape(6, 3) * (s, 1, 1)
                    low(q, [f if s > 0 else f[::-1] for f in ([0, 1, 2, 3], [1, 4, 5, 2])])
                    for z_ in (-tall * .32, tall * .32):
                        plank((s * .006, -.040, z_), (s * .200, -.040, z_), .050, .016, up=(0, -1, 0), tone=.0, age=.4, wear=.9, chips=.2, split=.3, kind='shutter', make_low=False, bend=(0, 0))
                        for x in (.05, .155):
                            nail((s * x, -.049, z_), (0, -1, 0), .009)


# ---- the cap ----------------------------------------------------------------------------------------------------------------
line = lambda t: V(1.52 * (1 - t) ** .92 * (1 - .10 * math.sin(math.pi * t)) + .05, 0, EAVE + 1.98 * t)  # radius and height, a little hollow


def shakes():
    """All of one kind and one colour, on the cap as on its gable (the owner: "the roof can be all one style")."""
    rows = 9
    for j in range(rows):
        t0, t1 = j / rows, min(1, (j + 1.55) / rows)
        p0, p1 = line(t0), line(t1)
        many = max(4, round((A1 - A0) * p0[0] / .215))
        for k in range(-1, many + 1):
            a = A0 + (A1 - A0) * (k + .5 + (j % 2) * .5 + rnd(.10)) / many
            lo, hi = polar(a, p0[0] + .034 + rnd(.012), p0[2] - .012 + rnd(.022)), polar(a + rnd(.012), p1[0] - .020, p1[2])
            d = unit(hi - lo)
            nor = unit(np.cross(V(-math.sin(a), math.cos(a), 0), d))
            nor = nor if nor @ polar(a, 1, .5) > 0 else -nor
            w = (A1 - A0) * p0[0] / many * rnd(.88, 1.06)
            narrow = max(.25, p1[0] / p0[0])
            first = j == 0 and 0 <= k < many
            plank(lo - (0, 0, .02) if j == 0 else lo, hi, w, .046, up=nor, tone=rnd(.26), age=.62 + rnd(.10), wear=.9, chips=.7, split=.9, kind='shake', cuts=(rnd(.16), 0), bend=(rnd(.004), rnd(.006)), make_low=first, segs=1, ends=(True, False), shape=lambda t, n=narrow: 1 - (1 - n) * t)
    k = 12
    la = np.linspace(A0, A1, k + 1)
    prof = []
    for j in range(rows):  # (a step to each row of shakes)
        for t, o in ((j / rows, .052), ((j + 1) / rows, .026)):
            prof.append((line(t)[0] + o, line(t)[2] + (.0 if o > .03 else -.004)))
    v = np.array([polar(a, r, h) for a in la for r, h in prof])
    low(v, outward(v, grid(k + 1, len(prof)), lambda c: c * (1, 1, 0) + (0, 0, 1)), True)
    # what is seen under the eave: boards towards the wall
    v = np.array([polar(a, r, h) for a in np.linspace(A0, A1, 160) for r, h in ((1.02, EAVE + .02), (1.30, EAVE - .02), (1.56, EAVE - .05))])
    down = lambda c: c * 0 + (0, 0, -1)
    put('wood_dark', v, outward(v, grid(160, 3), down), v, (-.5, .3, 0, .4))
    v = np.array([polar(a, r, h) for a in la for r, h in ((1.02, EAVE + .02), (1.56, EAVE - .05))])
    low(v, outward(v, grid(k + 1, 2), down))


def gable():
    """The little house the shaft comes out of, its boards, its two slopes of shakes, the shaft with its iron, the finial with a vane."""
    y0, y1, z0 = -.20, -1.64, HUB
    for i in range(5):
        z = z0 - .42 + .155 * (i + .5)
        k = .44 if z < z0 + .08 else .44 * max(.12, 1 - (z - z0 - .08) / .56)
        plank((-k, y1, z), (k, y1, z), .172, .030, up=(0, -1, .10), tone=rnd(.5), age=.4 + rnd(.3), wear=.9, chips=.4, split=.8, make_low=False, bend=(0, 0), kind='board')
    q = [(-.44, y1 - .016, z0 - .46), (.44, y1 - .016, z0 - .46), (.44, y1 - .016, z0 + .10), (0, y1 - .016, z0 + .64), (-.44, y1 - .016, z0 + .10)]
    low(np.array(q), [[0, 1, 2, 3, 4]])
    for s in (-1, 1):
        for i in range(4):
            z = z0 - .42 + .155 * (i + .5)
            plank((s * .43, y1 + .02, z), (s * .43, y0, z), .172, .030, up=(s, 0, .10), tone=rnd(.5), age=.5 + rnd(.3), wear=.9, chips=.3, split=.7, make_low=False, bend=(0, 0), kind='board')
        q = np.array([(s * .448, y1, z0 - .46), (s * .448, y0, z0 - .46), (s * .448, y0, z0 + .14), (s * .448, y1, z0 + .14)])
        low(q, [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]])
        plank((s * .425, y1 - .01, z0 - .47), (s * .425, y1 - .01, z0 + .16), .110, .100, up=(0, -1, 0), tone=.1, age=.5, wear=1.0, chips=.5, split=.6, segs=1, r=.013, **DARK)
        d, nor = V(s * .66, 0, -.75), V(s * .75, 0, .66)
        top = V(0, 0, z0 + .69)
        for j in range(5):
            for i in range(8):
                y = y0 + .06 - (y0 - y1 + .22) * (i + .5 + (j % 2) * .4) / 8
                e = top + d * (.765 - .150 * j + rnd(.014)) + nor * (.030 + .003 * j) + V(0, max(y, y1 - .14), 0)
                plank(e, e - d * .215 - nor * .020, .205 + rnd(.02), .046, up=nor, tone=rnd(.26), age=.62 + rnd(.10), wear=.9, chips=.6, split=.8, kind='shake', cuts=(rnd(.14), 0), bend=(0, rnd(.004)), make_low=False)
        q = np.array([top + nor * .035 + V(0, y1 - .16, 0), top + nor * .035 + V(0, y0, 0), top + d * .775 + nor * .045 + V(0, y0, 0), top + d * .775 + nor * .045 + V(0, y1 - .16, 0), top + d * .775 + V(0, y1 - .16, 0), top + V(0, y1 - .16, 0)])
        low(q, [f if s > 0 else f[::-1] for f in ([0, 3, 2, 1], [0, 5, 4, 3])])
        plank(top + V(0, y1 - .135, -.02), top + d * .80 + V(0, y1 - .135, -.02), .125, .040, up=(0, -1, 0), tone=.25, age=.45, wear=1.0, chips=.5, split=.7, segs=1, r=.010, bend=(0, 0), **DARK)
    plank((0, y1 - .17, z0 + .735), (0, y0, z0 + .735), .110, .050, tone=0, age=.62, wear=1.0, chips=.6, split=.7, segs=1, kind='shake', bend=(0, 0))
    plank((-.54, y1 - .04, z0 - .43), (.54, y1 - .04, z0 - .425), .160, .160, up=(0, -1, 0), tone=.15, age=.5, wear=1.1, chips=.7, split=.9, segs=1, r=.018, **DARK)
    y = np.linspace(y1 + .10, -2.36 + .08, 24)
    sweep(np.stack([0 * y, y, 0 * y + z0], 1), .128, 'wood_dark', sides=8, dense=60, low_every=23, par=(.2, .4, 0, .8))
    for y_ in (y1 - .10, -2.10):
        lathe_ring(y_, z0, .142, .070)
    z = EAVE + 1.98
    lathe([(.105, z - .08), (.120, z - .01), (.060, z + .05), (.050, z + .09), (.095, z + .16), (.100, z + .20), (.070, z + .27), (.0, z + .31)], 'nail', (.1, .4, 0, .8), dense=.007, lo_segs=8, lo_rows=[0, 1, 2, 4, 5, 7], shake=.001, chips=0, worn=0)
    sweep(np.stack([0 * y[:6], 0 * y[:6], np.linspace(z + .28, z + .80, 6)], 1), .013, 'nail', sides=4, dense=10, low_every=5)
    # the vane: a cockerel would be too small to read, so an arrow with a tail
    o = [(-.30, .075), (-.30, -.075), (-.17, -.020), (.20, -.016), (.20, -.075), (.33, 0), (.20, .075), (.20, .016), (-.17, .020)]
    c, s_ = math.cos(.5), math.sin(.5)
    v = np.array([(x * c, x * s_, z + .66 + h) for x, h in o])
    n = V(-s_, c, 0) * .008
    f = [[0, 1, 2, 8], [2, 3, 7, 8], [4, 5, 6], [3, 4, 6, 7]]
    for sg in (-1, 1):
        put('nail', v + n * sg, [q[::sg] for q in f], v, (.2, .5, 0, .8), False)
        low(v + n * sg, [q[::sg] for q in f])


def lathe_ring(y, z, r, long):
    a = np.arange(48) * math.tau / 48
    prof = ((-long / 2, r - .02), (-long / 2, r + .010), (-long / 2 + .012, r + .018), (long / 2 - .012, r + .018), (long / 2, r + .010), (long / 2, r - .02))
    v = np.array([(q * math.cos(t), y + h, z + q * math.sin(t)) for h, q in prof for t in a])
    f = grid(len(prof), 48, wrap_v=True)
    n = np.cross(v[f[100][1]] - v[f[100][0]], v[f[100][3]] - v[f[100][0]]) @ (v[f[100][0]] - V(0, v[f[100][0]][1], z))
    put('nail', v, f if n > 0 else [q[::-1] for q in f], v, (.1, .5, 0, .8), False)
    a = a[::6]
    v = np.array([(q * math.cos(t), y + h, z + q * math.sin(t)) for h, q in ((-long / 2, r - .02), (-long / 2, r + .014), (long / 2, r + .014), (long / 2, r - .02)) for t in a])
    f = grid(4, 8, wrap_v=True)
    low(v, f if n > 0 else [q[::-1] for q in f], True)


def millstone():
    """A worn stone that leans against the foot, its furrows still to be seen."""
    b = math.radians(-6)
    tilt = math.radians(14)
    o = V(math.cos(b) * math.cos(tilt), math.sin(b) * math.cos(tilt), math.sin(tilt))
    u = V(-math.sin(b), math.cos(b), 0)
    furrow = lambda a, z, s=None: np.where(z > .064, -.007 * (np.abs(np.sin(a * 6)) < .16), 0.0)
    with at(polar(b, 2.05, .46), np.stack([u, np.cross(o, u), o], 1)):
        lathe([(.44, -.07), (.47, -.05), (.47, .045), (.445, .070), (.13, .070), (.11, .055), (.11, -.02), (.0, -.02)], 'stone', (.35, 0, 0, 1.0), dense=.010, lo_segs=16, lo_rows=[0, 1, 2, 3, 4, 6, 7], shake=.006, chips=.7, wave=furrow)


def mill_tower():
    masonry(), walk(), sides(), shakes()
    HALF[0] = sum(len(p[1]) for p in shapes.LO)
    door(), gable(), millstone()


def poses(lo):
    """The painted half and, at the back, the same half once more, turned round."""
    import bmesh
    import bpy
    o = lo.copy()
    o.data = lo.data.copy()
    o.name = 'mill_tower'
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    got = bmesh.ops.duplicate(bm, geom=bm.faces[:HALF[0]])['geom']
    for v in got:
        if isinstance(v, bmesh.types.BMVert):
            v.co.x, v.co.y = -v.co.x, -v.co.y
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    lo.name = 'mill_half'
    o.name = o.data.name = 'mill_tower'
    return {'mill_tower': o}


# ---- the sails --------------------------------------------------------------------------------------------------------------
def sail(q, a):
    """One arm that points up, turned by a: the stock, a lattice of bars and laths, canvas laced to it, blown a little full."""
    R_ = np.array([(math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a))])
    p = math.radians(11)
    P_ = np.array([(math.cos(p), -math.sin(p), 0), (math.sin(p), math.cos(p), 0), (0, 0, 1)])  # (a sail stands a little across the wind)
    lead, trail = -.20, .74
    with at((0, 0, 0), R_ @ P_):
        for r0, r1, w in ((.0, 1.20, .165), (1.05, 2.30, .130), (2.12, 3.24, .098)):
            plank((0, 0, r0), (rnd(.004), 0, r1), w, w, up=(0, -1, 0), tone=.15 + rnd(.2), age=.45, wear=1.0, chips=.5, split=.9, segs=2, r=.014, taper=.94)
        for r in (1.10, 2.18):
            v = [(-.088, .088), (.088, .088), (.088, -.088), (-.088, -.088)]
            c = .82 if r > 2 else 1.0
            pr = [(-.034, .97), (-.030, 1.0), (.030, 1.0), (.034, .97)]
            pts = np.array([(x * c * k, y * c * k, r + h) for h, k in pr for x, y in v])
            put('nail', pts, grid(4, 4, wrap_v=True), pts, (.1, .5, 0, .8), False)
        for x, t in ((trail, .046), (.37, .032), (lead, .046)):
            plank((x, .034, .70), (x + rnd(.006), .034, 3.17), t, t * .8, up=(0, -1, 0), tone=rnd(.3), age=.6, wear=.9, chips=.4, split=.5, segs=2, bend=(rnd(.004), 0), kind='board')
        n = 12
        for k in range(n):
            r = .74 + 2.38 * k / (n - 1)
            plank((lead - .045 + rnd(.012), .060, r + rnd(.006)), (trail + .045 + rnd(.012), .060, r + rnd(.006)), .040, .026, up=(0, -1, 0), tone=rnd(.4), age=.7, wear=.8, chips=.3, split=.5, segs=1, kind='board', bend=(0, 0))
        r0, r1 = .86, 2.96 - (.0, .26)[q]
        bays = 5

        def cloth(nu, nv, fine):
            u, v = np.repeat(np.linspace(0, 1, nu), nv), np.tile(np.linspace(0, 1, nv), nu)
            full = .125 * np.sin(math.pi * np.clip(v, 0, 1)) ** .75 * (.40 + .60 * np.abs(np.sin(math.pi * u * bays)) ** .7) + .010
            z = r0 + (r1 - r0) * u + .035 * np.sin(math.pi * v) * np.where(u > .5, 1, -.6) * np.abs(2 * u - 1) ** 3
            pull = .030 * np.abs(np.sin(math.pi * u * bays)) * np.clip((v - .75) / .25, 0, 1) ** 2  # drawn in between its laces
            x = .055 + (trail - .075) * v - pull
            s = np.stack([x, -full, z], 1)
            if fine:
                g = np.stack([x * 3, z * 2.2, 0 * x], 1)
                crease = .012 * noise(g * (3.0, 1.0, 1) + q * 7) + .006 * noise(g * (7, 3, 1) + 4)
                rays = .007 * np.sin(v * 26 + 4 * np.sin(math.pi * u * bays)) * np.clip(1 - np.abs(np.sin(math.pi * u * bays)) * 2.2, 0, 1)
                hem = .004 * (np.exp(-((v - .985) / .012) ** 2) + np.exp(-((u - .99) / .006) ** 2))
                s[:, 1] -= crease + rays * .8 + hem
            return s, u, v
        s, u, v = cloth(330, 100, True)
        band = np.clip((np.abs((u * bays) % 1 - .5) - .485) / .010, 0, 1)
        tone = -.35 * band + .18 * np.sin(np.floor(u * bays) * 5 + q * 3)
        patch = (np.abs(u - (.30, .72)[q]) < .062) & (np.abs(v - (.62, .34)[q]) < .16)
        s[:, 1] -= .005 * patch
        tone = np.where(patch, -.65, tone)
        put('canvas', s, grid(330, 100), s[:, [0, 2, 1]], np.stack([tone, 0 * u + .5, 0 * u, 0 * u + .5], 1))
        s, _, _ = cloth(2 * bays + 1, 5, False)
        low(s, grid(2 * bays + 1, 5), True)
        for k in range(bays + 1):  # laced to the lath with cord
            z = r0 + (r1 - r0) * k / bays
            t = np.linspace(0, math.tau, 14, endpoint=False)
            for o in (-.014, .014):
                sweep(np.stack([trail - .012 + .042 * np.cos(t), .020 + .038 * np.sin(t), 0 * t + z + o], 1), .0065, 'twine', sides=3, dense=8, strands=2, twist=160, closed=True, low_every=7, make_low=False)


def blades():
    for q in (0, 1):
        sail(q, q * math.pi / 2)
    BLADES[0] = sum(len(p[1]) for p in shapes.LO)
    plank((0, .20, 0), (0, -.20, 0), .46, .46, up=(0, 0, 1), tone=.1, age=.4, wear=1.1, chips=.7, split=.9, segs=1, r=.045, kind='wood_dark')
    lathe_ring(-.20, 0, .200, .060)
    for i in range(4):
        a = (i + .5) * math.tau / 4
        nail((.17 * math.cos(a), -.205, .17 * math.sin(a)), (0, -1, 0), .024, 'nail')
    a = np.arange(40) * math.tau / 40
    v = np.array([(r * math.cos(t), y, r * math.sin(t)) for y, r in ((-.20, .150), (-.27, .145), (-.31, .110), (-.325, .001)) for t in a])
    f = grid(4, 40, wrap_v=True)
    n = np.cross(v[f[80][1]] - v[f[80][0]], v[f[80][3]] - v[f[80][0]])
    f = f if n[1] < 0 else [q[::-1] for q in f]
    put('nail', v, f, v, (.2, .4, 0, .9))
    b = np.array([(r * math.cos(t), y, r * math.sin(t)) for y, r in ((-.20, .150), (-.27, .145), (-.325, .001)) for t in a[::5]])
    g = grid(3, 8, wrap_v=True)
    low(b, g if n[1] < 0 else [q[::-1] for q in g], True)


BLADES = [0]


def blade_poses(lo):
    import bmesh
    import bpy
    o = lo.copy()
    o.data = lo.data.copy()
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    got = bmesh.ops.duplicate(bm, geom=bm.faces[:BLADES[0]])['geom']
    for v in got:
        if isinstance(v, bmesh.types.BMVert):
            v.co.x, v.co.z = -v.co.x, -v.co.z
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    lo.name = 'blades_half'
    o.name = o.data.name = 'mill_blades'
    return {'mill_blades': o}


_nail = ('iron', {'rust': .12, 'tones': ('#1f1e1e', '#393736', '#5c5955')})
PAINT = {'wood_dark': ('wood', {'fresh': ('#2e2015', '#5a4029', '#8a6748'), 'old': ('#3c352d', '#6a5f51', '#958a79'), 'moss': 0, 'mud': .8}),
         'board': ('wood', {'fresh': ('#5a3f28', '#93704c', '#c09a6e'), 'old': ('#5b5246', '#918572', '#bfb39c'), 'moss': 0, 'mud': .4, 'dark': 1.7}),
         'shake': ('wood', {'fresh': ('#48301f', '#7d583a', '#a88058'), 'old': ('#4a3f35', '#7b6b5a', '#a8967f'), 'moss': 0, 'mud': 0, 'dark': 2.0}),
         'shutter': ('wood', {'fresh': ('#26392f', '#456152', '#6d8a76'), 'old': ('#3c4a40', '#69796a', '#97a18c'), 'moss': 0, 'mud': 0}),
         'wood': ('wood', {'moss': 0, 'mud': 0}), 'stone': ('stone', {'moss': .10, 'tones': ('#57524a', '#8d867a', '#bdb5a4')}),
         'nail': _nail, 'iron': ('iron', {'rust': .18}), 'glass': ('void', {'rough': .18}), 'twine': ('rope', {'pale': True}),
         'canvas': ('cloth', {'tones': ('#a3967a', '#cdc2a6', '#ebe3cd'), 'weave': 240.0, 'stained': .30, 'soil': .35})}
THINGS = {
    'mill': {'make': mill_tower, 'poses': poses, 'half': True, 'tile': 2048, 'step': .010, 'seed': 71, 'paint': PAINT, 'cage': .050, 'reach': .130, 'smooth': 42, 'angle': 55, 'shade': .15},
    'mill_sails': {'make': blades, 'poses': blade_poses, 'floor': False, 'half': True, 'tile': 1024, 'step': .007, 'seed': 72, 'paint': PAINT, 'cage': .030, 'reach': .075, 'smooth': 45, 'shade': .25},
}
