"""The loose things on tables, bars, shelves and floors (S1-14, made anew after the owner's word of 28 December 2026): turned, thrown, baked and sculpted, each with a shape of its own.
Modelled four times as large as they are, so that small carving survives; pieces/small_in.py makes them small. Two tiles: 'goods_a' (dishes, food, candles) and 'goods_b' (the rest)."""
import math
import numpy as np
from shapes import *
from shapes import XF
import shapes
import home
from home import V, at, rot, P, T, lay, poses, GRID
import scarecrow

TAU = math.tau
BRASS, PEWTER = (.42, .245, .070, 1), (.30, .30, .29, 1)
DARKWOOD = (rnd(.1), .05, 0, .6)


UP = lambda p: np.tile((0, 0, 1.), (len(p), 1))


def cloth(*a, out=UP, **k):
    scarecrow.cloth(*a, out=out, **k)


# ---- sculpting ----------------------------------------------------------------------------------------------------------------------
def sculpt(fn, lo, hi, kind, par, tris=200, step=.010):
    """A body given as how far every point is from it (fn(points) -> distance, below 0 inside). par: a colour or a function of the points."""
    import bpy
    import openvdb
    lo, hi = V(*lo), V(*hi)
    n = np.ceil((hi - lo) / step).astype(int) + 1
    out = np.empty(n, np.float32)
    y, z = np.meshgrid(lo[1] + np.arange(n[1]) * step, lo[2] + np.arange(n[2]) * step, indexing='ij')
    for a in range(0, n[0], 16):
        x = lo[0] + np.arange(a, min(n[0], a + 16)) * step
        q = np.stack([np.repeat(x, y.size), np.tile(y.ravel(), len(x)), np.tile(z.ravel(), len(x))], 1)
        out[a:a + 16] = fn(q).reshape(len(x), n[1], n[2])
    g = openvdb.FloatGrid(9.0)
    g.copyFromArray(out)
    v, f = g.convertToQuads(0.0)
    v = np.asarray(v, float) * step + lo
    f = np.asarray(f, int)
    N = normals(v, f)
    if (fn(v + N * step) - fn(v - N * step)).mean() < 0:
        f = f[:, ::-1]
    put(kind, v, f.tolist(), v + rnd(20), par(v) if callable(par) else par)
    if tris:
        thin(v, f.tolist(), tris)


def thin(v, f, tris):
    """The light mesh of a dense one."""
    import bpy
    me = bpy.data.meshes.new('thin')
    me.from_pydata(v.tolist(), [], [list(q) for q in f])
    o = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('d', 'DECIMATE')
    m.ratio = tris / (2 * len(f))
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    t = e.to_mesh()
    low(np.array([p.co for p in t.vertices]), [list(p.vertices) for p in t.polygons], True)
    e.to_mesh_clear()
    bpy.data.objects.remove(o)


ell = lambda q, c, r, m=None: (lambda p: (np.linalg.norm(p / V(*r), axis=1) - 1) * min(r))((q - V(*c)) @ (np.eye(3) if m is None else m))


def pill(q, a, b, ra, rb=None):
    a, b = V(*a), V(*b)
    t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) - (ra + t * ((ra if rb is None else rb) - ra))


def block(q, c, h, r=.02, m=None):
    p = np.abs((q - V(*c)) @ (np.eye(3) if m is None else m)) - V(*h) + r
    return np.linalg.norm(np.maximum(p, 0), axis=1) + np.minimum(p.max(1), 0) - r


def blend(*d, k=.05):
    o = d[0]
    for e in d[1:]:
        h = np.clip(.5 + .5 * (e - o) / k, 0, 1)
        o = e * (1 - h) + o * h - k * h * (1 - h)
    return o


cut = lambda a, b, k=.02: -blend(-a, b, k=k)
mixc = lambda t, a, b: np.asarray(a) * (1 - t[:, None]) + np.asarray(b) * t[:, None]
soft = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def turned_(prof, kind, par, segs=12, **k):
    lathe(prof, kind, par, **{**dict(dense=.0045, lo_segs=segs, shake=.0015, chips=0, worn=0, seed=rnd(40)), **k})


def curl(c, r, a0, a1, tilt=0, n=14):
    """Points of a handle in the plane through the axis: c (out, up), r (out, up)."""
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + r[0] * np.cos(a), 0 * a, c[1] + r[1] * np.sin(a)], 1)


# ---- dishes ----------------------------------------------------------------------------------------------------------------------
BOWL = [(.19, 0), (.21, .012), (.20, .035), (.30, .070), (.42, .150), (.475, .245), (.490, .300), (.478, .318), (.455, .305), (.435, .245), (.36, .145), (.22, .085), (0, .075)]


def bowl():
    turned_(BOWL, 'maple', DARKWOOD, 14, wave=lambda a, z, *s: .0035 * np.sin(z * 95), lo_rows=[0, 3, 4, 6, 8, 10, 12])


def bowl_stew():
    bowl()
    turned_([(.446, .262), (.30, .270), (0, .272)], 'food', (.20, .055, .012, 1), 12, shake=.012, lo_rows=[0, 2])
    bits = [((.36, .13, .025), .075), ((.17, .10, .055), .070), ((.40, .27, .09), .080), ((.085, .13, .025), .050)]
    for i in range(11):
        a, r = i * 2.4, .33 * math.sqrt((i + .4) / 11)
        col, s = bits[i % 4]
        m = rot('z', rnd(180)) @ rot('x', rnd(35))
        c = (r * math.cos(a), r * math.sin(a), .278)
        sculpt(lambda q: block(q, c, (s, s * .8, s * .55), .030, m) + .010 * noise(q * 22), V(*c) - .13, V(*c) + .13, 'food', (*col, 1), 12, .007)
    sculpt(lambda q: np.minimum(pill(q, (.20, -.05, .27), (.70, -.24, .47), .026, .034), cut(ell(q, (.12, -.02, .25), (.13, .085, .05)), ell(q, (.12, -.02, .29), (.11, .066, .05)))), (-.03, -.32, .16), (.78, .10, .54), 'maple', DARKWOOD, 60, .007)


def tankard(full):
    """Staves held by two hoops, a handle of one bent piece, worn at the lip."""
    n = 11
    for i in range(n):
        a = i * TAU / n
        d = V(math.cos(a), math.sin(a), 0)
        r0, r1 = .275, .235
        P(d * r0, d * r1 + V(0, 0, .63 + rnd(.005)), TAU * .255 / n * 1.02, .048, up=d, kind='oak', tone=rnd(.5), age=.10, taper=.88, segs=1, wear=.9, make_low=False)
    lathe([(.302, 0), (.302, .02), (.262, .628), (.208, .628), (.225, .30 if not full else .54), (0, .30 if not full else .54)], 'void', (.006, .003, .001, 1), lo_segs=11, dense=.02, shake=0, chips=0, worn=0, lo_rows=[0, 2, 3, 4, 5])
    shapes.HI.pop('void')
    turned_([(.21, .06), (0, .06)], 'oak', DARKWOOD, 8)
    shapes.LO.pop()
    for z in (.09, .47):
        r = .302 - .040 * z / .63 + .006
        turned_([(r - .02, z - .034), (r + .006, z - .034), (r + .003, z + .034), (r - .02, z + .034)], 'iron', (0, .3, 0, .8), 12)
        shapes.LO.pop()
        for a in (.5, 3.6):
            nail(V(math.cos(a), math.sin(a), 0) * (r + .004) + V(0, 0, z), V(math.cos(a), math.sin(a), 0), .013)
    h = np.concatenate([[(.24, 0, .53)], curl((.33, .32), (.20, .21), 85, -80), [(.27, 0, .10)]])
    sweep(h, .040, 'oak', sides=5, dense=14, flat=1.35, low_every=3, par=(.1, .1, 0, .7), rough=.004)
    if full:
        g = np.random.default_rng(5)  # a round head that stands over the rim, of bubbles big and small, and runs over in two places
        k = np.arange(70) + .5
        r, a = .235 * np.sqrt(k / 70), k * 2.39996
        big = .026 + .030 * g.random(70) ** 2
        bub = np.stack([r * np.cos(a), r * np.sin(a), .640 + .125 * np.sqrt(np.clip(1 - (r / .262) ** 2, 0, 1)) - big * .35], 1)

        def head(q):
            d = ell(q, (0, 0, .635), (.258, .258, .125))
            for x, y, wide, low_ in ((.205, -.165, .062, .50), (-.10, -.250, .075, .43), (-.262, .04, .055, .53)):
                d = blend(d, pill(q, (x, y, .645), (x * 1.045, y * 1.045, low_), wide * .72, wide * .60), k=.045)
            return d

        def foam(q):
            b = np.min(np.linalg.norm(q[:, None] - bub[None], axis=2) - big[None], axis=1)
            return blend(head(q), b, k=.012) + .0025 * noise(q * 60)
        sculpt(foam, (-.36, -.36, .34), (.34, .34, .82), 'wax', lambda v: mixc(soft(head(v), .0, .020), (.62, .47, .26, 1), (.90, .84, .70, 1)), 300, .006)


mug_empty, mug_full = lambda: tankard(False), lambda: tankard(True)
PLATE = [(.30, 0), (.40, .010), (.60, .050), (.655, .062), (.668, .074), (.655, .086), (.60, .074), (.47, .040), (.42, .022), (0, .020)]


def plate():
    turned_(PLATE, 'pewter', PEWTER, 16, lo_rows=[0, 2, 4, 6, 8, 9], wave=lambda a, z, s: .004 * np.sin(np.clip((s - .9) * 60, 0, 12.5)) if np.size(s) > 1 else np.zeros(np.size(a)))


def herbs(c, r, n=9, h=.05):
    for i in range(n):
        a = i * TAU / n + rnd(.25)
        d = V(math.cos(a), math.sin(a), 0)
        cloth(lambda t, w, d=d: V(*c) + d * (r * (.55 + .5 * t))[:, None] + np.stack([-d[1] * w, d[0] * w, 0 * w], 1) * (r * .34 * np.sin(np.pi * np.clip(t * .92 + .08, 0, 1)) * (1 + .22 * np.sin(t * 34)))[:, None] + V(0, 0, 1) * (h * np.sin(t * 2.6) + .02 * np.sin(w * 5 + a))[:, None],
              'leaf', 34, 18, 2, 2, -1, 1, (rnd(.5), 0, 0, 1), thick=.006)


