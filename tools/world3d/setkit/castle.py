"""What a castle is made of: hewn walls that stay whole inside, arches, battlements, and the ruler's own things (canopy, banner, great chandelier, dais).
The four things of its own are pieces of the asset list too: ca_canopy, ca_banner, ca_chandelier, ca_dais (pieces/castle_in.py)."""
import math
from .core import CANDLE, M, R, add, glow, lamp
from .build import V3, beam, box, flat, lathe, obox, stones, tube, unit
from .clutter import candle

ASH = M.castle.tinted(1.42, 1.29, 1.13)       # the hewn blocks, by lamplight
PALE = M.mortar.tinted(1.02, .95, .85)      # dressed stone: arches, caps, steps
DARK = M.mortar.tinted(.52, .47, .41)
RED, GOLD = M.cloth.tinted(.92, .13, .10), M.brass.tinted(1.25, .98, .55)


def spots(ax, at):
    """(along the wall, height, out of it) -> a place. ax 'z' runs west and east and looks south; 'x' runs north and south and looks east."""
    return (lambda u, y, d=0.0: (u, y, at + d)) if ax == 'z' else (lambda u, y, d=0.0: (at + d, y, u))


def face(ax, at, a, b, y0, y1, mat=None, size=(.72, .40), depth=.035, **k):
    if ax == 'z':
        stones((a, y0, at), (1, 0, 0), (0, 1, 0), b - a, y1 - y0, mat or ASH, size, depth, mortar=DARK, **k)
    else:
        stones((at, y0, b), (0, 0, -1), (0, 1, 0), b - a, y1 - y0, mat or ASH, size, depth, mortar=DARK, **k)


def wall(ax, at, a, b, y0, y1, gaps=(), look='stone', thick=.26, cap=True, mat=None, trim=None, tint=(1, 1, 1)):
    """An inner wall as high as a man can reach and more, never a low one. Its face lies at `at`. gaps: (from, to, height) of doorways.
    look: 'stone', 'plaster' (a stone foot under lime), 'panel' (oak boards under lime)."""
    put = spots(ax, at)
    gaps = sorted(gaps)
    runs, u = [], a
    for g in gaps:
        runs.append((u, g[0]))
        u = g[1]
    runs.append((u, b))
    lime = M.plaster.tinted(*tint)

    def skin(p, q, low):
        if q - p < .04:
            return
        if look == 'stone':
            return face(ax, at, p, q, low, y1, mat)
        foot = .52 if look == 'plaster' else 1.24
        ring = [put(p, max(low, y0 + foot - .05)), put(q, max(low, y0 + foot - .05)), put(q, y1), put(p, y1)]
        flat(ring if ax == 'z' else ring[::-1], lime)
        if low > y0 + .1:
            return
        if look == 'plaster':
            face(ax, at + .02, p, q, y0, y0 + foot, mat or M.fieldstone.tinted(.95, .9, .84), (.44, .22), .035)
            beam(put(p, y0 + foot + .03, .03), put(q, y0 + foot + .03, .03), .13, .09, M.beam, sag=0)
        else:
            wood = trim or M.oak.tinted(.62, .46, .34)
            n = max(1, round((q - p) / .46))
            ring = [put(p, y0, .005), put(q, y0, .005), put(q, y0 + foot, .005), put(p, y0 + foot, .005)]
            flat(ring if ax == 'z' else ring[::-1], wood.tinted(*(v * .62 for v in wood.tint)))
            for i in range(n):
                c, w = p + (q - p) * (i + .5) / n, (q - p) / n
                z = [put(c - w * .38, y0 + .24, .03), put(c + w * .38, y0 + .24, .03), put(c + w * .38, y0 + foot - .16, .03), put(c - w * .38, y0 + foot - .16, .03)]
                flat(z if ax == 'z' else z[::-1], wood)
            for i in range(n + 1):
                c = p + (q - p) * i / n
                beam(put(c, y0, .03), put(c, y0 + foot, .03), .085, .06, wood, sag=0, up=(0, 0, 1) if ax == 'z' else (1, 0, 0))
            for y, h in ((.08, .16), (foot - .03, .11)):
                beam(put(p, y0 + y, .045), put(q, y0 + y, .045), .09, h, wood, sag=0)
    for p, q in runs:
        skin(p, q, y0)
        for s in ((p, q),):                                  # its back stops the light
            ring = [put(s[1], y0, -thick), put(s[0], y0, -thick), put(s[0], y1, -thick), put(s[1], y1, -thick)]
            flat(ring if ax == 'z' else ring[::-1], DARK)
    for p, q, high in gaps:
        if y0 + high < y1 - .05:
            skin(p, q, y0 + high)
            ring = [put(q, y0 + high, -thick), put(p, y0 + high, -thick), put(p, y1, -thick), put(q, y1, -thick)]
            flat(ring if ax == 'z' else ring[::-1], DARK)
    if cap:
        lo, hi = -thick - .02, .07
        if ax == 'z':
            stones((a, y1, at + hi), (1, 0, 0), (0, 0, -1), b - a, hi - lo, PALE, (.62, .5), .05, mortar=DARK)
        else:
            stones((at + lo, y1, b), (1, 0, 0), (0, 0, -1), hi - lo, b - a, PALE, (.5, .62), .05, mortar=DARK)
        ring = [put(a, y1 - .06, hi), put(b, y1 - .06, hi), put(b, y1 + .01, hi), put(a, y1 + .01, hi)]
        flat(ring if ax == 'z' else ring[::-1], PALE)
        ends = put(b, y1 - .06, lo), put(b, y1 - .06, hi), put(b, y1 + .02, hi), put(b, y1 + .02, lo)
        flat(ends[::-1] if ax == 'z' else [ends[0], ends[1], ends[2], ends[3]], PALE)


