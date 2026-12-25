#!/usr/bin/env python3
"""Paints the texture library: 64 seamless surfaces in two pictures of 4096 x 4096 (GUIDE.md 5.2 has the list).

  A:/Tools/blender/5.3/python/bin/python.exe tools/world3d/library.py [--only=9,0,2] [--jobs=4]

Needs only numpy. Everything lives on a torus (noise from a Fourier series, stones and boards that wrap), so there are no seams.
Each layer is a height field first; normal, cavity, roughness and colour come from it. Writes
  assets/world3d/library/library_albedo.png   RGB colour (sRGB)
  assets/world3d/library/library_nrm.png      R normal x, G normal y (up), B roughness, A openness (1 = open, dark in the joints)
  assets/world3d/library/library.json         name -> layer and span (units after which the tile repeats)
  build/world3d/library.png                   the contact sheet, every tile 2 x 2
Wood grain runs along x of the tile. Roof tiles, bark and logs: down in the picture is down the slope, along the trunk, down the wall.
--only paints these layers again and keeps the rest.
"""
import json, os, struct, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np

N = 512
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(ROOT, 'assets', 'world3d', 'library')
SHEET = os.path.join(ROOT, 'build', 'world3d', 'library.png')
OPT = dict((a[2:].split('=', 1) + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
V, U = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing='ij')
FY, FX = np.meshgrid(np.fft.fftfreq(N, 1 / N), np.fft.fftfreq(N, 1 / N), indexing='ij')
clip01 = lambda a: np.clip(a, 0, 1)


def smooth(a, b, x):
    t = clip01((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def fit(a):
    """0..1 with the extremes cut, so one odd pixel does not flatten the rest."""
    lo, hi = np.percentile(a, (.5, 99.5))
    return clip01((a - lo) / (hi - lo + 1e-9))


def noise(seed, freq=4, rough=1.6, sx=1.0, sy=1.0, top=200):
    """Periodic cloud noise, 0..1. freq: the largest blobs per tile; sx, sy > 1 stretch it along x or y."""
    w = np.fft.fft2(np.random.default_rng(seed).standard_normal((N, N)))
    f = np.sqrt((FX * sx) ** 2 + (FY * sy) ** 2)
    amp = np.where(f > 0, (np.maximum(f, freq) / freq) ** -rough, 0) * np.exp(-(freq * .5 / np.maximum(f, 1e-6)) ** 4) * np.exp(-(f / top) ** 2)
    return fit(np.fft.ifft2(w * amp).real)


def blur(a, px):
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * px / N) ** 2 * (FX ** 2 + FY ** 2))).real


def warped(seed, amount, freq=5):
    """The tile's coordinates, bent: no edge drawn with them is straight."""
    return (U + (noise(seed, freq, 3.2) - .5) * amount) % 1, (V + (noise(seed + 1, freq, 3.2) - .5) * amount) % 1


def spots(seed, n, jitter=.8, u=None, v=None, sx=1.0, sy=1.0):
    """Scattered points on a jittered grid (n across): distance to the nearest and second nearest, the nearest one's number."""
    u, v = (U, V) if u is None else (u, v)
    r = np.random.default_rng(seed)
    nx, ny = max(1, round(n / sx)), max(1, round(n / sy))
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    ox = ((gx + .5 + (gy % 2) * .5 * (ny % 2 == 0) + (r.random(gx.shape) - .5) * jitter) / nx)
    oy = ((gy + .5 + (r.random(gx.shape) - .5) * jitter) / ny)
    cx, cy = np.floor(u * nx).astype(int), np.floor(v * ny).astype(int)
    f1, f2, who = np.full(u.shape, 9.), np.full(u.shape, 9.), np.zeros(u.shape, int)
    for j in range(-2, 3):
        for i in range(-2, 3):
            a, b = (cx + i) % nx, (cy + j) % ny
            dx = (ox[b, a] - u + .5) % 1 - .5
            dy = (oy[b, a] - v + .5) % 1 - .5
            d = np.hypot(dx * nx, dy * ny)
            k = b * nx + a
            new = d < f1
            same = k == who
            f2 = np.where(new, f1, np.where((d < f2) & ~(same & (d == f1)), d, f2))
            who = np.where(new, k, who)
            f1 = np.where(new, d, f1)
    return f1, f2, who


def courses(seed, rows, per, hvar=.25, wvar=.35, u=None, v=None, half=False):
    """Rows of stones or boards. Returns number, distance to the edge in tile widths, place inside (0..1, 0..1), row."""
    u, v = (U, V) if u is None else (u, v)
    r = np.random.default_rng(seed)
    hs = 1 + (r.random(rows) - .5) * 2 * hvar
    ye = np.concatenate([[0], np.cumsum(hs / hs.sum())])
    row = np.clip(np.searchsorted(ye, v, side='right') - 1, 0, rows - 1)
    num, ds, dt, s = np.zeros(u.shape, int), np.zeros(u.shape), np.minimum(v - ye[row], ye[row + 1] - v), np.zeros(u.shape)
    for k in range(rows):
        ws = 1 + (r.random(per) - .5) * 2 * wvar
        xe = np.concatenate([[0], np.cumsum(ws / ws.sum())])
        off = (k % 2) * .5 / per if half else r.random()
        m = row == k
        x = (u[m] - off) % 1
        c = np.clip(np.searchsorted(xe, x, side='right') - 1, 0, per - 1)
        num[m], ds[m], s[m] = k * per + c, np.minimum(x - xe[c], xe[c + 1] - x), (x - xe[c]) / (xe[c + 1] - xe[c])
    return num, ds, dt, s, (v - ye[row]) / (ye[row + 1] - ye[row]), row


def rounded(ds, dt, r):
    return r - np.hypot(np.maximum(r - ds, 0), np.maximum(r - dt, 0))


def each(seed, num):
    """A number 0..1 for every stone."""
    return np.random.default_rng(seed).random(int(num.max()) + 1)[num]