def carrot(p, turn, L=.30):
    m = rot('z', turn)
    with at(p, m):
        sculpt(lambda q: pill(q, (0, 0, 0), (L, 0, -.005), .042, .014) + .003 * np.sin(q[:, 0] * 95), (-.07, -.06, -.06), (L + .05, .06, .06), 'food', (.52, .15, .018, 1), 16, .007)


def potato(p, r=.075):
    k = rnd(40)
    sculpt(lambda q: ell(q, p, (r * 1.2, r, r * .85), rot('z', k * 9)) + .014 * noise(q * 11 + k), V(*p) - r * 1.6, V(*p) + r * 1.6, 'food', lambda v: mixc(soft(noise(v * 14 + k), -.1, .5), (.46, .27, .085, 1), (.24, .095, .022, 1)), 22, .008)


def plate_pork():
    """Three thick slices of roast with their rind, potatoes, carrots and gravy."""
    plate()
    turned_([(.44, .030), (.30, .040), (0, .042)], 'food', (.13, .035, .008, 1), 10, wave=lambda a, z, *s: .05 * np.sin(a * 3 + 1), lo_rows=[0, 2])
    for i, x in enumerate((-.16, -.02, .13)):
        m = rot('y', -52 + rnd(5)) @ rot('z', rnd(10))
        c = V(x, -.07, .125)

        def slice_(q, c=c, m=m):
            p = (q - c) @ m
            r = np.hypot(p[:, 0] / 1.0, p[:, 1] / 1.45) + .012 * noise(q * 9 + i)
            return np.maximum(r - .165, np.abs(p[:, 2]) - .032) - .010

        def col(v, c=c, m=m):
            p = (v - c) @ m
            r = np.hypot(p[:, 0], p[:, 1] / 1.45)
            a = mixc(soft(noise(p * V(14, 5, 1) + i), -.2, .5), (.47, .19, .105, 1), (.60, .33, .20, 1))
            a = mixc(soft(r, .128, .136), a, (.70, .52, .32, 1))
            return mixc(soft(r, .155, .163), a, (.19, .055, .012, 1))
        sculpt(slice_, c - .30, c + .30, 'meat', col, 44, .008)
    for i, p in enumerate(((.27, .18, .10), (.12, .27, .10), (.30, .02, .10), (.20, .16, .18))):
        potato(p)
    carrot((-.30, .20, .075), 20), carrot((-.24, .27, .075), 5), carrot((-.28, .22, .13), 32)
    herbs((-.05, .19, .10), .12, 6)


def bird(q):
    """A roast fowl on its back: breast, legs drawn up with their knuckles, wings folded."""
    d = blend(ell(q, (0, 0, .23), (.30, .215, .185)), ell(q, (.13, .075, .30), (.19, .115, .12)), ell(q, (.13, -.075, .30), (.19, .115, .12)), k=.06)
    for s in (-1, 1):
        d = blend(d, ell(q, (-.14, .19 * s, .225), (.165, .085, .115), rot('y', 24)), k=.045)
        d = blend(d, pill(q, (-.23, .185 * s, .26), (-.40, .125 * s, .345), .058, .026), k=.04)
        d = blend(d, ell(q, (-.425, .118 * s, .358), (.034, .040, .034)), ell(q, (-.415, .140 * s, .340), (.030, .030, .030)), k=.02)
        d = blend(d, pill(q, (.20, .20 * s, .22), (.02, .262 * s, .165), .050, .040), pill(q, (.02, .262 * s, .165), (.20, .285 * s, .135), .038, .022), k=.03)
    return cut(blend(d, ell(q, (.29, 0, .20), (.07, .06, .06)), k=.05), ell(q, (-.335, 0, .22), (.10, .075, .07)), .03) + .004 * noise(q * 17) + .0025 * np.abs(noise(q * 45))


def crisp(v, d=0.0):
    t = soft(v[:, 2] + .10 * noise(v * 5 + d) + .03 * noise(v * 17), .10, .42)
    return mixc(soft(noise(v * 8 + 9 + d), .10, .55) * .7, mixc(t, (.55, .27, .070, 1), (.36, .115, .022, 1)), (.14, .036, .009, 1))


def plate_chicken():
    plate()
    herbs((0, 0, .055), .50, 12, .06)
    with at((.02, 0, -.005)):
        sculpt(bird, (-.52, -.36, .02), (.42, .36, .50), 'crust', crisp, 330, .008)
    for i, p in enumerate(((.40, .24, .10), (.42, -.22, .10), (-.33, -.35, .10))):
        potato(p, .068)
    carrot((-.24, .42, .085), 12, .26), carrot((-.02, -.47, .085), 14, .26)


def platter_pig():
    with at((0, 0, 0), np.eye(3) * .84):
        feast()


def feast():
    """The feast: a sucking pig on a long oak board, an apple in its mouth, crossed cuts in its crackling."""
    sculpt(lambda q: np.maximum(np.maximum(((q[:, 0] / 1.38) ** 4 + (q[:, 1] / .74) ** 4) ** .25 - 1, np.abs(q[:, 2] - .035) - .030), -np.maximum(((q[:, 0] / 1.28) ** 4 + (q[:, 1] / .65) ** 4) ** .25 - 1, .050 - q[:, 2])) * .7 - .006, (-1.45, -.82, -.01), (1.45, .82, .09), 'oak',
           (0, .1, 0, .7), 60, .012)
    herbs((-.10, 0, .07), .66, 15, .07), herbs((-.75, 0, .07), .42, 9, .07), herbs((.62, 0, .07), .46, 9, .07)

    def pig(q):
        d = blend(ell(q, (-.12, 0, .36), (.66, .31, .285)), ell(q, (-.55, 0, .35), (.33, .30, .27)), ell(q, (.35, 0, .36), (.32, .27, .26)), k=.10)
        d = blend(d, ell(q, (.76, 0, .37), (.25, .185, .185)), ell(q, (.92, 0, .32), (.17, .110, .105)), k=.09)
        d = blend(d, ell(q, (1.055, 0, .315), (.045, .088, .080)), k=.03)
        for s in (-1, 1):
            d = blend(d, ell(q, (-.62, .23 * s, .24), (.27, .130, .17)), ell(q, (.36, .22 * s, .22), (.20, .105, .14)), k=.05)
            d = blend(d, pill(q, (-.50, .28 * s, .135), (-.22, .35 * s, .115), .070, .046), pill(q, (.42, .25 * s, .125), (.68, .32 * s, .110), .060, .042), k=.04)
            d = blend(d, ell(q, (-.17, .358 * s, .108), (.060, .040, .038)), ell(q, (.73, .325 * s, .105), (.056, .038, .036)), k=.015)
            ear = np.maximum(ell(q, (.66, .155 * s, .555), (.115, .030, .120), rot('x', -34 * s) @ rot('y', 32)), -ell(q, (.69, .185 * s, .555), (.085, .030, .090), rot('x', -34 * s) @ rot('y', 32)))
            d = blend(d, ear, k=.018)
            d = cut(d, ell(q, (.865, .118 * s, .425), (.030, .022, .014)), .012)
            d = cut(d, ell(q, (1.098, .032 * s, .325), (.020, .014, .020)), .010)
        d = cut(d, ell(q, (1.02, 0, .225), (.10, .070, .045)), .02)
        a = np.linspace(0, 2.2 * TAU, 26)
        tail = np.stack([-.87 - .010 * a, .045 * np.sin(a), .47 + .045 * np.cos(a)], 1)
        for i in range(25):
            d = np.minimum(d, pill(q, tail[i], tail[i + 1], .020))
        x, y = q[:, 0] * .8 + q[:, 1] * .9, q[:, 0] * .8 - q[:, 1] * .9
        line = np.abs((q[:, 0] + .10 * noise(q * 3)) / .150 % 1 - .5) * .150  # (cut across the back, once every hand's breadth)
        top_ = soft(q[:, 2], .30, .42) * soft(-q[:, 0], -.46, -.30)
        return d + .010 * np.exp(-(line / .012) ** 2) * top_ + .006 * noise(q * 5) + .003 * noise(q * 17)

    def col(v):
        c = crisp(v * V(.8, 1, .75)) * V(.86, .66, .52, 1)
        c = mixc(soft(noise(v * 4) + .5 * noise(v * 11), .05, .7) * .6, c, (.20, .050, .014, 1))  # (browner where the fire was hotter)
        x, y = v[:, 0] * .8 + v[:, 1] * .9, v[:, 0] * .8 - v[:, 1] * .9
        line = np.abs((v[:, 0] + .10 * noise(v * 3)) / .150 % 1 - .5) * .150
        return mixc(np.exp(-(line / .013) ** 2) * soft(v[:, 2], .30, .42) * soft(-v[:, 0], -.46, -.30) * .75, c, (.72, .44, .20, 1))
    with at((-.09, 0, -.03), np.diag((1.24, 1.42, 1.36))):
        sculpt(pig, (-1.02, -.45, .03), (1.16, .45, .74), 'crust', col, 620, .011)
        sculpt(lambda q: ell(q, (1.10, 0, .235), (.085, .092, .080)) + .02 * np.exp(-((q[:, 1] ** 2 + (q[:, 0] - 1.16) ** 2) / .0006)), (.98, -.12, .13), (1.21, .12, .34), 'glaze', (.36, .020, .012, 1), 40, .008)
    for p in ((-1.02, .50, .13), (-.84, .56, .13), (.98, .47, .13), (.92, -.50, .13)):
        k = .10
        sculpt(lambda q: ell(q, p, (k, k, k * .9)) + .03 * np.exp(-(((q - V(*p))[:, :2] ** 2).sum(1)) / .0009) * (q[:, 2] > p[2]), V(*p) - .14, V(*p) + .14, 'glaze', lambda v: mixc(soft(noise(v * 6), -.2, .4), (.38, .030, .015, 1), (.42, .25, .035, 1)), 34, .009)
    for p in ((.05, .60, .12), (.24, .58, .12), (-.30, -.61, .12), (.40, -.58, .12), (.20, -.61, .12), (-1.0, -.50, .12), (-1.16, -.34, .12)):
        potato(p, .095)