def end(ax, at, b, y0, y1, thick=.26, mat=None):
    """The end of a wall that the viewer sees: the east end of a 'z' wall, the south end of an 'x' wall."""
    if ax == 'z':
        stones((b, y0, at), (0, 0, -1), (0, 1, 0), thick, y1 - y0, mat or ASH, (.62, .34), .03, mortar=DARK)
    else:
        stones((at - thick, y0, b), (1, 0, 0), (0, 1, 0), thick, y1 - y0, mat or ASH, (.62, .34), .03, mortar=DARK)


def doorway(ax, at, p, q, high, y0=0.0, wood=None, thick=.26):
    """Dressed stone round a doorway (or timbers: wood), standing a little out of the wall."""
    put, m = spots(ax, at), wood or PALE
    up = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    for u in (p + .02, q - .02):
        n = 1 if wood else 4
        for i in range(n):
            w = .17 + (.05 if i % 2 and not wood else 0)
            beam(put(u, y0 + high * i / n, -thick / 2 + .02), put(u, y0 + high * (i + 1) / n - (0 if wood else .012), -thick / 2 + .02), w, thick + .10, m, sag=0, up=up)
    beam(put(p - .16, y0 + high + .09, -thick / 2 + .02), put(q + .16, y0 + high + .09, -thick / 2 + .02), thick + .12, .20, m, sag=0)