def strokes(seed, n, length, width, angle, spread, bend=.0, leaf=False):
    """Blades, straws or leaves thrown on a torus, later ones on top. Returns height, own tone, place along (0 foot, 1 tip)."""
    r = np.random.default_rng(seed)
    h, tone, along = np.zeros((N, N)), np.full((N, N), -1.), np.zeros((N, N))
    for k in range(n):
        L, w = length * N * r.uniform(.6, 1.25), width * N * r.uniform(.7, 1.3)
        a = angle + r.normal() * spread if spread < 3 else r.uniform(0, 2 * np.pi)
        c, s, x0, y0 = np.cos(a), np.sin(a), r.uniform(0, N), r.uniform(0, N)
        R = int(L / 2 + w + 2)
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
        t = (xx * c + yy * s) / L + .5
        q = (-xx * s + yy * c) - bend * L * (t - .5) ** 2 * (1 if k % 2 else -1)
        wide = w * (np.sin(np.pi * clip01(t)) ** .7 if leaf else clip01(1.15 - t) ** .5)
        inside = (t > 0) & (t < 1) & (np.abs(q) < wide)
        if not inside.any():
            continue
        iy, ix = (yy[inside] + int(y0)) % N, (xx[inside] + int(x0)) % N
        prof = 1 - (np.abs(q[inside]) / wide[inside]) ** 2
        if leaf:
            prof = .35 + .65 * np.minimum(np.abs(q[inside]) / (wide[inside] * .25 + .5), 1) * prof ** .3  # a rib down the middle
        h[iy, ix] = .25 + .75 * k / n * .6 + .3 * prof
        tone[iy, ix] = r.random()
        along[iy, ix] = t[inside]
    return h, tone, along


SATURATION = .80  # lamps and hearths colour everything again: loud tiles turn neon under them


# ---- colour --------------------------------------------------------------------------------------------------------------
def paint(base, x, spread=.32):
    """Five soft tones of one hue. base: sRGB, x: 0..1 dark to light."""
    x = clip01(x) * 5
    q = (np.floor(x) + smooth(.3, .7, x - np.floor(x))) / 5
    lum = 1 + spread * (1.2 * q + .8 * x / 5 - 1)
    return np.array(base)[None, None, :] * lum[:, :, None]