# ---- food -------------------------------------------------------------------------------------------------------------------------
def bread():
    """A long country loaf, slashed three times before it was baked, dusted with flour."""
    def cuts(q):
        return np.min([np.abs((q[:, 0] - x) * .92 + q[:, 1] * .39) for x in (-.24, .0, .24)], axis=0)

    def f(q):
        d = ell(q, (0, 0, .13), (.56, .30, .25))
        d = np.maximum(d, .0 - q[:, 2] + .012)
        c = cuts(q)
        up = soft(q[:, 2], .20, .30)
        return d + (.055 * np.exp(-(c / .034) ** 2) - .024 * np.exp(-((c - .058) / .026) ** 2)) * up + .010 * noise(q * 7) + .003 * noise(q * 34)

    def col(v):
        c = mixc(soft(v[:, 2] + .05 * noise(v * 6), .03, .30), (.48, .225, .060, 1), (.33, .105, .020, 1))
        c = mixc(np.exp(-(cuts(v) / .030) ** 2) * soft(v[:, 2], .18, .27), c, (.72, .50, .25, 1))
        return mixc(soft(noise(v * 16) + .5 * noise(v * 40), .22, .60) * soft(v[:, 2], .20, .34) * .75, c, (.78, .68, .50, 1))
    sculpt(f, (-.64, -.40, -.02), (.64, .40, .46), 'crust', col, 230, .009)
    for i in range(7):
        a = rnd(math.pi)
        p = V(.62 * math.cos(a), .38 * math.sin(a), .010)
        sculpt(lambda q: ell(q, p, (.020, .016, .014)), p - .04, p + .04, 'crust', (.50, .25, .08, 1), 4, .008)
        shapes.LO.pop()


def cheese():
    """A wheel in its yellow rind on a round board, one wedge cut and lying before it."""
    turned_([(.58, 0), (.61, .012), (.61, .050), (.59, .062), (0, .062)], 'maple', DARKWOOD, 16)
    holes = [(rnd(.36), rnd(.36), .10 + abs(rnd(.18)), .022 + abs(rnd(.026))) for _ in range(46)]
    A0, A1 = math.radians(-118), math.radians(-62)

    def body(q, inside):
        a, r = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
        d = np.maximum(r - .43 + .018 * ((q[:, 2] - .195) / .13) ** 2, np.abs(q[:, 2] - .195) - .130 + .010 * r)
        n0, n1 = V(-math.sin(A0), math.cos(A0)), V(math.sin(A1), -math.cos(A1))
        w = -np.minimum(q[:, :2] @ n0, q[:, :2] @ n1)
        d = np.maximum(d, w if inside else -w)
        for x, y, z, s in holes:
            d = np.maximum(d, -(np.linalg.norm(q - V(x, y, z + .06), axis=1) - s))
        return d - .006 + .002 * noise(q * 20)

    def col(v):
        r = np.hypot(v[:, 0], v[:, 1])
        rind = np.maximum(soft(r, .405, .418), soft(np.abs(v[:, 2] - .195), .112, .122))
        return mixc(rind, (.66, .42, .105, 1), (.42, .185, .028, 1))
    sculpt(lambda q: body(q, False), (-.48, -.48, .03), (.48, .48, .36), 'cheese', col, 110, .009)
    with at((.10, -.07, .0), rot('z', 16)):
        sculpt(lambda q: body(q, True), (-.48, -.48, .03), (.48, .10, .36), 'cheese', col, 46, .009)


def pome(p, r, col, kind='glaze', tris=60, pear=False):
    a = rnd(9)
    q0 = V(*p)

    def f(q):
        x = q - q0
        s = np.hypot(x[:, 0], x[:, 1])
        d = np.linalg.norm(x / V(1, 1, .92), axis=1) - r * (1 + .03 * np.cos(np.arctan2(x[:, 1], x[:, 0]) * 5) * soft(-x[:, 2], 0, r))
        d = d + .42 * r * np.exp(-(s / (.30 * r)) ** 2) * (np.abs(x[:, 2]) > .3 * r)
        return blend(d, ell(q, q0 + V(.02, 0, r * 1.05), (r * .55, r * .55, r * .75)), k=.09) if pear else d
    c = lambda v: mixc(soft(noise((v - q0) * V(5, 5, 2) / r * .12 + a) + .35 * noise(v * V(60, 60, 9)), -.25, .45), col[0], col[1])
    sculpt(f, q0 - r * 1.3, q0 + V(r * 1.3, r * 1.3, r * 2.1), kind, c, tris, .008)
    h = r * (1.75 if pear else .62)
    sweep(q0 + V((0, 0, h), (.012, .005, h + .06), (.040, .010, h + .12)), .010, 'dark', sides=3, dense=6, low_every=1)


RIPE, GOLDEN, SOUR = ((.36, .018, .012, 1), (.40, .20, .030, 1)), ((.50, .24, .035, 1), (.44, .070, .018, 1)), ((.25, .30, .035, 1), (.40, .33, .055, 1))


def apples():
    turned_([(.24, 0), (.26, .015), (.25, .045), (.42, .085), (.585, .150), (.60, .172), (.575, .176), (.40, .110), (0, .085)], 'maple', DARKWOOD, 15, lo_rows=[0, 3, 4, 5, 7, 8])
    for i, (p, c) in enumerate((((.24, .02, .23), RIPE), ((-.02, .25, .23), GOLDEN), ((-.26, -.01, .23), RIPE), ((.0, -.25, .23), SOUR), ((-.01, .01, .40), RIPE))):
        pome(p, .145, c)
    with at((.33, -.23, .22), rot('z', -30) @ rot('y', 74)):
        pome((0, 0, 0), .115, SOUR, pear=True)


def basket():
    """A wicker basket with a linen cloth folded over its rim, and six rolls."""
    home.basket((0, 0), 0, .52, .36)
    a = np.linspace(0, math.pi, 30)
    sweep(np.stack([.53 * np.cos(a), .0 * a, .33 + .42 * np.sin(a)], 1), .024, 'wicker', sides=4, dense=10, strands=3, twist=30, low_every=5)

    def linen(t, a):
        r = .36 + .20 * t
        z = .30 + .115 * np.sin(np.clip(t * 1.5, 0, 1) * math.pi * .60) - .22 * np.clip(t - .62, 0, 1)
        k = .022 * np.sin(a * 7 + 1) + .016 * np.sin(a * 13)
        return np.stack([(r + k * t) * np.cos(a), (r + k * t) * np.sin(a), z + .5 * k], 1)
    cloth(linen, 'linen', 60, 260, 3, 12, par=(.1, .5, 0, .5), thick=.010, scale=(1, 3), out=lambda p: p * (1, 1, 0) + (0, 0, .5))
    turned_([(.42, .30), (.30, .35), (0, .37)], 'linen', (.1, .5, 0, .5), 8, shake=.02)
    for i in range(7):
        b, r = i * TAU / 6, .27 * (i < 6)
        c = V(r * math.cos(b), r * math.sin(b), .38 + .10 * (i == 6))
        sculpt(lambda q: ell(q, c, (.150, .125, .105), rot('z', math.degrees(b) + 60)) + .030 * np.exp(-((((q - c) @ rot('z', math.degrees(b) + 60))[:, 1] / .022) ** 2)) * (q[:, 2] > c[2] + .03) + .005 * noise(q * 14 + i), c - .20, c + .20, 'crust',
               lambda v: mixc(soft(v[:, 2] - c[2] + .03 * noise(v * 9), -.04, .10), (.56, .30, .090, 1), (.36, .125, .026, 1)), 34, .009)


# ---- drink and light ----------------------------------------------------------------------------------------------------------------
def jug():
    """A thrown jug: honey glaze run down over red clay, a pulled handle, a pinched lip."""
    prof = [(.20, 0), (.225, .012), (.22, .04), (.315, .18), (.350, .32), (.325, .46), (.225, .62), (.180, .70), (.185, .78), (.225, .865), (.232, .885), (.212, .885), (.165, .78), (.160, .66), (0, .60)]
    lip = lambda a, z, *s: .085 * np.clip(np.cos(a + math.pi / 2), 0, 1) ** 6 * np.clip((z - .72) / .16, 0, 1) + (.0035 * np.sin(z * 70) * (z < .6) if np.size(a) > 1 else 0)
    b = len(shapes.HI.get('glaze', []))
    turned_(prof, 'glaze', (.4, .4, .4, 1), 13, wave=lip, lo_rows=[0, 2, 3, 4, 5, 6, 8, 10, 12, 14])
    q = shapes.HI['glaze'][b]
    v = q[2]
    x = q[0] - XF[-1][1]
    a = np.arctan2(x[:, 1], x[:, 0])
    line = .30 + .06 * np.sin(a * 5) + .05 * np.sin(a * 11 + 2) + .03 * np.sin(a * 23)
    par = mixc(soft(x[:, 2], line - .012, line + .012), (.33, .115, .050, 1), (.40, .155, .022, 1))
    par = mixc(np.exp(-((x[:, 2] - line - .03) / .03) ** 2) * .7, par, (.15, .045, .008, 1))
    shapes.HI['glaze'][b] = (q[0], q[1], v, par, q[4])
    with at((0, 0, 0), rot('z', 90)):
        sweep(np.concatenate([[(.17, 0, .76)], curl((.30, .58), (.21, .20), 100, -65), [(.31, 0, .37), (.29, 0, .33)]]), .038, 'glaze', sides=5, flat=1.5, dense=14, low_every=3, par=(.38, .145, .022, 1), rough=.004)