def arch(ax, at, mid, spring, r, mat=None, n=9, w=.30, d=.34, pointed=.18):
    """A ring of wedge stones over an opening 2r wide; `spring` is where the round begins. A little pointed."""
    put = spots(ax, at)
    pts = []
    for i in range(n + 1):
        t = math.pi * (1 - i / n)
        pts.append((mid + math.cos(t) * (r + w / 2), spring + math.sin(t) * (r + w / 2) + pointed * r * (1 - abs(math.cos(t)))))
    for i in range(n):
        (u0, y0), (u1, y1) = pts[i], pts[i + 1]
        k = .012 / math.dist((u0, y0), (u1, y1))
        a, b = put(u0 + (u1 - u0) * k, y0 + (y1 - y0) * k, -d / 2 + .06), put(u1 - (u1 - u0) * k, y1 - (y1 - y0) * k, -d / 2 + .06)
        beam(a, b, d, w * (1.18 if i == n // 2 else 1), mat or PALE, sag=0, segs=1)


def battlements(ax, at, a, b, y, mat=None, tall=.46, every=.92, wide=.52, thick=.42):
    """A ledge on corbels, a low wall and its teeth, along the top of a wall whose face lies at `at`."""
    if ax == 'x':
        at, y, a, b = at + .014, y + .017, a + .02, b - .02                # no two faces in one plane where two of them cross
    put, m = spots(ax, at), mat or ASH
    beam(put(a - .08, y - .06, .04), put(b + .08, y - .06, .04), .22, .14, PALE, sag=0)
    n = max(1, round((b - a) / .46))
    for i in range(n):
        u = a + (b - a) * (i + .5) / n
        obox(put(u, y - .22, .05), (.13, .20, .16), PALE)
    face(ax, at + .10, a - .1, b + .1, y, y + .42, m, (.6, .22), .03)
    lid = [put(a - .1, y + .42, .10), put(b + .1, y + .42, .10), put(b + .1, y + .42, .10 - thick), put(a - .1, y + .42, .10 - thick)]
    flat(lid if ax == 'z' else lid[::-1], PALE)
    for u in (a + .11, b - .11):                   # the corner stones under the end teeth
        obox(put(u, y + .2, -.11), (.45, .43, .45), m, grain='h')
    n = max(2, round((b - a) / every) + 1)
    for i in range(n):
        u = a + .16 + (b - a - .32) * i / (n - 1)
        s = (wide, tall, thick) if ax == 'z' else (thick, tall, wide)
        obox(put(u, y + .42 + tall / 2, .10 - thick / 2), s, m, grain='h')
        s = (wide + .08, .09, thick + .08) if ax == 'z' else (thick + .08, .09, wide + .08)
        obox(put(u, y + .42 + tall + .045, .10 - thick / 2), s, PALE)


def slit(ax, at, mid, low, high=.95, w=.26, lit='B', level=.8):
    """An arrow slit in dressed stone, lit from inside."""
    put = spots(ax, at)
    ring = [put(mid - w / 2, low, .055), put(mid + w / 2, low, .055), put(mid + w / 2, low + high, .055), put(mid - w / 2, low + high, .055)]
    flat(ring if ax == 'z' else ring[::-1], glow(lit, level=level))
    for u in (mid - w / 2 - .09, mid + w / 2 + .09):
        for i in range(3):
            y0, y1 = low + high * i / 3, low + high * (i + 1) / 3 - .012
            beam(put(u, y0, .03), put(u, y1, .03), .18 + .05 * (i % 2), .14, PALE, sag=0, up=(0, 0, 1) if ax == 'z' else (1, 0, 0))
    for y in (low - .08, low + high + .09):
        beam(put(mid - w / 2 - .24, y, .04), put(mid + w / 2 + .24, y, .04), .18, .17, PALE, sag=0)
    beam(put(mid, low, .065), put(mid, low + high, .065), .025, .025, M.iron, sag=0)


# ---- the ruler's own things ------------------------------------------------------------------------------------------------------
def crown(put, u, y, s=1.0, mat=None):
    """A gold crown on cloth: a band, five points, their pearls. put(u, y, d) as spots() gives it."""
    m = mat or GOLD
    q = [(-.5, 0), (.5, 0), (.62, .62), (.32, .30), (.0, .78), (-.32, .30), (-.62, .62)]
    ring = [put(u + a * s, y + b * s, .012) for a, b in q]
    for tri in ((0, 1, 3), (0, 3, 5), (1, 2, 3), (5, 6, 0), (3, 4, 5)):
        flat([ring[i] for i in tri], m)
    for a, b in ((.62, .68), (0, .85), (-.62, .68)):
        obox(put(u + a * s, y + b * s, .02), (.13 * s, .13 * s, .03), m, rz=45)


def banner(x, h, z, w=.95, high=2.1, tint=None, turn='S', sign=True):
    """A long banner on a pole against a wall: gold hem, a crown, two tails. (x, h, z): the middle of its pole; it hangs `high` down."""
    red = M.cloth.tinted(*(tint or (.92, .13, .10)))
    put = (lambda u, y, d=0: (x + u, h + y, z + d)) if turn == 'S' else (lambda u, y, d=0: (x + d, h + y, z - u))
    beam(put(-w * .60, 0, .05), put(w * .60, 0, .05), .055, .055, M.oak.tinted(.62, .46, .34), sag=0)
    for s in (-1, 1):
        a = put(s * w * .62, 0, .05)
        obox(a, (.10, .10, .10), GOLD, rz=45)
    n, k = 4, 7
    fold = lambda i, j: .045 + .028 * math.sin(i * 2.1 + j * .55) * (j / k)
    for i in range(n):
        for j in range(k):
            y0, y1 = -high * j / k, -high * (j + 1) / k
            u0, u1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
            tail = lambda u: -abs(abs(u) - w * .25) * .0 + (.20 * (1 - abs(u) / (w / 2)) if j == k - 1 else 0)
            flat([put(u0, y1 + tail(u0), fold(i, j + 1)), put(u1, y1 + tail(u1), fold(i + 1, j + 1)), put(u1, y0, fold(i + 1, j)), put(u0, y0, fold(i, j))], red)
    for s in (-1, 1):
        beam(put(s * w * .46, -.02, .075), put(s * w * .46, -high + .03, .075), .045, .012, GOLD, sag=0, up=(0, 0, 1) if turn == 'S' else (1, 0, 0))
        beam(put(s * w * .5, -high, .08), put(0, -high + .20, .08), .02, .05, GOLD, sag=0)
        tube([put(s * w * .5, -high, .08), put(s * w * .5, -high - .12, .08)], .022, GOLD, 4)
    if sign:
        crown(lambda u, y, d: put(u, y, d + .085), 0, -high * .45, w * .42)


def canopy(x, h, z, w=2.5, high=2.9, deep=1.15):
    """The ruler's canopy: a red cloth down the wall, a boarded roof with a scalloped, gold-hemmed valance, gold knobs. z: the wall's face; h: the dais."""
    red, dark = RED, M.cloth.tinted(.62, .08, .07)
    n = 9
    for i in range(n):                              # the back cloth in folds
        a, b = x - w / 2 + .12 + (w - .24) * i / n, x - w / 2 + .12 + (w - .24) * (i + 1) / n
        d0, d1 = .05 + .05 * (i % 2), .05 + .05 * ((i + 1) % 2)
        flat([(a, h, z + d0), (b, h, z + d1), (b, h + high, z + d1), (a, h + high, z + d0)], red if i % 2 else dark)
    put = spots('z', z + .11)
    crown(lambda u, y, d: put(u, y, d), x, h + high * .70, .52)
    box(x - w / 2, h + high, z, x + w / 2, h + high + .10, z + deep, M.oak.tinted(.60, .44, .32), 'x')
    beam((x - w / 2 - .05, h + high + .14, z + deep), (x + w / 2 + .05, h + high + .14, z + deep), .12, .11, GOLD, sag=0)
    beam((x + w / 2, h + high + .14, z), (x + w / 2, h + high + .14, z + deep), .12, .11, GOLD, sag=0)
    for ax, at, a, b in (('z', z + deep + .02, x - w / 2, x + w / 2), ('x', x + w / 2 + .02, z, z + deep)):
        q, m = spots(ax, at), max(2, round((b - a) / .36))
        for i in range(m):
            u0, u1 = a + (b - a) * i / m, a + (b - a) * (i + 1) / m
            c = (u0 + u1) / 2
            ring = [q(u0, h + high - .20), q(u0 + (u1 - u0) * .25, h + high - .33), q(c, h + high - .37), q(u0 + (u1 - u0) * .75, h + high - .33), q(u1, h + high - .20), q(u1, h + high + .10), q(u0, h + high + .10)]
            flat(ring if ax == 'z' else ring[::-1], red if i % 2 else dark)
            for r, s in zip(range(4), range(1, 5)):
                beam(V3(*ring[r]) , V3(*ring[s]), .02, .035, GOLD, sag=0)
    for u in (x - w / 2, x + w / 2):
        lathe([(.03, 0), (.10, .07), (.10, .15), (.03, .23), (.05, .27), (.001, .34)], (u, h + high + .18, z + deep), GOLD, 8)
    for s in (-1, 1):                              # curtains tied at both sides
        u = x + s * (w / 2 - .06)
        lathe([(.13, 0), (.15, .5), (.075, 1.05), (.14, 1.6), (.16, high)], (u, h, z + .20), dark, 9, squash=.7, cap=False)
        lathe([(.085, 0), (.10, .04), (.085, .08)], (u, h + 1.02, z + .20), GOLD, 9, cap=False)


def chandelier(S, x, h, z, r=.85, power=90, chain=1.0, note=True):
    """A great iron chandelier: two hoops, twelve candles, chains to one ring."""
    iron = M.iron.tinted(.46, .40, .36)
    for rr, y in ((r, h), (r * .5, h + .34)):
        n = 16 if rr == r else 10
        tube([(x + math.cos(i * math.tau / n) * rr, y, z + math.sin(i * math.tau / n) * rr) for i in range(n + 1)], .030, iron, 5)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        tube([(x + c * r, h, z + s * r), (x + c * r * .5, h + .34, z + s * r * .5), (x, h + .85, z)], .013, iron, 3)
        beam((x - c * r, h, z - s * r), (x + c * r, h, z + s * r), .035, .03, iron, sag=0) if i < 2 else None
    tube([(x, h + .85, z), (x, h + .85 + chain, z)], .018, iron, 4)
    lathe([(.001, -.16), (.06, -.06), (.03, 0), (.07, .05), (.001, .10)], (x, h, z), iron, 8)
    for i in range(12):
        rr, y, a = (r, h, i * math.tau / 8) if i < 8 else (r * .5, h + .34, i * math.tau / 4 + .4)
        cx, cz = x + math.cos(a) * rr, z + math.sin(a) * rr
        lathe([(.02, .02), (.055, .05), (.045, .05)], (cx, y, cz), iron, 6, cap=False)
        candle(None, cx, y + .04, cz, 0, .13)
    if power:
        lamp('B', (x, h - .28, z), power, CANDLE, .45, note=note)


def dais(x0, x1, z0, z1, steps=2, rise=.17, tread=.42, mat=None):
    """Steps up to a throne or an altar, on the south and the east and west sides, each with a worn stone edge."""
    m = mat or PALE
    for i in range(steps):
        k = (steps - 1 - i) * tread
        a, b, c, y = x0 - k, x1 + k, z1 + k, rise * (i + 1)
        face('z', c, a, b, y - rise, y, m, (.9, .3), .02)
        face('x', b, z0, c, y - rise, y, m, (.9, .3), .02)
        stones((a, y - .02, c), (1, 0, 0), (0, 0, -1), b - a, c - z0, m, (.72, .60), .03, mortar=DARK)
        flat([(a, 0, z0), (a, 0, c), (a, y, c), (a, y, z0)], m)


def buttress(ax, at, mid, y, w=.62, d=.34, mat=None, low=-.1):
    """A pier against an outer wall, stepped back once, with sloped stone caps."""
    put, m = spots(ax, at), mat or ASH
    for y0, y1, k in ((low, low + (y - low) * .55, 1.0), (low + (y - low) * .55, y, .55)):
        size = (w, y1 - y0, d * k) if ax == 'z' else (d * k, y1 - y0, w)
        n = max(2, round((y1 - y0) / .42))
        for i in range(n):
            q = (y1 - y0) / n
            t = w + (.07 if i % 2 else 0)
            obox(put(mid, y0 + q * (i + .5), d * k / 2), (t, q - .012, d * k) if ax == 'z' else (d * k, q - .012, t), m, grain='h')
        ring = [put(mid - w / 2 - .06, y1, d * k + .05), put(mid + w / 2 + .06, y1, d * k + .05), put(mid + w / 2 + .06, y1 + .26, .02), put(mid - w / 2 - .06, y1 + .26, .02)]
        flat(ring if ax == 'z' else ring[::-1], PALE)
        for u in (mid - w / 2 - .06, mid + w / 2 + .06):
            tri = [put(u, y1, .02), put(u, y1, d * k + .05), put(u, y1 + .26, .02)]
            flat(tri, PALE)
            flat(tri[::-1], PALE)


def lancet(ax, at, mid, low, high=1.35, w=.62, lit='B', level=.8):
    """A pointed window in dressed stone with a stone bar down its middle, lit from inside."""
    put = spots(ax, at)
    ring = [put(mid - w / 2, low, .05), put(mid + w / 2, low, .05), put(mid + w / 2, low + high * .68, .05), put(mid + w * .27, low + high * .90, .05), put(mid, low + high, .05),
            put(mid - w * .27, low + high * .90, .05), put(mid - w / 2, low + high * .68, .05)]
    flat(ring if ax == 'z' else ring[::-1], glow(lit, level=level))
    for s in (-1, 1):
        for i in range(3):
            q = high * .68 / 3
            obox(put(mid + s * (w / 2 + .09), low + q * (i + .5), .05), (.2 + .06 * (i % 2), q - .012, .2) if ax == 'z' else (.2, q - .012, .2 + .06 * (i % 2)), PALE)
        a, b, c = put(mid + s * (w / 2 + .06), low + high * .68, .05), put(mid + s * (w * .30 + .05), low + high * .95, .05), put(mid, low + high + .08, .05)
        beam(a, b, .2, .18, PALE, sag=0)
        beam(b, c, .2, .18, PALE, sag=0)
        beam(put(mid + s * w * .25, low + high * .3, .065), put(mid + s * w * .25, low + high * .31, .065), w * .5, .025, M.iron, sag=0, up=(0, 1, 0))
    beam(put(mid, low, .07), put(mid, low + high * .95, .07), .06, .05, PALE, sag=0)
    beam(put(mid - w / 2 - .2, low - .07, .07), put(mid + w / 2 + .2, low - .07, .07), .24, .15, PALE, sag=0)