def finish(h, col, rough, deep=6.0, mean=.45, dark=.55, worn=.35, cav=1.0, hold=False):
    """Height and colour into the two tiles. deep: strength of the bumps; dark: how black joints get; worn: light upper edges."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    n = np.dstack([-gx * deep, gy * deep, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    low = clip01((blur(h, 7) - h) * 2.6) * .7 + clip01((blur(h, 22) - h) * 1.6) * .5
    openness = clip01(1 - low * cav)
    top = clip01(blur(gy, 1.2) * 14) * worn  # the edge that looks up catches the light
    c = col * (1 - dark * (1 - openness))[:, :, None]
    c = c + (1 - c) * (top * .45)[:, :, None] * (.45 + .55 * c / c.max(axis=2, keepdims=True).clip(.01))
    c = c.mean(axis=2, keepdims=True) * (1 - SATURATION) + c * SATURATION
    if not hold:
        c = c * (mean / c.mean())
        c = c * (mean / np.clip(c, 0, .97).mean())
    rg = clip01(rough + (1 - openness) * .15)
    return clip01(c), np.dstack([n[:, :, 0] * .5 + .5, n[:, :, 1] * .5 + .5, rg, .25 + .75 * openness])


# ---- families ------------------------------------------------------------------------------------------------------------
def grain(seed, lines=16, knots=2):
    """Wood along x: long fibres, the arches of the year rings, a knot or two. 0..1."""
    r = np.random.default_rng(seed)
    v = V + (noise(seed, 2, 3.0, 3.0, 1) - .5) * .10  # the rings drift slowly along the board
    for _ in range(knots):  # and part round a knot
        dx, dy = (U - r.random() + .5) % 1 - .5, (V - r.random() + .5) % 1 - .5
        v = v - .035 * np.exp(-(dx / .07) ** 2 - (dy / .05) ** 2) * dy / .03
    wide = lines * v + .7 * noise(seed + 2, 2, 2.8, 5, 1.0)
    ring = wide % 1
    rings = smooth(0, .75, ring) * smooth(1.0, .86, ring)  # slow to light, then a sharp dark line
    fibre = noise(seed + 1, 36, .7, 22, 1)
    knot = np.zeros((N, N))
    r = np.random.default_rng(seed)
    for _ in range(knots):
        dx, dy = (U - r.random() + .5) % 1 - .5, (V - r.random() + .5) % 1 - .5
        knot = np.maximum(knot, smooth(.022, .010, np.hypot(dx * .7, dy)))
    return clip01(.55 * rings + .45 * fibre) * (1 - .75 * knot), fibre


def plaster(seed, base, straw=False, mean=.55, chips=True):
    """Lime plaster: broad arcs of the trowel, long hairline cracks, a few places where the top coat has come off."""
    big, fine = noise(seed, 2, 2.6), noise(seed + 1, 30, .9)
    _, tone, along = strokes(seed + 2, 420, .26, .034, 0, 9, .35)
    sweep = blur(tone.clip(0), 1.6)
    ridge = clip01(np.abs(np.roll(sweep, 1, 0) - np.roll(sweep, -1, 0)) + np.abs(np.roll(sweep, 1, 1) - np.roll(sweep, -1, 1)))
    f1, f2, who = spots(seed + 4, 3, 1.0, *warped(seed + 5, .10, 5))
    crack = smooth(.020, .002, f2 - f1) * smooth(.58, .72, noise(seed + 7, 3, 2.2))
    off = smooth(.90, .92, noise(seed + 9, 3, 2.0)) if chips else np.zeros((N, N))
    h = .3 * big + .12 * sweep + .05 * fine - .30 * crack - .30 * off + off * .10 * noise(seed + 10, 16, 1)
    x = .50 * big + .17 * sweep + .12 * fine + .12
    if straw:
        s, t, _ = strokes(seed + 8, 420, .05, .003, 0, 9)
        h, x = h + (t >= 0) * .12, x + (t >= 0) * .3
    c = paint(base, x, .17) * (1 - .05 * clip01(ridge * 2) - .20 * off - .22 * crack)[:, :, None]
    return finish(h, c, .9, 5, mean, .45, .35)


def stones(seed, base, rows, per, joint, edge, bend, tone=.5, bumpy=.25, mean=.45, hvar=.25, wvar=.35, deep=7, half=False, mortar=.62, rough=.85):
    u, v = warped(seed, bend, 6)
    num, ds, dt, s, t, _ = courses(seed, rows, per, hvar, wvar, u, v, half)
    d = rounded(ds, dt, edge * 1.6)
    body = smooth(joint, joint + edge, d)
    own, lean = each(seed + 1, num), each(seed + 2, num) - .5
    face = noise(seed + 3, 10, 1.3)
    chip = smooth(.62, .8, noise(seed + 4, 14, 1.1)) * smooth(joint + edge * 1.8, joint + edge * .3, d)
    h = body * (.62 + .22 * own + .16 * lean * (s + t - 1) + bumpy * (face - .5) - .18 * chip) + (1 - body) * (.12 + .06 * face)
    x = tone * own + (1 - tone) * (.6 * face + .4 * noise(seed + 5, 4, 1.8)) - .1 * chip
    c = paint(base, x, .36) * (mortar + (1 - mortar) * body)[:, :, None]
    return finish(h, c, rough, deep, mean)


def stoneface(seed, base, mean, pits=.5, bed=.0, chisel=.0, stain=.25, spread=.24, rough=.88, deep=4.5):
    """The face of one single stone or brick, without any joint: the stones are modelled. Grain, pits, soft worn patches.
    bed: level layers as in sandstone; chisel: short strokes of the tool; stain: broad darker clouds."""
    big, mid, fine = noise(seed, 3, 2.4), noise(seed + 1, 9, 1.5), noise(seed + 2, 60, .5)
    f1, _, who = spots(seed + 3, 34, 1.0)
    pit = smooth(.40, .10, f1 / (.25 + 1.3 * each(seed + 4, who) ** 3)) * (each(seed + 5, who) > 1 - pits) * smooth(.30, .62, noise(seed + 6, 5, 1.6))
    worn = smooth(.50, .80, noise(seed + 7, 4, 2.0))  # where hands and weather have rubbed it smooth and pale
    h = .5 + .16 * (big - .5) + .20 * (mid - .5) + .10 * (fine - .5) * (1 - .6 * worn) - .16 * pit
    x = .5 + .40 * (big - .5) + .42 * (mid - .5) + .22 * (fine - .5) + .16 * (worn - .4)
    if bed:
        layer = noise(seed + 8, 7, 1.5, 7, 1)
        h, x = h + bed * .14 * (layer - .5), x * (1 - bed * .5) + bed * .5 * layer
    if chisel:
        _, tone, along = strokes(seed + 9, 1500, .055, .007, .9, .28)
        cut = blur(np.where(tone < 0, .5, along), 1.2)
        h, x = h + chisel * .16 * (cut - .5), x + chisel * .10 * (cut - .5)
    c = np.array(base)[None, None, :] * (1 + spread * 2 * (x - .5))[:, :, None] * (1 - stain * smooth(.75, .0, noise(seed + 10, 3, 2.0)) - .11 * pit)[:, :, None]
    return finish(h, c, rough - .10 * worn, deep, mean, .35, .10)


def boards(seed, base, rows, per, joint=.004, sag=.0, mean=.45, worn=.3, nails=True, gap=.62, rough=.6, spread=.34):
    num, ds, dt, s, t, row = courses(seed, rows, per, .12, .25, *(warped(seed, .008, 4) if sag else (U, V)))
    g, fibre = grain(seed + 1, 6 * rows, 0)
    shift = (each(seed + 2, num) * N).astype(int)
    yy, xx = np.mgrid[0:N, 0:N]
    g, fibre = g[(yy + shift * 3) % N, (xx + shift) % N], fibre[(yy + shift * 3) % N, (xx + shift) % N]
    d = np.minimum(ds, dt)
    body = smooth(joint * .5, joint * 2.2, d)
    own = each(seed + 3, num)
    cup = -.5 * (t - .5) ** 2
    h = body * (.68 + .14 * own + .16 * (g - .5) + cup * .3 + .10 * (fibre - .5)) + (1 - body) * .05
    x = .5 * own + .3 * g + .2 * fibre
    c = paint(base, x, spread)
    if nails:
        end = np.abs(ds - .018) + 0
        hole = smooth(.0055, .0035, np.hypot(end, np.minimum(np.abs(t - .22), np.abs(t - .78)) / rows))
        h, c = h - hole * .2, c * (1 - .5 * hole)[:, :, None]
    return finish(h, c * (gap + (1 - gap) * body)[:, :, None], rough, 6, mean, .6, worn)


def timber(seed, base, lines, knots, mean, rough, crack=.0, worn=.2, deep=5):
    g, fibre = grain(seed, lines, knots)
    h = .55 * g + .3 * fibre + .25 * noise(seed + 9, 3, 2, 2, 1)
    x = .5 * g + .25 * fibre + .25 * noise(seed + 8, 3, 1.8, 2, 1)
    if crack:
        k = smooth(.80, .9, noise(seed + 10, 9, 1.2, 9, 1))
        h, x = h - crack * k, x - .5 * k
    return finish(h, paint(base, x, .27), rough, deep, mean, .4, worn)


def roof(seed, base, rows, per, mean=.40, wood=False, rough=.6, wvar=.22):
    """Slates or shingles: each row lies on the one below it, thick at its lower edge."""
    u = (U + (noise(seed, 8) - .5) * .008) % 1
    num, ds, _, s, t, row = courses(seed, rows, per, .0, wvar, u, V, True)
    r = np.random.default_rng(seed + 5)
    low = 1 - (each(seed + 1, num) * .16 + (noise(seed + 2, 14, 1.0) - .5) * .10)  # where this one ends: uneven
    under = t > low
    up = np.roll(num, -int(N / rows), 0)  # below the ragged end shows the next row
    own = np.where(under, each(seed + 3, up), each(seed + 3, num))
    lean = (each(seed + 4, num) - .5) * .25 * (s - .5)
    face = noise(seed + 6, 12, 1.2, 1, 1) if not wood else np.roll(grain(seed + 6, 40, 0)[0].T, 7, 1)
    side = smooth(.0, .007, ds)
    h = np.where(under, .06 + .1 * t, (.30 + .55 * t / low.clip(.5) + lean) * (.35 + .65 * side)) + .12 * (face - .5)
    x = .55 * own + .45 * face
    c = paint(base, x, .40) * (1 - .45 * smooth(.30, .0, t) * ~under - .4 * under)[:, :, None]
    c = c * (.62 + .38 * side)[:, :, None]
    return finish(h, c, rough, 7, mean, .5, .15)


def pebbles(seed, base, n, joint, dome, flat=0., mean=.45, rough=.8, jitter=.7, tone=.55, bend=.03, sx=1., sy=1., bed=.5, bumpy=.18):
    f1, f2, who = spots(seed, n, jitter, *warped(seed + 1, bend, 7), sx, sy)
    d = (f2 - f1)
    body = smooth(joint, joint + dome, d)
    own, face = each(seed + 2, who), noise(seed + 3, 16, 1.2)
    bulge = np.sqrt(clip01(1 - (f1 / .85) ** 2)) * (1 - flat) + flat
    h = body * (.35 + .45 * bulge + .15 * own + bumpy * (face - .5)) + (1 - body) * (.10 + .10 * face)
    x = tone * own + (1 - tone) * (.55 * face + .45 * noise(seed + 4, 4))
    return finish(h, paint(base, x, .38) * (bed + (1 - bed) * body)[:, :, None], rough, 7, mean, .6)


def earth(seed, base, mean=.42, wet=0., bits=0, bumps=.5, rough=.95, cracks=0.):
    big, mid, fine = noise(seed, 3, 1.9), noise(seed + 1, 11, 1.2), noise(seed + 2, 40, .7)
    h = .5 * big + .3 * mid + .2 * fine
    x = .45 * big + .3 * mid + .25 * fine
    c = paint(base, x, .34)
    rg = np.full((N, N), rough)
    if cracks:
        f1, f2, who = spots(seed + 5, 6, .8, *warped(seed + 6, .06, 6))
        k = smooth(.07, .01, f2 - f1)
        h, c = h * .5 + .3 - cracks * k, c * (1 - .55 * k)[:, :, None]
    if wet:
        pool = smooth(.42, .30, big)
        h, rg = h * (1 - pool) + pool * .3, rg - wet * (.35 + .4 * pool)
        c = c * (1 - .3 * pool)[:, :, None]
    if bits:
        f1, f2, who = spots(seed + 7, bits, 1.0)
        there = (each(seed + 8, who) > .62) * smooth(.40, .22, f1 / (.6 + .5 * each(seed + 9, who)))
        h = h + there * .35
        c = c * (1 - there)[:, :, None] + paint(base, .55 + .45 * each(seed + 10, who), .5) * there[:, :, None]
    return finish(h * (bumps + .5), c, rg, 6, mean, .5, .2)


def blades(seed, base, n, length, width, angle, spread, mean=.42, under=.5, bend=.25, leaf=False, tip=.25, rough=.85, vary=.45):
    h, tone, along = strokes(seed, n, length, width, angle, spread, bend, leaf)
    bare = tone < 0
    x = np.where(bare, .1, .2 + vary * tone + tip * along + .15 * noise(seed + 1, 3))
    return finish(h, paint(base, x, .5) * np.where(bare, under, 1)[:, :, None], rough, 5, mean, .6, .1)


def rockface(seed, base, layers=0., mean=.42, big=3, rough=.88):
    a = 1 - np.abs(noise(seed, big, 1.5) * 2 - 1)
    b = 1 - np.abs(noise(seed + 1, big * 2.7, 1.4) * 2 - 1)
    f1, f2, who = spots(seed + 2, big + 2, 1.0, *warped(seed + 3, .05, 5), 1.0, 1.4)
    a2, _, w2 = spots(seed + 14, 2 * big + 3, 1.0, *warped(seed + 15, .04, 6), 1.0, 1.3)  # smaller breaks inside the big ones
    facet = .65 * each(seed + 4, who) + .35 * each(seed + 16, w2)
    facet = facet + (U * 0 + .25) * (f1 - .5)
    split = smooth(.09, .0, f2 - f1)
    h = .30 * a + .15 * b + .35 * facet + .12 * noise(seed + 5, 20, 1) - .35 * split
    if layers:
        bent = V + (noise(seed + 6, 2, 2) - .5) * .12
        band = (bent * layers) % 1
        h = h * .65 + .35 * smooth(0, .75, band) * (.6 + .4 * noise(seed + 7, 5, 1.5, 4, 1))
    x = .45 * h + .3 * facet + .25 * noise(seed + 8, 6)
    return finish(h, paint(base, x, .42), rough, 8, mean, .6, .5)


def weave(seed, base, threads, mean=.45, rough=.92, fuzz=.2, motif=None):
    a, b = U * threads, V * threads
    over = ((np.floor(a) + np.floor(b)) % 2).astype(bool)
    pa, pb = np.sin(np.pi * (a % 1)), np.sin(np.pi * (b % 1))
    h = np.where(over, pa ** .6 * (.55 + .45 * pb), pb ** .6 * (.55 + .45 * pa)) * .6 + fuzz * noise(seed, 40, .7) + .2 * noise(seed + 1, 3, 2)
    x = .35 * h + .35 * noise(seed + 2, 5) + .3 * np.where(over, .35, .75)
    if motif is not None:
        x = x * .5 + motif * .55
    return finish(h, paint(base, x, .34), rough, 3.5, mean, .5, .05)


def metal(seed, base, mean, rough, dents=9, scratch=.25, deep=2.5):
    """Beaten sheet: round hammer marks that touch, each lit on its far side; a few scratches."""
    f1, f2, who = spots(seed, dents, .6)
    bowl = clip01(f1 / .62) ** 2
    r = np.random.default_rng(seed)
    gx, gy = (np.roll(bowl, -2, 1) - np.roll(bowl, 2, 1)), (np.roll(bowl, -2, 0) - np.roll(bowl, 2, 0))
    shine = clip01(.45 + (gx + gy) * dents * .35)
    line = smooth(.72, .95, noise(seed + 2, 40, .4, 24, 1))
    worn = noise(seed + 4, 3, 2.2)
    h = .6 * bowl + .15 * worn - scratch * .3 * line
    streak = noise(seed + 7, 2, 2.2, 1, 1)  # a slow sheen, as on polished sheet
    x = .30 * shine + .40 * streak + .10 * each(seed + 5, who) + .25 * line
    return finish(h, paint(base, x, .46), clip01(rough + .2 * (worn - .5)), deep, mean, .3, .2)


def candlewax(seed, base):
    """Runs of wax: long drops that end in a round bead."""
    r = np.random.default_rng(seed)
    h = .15 * noise(seed, 4, 2.4)
    x = .45 + .2 * noise(seed + 1, 3, 2.4)
    for k in range(30):
        x0, y0, w, L = r.random(), r.random(), r.uniform(.022, .042), r.uniform(.25, .7)
        dx, dy = np.abs((U - x0 + .5) % 1 - .5), (V - y0) % 1  # dy: down from where the run starts
        run = np.sqrt(clip01(1 - (dx / (w * .62)) ** 2)) * smooth(0, .12, dy) * (dy < L)
        bead = np.sqrt(clip01(1 - (dx / w) ** 2 - ((dy - L) / (w * 1.5)) ** 2))
        drop = np.maximum(run * .8, bead)
        h = np.maximum(h, drop * (.45 + .4 * r.random()))
        x = np.where(drop > .05, np.maximum(x, .45 + .5 * drop), x)
    return finish(h, paint(base, x, .26), .4, 7, .58, .5, .3)


def logs(seed, base, n):
    t = (V * n) % 1
    k = np.floor(V * n).astype(int)
    g, fibre = grain(seed, 10 * n, 3)
    round_ = np.sqrt(clip01(1 - ((t - .5) / .47) ** 2))
    gap = np.abs(t - .5) > .44
    own = np.random.default_rng(seed).random(n)[k]
    h = np.where(gap, .08 + .06 * noise(seed + 3, 20), .15 + .7 * round_ + .10 * (g - .5))
    x = .4 * own + .35 * g + .25 * fibre
    c = paint(base, x, .36) * (.30 + .70 * round_)[:, :, None]
    clay = np.array((.62, .56, .46)) * (.7 + .4 * noise(seed + 4, 12))[:, :, None]
    return finish(h, np.where(gap[:, :, None], clay * .75, c), .8, 9, .42, .55, .2)


def pantiles(seed, base, rows, per):
    a = (U * per) % 1
    col = np.floor(U * per).astype(int)
    t = (V * rows) % 1
    row = np.floor(V * rows).astype(int)
    own = np.random.default_rng(seed).random((rows, per))[row, col]
    wave = np.where(a < .62, np.sin(np.pi * a / .62), -.45 * np.sin(np.pi * (a - .62) / .38))
    end = smooth(1.0, .965, t + .02 * (own - .5))
    h = (.35 + .30 * wave + .30 * t) * (.3 + .7 * end) + .06 * noise(seed + 1, 14)
    x = .5 * own + .25 * noise(seed + 2, 8) + .25 * (wave + .45) / 1.45
    return finish(h, paint(base, x, .34) * (1 - .4 * smooth(.2, 0, t))[:, :, None], .8, 9, .44, .5, .15)


def thatch(seed, base, rows):
    h, tone, along = strokes(seed, 5200, .13, .0036, np.pi / 2, .10, .05)
    t = (V * rows + (noise(seed + 1, 7) - .5) * .30) % 1
    h = h * .45 + .5 * smooth(0, .9, t) * smooth(1.0, .95, t)
    x = .25 + .5 * tone.clip(0) + .25 * noise(seed + 2, 3)
    return finish(h, paint(base, x, .42) * (.62 + .38 * smooth(0, .35, t))[:, :, None], .95, 6, .45, .6, .1)


def bark(seed, base):
    f1, f2, who = spots(seed, 9, .9, *warped(seed + 1, .10, 5), 1.0, 3.0)
    ridge = smooth(.02, .45, f2 - f1)
    fibre = noise(seed + 2, 24, .9, 1, 6)
    h = .65 * ridge + .2 * fibre + .15 * each(seed + 3, who)
    return finish(h, paint(base, .5 * ridge + .3 * fibre + .2 * noise(seed + 4, 4), .42), .92, 9, .38, .6, .2)


def marble(seed, base):
    veins = np.zeros((N, N))
    for k, (f, w) in enumerate(((2, .05), (2, .03), (4, .018))):
        a = np.abs(((U * (1, 2, 1)[k] + V * (1, 1, -2)[k] + (noise(seed + k, f, 2.3) - .5) * 1.3) % 1) - .5)
        veins = np.maximum(veins, smooth(w * (.4 + 1.2 * noise(seed + 9 + k, 5, 2)), 0, a) * (1, .75, .55)[k])
    soft = blur(veins, 9)
    cloud = noise(seed + 5, 3, 2.4)
    c = paint(base, .3 * cloud + .7, .12) * (1 - .55 * clip01(veins) - .35 * clip01(soft))[:, :, None]
    return finish(.5 + .03 * cloud, c, .18, 1, .60, .2, 0)


def rope(seed, base, turns):
    a = (V * turns * 2 + U * turns) % 1
    k = np.floor(V * turns * 2 + U * turns)
    line = (V * 4) % 1
    round_ = np.sin(np.pi * a) ** .6 * (.45 + .55 * np.sin(np.pi * line) ** .5)
    fibre = noise(seed, 30, .8, 5, 1)
    return finish(.75 * round_ + .2 * fibre, paint(base, .45 * round_ + .55 * fibre, .36), .95, 7, .46, .6, .1)


def basket(seed, base):
    """Brick paving: pairs of bricks, turned from field to field."""
    n = 4
    cx, cy = np.floor(U * n).astype(int), np.floor(V * n).astype(int)
    a, b = (U * n) % 1, (V * n) % 1
    turn = (cx + cy) % 2 == 0
    p, q = np.where(turn, a, b), np.where(turn, b, a)  # p along the brick, q across the pair
    half = (q * 2).astype(int)
    q2 = (q * 2) % 1
    d = rounded(np.minimum(p, 1 - p), np.minimum(q2, 1 - q2) * .5, .10) + (noise(seed, 16) - .5) * .03
    body = smooth(.02, .07, d)
    own = np.random.default_rng(seed).random((n, n, 2))[cy, cx, half]
    face = noise(seed + 1, 14, 1.1)
    h = body * (.6 + .2 * own + .2 * (face - .5)) + (1 - body) * .12
    return finish(h, paint(base, .6 * own + .4 * face, .32) * (.6 + .4 * body)[:, :, None], .85, 7, .42)


def panes(seed, base):
    """Leaded diamond panes, dark: seen from outside with no light behind."""
    n = 4
    a, b = (U * n + V * n) % 1, (U * n - V * n) % 1
    d = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b))
    lead = smooth(.075, .05, d)
    own = np.random.default_rng(seed).random((3 * n, 3 * n))[np.floor(U * n + V * n).astype(int) % n, np.floor(U * n - V * n).astype(int) % n]
    h = lead * .6 + .08 * own + .06 * noise(seed + 1, 8)
    glass = paint(base, .5 * own + .5 * noise(seed + 2, 5), .5)
    c = glass * (1 - lead)[:, :, None] + np.array((.20, .20, .21)) * lead[:, :, None]
    return finish(h, c, .18 + .5 * lead, 4, .2, .2, .3, 1, True)


def glowing():
    g = .92 + .08 * np.sin(np.pi * V)
    c = np.dstack([g, g, g])
    return c, np.dstack([np.full((N, N), .5), np.full((N, N), .5), np.full((N, N), 1.), np.ones((N, N))])


def leather(seed, base):
    f1, f2, who = spots(seed, 52, .9, *warped(seed + 1, .02, 5))
    fold = smooth(.05, 0, np.abs(noise(seed + 2, 4, 2.0) - .5)) * smooth(.4, .7, noise(seed + 3, 3))
    worn = noise(seed + 4, 3, 2)
    h = .14 * smooth(0, .4, f2 - f1) + .25 * worn - .30 * fold
    x = .55 * worn + .2 * each(seed + 5, who) + .2 - .3 * fold
    for a, b in ((U, V), (V, U)):  # sewn from square pieces: a seam with a row of stitches on each side
        d = np.abs(a - .5)
        h = h + .35 * smooth(.16, .02, d) - .8 * smooth(.008, .003, d)
        x = x + .25 * smooth(.12, .03, d) - .7 * smooth(.010, .004, d)
        stitch = smooth(.006, .003, np.abs(d - .034)) * (np.abs((b * 26) % 1 - .5) < .30)
        h, x = h + .25 * stitch, x + 1.0 * stitch
    return finish(h, paint(base, x, .36), .45, 5, .37, .45, .2, .7)


def bottle_glass(seed, base):
    """Old green glass: slanting streaks of light, swirls, a few small bubbles."""
    a = (U + V + (noise(seed, 2, 2.8) - .5) * .03) % 1
    streak = smooth(.10, .16, a) * smooth(.34, .28, a) + .6 * smooth(.42, .45, a) * smooth(.52, .49, a)
    f1, _, who = spots(seed + 2, 9, 1.0)
    bubble = smooth(.16, .11, f1) * (each(seed + 3, who) > .82)
    ring = bubble * smooth(.03, .10, f1)
    x = .30 + .25 * noise(seed + 1, 2, 2.6) + .5 * streak + .3 * ring
    c = paint(base, x, .34)
    c = c + (1 - c) * (.38 * streak + .2 * ring)[:, :, None]
    return finish(.2 * noise(seed, 2, 2.8) + .25 * bubble, c, .06, 2, .52, .1, 0)


def carpet_motif():
    a, b = (U * 4) % 1 - .5, (V * 4) % 1 - .5
    d = np.abs(a) + np.abs(b)
    return .35 + .45 * (smooth(.40, .37, d) - smooth(.30, .27, d) + smooth(.14, .11, d)) + .25 * (np.maximum(np.abs(a), np.abs(b)) > .46)


def flowers(seed):
    c, n = blades(seed, (.30, .42, .17), 2600, .06, .006, -np.pi / 2, .5, .40)
    r = np.random.default_rng(seed)
    kinds = np.array([(.86, .78, .40), (.80, .42, .46), (.80, .78, .84), (.55, .45, .75)])
    for k in range(150):
        x, y, R, col = r.uniform(0, N), r.uniform(0, N), r.uniform(7, 13), kinds[r.integers(4)]
        yy, xx = np.mgrid[-16:17, -16:17]
        ang, d = np.arctan2(yy, xx) + r.uniform(0, 6), np.hypot(xx, yy)
        petal = d < R * (.62 + .38 * np.abs(np.cos(ang * 2.5)))
        iy, ix = (yy[petal] + int(y)) % N, (xx[petal] + int(x)) % N
        c[iy, ix] = col * (.72 + .35 * (d[petal] / R))[:, None]
        n[iy, ix, 3] = 1
        eye = d < R * .25
        c[(yy[eye] + int(y)) % N, (xx[eye] + int(x)) % N] = (.78, .58, .18)
    return c, n


P = np.pi
# layer: (name, span in units, maker). Base colours are sRGB; the mean brightness is set by `mean`.
LAYERS = [
    ('plaster', 3.0, lambda: plaster(100, (.90, .77, .56), mean=.59)),
    ('plaster_ochre', 3.0, lambda: plaster(110, (.82, .62, .36), mean=.50)),
    ('fieldstone', 2.0, lambda: stones(120, (.60, .56, .50), 7, 5, .006, .022, .045, .55, .30, .43, .30, .45, 7)),
    ('castle', 2.0, lambda: stones(130, (.56, .56, .57), 5, 3, .004, .012, .010, .5, .22, .45, .10, .22, 7)),
    ('sandstone', 2.0, lambda: stones(140, (.80, .64, .43), 5, 3, .003, .010, .008, .45, .20, .54, .08, .25, 6)),
    ('adobe', 3.0, lambda: plaster(150, (.74, .52, .36), True, .48)),
    ('logs', 1.6, lambda: logs(160, (.54, .40, .28), 4)),
    ('brick', 1.4, lambda: stones(170, (.66, .36, .27), 12, 4, .004, .007, .006, .65, .16, .42, .03, .05, 6, True, .75)),
    ('beam', 1.6, lambda: timber(180, (.46, .33, .23), 12, 2, .36, .75, .35, .25, 6)),
    ('oak', 1.6, lambda: timber(190, (.66, .44, .25), 12, 2, .44, .62, .15)),
    ('planks', 2.0, lambda: boards(200, (.60, .41, .25), 8, 2, .004, 1, .42)),
    ('planks_old', 2.0, lambda: boards(210, (.56, .51, .45), 8, 2, .006, 1, .43, .4, True, .45, .85, .42)),
    ('table', 1.6, lambda: timber(220, (.62, .42, .26), 9, 1, .44, .32, 0, .05, 2)),
    ('bark', 1.5, lambda: bark(230, (.48, .37, .28))),
    ('slate', 1.6, lambda: roof(240, (.42, .44, .48), 8, 6, .38)),
    ('clay_tile', 1.6, lambda: pantiles(250, (.76, .43, .28), 5, 7)),
    ('thatch', 2.0, lambda: thatch(260, (.74, .60, .36), 3)),
    ('shingle', 1.6, lambda: roof(270, (.56, .42, .29), 7, 9, .40, True, .85, .35)),
    ('flat_roof', 3.0, lambda: earth(280, (.72, .60, .46), .50, cracks=.25)),
    ('hay', 1.5, lambda: blades(290, (.80, .66, .34), 2600, .22, .0042, 0, 9, .48, .4, .12)),
    ('cobbles', 2.0, lambda: pebbles(300, (.54, .52, .50), 9, .06, .34, .25, .40, .62, .55, bed=.42)),
    ('flagstone', 3.0, lambda: pebbles(310, (.60, .57, .52), 5, .035, .09, .92, .46, .75, .85, .6, .05, bed=.45, bumpy=.22)),
    ('terracotta', 2.0, lambda: stones(320, (.76, .45, .30), 5, 5, .004, .010, .005, .6, .14, .45, .0, .0, 6, False, .6, .7)),
    ('mortar', 2.0, lambda: plaster(330, (.70, .68, .64), mean=.50, chips=False)),
    ('rough_stone', 2.0, lambda: rockface(340, (.56, .54, .51), 0, .44, 4)),
    ('marble', 3.0, lambda: marble(350, (.84, .82, .79))),
    ('gravel', 1.6, lambda: pebbles(360, (.62, .58, .53), 26, .04, .35, .0, .45, .9, .95, .75, .02, bed=.45)),
    ('brick_paving', 1.6, lambda: basket(370, (.62, .38, .29))),
    ('turf', 3.0, lambda: blades(380, (.36, .46, .20), 7000, .045, .0040, -P / 2, .55, .37, .55, .3)),
    ('grass', 3.0, lambda: blades(390, (.34, .54, .18), 7000, .075, .0052, -P / 2, .45, .40, .5, .3)),
    ('dirt', 3.0, lambda: earth(400, (.56, .41, .28), .40, bits=22)),
    ('mud', 3.0, lambda: earth(410, (.44, .33, .24), .36, wet=.8)),
    ('sand', 4.0, lambda: finish((lambda w: .6 * (.5 + .5 * np.sin(2 * P * (V * 9 + (noise(420, 3, 2) - .5) * 1.6))) + .25 * noise(421, 40, .6) + .3 * w)(noise(422, 3, 2)), paint((.86, .72, .50), .5 * noise(423, 4) + .5 * noise(424, 60, .3), .16), .95, 4, .56, .35, .2)),
    ('sand_wet', 4.0, lambda: earth(430, (.62, .50, .36), .42, wet=.6, bumps=.2)),
    ('pebbles', 2.0, lambda: pebbles(440, (.62, .59, .55), 14, .02, .5, .0, .46, .55, .95, .8, .02, bed=.5, bumpy=.08)),
    ('leaf_litter', 2.0, lambda: blades(450, (.64, .40, .19), 1500, .085, .017, 0, 9, .42, .4, .1, True, .1, .9, .7)),
    ('forest_floor', 3.0, lambda: (lambda a, b, m: tuple(p * (1 - m) + q * m for p, q in zip(a, b)))(earth(460, (.42, .34, .23), .36, bits=18), blades(461, (.42, .40, .20), 1500, .055, .009, 0, 9, .38, .8, .1, True, .1), smooth(.45, .6, noise(462, 5))[:, :, None])),
    ('swamp_mud', 3.0, lambda: earth(470, (.40, .36, .26), .35, wet=.95)),
    ('scree', 2.0, lambda: pebbles(480, (.54, .52, .50), 11, .03, .20, .35, .42, .9, 1.0, .6, .08, bed=.4, bumpy=.35)),
    ('corrupted', 3.0, lambda: earth(490, (.42, .32, .44), .35, cracks=.5)),
    ('cliff', 4.0, lambda: rockface(500, (.58, .53, .47), 7, .43)),
    ('cave', 3.0, lambda: rockface(510, (.46, .43, .42), 0, .37, 3)),
    ('crypt', 2.0, lambda: stones(520, (.48, .50, .52), 4, 3, .006, .016, .016, .45, .34, .38, .06, .15, 8, True)),
    ('mountain', 6.0, lambda: rockface(530, (.55, .55, .58), 4, .44, 4)),
    ('leather', 1.0, lambda: leather(540, (.47, .31, .21))),
    ('cloth', 1.0, lambda: weave(550, (.72, .66, .58), 48, .50)),
    ('carpet', 2.0, lambda: weave(560, (.66, .30, .24), 64, .38, .98, .45, carpet_motif())),
    ('canvas', 1.5, lambda: weave(570, (.80, .74, .62), 64, .56, .92, .1)),
    ('rope', .5, lambda: rope(580, (.74, .60, .40), 6)),
    ('straw', 1.5, lambda: blades(590, (.80, .68, .42), 1500, .30, .0060, 0, 9, .48, .45, .06)),
    ('iron', 1.0, lambda: metal(600, (.46, .47, .50), .37, .45)),
    ('brass', 1.0, lambda: metal(610, (.80, .60, .28), .46, .30, 7, .15, 1.6)),
    ('copper', 1.0, lambda: metal(620, (.80, .46, .31), .45, .30, 9, .15, 2.2)),
    ('glass', 1.0, lambda: bottle_glass(630, (.50, .66, .58))),
    ('clay', 1.0, lambda: finish(.35 * (.5 + .5 * np.sin(2 * P * (V * 22 + .25 * noise(640, 4)))) + .3 * noise(641, 4), paint((.70, .46, .33), .5 * noise(642, 4, 1.5, 3, 1) + .5 * noise(643, 24), .28), .75, 4, .45, .4, .1)),
    ('wax', 1.0, lambda: candlewax(650, (.90, .80, .60))),
    ('leaves', 1.5, lambda: blades(660, (.34, .47, .17), 1900, .080, .020, 0, 9, .38, .35, .1, True, .15, .7, .55)),
    ('needles', 1.2, lambda: blades(670, (.27, .38, .21), 5200, .085, .0036, -P / 2, .9, .36, .35, .1)),
    ('crops', 2.0, lambda: blades(680, (.76, .62, .28), 3200, .15, .0065, -P / 2, .16, .45, .35, .25, False, .4)),
    ('flowers', 1.5, lambda: flowers(690)),
    ('window_dark', 1.0, lambda: panes(700, (.16, .21, .27))),
    ('glow_a', 1.0, glowing), ('glow_b', 1.0, glowing), ('glow_c', 1.0, glowing)]


# The outside has layers of its own, so that nothing done for it changes the finished sets (the tavern). A vertex can only name 64 layers: a
# model of the kit wears one of WORN, which no house uses otherwise, and the material's skin (SetLibrary.outside) draws the layer behind it.
FACES = ['stone', 'plaster', 'timber', 'timber_end', 'thatch', 'slate', 'bark', 'earth']  # layers 64 to 71, sculpted: library_faces.py
WORN = 26  # stone is written as layer 26, plaster as 27, and so on
PLAIN = [  # layers 72 to 76: the stones of the houses (2, 3, 4, 7, 24) without the painted joints, until the houses wear FACES
    ('fieldstone', 2.0, lambda: stoneface(120, (.60, .56, .50), .43, .6, chisel=.0, stain=.20)),
    ('castle', 2.0, lambda: stoneface(130, (.56, .56, .57), .45, .45, chisel=.7, stain=.16, spread=.20)),
    ('sandstone', 2.0, lambda: stoneface(140, (.80, .64, .43), .54, .30, bed=.7, stain=.12, spread=.20)),
    ('brick', 1.4, lambda: stoneface(170, (.66, .36, .27), .42, .55, stain=.24, spread=.26, rough=.8)),
    ('rough_stone', 2.0, lambda: stoneface(340, (.56, .54, .51), .44, .75, chisel=.35, stain=.22, spread=.28, deep=7)),
]
MORE = ['log', 'adobe', 'castle']  # layers 77 to 79, sculpted too; written as 34 to 36
ALL = 80


def drawn(n):
    """The sculpted face behind a layer, or None."""
    return FACES[n - 64] if 64 <= n < 72 else MORE[n - 77] if 77 <= n < 80 else None


# ---- files ---------------------------------------------------------------------------------------------------------------
def picture(name):
    from PIL import Image
    return np.array(Image.open(name))


def make(n):
    if n >= 64:
        if drawn(n):  # (sculpted before: library_faces.py; the place of a face that is not there yet stays grey)
            files = [os.path.join(ROOT, 'build/world3d/faces/%s_%s.png' % (drawn(n), k)) for k in ('albedo', 'nrm')]
            if os.path.isfile(files[0]):
                return (n, *[picture(f) for f in files])
        if not 72 <= n < 72 + len(PLAIN):
            return n, np.full((N, N, 3), 128, np.uint8), np.full((N, N, 4), (128, 128, 220, 255), np.uint8)
    c, m = (LAYERS[n] if n < 64 else PLAIN[n - 72])[2]()
    t = (np.dstack([clip01(c), clip01(m)]) * 255 + .5).astype(np.uint8)
    for ax in (0, 1):
        s = steps(t[:, :, [0, 1, 2, 6]], ax)
        if s[-1] > 1.15 * s[:-1].max() + .5:
            sys.exit('FAIL layer %d does not wrap: the edge stands out from every joint' % n)
        if s[-1] > s.mean():  # a joint lies just on the tile's edge: move the cut to the nearest quiet line
            t = np.roll(t, -next(k for k in range(1, N) if s[k - 1] <= s.mean()), ax)
    return n, t[:, :, :3], t[:, :, 3:]


def png(path, a):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w, k = a.shape
    d = a.reshape(h, w * k).astype(np.uint8)
    f = np.empty((h, w * k + 1), np.uint8)  # filter 1 (difference to the pixel on the left)
    f[:, 0] = 1
    f[:, 1:1 + k] = d[:, :k]
    f[:, 1 + k:] = d[:, k:] - d[:, :-k]
    part = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[k], 0, 0, 0)) + part(b'IDAT', zlib.compress(f.tobytes(), 6)) + part(b'IEND', b''))


def steps(tile, ax):
    """The mean step from each line of pixels to the next, the last one being the step over the tile's edge."""
    t = tile.astype(float)
    return np.abs(np.roll(t, -1, ax) - t).mean(axis=tuple(i for i in (0, 1, 2) if i != ax))