def goblet():
    prof = [(.205, 0), (.215, .012), (.205, .030), (.12, .055), (.050, .085), (.038, .15), (.066, .185), (.072, .205), (.066, .225), (.038, .255), (.045, .30), (.12, .325), (.190, .385), (.215, .47), (.212, .60), (.218, .612), (.200, .612), (.192, .48), (.10, .37), (0, .355)]

    def chase(a, z, s):  # lobes round the cup, beads round the foot
        return .008 * np.abs(np.sin(a * 6)) * np.exp(-((z - .40) / .050) ** 2) + .005 * np.sin(a * 22) * np.exp(-((z - .515) / .012) ** 2) + .005 * np.abs(np.sin(a * 5)) * np.exp(-((z - .205) / .018) ** 2)
    turned_(prof, 'brass', BRASS, 14, wave=lambda a, z, s: chase(a, z, s) if np.size(a) > 1 else np.zeros(np.size(a)), dense=.0035, lo_rows=[0, 2, 3, 4, 5, 7, 9, 11, 12, 13, 15, 17, 19])
    turned_([(.188, .53), (0, .53)], 'wine', (.085, .004, .008, 1), 8)


def wine():
    prof = [(.05, .035), (.15, 0), (.172, .015), (.178, .06), (.178, .58), (.165, .67), (.105, .78), (.068, .86), (.060, 1.08), (.074, 1.09), (.074, 1.125), (.060, 1.13), (.050, 1.13), (0, 1.13)]
    turned_(prof, 'glass', (.016, .050, .018, 1), 11, lo_rows=[1, 3, 4, 5, 6, 7, 11, 13], dense=.006)
    drip = lambda a, z, *s: (.010 * np.sin(a * 3) + .008 * np.sin(a * 7 + 1)) * (z < .99) if np.size(a) > 1 else np.zeros(np.size(a))
    turned_([(.066, .955), (.074, .985), (.070, 1.08), (.086, 1.09), (.086, 1.13), (.070, 1.15), (0, 1.152)], 'wax', (.30, .012, .012, 1), 8, wave=drip)
    shapes.LO.pop()
    a = np.linspace(-1.35, 1.35, 90) - math.pi / 2
    z = np.linspace(.17, .47, 40)
    A, Z = np.repeat(a, 40), np.tile(z, 90)
    R_ = .182 + .003 * noise(np.stack([A * 3, Z * 9, A * 0], 1))
    v = np.stack([R_ * np.cos(A), R_ * np.sin(A), Z], 1)
    u, w = (A + math.pi / 2) / 1.35, (Z - .32) / .15
    ink = np.zeros(len(v))
    ink = np.maximum(ink, ((np.abs(u) > .82) & (np.abs(u) < .87) & (np.abs(w) < .87)) | ((np.abs(w) > .80) & (np.abs(w) < .87) & (np.abs(u) < .87)))
    d = np.hypot(u * 2.2, w - .18)
    ink = np.maximum(ink, np.minimum.reduce([np.hypot(u * 2.2 - x * .20, w - y * .20) for x, y in ((0, 1.6), (-.6, 1), (.6, 1), (0, .8), (-.35, .2), (.4, .2), (0, -.4))]) < .115)
    ink = np.maximum(ink, (np.abs(w + .55) < .05) & (np.abs(u) < .55) & (np.sin(u * 60) > -.55))
    put('paper', v, grid(90, 40, flip=False) if normals(v, grid(90, 40))[1800] @ v[1800] > 0 else grid(90, 40, flip=True), v, mixc(ink, (.60, .47, .26, 1), (.10, .035, .02, 1)))


def bottle_wicker():
    """A round bottle in its woven coat, cord round the neck, a cork and a tag."""
    prof = [(.20, 0), (.30, .02), (.37, .16), (.385, .34), (.34, .52), (.22, .68), (.105, .80), (.080, .90), (.078, 1.06), (.098, 1.07), (.098, 1.12), (.075, 1.13), (0, 1.13)]
    turned_(prof, 'glass', (.055, .065, .015, 1), 12, lo_rows=[0, 2, 3, 4, 5, 6, 8, 11, 12], dense=.008)
    weave = lambda a, z, *s: .0095 * np.sign(np.sin(a * 13)) * np.sin(z / .0125) + .004 if np.size(a) > 1 else np.full(np.size(a), .012)
    turned_([(.21, -.0), (.312, .018), (.384, .16), (.399, .34), (.362, .485)], 'wicker', (.05, .1, 0, .5), 12, wave=weave, dense=.0038)
    shapes.LO.pop()
    x = np.arange(60) * TAU / 60
    for r, z in ((.366, .49), (.322, .03)):
        sweep(np.stack([r * np.cos(x), r * np.sin(x), z + 0 * x], 1), .022, 'wicker', dense=8, closed=True, strands=3, twist=40, make_low=False)
    for z in (.835, .872, .905):
        sweep(np.stack([.100 * np.cos(x), .100 * np.sin(x), z + .006 * np.sin(x * 2)], 1), .016, 'twine', dense=8, closed=True, strands=3, twist=60, make_low=False)
    T([(.066, 1.12), (.070, 1.19), (.060, 1.21), (0, 1.212)], 'cork', (.36, .20, .085, 1), segs=7)
    with at((0, -.235, .70), rot('x', 38)):
        block_ = lambda q: block(q, (0, 0, -.06), (.075, .008, .10), .008) + .004 * np.sin(q[:, 0] * 30)
        sculpt(block_, (-.12, -.05, -.20), (.12, .05, .07), 'paper', (.58, .44, .24, 1), 10, .006)


def wick(x, y, z, r=.010):
    sweep(V((x, y, z), (x + .004, y, z + .03), (x + .014, y, z + .055)), r, 'soot', sides=3, dense=6, par=(.012, .009, .007, 1))


def waxen(x, y, z, r, h, seed, tris=70):
    """A burnt candle: a hollowed top, runs of wax down its side, a pool at its foot."""
    g = np.random.default_rng(seed)
    runs = [(g.uniform(0, TAU), g.uniform(.15, .75), g.uniform(.12, .20)) for _ in range(7)]
    o = V(x, y, z)

    def f(q):
        p = q - o
        s = np.hypot(p[:, 0], p[:, 1])
        d = np.maximum(s - r * (1 - .10 * p[:, 2] / h), np.abs(p[:, 2] - h / 2) - h / 2 + .012) - .010
        d = cut(d, ell(q, o + V(.1 * r, 0, h + .01), (r * .72, r * .72, .06)), .02)
        for a, to, w in runs:
            e = V(math.cos(a), math.sin(a), 0)
            d = blend(d, pill(q, o + e * r * .88 + V(0, 0, h - .01), o + e * r * 1.02 + V(0, 0, h * (1 - to)), r * w, r * w * 1.45), k=.018)
        return d + .003 * noise(q * 18)
    m = r * 1.5
    sculpt(f, o + V(-m, -m, -.02), o + V(m, m, h + .05), 'wax', lambda v: mixc(soft(v[:, 2] - z, h * .55, h), (.62, .50, .29, 1), (.80, .62, .32, 1)), tris, .007)
    wick(x, y, z + h - .035)


def candle_stub():
    turned_([(.27, 0), (.30, .010), (.335, .055), (.345, .080), (.330, .085), (.29, .038), (.12, .028), (0, .028)], 'brass', BRASS, 14, lo_rows=[0, 2, 3, 5, 7])
    with at((0, 0, 0), rot('z', -40)):
        sweep(curl((.415, .085), (.085, .075), -170, 150, n=18), .020, 'rod', sides=4, dense=10, low_every=4, par=BRASS)
    turned_([(.135, .024), (.150, .035), (.135, .055), (.120, .060)], 'brass', BRASS, 9)
    waxen(0, 0, .035, .112, .33, 3, 110)


def candles_brass():
    prof = [(.30, 0), (.315, .015), (.305, .040), (.20, .075), (.10, .10), (.055, .15), (.048, .23), (.090, .285), (.098, .31), (.088, .335), (.045, .375), (.040, .52), (.075, .56), (.085, .585), (.070, .61), (.040, .65), (.038, .78), (.05, .80)]
    turned_(prof, 'brass', BRASS, 10, wave=lambda a, z, s: .007 * np.abs(np.sin(a * 6)) * np.exp(-((z - .31) / .035) ** 2) if np.size(a) > 1 else np.zeros(np.size(a)), lo_rows=[0, 2, 3, 4, 6, 8, 10, 11, 13, 15, 17], dense=.004)
    for s in (-1, 1):
        t = np.linspace(0, 1, 26)
        arm = np.stack([s * (.04 + .40 * t), 0 * t, .585 - .13 * np.sin(t * math.pi * .9) + .165 * t ** 2.2], 1)
        sweep(arm, .021, 'rod', sides=4, dense=10, low_every=6, par=BRASS)
        c = np.radians(np.linspace(200, 560, 18))
        r = np.linspace(.075, .022, 18)
        sweep(np.stack([s * (.17 + r * np.cos(c)), 0 * c, .40 + r * np.sin(c)], 1), .013, 'rod', sides=3, dense=8, make_low=False, par=BRASS)
    for x, z in ((-.44, .745), (0, .79), (.44, .745)):
        with at((x, 0, z)):
            turned_([(.030, -.02), (.055, .0), (.115, .020), (.125, .032), (.060, .030), (.066, .075), (.052, .078)], 'brass', BRASS, 8, lo_rows=[0, 2, 3, 5], dense=.004)
        waxen(x, 0, z + .04, .046, .34 if x else .42, int(x * 9 + 7), 40)


# ---- games, papers, music, cloth ----------------------------------------------------------------------------------------------------
def books():
    """Three old books of leather with raised bands, gilt on the spine and brass on the corners; one is held by a strap."""
    dy = 0
    for i, (w, d, h, turn, col) in enumerate(((.98, .74, .150, 4, (.17, .022, .012, 1)), (.88, .66, .120, -13, (.045, .055, .020, 1)), (.78, .58, .115, 19, (.065, .026, .012, 1)))):
        with at((rnd(.02), rnd(.02), dy + h / 2), rot('z', turn)):
            t = .020
            pages = lambda q: block(q, (.012, 0, 0), (w / 2 - .035, d / 2 - .030, h / 2 - t), .008) + .0035 * np.sin(q[:, 2] * 420 + 3 * noise(q * 5)) + .003 * noise(q * 9)
            sculpt(pages, (-w / 2, -d / 2, -h / 2), (w / 2, d / 2, h / 2), 'paper', (.60, .47, .27, 1), 12, .0065)

            def boards(q):
                a = np.minimum(block(q, (0, 0, h / 2 - t / 2), (w / 2, d / 2, t / 2), .008), block(q, (0, 0, -h / 2 + t / 2), (w / 2, d / 2, t / 2), .008))
                sp = np.maximum(np.maximum(ell(q, (-w / 2 + .010, 0, 0), (.050, 9, h / 2 + .004)), np.abs(q[:, 1]) - d / 2 + .004), q[:, 0] + w / 2 - .022)
                band = np.min([np.abs(q[:, 1] - d * y) for y in (-.34, -.12, .12, .34)], axis=0)
                return np.minimum(a, sp - .011 * np.exp(-(band / .014) ** 2)) + .002 * noise(q * 30)

            def col_(v, col=col):
                fx, fy = np.abs(v[:, 0]) / (w / 2), np.abs(v[:, 1]) / (d / 2)
                e = np.minimum((1 - fx) * w / 2, (1 - fy) * d / 2)
                gold = (np.abs(e - .060) < .0065) & (np.abs(v[:, 2]) > h / 2 - .006)
                gold |= np.abs(np.hypot(v[:, 0], v[:, 1]) - .13) < .008
                gold |= (np.abs(np.abs(v[:, 0]) / .13 + np.abs(v[:, 1]) / .13 - .62) < .05) & (np.abs(v[:, 2]) > h / 2 - .006)
                band = np.min([np.abs(v[:, 1] - d * y) for y in (-.30, -.16, -.08, .08, .16, .30)], axis=0)
                gold |= (v[:, 0] < -w / 2 - .004) & (band < .006)
                return mixc(gold * (.55 + .45 * (noise(v * 16) > -.25)), col, (.44, .26, .060, 1))
            sculpt(boards, (-w / 2 - .07, -d / 2 - .02, -h / 2 - .02), (w / 2 + .02, d / 2 + .02, h / 2 + .02), 'hide', col_, 130, .0065)
            for x in (-1, 1):
                for y in (-1, 1):
                    c = V(x * (w / 2 - .045), y * (d / 2 - .045), h / 2)
                    if x > 0 or i == 0:
                        sculpt(lambda q: np.maximum(block(q, c, (.050, .050, .008), .005), -((q[:, 0] * x - (w / 2 - .11)) + (q[:, 1] * y - (d / 2 - .11)) - .045)), c - .06, c + .06, 'brass', BRASS, 6, .006)
                        shapes.LO.pop()
            if i == 2:
                P((.24, -d / 2 - .012, h / 2 + .008), (.24, d / 2 + .012, h / 2 + .008), .055, .012, up=(0, 0, 1), kind='leather', make_low=False)
        dy += h + .003


def dice():
    """A leather cup, stitched, on its side, and three bone dice it has thrown."""
    with at((-.22, .10, .205), rot('z', 25) @ rot('x', 84)):
        prof = [(.15, -.26), (.182, -.25), (.188, -.20), (.180, .0), (.196, .24), (.210, .27), (.196, .29), (.176, .27), (.158, -.14), (0, -.15)]
        turned_(prof, 'leather', (.1, .1, 0, .5), 11, shake=.006, lo_rows=[0, 1, 3, 5, 7, 8, 9])
        x = np.arange(48) * TAU / 48
        for z, r in ((-.20, .192), (.225, .200)):
            sweep(np.stack([r * np.cos(x), r * np.sin(x), z + 0 * x], 1), .010, 'twine', dense=6, closed=True, strands=2, twist=50, make_low=False)
        for z in np.linspace(-.17, .19, 13):
            nail((.184, .0, z), (1, 0, 0), .010, 'twine')
    pips = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)], 6: [(-1, -1), (1, 1), (-1, 1), (1, -1), (-1, 0), (1, 0)]}
    for i, (x, y, turn, col) in enumerate(((.20, -.22, 20, (.70, .60, .42, 1)), (.44, .0, 52, (.70, .60, .42, 1)), (.02, -.36, -14, (.30, .018, .015, 1)))):
        h = .082
        m = rot('z', turn)
        sides = [(m @ rot('x', 0), 5 - i), (m @ rot('x', 90), 3), (m @ rot('y', 90), 6 if i else 1), (m @ rot('x', -90), 4), (m @ rot('y', -90), 2)]
        dots = [V(x, y, h) + (s @ V(a * h * .52, b * h * .52, h)) for s, n in sides for a, b in pips[n]]
        ink = (.02, .015, .012, 1) if i < 2 else (.75, .68, .52, 1)

        def f(q, c=V(x, y, h), m=m, dots=dots):
            d = np.maximum(block(q, c, (h, h, h), .012, m), np.linalg.norm(q - c, axis=1) - h * 1.52)
            for p in dots:
                d = np.maximum(d, -(np.linalg.norm(q - p, axis=1) - .017))
            return d

        def c_(v, dots=dots, ink=ink, col=col):
            return mixc((np.min([np.linalg.norm(v - p, axis=1) for p in dots], axis=0) < .0195) * 1.0, col, ink)
        sculpt(f, (x - .13, y - .13, -.01), (x + .13, y + .13, .19), 'bone', c_, 22, .0045)


def coins():
    """Gold and silver struck with a crown, in two leaning stacks and a spill, beside a small purse."""
    g = np.random.default_rng(8)
    spots = [(-.20 + .008 * math.sin(k * 2), .16 + .010 * math.cos(k * 3), .013 + k * .027, 0, 0) for k in range(6)] + [(.06 + .010 * math.sin(k), .24, .013 + k * .027, 0, 0) for k in range(4)]
    spots += [(-.02, -.02, .014, 0, 0), (.17, .02, .014, 0, 0), (.02, -.22, .014, 0, 0), (-.20, -.14, .014, 0, 0), (.24, -.16, .014, 0, 0), (.115, -.10, .045, 14, 40), (-.105, -.075, .043, -12, 100), (.32, .10, .014, 0, 0)]
    for i, (x, y, z, tilt, turn) in enumerate(spots):
        r = .092
        silver = i in (4, 7, 12, 15)
        m = rot('z', turn + i * 37) @ rot('x', tilt)
        c = V(x, y, z)

        def f(q, c=c, m=m):
            p = (q - c) @ m
            s, a = np.hypot(p[:, 0], p[:, 1]), np.arctan2(p[:, 1], p[:, 0])
            d = np.maximum(s - r + .0022 * np.sin(a * 44), np.abs(p[:, 2]) - .0125)
            crown = np.maximum(np.abs(p[:, 0]) - .042, np.maximum(-.030 - p[:, 1], p[:, 1] - .004 - .034 * np.abs(((p[:, 0] / .028) % 1) * 2 - 1)))
            relief = np.maximum(np.exp(-((s - r * .90) / .006) ** 2), np.maximum((crown < 0) * 1.0, np.exp(-((s - r * .72) / .0035) ** 2) * (np.sin(a * 26) > 0)))
            return d - .0050 * relief - .002
        sculpt(f, c - V(.11, .11, .045), c + V(.11, .11, .045), 'brass' if not silver else 'pewter', (.56, .33, .070, 1) if not silver else (.42, .42, .40, 1), 1, .0045)
        shapes.LO.pop()
        with at(c, m):
            a = np.arange(9) * TAU / 9
            ring_ = lambda z_: np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z_], 1)
            low(np.concatenate([ring_(-.013), ring_(.013)]), [[j, (j + 1) % 9, 9 + (j + 1) % 9, 9 + j] for j in range(9)] + [list(range(9, 18))], False)


CARD = {'heart': lambda x, y: ((x * 1.1) ** 2 + (y * 1.1 - np.sqrt(np.abs(x) * 1.1) * .75) ** 2) < .75, 'diamond': lambda x, y: np.abs(x) * 1.3 + np.abs(y) < 1.0,
        'spade': lambda x, y: (((x * 1.1) ** 2 + (-y * 1.1 + .25 - np.sqrt(np.abs(x) * 1.1) * .75) ** 2) < .62) | ((np.abs(x) < .14) & (y < 0) & (y > -1))}


def card(p, turn, face, tilt=0, bend=.012, back=False, tris=1):
    w, h = .165, .240
    n, m_ = 60, 84
    x, y = np.repeat(np.linspace(-1, 1, n), m_), np.tile(np.linspace(-1, 1, m_), n)
    v = np.stack([x * w / 2, y * h / 2, bend * (x ** 2 + .5 * y ** 2)], 1)
    ink = np.zeros(n * m_)
    red = (.36, .016, .014, 1)
    if back:
        col = np.tile(red, (len(v), 1))
        pat = (np.sin((x * w + y * h) * 105) * np.sin((x * w - y * h) * 105) > .12) & (np.abs(x) < .82) & (np.abs(y) < .87)
        edge_ = (np.abs(x) > .92) | (np.abs(y) > .945) | ((np.abs(np.abs(x) - .85) < .025) & (np.abs(y) < .90)) | ((np.abs(np.abs(y) - .89) < .02) & (np.abs(x) < .86))
        col = mixc((pat | edge_) * 1.0, col, (.68, .58, .40, 1))
    else:
        kind, many = face
        spots = {1: [(0, 0, .46)], 3: [(0, .55, .22), (0, 0, .22), (0, -.55, .22)], 5: [(-.42, .55, .2), (.42, .55, .2), (0, 0, .2), (-.42, -.55, .2), (.42, -.55, .2)], 7: [(-.42, .6, .18), (.42, .6, .18), (-.42, 0, .18), (.42, 0, .18), (0, .3, .18), (-.42, -.6, .18), (.42, -.6, .18)]}[many]
        for a, b, s in spots + [(-.80, .86, .09), (.80, -.86, .09)]:
            ink = np.maximum(ink, CARD[kind]((x - a) / s, (y - b) / s * h / w) * 1.0)
        col = mixc(ink, (.70, .61, .43, 1), (.02, .016, .016, 1) if kind == 'spade' else red)
    with at(p, rot('z', turn) @ rot('x', tilt)):
        f = grid(n, m_)
        f = f if normals(v, f)[9][2] > 0 else [q[::-1] for q in f]
        put('card', v, f, v + rnd(9), col)
        q = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
        low(np.concatenate([np.c_[q, [bend] * 4], [[0, 0, 0]]]), [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], True)