def seams(tile):
    """How the step over the tile's edge compares with the mean step inside it (1 = the same)."""
    return max(s[-1] / max(s[:-1].mean(), 1e-6) for s in (steps(tile, 0), steps(tile, 1)))


def main():
    tiles = {}
    if 'only' in OPT:  # the other layers stay as they are in the pictures
        for k in ('albedo', 'nrm'):
            a = picture(os.path.join(LIB, 'library_%s.png' % k))
            for n in range(a.shape[0] // N * 8):
                tiles.setdefault(n, []).append(a[n // 8 * N:n // 8 * N + N, n % 8 * N:n % 8 * N + N])
    todo = [int(x) for x in OPT['only'].split(',')] if tiles else list(range(ALL))
    with ProcessPoolExecutor(int(OPT.get('jobs', 4))) as ex:
        for n, c, m in ex.map(make, todo):
            tiles[n] = (c, m)
    C, M = np.stack([tiles[n][0] for n in range(ALL)]), np.stack([tiles[n][1] for n in range(ALL)])
    lay = lambda a: a.reshape(ALL // 8, 8, N, N, -1).transpose(0, 2, 1, 3, 4).reshape(ALL // 8 * N, 8 * N, -1)
    png(os.path.join(LIB, 'library_albedo.png'), lay(C))
    png(os.path.join(LIB, 'library_nrm.png'), lay(M))
    json.dump({name: {'layer': n, 'span': span} for n, (name, span, _) in enumerate(LAYERS)}, open(os.path.join(LIB, 'library.json'), 'w', newline='\n'), indent=1)
    import library_faces as sculpted
    worn = [(f, WORN + k, 64 + k) for k, f in enumerate(FACES)] + [(f, 34 + k, 77 + k) for k, f in enumerate(MORE)]
    json.dump({'face_' + f: {'layer': k, 'drawn': n, 'span': sculpted.SPAN[f], 'tints': {c: sculpted.tint(f, v) for c, v in sculpted.COLOURS[f].items()}}
               for f, k, n in worn if f in sculpted.FACES}, open(os.path.join(LIB, 'library_faces.json'), 'w', newline='\n'), indent=1)
    text = open(os.path.join(ROOT, 'docs/plans/world_rebuild/reference/library_import.txt'), encoding='utf-8').read()
    for f in ('library_albedo', 'library_nrm'):
        p = os.path.join(LIB, f + '.png.import')
        if not os.path.isfile(p):  # (Godot adds its own lines to this file)
            open(p, 'w', encoding='utf-8', newline='\n').write(text)
    # contact sheet: each tile 2 x 2 at a quarter of its size, lit from the upper left
    small = []
    for n in range(64):
        c = np.tile(C[n].astype(float) / 255, (2, 2, 1))
        m = np.tile(M[n].astype(float) / 255, (2, 2, 1))
        nx, ny = m[:, :, 0] * 2 - 1, m[:, :, 1] * 2 - 1
        light = clip01(-nx * .45 + ny * .45 + np.sqrt(clip01(1 - nx ** 2 - ny ** 2)) * .77) * m[:, :, 3] * 1.25
        s = (clip01((c ** 2.2 * light[:, :, None])) ** (1 / 2.2)).reshape(256, 4, 256, 4, 3).mean(axis=(1, 3))
        s[:3], s[:, :3] = 0, 0
        small.append(s)
    png(SHEET, (np.stack(small).reshape(8, 8, 256, 256, 3).transpose(0, 2, 1, 3, 4).reshape(2048, 2048, 3) * 255).astype(np.uint8))
    bad = [(LAYERS[n][0], round(s, 2)) for n in range(64) for s in [seams(np.dstack([C[n], M[n][:, :, 3:]]))] if s > 1.3]
    grey = [(LAYERS[n][0], round(b, 2)) for n in range(60) for b in [C[n].mean() / 255] if not .345 < b < .605]
    print('SEAMS OK 64' if not bad else 'SEAMS BAD %s' % bad)
    print('BRIGHTNESS OK' if not grey else 'BRIGHTNESS OUT %s' % grey)
    sys.exit(bool(bad or grey))


if __name__ == '__main__':
    main()