def cards():
    with at((-.36, .16, 0), rot('z', 12)):  # the pack, its edges showing
        sculpt(lambda q: block(q, (0, 0, .052), (.084, .122, .050), .006) + .0028 * np.sin(q[:, 2] * 500), (-.11, -.15, -.01), (.11, .15, .12), 'card', (.62, .53, .37, 1), 12, .0055)
        shapes.LO.pop()
        a = V((-.085, -.123, 0), (.085, -.123, 0), (.085, .123, 0), (-.085, .123, 0))
        low(np.concatenate([a, a + V(0, 0, .100)]), [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], False)
        card((0, 0, .106), 3, None, back=True, bend=.003)
    for i, f in enumerate((('heart', 5), ('spade', 3), ('diamond', 7), ('spade', 1))):  # a hand laid down
        a = 34 - i * 22
        card((.10 - .14 * math.sin(math.radians(a)), -.14 + .16 * math.cos(math.radians(a)) - .06, .012 + i * .010), a, f)
    card((.44, .22, .010), -62, None, back=True), card((-.26, -.28, .010), 71, ('heart', 1))


def map_():
    """A chart on parchment with both ends rolled, a coast in ink, hills, woods, a road in red and a rose of winds."""
    n, m_ = 360, 190
    s, y = np.repeat(np.linspace(-1.18, 1.18, n), m_), np.tile(np.linspace(-.56, .56, m_), n)
    A = .82  # from here on it rolls up
    k = np.clip(np.abs(s) - A, 0, 9)
    r = .070
    x = np.sign(s) * (np.minimum(np.abs(s), A) + r * np.sin(k / r * .93))
    z = .012 + r * (1 - np.cos(k / r * .93)) * (1 - .10 * k) + .010 * noise(np.stack([s * 2.4, y * 2.4, 0 * s], 1)) * (k == 0)
    torn = .018 * noise(np.stack([s * 9, np.sign(y), 0 * s], 1)) + .010 * noise(np.stack([s * 31, np.sign(y), 0 * s], 1))
    v = np.stack([x, y * (1 + torn), z], 1)
    q = np.stack([s * 1.7, y * 1.7, 0 * s], 1)
    land = noise(q + 5) + .45 * noise(q * 2.3 + 9) + .22 * noise(q * 6) + .35 * s
    col = np.tile((.60, .44, .22, 1.), (len(v), 1))
    col = mixc(soft(noise(q * 1.8 + 30), .0, .5) * .45, col, (.40, .245, .095, 1))
    sea = land < 0
    col = mixc(sea * .50, col, (.20, .27, .25, 1))
    col = mixc(((np.abs(land) < .035) | (sea & (np.abs((land / .11) % 1 - .5) < .10) & (land > -.36))) * .85, col, (.075, .035, .016, 1))
    for hx, hy in ((.28, .22), (.42, .28), (.36, .12), (.52, .16), (.62, .30), (.24, .34)):
        d = np.maximum(np.abs(s - hx) * 1.0 + (y - hy) * .9 - .055, -(y - hy))
        col = mixc((np.abs(d) < .008) * 1.0, col, (.09, .045, .02, 1))
    for hx, hy in ((.30, -.20), (.36, -.26), (.24, -.27), (.42, -.18), (.48, -.27), (.34, -.34)):
        d = np.hypot(s - hx, y - hy) - .024
        col = mixc(((np.abs(d) < .007) | ((np.abs(s - hx) < .005) & (np.abs(y - hy + .04) < .02))) * 1.0, col, (.07, .10, .03, 1))
    way = np.linspace(0, 1, 160)
    road = np.stack([.10 + .62 * way, -.05 + .10 * np.sin(way * 7), 0 * way], 1)
    d = np.min([np.hypot(s - a, y - b) for i, (a, b, _) in enumerate(road) if i % 14 < 9], axis=0)
    col = mixc((d < .010) * 1.0, col, (.42, .025, .015, 1))
    e = (s - .74, y - .02)
    col = mixc((((np.abs(e[0] - e[1]) < .012) | (np.abs(e[0] + e[1]) < .012)) & (np.hypot(*e) < .06)) * 1.0, col, (.42, .025, .015, 1))
    e = (s + .55, y + .26)
    a, w = np.arctan2(e[1], e[0]), np.hypot(*e)
    col = mixc(((w < .17 * np.abs(np.cos(a * 2)) ** 5) | (w < .10 * np.abs(np.sin(a * 2)) ** 5) | (np.abs(w - .125) < .006)) * 1.0, col, (.11, .045, .018, 1))
    col = mixc(((np.abs(np.abs(y) - .50) < .007) & (k == 0)) * .9, col, (.09, .045, .02, 1))
    f = grid(n, m_)
    f = f if normals(v, f)[(n // 2) * m_ + 90][2] > 0 else [w_[::-1] for w_ in f]
    put('card', v, f, v, col)
    put('card', v - normals(v, f) * .012, [w_[::-1] for w_ in f], v, col * V(.7, .7, .7, 1))
    ls = np.concatenate([np.linspace(-1.18, -.84, 8), [-.4, 0, .4], np.linspace(.84, 1.18, 8)])
    i = np.array([np.argmin(np.abs(np.linspace(-1.18, 1.18, n) - q_)) for q_ in ls])
    j = [0, m_ // 2, m_ - 1]
    lv = v.reshape(n, m_, 3)[i][:, j].reshape(-1, 3)
    lf = grid(len(i), 3)
    N = normals(lv, lf)
    lf = lf if N[len(i) // 2 * 3 + 1][2] > 0 else [w_[::-1] for w_ in lf]
    low(lv, lf, True)
    ends = [q_ for q_ in range(len(lf))]
    low(lv - normals(lv, lf) * .012, [lf[q_][::-1] for q_ in ends if q_ // 2 < 7 or q_ // 2 > 10], True)


def lute():
    """A lute: a ribbed pear-shaped back, a carved rose, a neck with frets, the pegbox bent back, six strings."""
    with at((0, 0, .02), rot('z', 0)):
        def half(x):  # how wide the body is at x
            t = np.clip((x + .72) / 1.12, 0, 1)
            return .40 * np.sin(np.pi * np.clip(t, 0, 1) ** .62) ** .72 * (1 - .35 * t)

        def body(q):
            w = np.maximum(half(q[:, 0]), .02)
            a = np.arctan2(.36 - q[:, 2], q[:, 1])
            rib = .006 * np.abs(np.sin(a * 5.5))
            d = np.hypot(q[:, 1], (q[:, 2] - .36) * 1.22) - w
            return np.maximum(np.maximum(d * .75 - .0 + rib, q[:, 2] - .36), np.abs(q[:, 0] + .16) - .56) - .004

        def col(v):
            a = np.arctan2(.36 - v[:, 2], v[:, 1])
            line = np.abs(((a / math.pi * 5.5) % 1) - .0)
            line = np.minimum(line, 1 - line) < .06
            odd = (np.floor(a / math.pi * 5.5) % 2)
            c = mixc(odd * 1.0, (.20, .070, .018, 1), (.30, .125, .034, 1))
            c = mixc(line * 1.0, c, (.50, .33, .14, 1))
            top_ = v[:, 2] > .352
            c = mixc(top_ * 1.0, c, (.52, .315, .115, 1))
            r = np.hypot(v[:, 0] + .10, v[:, 1])
            t = np.arctan2(v[:, 1], v[:, 0] + .10)
            rose = (r < .105) & ((np.abs(np.sin(t * 4) * .5 + np.cos(r * 90) * .6) > .36) | (r < .02))
            c = mixc((top_ & rose) * 1.0, c, (.035, .014, .006, 1))
            c = mixc((top_ & (np.abs(r - .118) < .008)) * 1.0, c, (.08, .03, .012, 1))
            edge_ = half(v[:, 0]) - np.abs(v[:, 1])
            return mixc((top_ & (edge_ < .020)) * 1.0, c, (.10, .035, .012, 1))
        sculpt(body, (-.80, -.46, -.05), (.46, .46, .40), 'varnish', col, 190, .0085)
        P((.24, 0, .345), (.98, 0, .345), .135, .055, up=(0, 0, 1), kind='dark', taper=.72, segs=1)
        for i in range(8):
            x = .36 + .60 * (1 - .87 ** i) / .7
            P((x, -.060, .376), (x, .060, .376), .009, .008, up=(0, 0, 1), kind='brass', make_low=False)
        P((.97, 0, .350), (1.10, 0, .10), .105, .050, up=(1, 0, .5), kind='dark', taper=.8, segs=1)
        for i in range(6):
            t = (i + .6) / 6
            c = V(.97 + .13 * t, 0, .350 - .25 * t)
            s = 1 if i % 2 else -1
            T_ = [(.010, 0), (.011, .05), (.024, .065), (.026, .09), (.012, .108), (0, .11)]
            with at(c + V(0, s * .045, 0), rot('x', -90 * s)):
                lathe(T_, 'bone', (.10, .035, .012, 1), dense=.004, lo_segs=3, shake=0, chips=0, worn=0, lo_rows=[0, 3, 5])
        P((-.46, -.12, .372), (-.46, .12, .372), .040, .024, up=(0, 0, 1), kind='dark', segs=1)
        for i in range(6):
            y = -.075 + .03 * i
            sweep(V((-.46, y, .388), (.40, y * .72, .390), (.97, y * .5, .388)), .0042, 'bone', sides=3, dense=5, par=(.62, .52, .36, 1), make_low=False)


def flowers():
    """Field flowers in a blue-glazed pot: poppies, daisies, corn flowers, ears of grass."""
    prof = [(.17, 0), (.185, .012), (.255, .13), (.275, .24), (.225, .37), (.155, .43), (.160, .47), (.205, .52), (.190, .525), (.140, .46), (0, .44)]
    turned_(prof, 'glaze', (.055, .125, .170, 1), 11, wave=lambda a, z, *s: .003 * np.sin(z * 80) if np.size(a) > 1 else np.zeros(np.size(a)), lo_rows=[0, 1, 3, 4, 5, 6, 7, 10])
    g = np.random.default_rng(12)
    heads = [(0, .02, .10), (.30, .8, .0), (.30, 2.1, .06), (.31, 3.3, -.02), (.29, 4.5, .04), (.32, 5.6, -.04), (.16, 1.4, .16), (.17, 3.9, .13), (.44, 0.1, -.17), (.45, 2.8, -.15), (.43, 5.0, -.16)]
    for i, (r, a, up) in enumerate(heads):
        e = V(math.cos(a), math.sin(a), 0)
        tip = e * r + V(0, 0, 1.06 + up)
        t = np.linspace(0, 1, 12)[:, None]
        stem = V(0, 0, .42) + e * .06 * (1 - t) * 0 + (tip - V(0, 0, .42)) * t + e * .06 * np.sin(t * math.pi) * -1
        sweep(stem, .011, 'stem', sides=3, dense=6, low_every=5, par=(0, 0, 0, 1))
        n = unit(stem[-1] - stem[-2])
        b = unit(np.cross(n, V(.3, 1, .2)))
        m = np.stack([b, np.cross(n, b), n], 1)
        kind = i % 3
        big = (.150, .125, .105)[kind]
        with at(tip, m):
            pet = (5, 13, 9)[kind]
            for j in range(pet):
                c = j * TAU / pet + rnd(.08)
                d, x = V(math.cos(c), math.sin(c), 0), V(-math.sin(c), math.cos(c), 0)
                wide = big * (.62, .20, .24)[kind]
                lift = (.075, .020, .055)[kind]
                n1, n2 = 18, 14
                T1, W = np.repeat(np.linspace(0, 1, n1), n2), np.tile(np.linspace(-1, 1, n2), n1)
                w = wide * np.sin(np.pi * np.clip(T1 * .80 + .14, 0, 1)) ** .7
                if kind == 2:
                    T1 = T1 * (1 + .16 * np.cos(W * 7))
                v = d * (T1 * big)[:, None] + x * (W * w)[:, None] + V(0, 0, 1) * (lift * T1 ** 2 + .020 * W ** 2 + .007 * np.sin(W * 6 + j))[:, None]
                col = {0: mixc(T1.clip(0, 1), (.045, .008, .010, 1), (.52, .030, .014, 1)), 1: mixc(T1.clip(0, 1), (.62, .52, .30, 1), (.76, .73, .64, 1)), 2: mixc(T1.clip(0, 1), (.10, .05, .22, 1), (.10, .16, .46, 1))}[kind]
                f = grid(n1, n2)
                put('petal', v, f, v, col), put('petal', v - V(0, 0, .004), [q[::-1] for q in f], v, col * V(.8, .8, .8, 1))
            a2, r2 = np.tile(np.arange(24) * TAU / 24, 8), np.repeat(np.linspace(0, big, 8), 24)
            lift = (.075, .020, .055)[kind]
            v = np.stack([r2 * np.cos(a2), r2 * np.sin(a2), lift * (r2 / big) ** 2 - .008], 1)
            f = grid(8, 24, wrap_v=True)
            back_ = ((.30, .016, .009, 1), (.56, .50, .36, 1), (.07, .10, .32, 1))[kind]
            put('petal', v, f, v, back_), put('petal', v - V(0, 0, .003), [q[::-1] for q in f], v, back_)
            sculpt(lambda q: ell(q, (0, 0, .015), (.036, .036, .026)) + .004 * noise(q * 60), (-.05, -.05, -.02), (.05, .05, .05), 'petal', ((.03, .025, .015, 1), (.50, .27, .025, 1), (.06, .03, .12, 1))[kind], 4, .007)
            shapes.LO.pop()
            s = 8
            a_ = np.arange(s) * TAU / s
            rim = np.stack([big * .96 * np.cos(a_), big * .96 * np.sin(a_), np.full(s, (.075, .020, .055)[kind])], 1)
            low(np.concatenate([rim, [(0, 0, .010)]]), [[j, (j + 1) % s, s] for j in range(s)] + [[(j + 1) % s, j, s] for j in range(s)], True)
    for i in range(7):
        a = i * .9 + .3
        e, x = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        cloth(lambda t, w: V(0, 0, .48) + e * (.05 + .30 * t)[:, None] + V(0, 0, 1) * (.36 * np.sin(t * 2.3))[:, None] + x * (w * .045 * np.sin(np.pi * np.clip(t + .05, 0, 1)))[:, None], 'leaf', 30, 8, 3, 2, -1, 1, (rnd(.4), 0, 0, 1), thick=.005)


def cat():
    """A tabby asleep, curled round: spine, haunch, ribs, a head on its paws, ears, the tail round its nose."""
    spine = [(math.cos(a) * r, math.sin(a) * r * .86, h, s) for a, r, h, s in ((2.9, .30, .20, .150), (2.2, .34, .235, .185), (1.4, .34, .25, .205), (.6, .33, .25, .215), (-.2, .33, .235, .215), (-.95, .33, .205, .190))]
    head_ = V(-.10, -.365, .205)
    M = rot('z', -160) @ rot('x', -14)
    tail = [(math.cos(a) * r, math.sin(a) * r, h) for a, r, h in ((-.75, .52, .10), (-1.05, .60, .085), (-1.4, .635, .078), (-1.75, .640, .075), (-2.1, .615, .075), (-2.45, .56, .078), (-2.75, .50, .082))]

    def f(q):
        d = ell(q, (.02, .05, .15), (.36, .32, .15))
        for i in range(5):
            a, b = spine[i], spine[i + 1]
            d = blend(d, pill(q, a[:3], b[:3], a[3], b[3]), k=.06)
        d = blend(d, ell(q, (.36, -.22, .185), (.20, .175, .165)), k=.05)  # haunch
        d = blend(d, ell(q, (-.30, .06, .20), (.155, .20, .15)), k=.05)  # shoulder
        d = blend(d, pill(q, (-.30, -.10, .10), (-.16, -.50, .058), .062, .050), pill(q, (-.18, -.10, .09), (-.02, -.52, .056), .058, .050), k=.03)  # paws under the chin
        d = blend(d, pill(q, (.30, -.34, .075), (.10, -.47, .060), .060, .050), k=.03)
        p = (q - head_) @ M
        hd = blend(ell(p, (0, 0, 0), (.155, .150, .130)), ell(p, (0, .105, -.030), (.072, .070, .055)), ell(p, (.055, .070, -.040), (.060, .055, .050)), ell(p, (-.055, .070, -.040), (.060, .055, .050)), k=.035)
        for s in (-1, 1):
            c = V(.090 * s, -.035, .125)
            e = p - c
            ear = np.maximum(np.maximum(np.abs(e[:, 0]) * .86 + e[:, 2] * .52 - .052, np.abs(e[:, 1] + .02 - .10 * (e[:, 2])) - .017), -e[:, 2] - .06)
            hd = blend(hd, ear, k=.014)
            eye = np.abs(p[:, 2] - .022 + .35 * (np.abs(p[:, 0]) - .062) ** 2 * 20) + 9 * np.maximum(np.abs(np.abs(p[:, 0]) - .062) - .034, 0)
            hd = hd + .008 * np.exp(-(eye / .007) ** 2) * (p[:, 1] > .06) * .5
        hd = blend(hd, ell(p, (0, .170, -.012), (.016, .012, .010)), k=.008)
        d = blend(d, hd, k=.03)
        for i in range(6):
            d = blend(d, pill(q, tail[i], tail[i + 1], .070 - .003 * i, .067 - .003 * i), k=.018)
        d = np.maximum(d, .004 - q[:, 2])
        return d + .0045 * noise(q * V(20, 20, 34)) + .003 * noise(q * 50)

    def col(v):
        a = np.arctan2(v[:, 1] / .86, v[:, 0])
        r = np.hypot(v[:, 0], v[:, 1])
        base = mixc(soft(noise(v * 9), -.3, .4), (.42, .185, .050, 1), (.52, .255, .080, 1))
        stripe = np.sin(a * 17 + 2.2 * noise(v * 5) + 5 * (r - .4)) + .5 * noise(v * 12)
        base = mixc(soft(stripe, .35, .8) * soft(v[:, 2], .12, .24), base, (.20, .062, .014, 1))
        p = (v - head_) @ M
        on = soft(-np.linalg.norm(p / V(1, 1, .9), axis=1), -.185, -.17)
        face = mixc(soft(np.sin(p[:, 0] * 95) * (p[:, 2] > .045), .3, .7), (.50, .240, .075, 1), (.21, .065, .015, 1))
        face = mixc(soft(.0 - p[:, 2], .005, .035) * soft(p[:, 1], .06, .11), face, (.74, .62, .46, 1))
        face = mixc((np.linalg.norm(p - V(0, .176, -.010), axis=1) < .020) * 1.0, face, (.42, .12, .10, 1))
        eye = np.abs(p[:, 2] - .022 + .35 * (np.abs(p[:, 0]) - .062) ** 2 * 20)
        face = mixc(((eye < .0075) & (np.abs(np.abs(p[:, 0]) - .062) < .036) & (p[:, 1] > .05)) * 1.0, face, (.035, .015, .008, 1))
        out = mixc(on, base, face)
        t = np.min([np.linalg.norm(v - V(*q), axis=1) for q in tail], axis=0) < .078
        out = mixc((t & (np.sin(np.arctan2(v[:, 1], v[:, 0]) * 19) > .2)) * .9, out, (.20, .062, .014, 1))
        return mixc(((v[:, 1] < -.45) & (v[:, 2] < .10) & (np.abs(v[:, 0] + .07) < .13)) * 1.0, out, (.72, .60, .45, 1))
    sculpt(f, (-.75, -.75, -.01), (.75, .72, .52), 'fur', col, 460, .009)


def rag():
    """A linen cloth dropped on the table: folded over, with a blue stripe."""
    def f(t, a):
        x, y = (t - .5) * .92, a * .36
        fold_ = .085 * np.exp(-((x - .16 * np.sin(y * 4) + .05) / .075) ** 2) + .070 * np.exp(-((x + .27 - .20 * y) / .060) ** 2) + .055 * np.exp(-((x - .29 + .25 * y) / .055) ** 2)
        return np.stack([x * (1 - .10 * np.sin(y * 5)), y * (1 + .16 * np.sin(x * 6 + 1)) + .04 * np.sin(x * 9), .014 + fold_ * (.65 + .5 * np.sin(y * 3 + 1)) + .012 * np.sin(y * 13 + x * 6)], 1)
    cloth(f, 'towel', 130, 100, 11, 6, -1, 1, par=(.1, .5, 0, .5), thick=.012)


def cloak():
    """A travelling cloak on its peg: wool in deep folds from a gathered neck, the lining showing where it falls open, the hood hanging in rolls, a clasp."""
    def f(t, a):
        z = 3.30 - 3.02 * t
        w = .20 + .74 * t ** .62
        open_ = np.exp(-(a / .16) ** 2)
        k = np.sin(a * 12.5 + 1.2 * np.sin(t * 2.6) + .8 * np.sin(a * 3 + 1))
        deep = (.020 + .125 * t ** .8) * (1 - .6 * open_)
        bow = np.cos(a * math.pi / 2 * .97)
        y = .46 - (.20 + .22 * t) * bow ** .8 - k * deep * bow ** .4 + open_ * .16 * t
        return np.stack([np.sin(a * math.pi / 2 * .98) * w + .028 * np.cos(a * 12.5) * t, np.minimum(y, .475), z + .05 * k * t - .10 * open_ * 0], 1)
    cloth(f, 'wool', 220, 520, 7, 42, -1, 1, par=(.0, .5, 0, .5), thick=.020, scale=(.5, .5), out=lambda p: np.tile((0, -1., 0), (len(p), 1)))
    for i, (z, wide, deep, r) in enumerate(((3.30, .27, .16, .085), (3.14, .37, .24, .095), (2.96, .42, .26, .080))):  # the hood, fallen into rolls
        x = np.linspace(-1, 1, 40)
        path = np.stack([x * wide, .44 - deep * np.cos(x * math.pi / 2) ** .8, z - (.10 + .09 * i) * np.cos(x * math.pi / 2) + .012 * np.sin(x * 9 + i)], 1)
        sculpt(lambda q: np.min([pill(q, path[m], path[m + 1], r * (.55 + .45 * math.cos(x[m] * 1.4)), r * (.55 + .45 * math.cos(x[m + 1] * 1.4))) for m in range(39)], axis=0) + .012 * np.sin(q[:, 0] * 22 + q[:, 2] * 18) + .008 * noise(q * 9), (-.55, .04, 2.70), (.55, .58, 3.48), 'wool', (.12 * (i % 2), .5, 0, .5), 56, .012)
    sculpt(lambda q: blend(ell(q, (0, .34, 3.40), (.13, .11, .16)), ell(q, (0, .38, 3.24), (.24, .10, .13)), k=.08) + .012 * np.sin(q[:, 0] * 45), (-.30, .18, 3.04), (.30, .52, 3.62), 'wool', (.1, .5, 0, .5), 40, .012)
    for x in (-.075, .075):
        with at((x, .075, 2.74), rot('x', 90)):
            lathe([(.060, 0), (.066, .012), (.050, .026), (.038, .020), (0, .036)], 'brass', BRASS, dense=.004, lo_segs=7, shake=0, chips=0, worn=0)
    P((0, .50, 3.52), (0, .28, 3.60), .060, .060, up=(0, 0, 1), kind='dark')


def keg():
    """A small keg on its cradle: bowed staves, four hoops, a tap with a wooden key, a dark drip under it."""
    n = 14
    L, R0 = .56, .38
    with at((0, 0, .56), rot('x', 90)):
        for i in range(n):
            a = i * TAU / n
            d = V(math.cos(a), math.sin(a), 0)
            P(d * R0 + V(0, 0, -L), d * R0 + V(0, 0, L), TAU * R0 * 1.03 / n, .045, up=d, kind='cask', tone=rnd(.4), age=.12, segs=2, shape=lambda t: 1 + .16 * np.sin(math.pi * t), curve=lambda t, d=d: d * (.075 * np.sin(math.pi * t))[:, None], make_low=False)
        bow = lambda z: R0 + .022 + .075 * math.sin(math.pi * (z + L) / 2 / L)
        lathe([(0, L - .045), (R0 - .025, L - .045), (R0 - .025, L), (R0 + .022, L)] + [(bow(z), z) for z in (.28, 0, -.28)] + [(R0 + .022, -L), (0, -L)], 'cask', DARKWOOD, lo_segs=14, dense=.03, shake=0)
        shapes.HI['cask'].pop()
        for i in range(5):
            x = -R0 + (i + .5) * R0 * 2 / 5
            h = math.sqrt(max(R0 ** 2 - x * x, .01)) - .03
            P((x, -h, L - .058), (x, h, L - .058), R0 * 2 / 5 - .004, .030, up=(0, 0, 1), kind='cask', tone=rnd(.4), make_low=False)
        for z in (-.49, -.27, .27, .49):
            q = bow(z) + .010
            T([(q - .02, z - .034), (q, z - .034), (q, z + .034), (q - .02, z + .034)], 'iron', (0, .4, 0, .8), segs=14)
            shapes.LO.pop()
            nail((0, q + .002, z), (0, 1, 0), .013)
        with at((0, -.20, L - .04)):
            lathe([(.045, 0), (.052, .03), (.036, .05), (.034, .20), (.048, .215), (.044, .25), (0, .255)], 'maple', DARKWOOD, dense=.005, lo_segs=6, shake=.001, chips=0, worn=0, lo_rows=[0, 2, 3, 6])
    sculpt(lambda q: np.minimum(block(q, (0, -.72, .47), (.075, .018, .030), .014), pill(q, (0, -.72, .36), (0, -.72, .47), .018)), (-.12, -.78, .30), (.12, -.66, .54), 'maple', DARKWOOD, 20, .007)
    for y in (-.32, .32):
        with at((0, y, 0)):
            sculpt(lambda q: np.maximum(block(q, (0, 0, .13), (.42, .050, .125), .012), -(np.hypot(q[:, 0], q[:, 2] - .56) - (bow(.32) + .005))), (-.46, -.08, -.01), (.46, .08, .28), 'oak', (0, .1, 0, .6), 34, .011)
    for x in (-.33, .33):
        P((x, -.42, .055), (x, .42, .055), .075, .055, kind='oak')


def sack():
    """A tied sack of meal, slumped on its foot, a patch sewn on, a little spilt."""
    import sewn
    a = len(shapes.LO)
    with at((0, 0, 0), np.eye(3) * 3.6):
        sewn.sack((0, 0, 0), 20, 0, .42, (.185, .150), 'sackcloth', .1, True, 3.0, sides=18)
        del shapes.LO[a:]
        for q in shapes.HI['sackcloth'][-1:]:
            thin((q[0] - XF[-2][1]) / 3.6, q[1], 420)


GOODS_A = ['bowl', 'bowl_stew', 'bread', 'cheese', 'candle_stub', 'candles_brass', 'jug', 'goblet', 'wine', 'basket', 'apples', 'mug_empty', 'mug_full', 'plate', 'plate_pork', 'plate_chicken']
GOODS_B = ['books', 'dice', 'coins', 'cards', 'sack', 'keg', 'lute', 'cloak', 'flowers', 'cat', 'map', 'rag', 'platter_pig', 'bottle_wicker']
_t = lambda **k: ('tinted', k)
PAINT = {**home.PAINT, 'maple': home._w('#4a2c14', '#875a30', '#b98850'), 'food': _t(rough=.42, mottle=.5), 'meat': _t(rough=.40, mottle=.45, grain=(9, 60, 30)), 'crust': _t(rough=.52, mottle=.6, bump=.003), 'cheese': _t(rough=.5, mottle=.25, dark='#3a1d06'),
         'wax': _t(rough=.38, mottle=.12, dark='#6b4a22', bump=.0006), 'glaze': _t(rough=.22, mottle=.22, bump=.0004), 'glass': _t(rough=.10, mottle=.10, bump=.0002, dark='#050805', rub=.35), 'rod': _t(rough=.36, mottle=.45, rub=.08, bump=.0005), 'wine': _t(rough=.08, mottle=.1, bump=.0), 'pewter': ('enamel', {'metal': True, 'worn': 0}),
         'paper': _t(rough=.85, mottle=.35, dark='#3a2612'), 'card': _t(rough=.70, mottle=.25, bump=.0004, dark='#3a2612'), 'cork': _t(rough=.9, mottle=.6), 'soot': _t(rough=.95), 'bone': _t(rough=.40, mottle=.22, dark='#4a3216', bump=.0005), 'hide': _t(rough=.45, mottle=.5, bump=.0014),
         'varnish': _t(rough=.25, mottle=.45, grain=(4, 70, 70), bump=.0008), 'fur': _t(rough=.85, mottle=.55, grain=(75, 75, 30), bump=.004, rub=.30), 'petal': _t(rough=.6, mottle=.2, bump=.0004, soil=.12), 'leaf': ('greens', {'tones': ('#26340f', '#4c6a22', '#7f9a3e')}),
         'stem': ('greens', {'tones': ('#2a3a14', '#4b6526', '#728c3c')}), 'towel': ('cloth', {'tones': ('#a79f8d', '#d6cfbf', '#f0ebdf'), 'stained': .15, 'soil': .3, 'stripe': '#33506b', 'wide': .5, 'weave': 260.0}),
         'wool': ('cloth', {'tones': ('#1c2a1c', '#33462f', '#526847'), 'stained': .1, 'soil': .55, 'weave': 200.0}), 'sackcloth': ('cloth', {'tones': ('#6d5636', '#a48858', '#cdb583'), 'stained': .2, 'soil': .5, 'weave': 190.0})}
map = map_
home.OTHER.update({n: globals()[n] for n in GOODS_A + GOODS_B})
_all = {**home._all, 'paint': PAINT, 'reach': .075, 'cage': .034, 'shade': .30, 'step': .012, 'floor': False}
THINGS = {'goods_a': {'make': lambda: lay(GOODS_A), 'poses': poses(GOODS_A), 'seed': 71, **_all}, 'goods_b': {'make': lambda: lay(GOODS_B), 'poses': poses(GOODS_B), 'seed': 72, **_all}}
