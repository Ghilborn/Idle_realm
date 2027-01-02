"""The approved farmhouse, barn and corner tavern again, in other sizes and materials: their walls, roofs, gables, windows, stair and attic with the measures as arguments.

g = House(S, W, D, ...) holds the measures and marks the plan; g.floor(), g.inside(), g.front(), g.roofs(), g.attic() draw. Nothing here has a shape of its own: it comes
from sets/farmhouse_yard.py, sets/barn_porch.py, sets/tavern_corner.py and the inner walls of setkit/castle.py.

The plan: the main house lies along the back, x 0 to W, z 0 to ZB, its ridge runs west and east. A wing comes forward from it, x XA to XB, z ZB to D, its gable to the street.
XA = 0: the wing at the west (an L); XB = W: at the east; between: a T. No wing: wing=None, ZB = D. Only a gable to the street: ZB = 0 and wing=(0, W)."""
import math, sys
import numpy as np
from . import castle as k, clutter as c, core, farm as fa, furniture as f, outside as o, stalls
from .bring import bring, building, mirrored, own
from .build import beam, box, door_leaf, flags, flat, lathe, obox, planks, ridge, rock, slope, stone_block, stones, timber_wall, tube, window
from .core import CANDLE, M, R, lamp, part
from .models import place

F = .30
STONE, BEAM, FRAME = M.fieldstone.tinted(1.42, 1.27, 1.06), M.oak.tinted(.6, .52, .46), M.oak.tinted(.7, .56, .44)
EARTH = M.mortar.tinted(.5, .45, .4)


def _sheets(mat, step=.42):
    """slope() with the arguments of thatch(): what lies to the north or the west is one flat sheet, nobody sees it."""
    def lay(x0, x1, top, foot, name, axis='x', hidden=None, sag=.08, seg=None, **_):
        if axis == 'x' and foot[1] < top[1]:
            return
        slope(x0, x1, top, foot, name, parts=1, axis=axis, cut=hidden, sag=sag, mat=mat, step=step)
    return lay


ROOFS = {'thatch': lambda t: (lambda *a, **b: fa.thatch(*a, mat=t or fa.STRAW, **b), lambda p, q, r=.19: fa.thatch_ridge(p, q, r), t or fa.STRAW)}
for _n, _m in (('slate', M.slate), ('tile', M.clay_tile), ('shingle', M.shingle)):
    ROOFS[_n] = (lambda m: lambda t: (_sheets(m.tinted(*t) if t else m), lambda p, q, r=.13: ridge(p, q, mat=(m.tinted(*[v * .86 for v in t]) if t else m), r=min(r, .13)), m.tinted(*t) if t else m))(_m)


BACK = '--plan=back' in sys.argv      # the street lies to the north: House(north=x) has its door there, and a plain wall in front


KNEE = .35                                      # a house of two floors: so much higher than the floor upstairs its outer walls go, as in the taverns; from there the roof slopes over the rooms


class House:
    def __init__(g, S, W, D, ZB=None, wing=None, H=2.6, roof='slate', tint=None, wall='stone', stone=None, lime=None, wood=None, gable='boards', pitch=1.10, wpitch=None, back=None, door=(2.5, 'wing'), upper=False, shutter=(.50, .60, .60), door_h=2.20, north=None):
        """north: the middle of the door in the north wall, for the back plan (keep the cell inside it free; a .5 number: the middle of a cell). back: no longer used (the rooms upstairs are drawn with level walls, the roof is even on both sides). door: its middle and where: 'wing' or 'main' (the wall that looks south)."""
        g.S, g.W, g.D, g.H, g.DH = S, W, D, H, door_h
        g.knee = upper is False and S.info['stories'] == 2 and not isinstance(g, Fort)      # rooms under the roof (the owner, 30 December: no third floor to be seen from outside, the walls upstairs slope with the roof)
        if g.knee:
            upper = KNEE + (.10 if roof == 'thatch' else 0)
        g.B = H + (upper or 0)                                          # where the roof and its gables begin. upper: the height of a real second storey under it (the scribe's, 30 December), else the rooms lie in the roof
        g.ZB = D if ZB is None else ZB
        g.XA, g.XB = wing or (0, 0)
        g.wing_, g.main_ = bool(wing), g.ZB > 0
        g.stone, g.lime, g.wood, g.dress, g.gable, g.shutter = stone or STONE, lime or M.plaster, wood, wall, gable, shutter
        g.lay, g.cap, g.sheet = ROOFS[roof](tint)
        fa.BOARD = wood if wood and wall == 'board' else M.oak.tinted(.86, .74, .62)      # gables of the same boards
        g.thatched = roof == 'thatch'
        g.FOOT, g.RZ = g.B + .12, g.ZB / 2
        g.TOP = g.FOOT + pitch * (g.RZ + .48)
        g.BE = g.FOOT                                                   # the eaves at the back: as low as in front, or the gable looks lopsided (the owner, 30 December)
        g.RX, g.HALF, g.GZ = (g.XA + g.XB) / 2, (g.XB - g.XA) / 2 + .48, D + .02
        g.WTOP = g.FOOT + (wpitch or pitch) * g.HALF
        if g.main_ and g.wing_:
            g.WTOP = min(g.WTOP, g.TOP - .02)
        if g.knee:
            S.info['height'] = round(max(g.TOP if g.main_ else 0, g.WTOP if g.wing_ else 0) + .7, 1)
        g.main = (lambda z: g.TOP - (z - g.RZ) * (g.TOP - g.FOOT) / (g.RZ + .48) if z > g.RZ else g.TOP - (g.RZ - z) * (g.TOP - g.BE) / (g.RZ + .45)) if g.main_ else lambda z: -9
        g.over = (lambda x: g.WTOP - abs(x - g.RX) * (g.WTOP - g.FOOT) / g.HALF) if g.wing_ else lambda x: -9
        low = .36 if g.thatched else .20                                # the roof's underside, for set_fit.py
        S.roof_at = lambda x, z: max(g.main(z), g.over(x) if g.wing_ and (z > g.RZ or not g.main_) else -9) - low
        g.DX, g.DZ = door[0], D if door[1] == 'wing' or not g.wing_ else g.ZB
        g.holes, g.doorways, g.levels = [], [], {}
        # the runs of the outer wall that the viewer sees, west to east and north to south
        r = []
        if g.wing_:
            r.append(['z', D, g.XA, g.XB])
            if g.main_ and g.XA > 0:
                r.append(['z', g.ZB, 0, g.XA])
            if g.main_ and g.XB < W:
                r.append(['z', g.ZB, g.XB, W])
            r += [['x', W, 0, D]] if g.XB == W else [['x', g.XB, g.ZB, D]] + ([['x', W, 0, g.ZB]] if g.main_ else [])
        else:
            r += [['z', D, 0, W], ['x', W, 0, D]]
        g.runs = [tuple(q) for q in r]
        S.solid = [[g.cell(x, z) for x in range(W)] for z in range(D)]
        dx, dz = int(g.DX), int(g.DZ) - 1
        g.north = S.north = north if BACK else None
        if g.north is not None:
            S.set_door(int(north), 0, (int(north), 1))
        else:
            S.set_door(dx, dz, (dx, dz - 1))
        g.partitions, g.flush = [], set()

    def cell(g, x, z):
        inside = (lambda x, z: 0 < x < g.W - 1 and 0 < z < g.ZB - 1 or g.wing_ and g.XA < x < g.XB - 1 and (0 if not g.main_ else g.ZB - 2) < z < g.D - 1)
        there = z < g.ZB or g.wing_ and z < g.D and g.XA <= x < g.XB
        return '.' if inside(x, z) else '#' if there else ' '

    # --- inside: floors and walls ---------------------------------------------------------------------------------------
    def wall(g, ax, line, a, b, door=None, look='plaster', tint=(1.05, .95, .80), high=None, wood=None, to=None, flush=False):
        """An inner wall in a row ('z') or a column ('x') of cells, from cell a to cell b; door: the cell of its doorway. Marks the plan, too.
        flush: a wall in the column where the wing begins (line == XA) runs on straight into the wing's west wall, without a step."""
        flush and g.flush.add(line)
        g.partitions.append((ax, line, a, b, door, look, tint, high or g.H, wood or FRAME))       # as high as the outer walls
        for u in range(a, b + 1):
            z, x = (line, u) if ax == 'z' else (u, line)
            g.S.solid[z][x] = '#' if u != door else '.'
        if door is not None:
            g.S.room_door((door, line) if ax == 'z' else (line, door), to or ((door, line + 1) if ax == 'z' else (line + 1, door)))

    def _span(g, walls, i, off):
        """_reach() for the inner wall walls[i], cut where another wall goes on in the same line: two walls in one place are drawn black."""
        ax, line, a, b, door = walls[i][:5]
        u0, u1, p0, p1, fill = g._reach(walls, i, off)
        cut = lambda p, q: g._reach(walls, p, off)[1] if walls[p][4] is not None and walls[p][4] + 1 > g._reach(walls, q, off)[0] else g._reach(walls, q, off)[0]
        for j, w in enumerate(walls):
            if j != i and w[0] == ax and w[1] == line:
                if w[2] in (b, b + 1) and w[3] > b:
                    u1, p1, fill = cut(i, j), False, []
                elif w[3] in (a, a - 1) and w[2] < a:
                    u0, p0 = cut(j, i), False
        return u0, u1, p0, p1, fill

    def _reach(g, walls, i, off):
        """From where to where the inner wall walls[i] is drawn, so that every room is shut: up to the wall it meets, or over the cut front wall.
        Gives (u0, u1, post at u0, post at u1, fillers); fillers: (ax, at, from, to) the pieces missing at the inner corners of an L or a T."""
        ax, line, a, b = walls[i][:4]
        cell = lambda u: g.cell(line, u) if ax == 'x' else g.cell(u, line)
        cross = [w[1] for w in walls if w[0] != ax and w[2] - 1 <= line <= w[3] + 1]
        fill, p0, p1 = [], False, False
        if a == 0:
            u0 = F
        elif any(L in (a - 1, a) for L in cross):
            L = next(L for L in cross if L in (a - 1, a))
            u0 = L + (F if ax == 'z' and L in g.flush else off) - .12
        elif ax == 'z' and a in (g.XA, g.XA + 1) and g.XA > 0:
            u0 = g.XA + (F if line >= g.ZB - 1 else .02)
        else:
            u0, p0 = a + .46, True
        if ax == 'z' and a in (g.XA, g.XA + 1) and g.XA > 0 and line < g.ZB - 1:      # as far as the wing's west wall, which comes up to it
            u0, p0 = g.XA + .02, False
        n = b + 1
        if any(L in (b, n) for L in cross):
            L = next(L for L in cross if L in (b, n))
            u1 = L + (F if ax == 'z' and L in g.flush else off)
        elif cell(n) == ' ':                                   # over the front wall that is cut away
            u1, p1 = n - .02, True
        elif ax == 'x' and line in g.flush and n == g.ZB:
            u1 = g.ZB - .28
        elif ax == 'x' and g.wing_ and g.main_ and line == g.XA and n == g.ZB:      # on into the wing's west wall, which stands a little further west
            u1, p1 = g.ZB - .26, True
            fill.append(('z', u1, g.XA + F - .04, g.XA + off))
        elif ax == 'x' and g.wing_ and g.main_ and g.XA < line < g.XB - 1 and a < g.ZB - 1 and n in (g.ZB, g.ZB + 1) and g.XB < g.W:
            u1 = g.ZB - .28
            fill.append(('z', u1, line + off - .10, g.XB - .02))
        elif cell(n) == '#':
            u1, p1 = (n + 1 if cell(n + 1) == ' ' else n) - .02, True
        else:
            u1, p1 = b + .72, True
        return u0, u1, p0, p1, fill

    def _west(g, walls, off):
        """Where the wing's west wall begins: at the inner wall that stands before it, or at the main house's front."""
        lines = [w[1] + off for w in walls if w[0] == 'z' and w[2] in (g.XA, g.XA + 1) and w[1] < g.ZB - 1]
        return min(lines + [g.ZB - .28])

    def end(g, x, z, high, stone=None, wide=.33):
        wall_end(x, z, high, stone if stone is not None else g.dress in ('stone', 'castle'), wide)

    def inside(g, looks=(), look='plaster', tint=(1.05, .95, .80), posts=True, wood=None):
        """The outer walls as the room sees them. looks: (ax, from, to, look, tint) for stretches of their own, ax 'z' the north wall, 'x' the west wall, 'w' the wing's west wall."""
        H, wood = g.H, wood or FRAME
        with part('in_walls'):
            lines = ([('z', F, 0, g.W), ('x', F, 0, g.ZB if g.XA > 0 or not g.wing_ else g.D - .02)]) if g.main_ else [('z', F, 0, g.XB), ('x', F, 0, g.D - .02)]
            if g.main_ and g.XA > 0:
                lines.append(('w', g.XA + F, g._west(g.partitions, .72), g.D - .02))
            for ax, at, a, b in lines:
                own_ = sorted(q for q in looks if q[0] == ax)
                cuts, u = [], a
                for _, p, q, lk, tn in own_:
                    p, q = max(p, a), min(q, b)
                    if p > u + .02:
                        cuts.append((u, p, look, tint))
                    cuts.append((p, q, lk, tn))
                    u = q
                if u < b - .02:
                    cuts.append((u, b, look, tint))
                for p, q, lk, tn in cuts:
                    n = g.north if ax == 'z' and g.north is not None and p < g.north < q else None
                    gp = ((n - .48, n + .48, 2.08),) if n is not None else ()
                    if lk in stalls.WALLS:
                        stalls.outer('x' if ax == 'w' else ax, at, p, q, H, lk, gp)
                    elif lk == 'log':
                        fa.log_wall('x' if ax == 'w' else ax, at, p, q, 0, H, crossed=False, gaps=tuple((u, v, 0, t) for u, v, t in gp))
                    elif lk == 'fieldstone':
                        k.wall('x' if ax == 'w' else ax, at, p, q, 0, H, gp, thick=.28, mat=M.fieldstone.tinted(*tn))
                    else:
                        k.wall('x' if ax == 'w' else ax, at, p, q, 0, H, gp, look=lk, thick=.28, tint=tn)
                if posts:
                    n = max(1, round((b - a) / 3.4))
                    for i in range(1, n):
                        u = a + (b - a) * i / n
                        if ax == 'z' and g.north is not None and abs(u - g.north) < .72:
                            continue
                        beam(*(((u, 0, at + .05), (u, H, at + .05)) if ax == 'z' else ((at + .05, 0, u), (at + .05, H, u))), .19, .17, M.beam, sag=0)
            if g.north is not None:
                k.doorway('z', F, g.north - .48, g.north + .48, 2.08, 0, M.oak.tinted(.55, .42, .32))
                flat([(g.north - .48, .006, F + .1), (g.north + .48, .006, F + .1), (g.north + .48, .006, -.05), (g.north - .48, .006, -.05)], M.mortar.tinted(.7, .62, .54))
            for ax, _, _, b in lines:                                  # the outer walls end in the open view, too
                m = F - .16
                g.end(*((b - .17, m) if ax == 'z' else ((g.XA if ax == 'w' else 0) + m, b - .15)), H)
            for i, (ax, line, a, b, door, look_, tint_, high, wd) in enumerate(g.partitions):
                at = line + (F if ax == 'x' and line in g.flush else .72)
                u0, u1, p0, p1, fill = g._span(g.partitions, i, .72)
                gaps = ((door + .05, door + .95, 2.04),) if door is not None else ()
                for q, t, v0, v1, gp in [(ax, at, u0, u1, gaps)] + [(*w, ()) for w in fill]:
                    if look_ in stalls.WALLS:
                        stalls.inner(q, t, v0, v1, high, gp, look_)
                    elif look_ == 'fieldstone':
                        k.wall(q, t, v0, v1, 0, high, gaps=gp, mat=M.fieldstone.tinted(*tint_))
                    else:
                        k.wall(q, t, v0, v1, 0, high, gaps=gp, look=look_, tint=tint_)
                if door is not None:
                    k.doorway(ax, at, door + .05, door + .95, 2.04, 0, wd)
                    a0, a1, b0, b1 = door + .02, door + .98, at - .50, at + .30        # under the doorway, where the floors of two rooms may not meet (grass showed there)
                    flat([(a0, -.004, b1), (a1, -.004, b1), (a1, -.004, b0), (a0, -.004, b0)] if ax == 'z' else [(b0, -.004, a1), (b1, -.004, a1), (b1, -.004, a0), (b0, -.004, a0)], M.mortar.tinted(.58, .48, .38))
                for yes, u in ((p0, u0 + .13), (p1, u1 - .15)):
                    if yes:
                        g.end(*((u, at - .13) if ax == 'z' else (at - .13, u)), high, look_ in ('stone', 'fieldstone'), .32)

    def north_door(g, wood=None):
        with part('in_street_door'):                    # (the game opens it)
            door_leaf(g.north - .47, .03, F - .10, .94, 2.04, wood or M.oak.tinted(.72, .60, .50))
        g.S.spill((g.north, .6, .5), 5.5)

    def floor(g, kind, x0, z0, x1, z1, tint=None, h=0.0):
        """'planks', 'boards' (north to south), 'flags', 'tiles', 'bricks', 'earth'. Between faces: g.whole() gives the outer ones."""
        x0, z0 = x0 - (.24 if x0 < 1 else .10), z0 - (.24 if z0 < 1 else .10)       # under the walls' foot, so that no day comes in there
        with part('in_floor'):
            if kind in ('planks', 'boards'):
                planks(x0, z0, x1, z1, h, M.oak.tinted(*(tint or (.74, .58, .45))), .27, along='x' if kind == 'planks' else 'z')
            elif kind == 'marble':                             # squares, pale and dark by turns
                n, m = max(1, round((x1 - x0) / .78)), max(1, round((z1 - z0) / .78))
                a, b = (x1 - x0) / n, (z1 - z0) / m
                for i in range(n):
                    for j in range(m):
                        w = R.uniform(.93, 1.05)
                        flat([(x0 + i * a, h, z0 + (j + 1) * b), (x0 + (i + 1) * a, h, z0 + (j + 1) * b), (x0 + (i + 1) * a, h, z0 + j * b), (x0 + i * a, h, z0 + j * b)], M.marble.tinted(*[v * w * (1 if (i + j) % 2 else .42) for v in (tint or (.85, .80, .72))]))
            elif kind == 'earth':
                flat([(x0, h, z1), (x1, h, z1), (x1, h, z0), (x0, h, z0)], M.dirt.tinted(*(tint or (1, .9, .8))))
            else:
                flags(x0, z0, x1, z1, h, {'flags': M.mortar.tinted(*(tint or (.80, .69, .56))), 'tiles': M.terracotta.tinted(*(tint or (1.02, .86, .74))), 'bricks': M.brick_paving.tinted(*(tint or (1, .9, .8)))}[kind],
                      {'flags': (.68, .56), 'tiles': (.60, .60), 'bricks': (.42, .30)}[kind])

    def light(g, *spots):
        """(x, z, power): what the walls throw back."""
        with part('in_props'):
            for x, z, power in spots:
                lamp('B', (x, 2.2, z), power, CANDLE, .9, note=False)

    # --- outside ----------------------------------------------------------------------------------------------------------
    def nook(g, y0, y1, mat, back=.09, wide=.17):
        """The inner corners of an L-shaped house: a post behind the joint of the two walls, or a slit of lamplight shows there."""
        if g.wing_ and g.main_ and g.ZB < g.D:
            for x, s in ((g.XB, -1), (g.XA, 1)):
                if 0 < x < g.W:
                    beam((x + s * back, y0, g.ZB - back), (x + s * back, y1, g.ZB - back), wide, wide, mat, sag=0)

    def hole(g, ax, at, mid, w=1.0, level=.9, curtain=.2, low=1.02, high=.98, shutters=True, bars=(2, 3)):
        """A window: set into stone with a timber over it and painted shutters, or between the timbers."""
        window(ax, at + .055, mid, low, w, high, level=level, curtain=curtain, wood=M.oak.tinted(.62, .52, .42), bars=bars)
        put = k.spots(ax, at)
        if g.dress == 'stone':
            beam(put(mid - w / 2 - .26, low + high + .13, .03), put(mid + w / 2 + .26, low + high + .13, .03), .16, .17, M.beam, sag=0)
            beam(put(mid - w / 2 - .12, low - .07, .07), put(mid + w / 2 + .12, low - .07, .07), .18, .10, M.mortar.tinted(1.0, .93, .82), sag=0)
        if g.dress == 'lime':
            beam(put(mid - w / 2 - .24, low + high + .16, -.03), put(mid + w / 2 + .24, low + high + .16, -.03), .15, .17, M.beam, sag=0)      # over the window: no slit of light above its head
        if shutters and g.shutter:
            col = M.oak.tinted(*g.shutter)
            for s in (-1, 1):
                for i in range(2):
                    u, q = mid + s * (w / 2 + .17 + i * .155), (.148, high - .02, .035)
                    obox(put(u, low + high / 2, .085), q if ax == 'z' else (q[2], q[1], q[0]), col, grain='h')
                for y in (low + .2, low + high - .2):
                    beam(put(mid + s * (w / 2 + .10), y, .11), put(mid + s * (w / 2 + .40), y, .11), .03, .07, M.oak.tinted(*[v * .8 for v in g.shutter]), sag=0)
        lamp('B', put(mid, 1.45, .6), 6, CANDLE, .35, note=False)

    def front(g, windows=(), door_wood=(.72, .60, .50), hood=True, corners=True, door_w=1.0, open_=()):
        """The outer walls. windows: (ax, at, middle, width, level, curtain, {more}). open_: (ax, at, from, to, low, high) places without a wall (a shop's hatch, an open workshop)."""
        S, H, D, SILL = g.S, g.H, g.D, M.oak.tinted(.42, .36, .32)
        d0, d1 = g.DX - door_w / 2, g.DX + door_w / 2
        if g.north is not None:                                         # no door here: the wall runs through, with a window in its place
            g.north_door(M.oak.tinted(*door_wood))
            d0 = d1 = -9
            if g.S.info.get('front_window', True):
                windows = tuple(windows) + (('z', g.DZ, g.DX, 1.0, 1.0, .1),)
        runs = []
        for ax, at, a, b in g.runs:
            if d0 > 0 and ax == 'z' and at == g.DZ and a < g.DX < b:
                runs += [(ax, at, a, d0), (ax, at, d1, b)]
            else:
                runs.append((ax, at, a, b))
        wall = lambda ax, at, a, b, y, high, size=(.46, .25), depth=.055: stones((a, y, at) if ax == 'z' else (at, y, b), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, high, g.stone, size, depth)
        gaps_of = lambda ax, at, a, b: tuple((m - w / 2 - .06, m + w / 2 + .06, q.get('low', 1.02) - .05, q.get('low', 1.02) + q.get('high', .98) + .05) for x, t, m, w, _, _, q in full if x == ax and t == at and a <= m <= b)
        full = [(*q[:6], q[6] if len(q) > 6 else {}) for q in windows]
        with part('stub'):
            for ax, at, a, b in runs:
                wall(ax, at, a, b, -.1, .40)
                beam(*(((a, .35, at - .15), (b, .35, at - .15)) if ax == 'z' else ((at - .15, .35, a), (at - .15, .35, b))), .34, .1, SILL)
        with part('front_wall'):
            for ax, at, a, b in runs:
                bare = [q for q in open_ if q[0] == ax and q[1] == at and a <= q[2] and q[3] <= b + .01]
                spans, u = [], a
                for q in sorted(bare, key=lambda q: q[2]):
                    spans.append((u, q[2], H))
                    if q[4] > .5:
                        spans.append((q[2], q[3], q[4]))
                    u = q[3]
                spans.append((u, b, H))
                for p, q, top in spans:
                    if q - p < .08:
                        continue
                    if g.dress == 'stone':
                        wall(ax, at, p, q, .38, top - .36)
                        ring = [(p, 0, at - .05), (q, 0, at - .05), (q, top, at - .05), (p, top, at - .05)] if ax == 'z' else [(at - .05, 0, q), (at - .05, 0, p), (at - .05, top, p), (at - .05, top, q)]
                        flat(ring, EARTH)
                    elif g.dress == 'lime':
                        if top < H:
                            wall(ax, at - .02, p, q, .38, top - .38)
                            continue
                        wall(ax, at - .02, p, q, .38, .64)
                        fa.lime_wall(ax, at - .04, p, q, 1.02, H, wall=g.lime, gaps=gaps_of(ax, at, p, q))
                    elif g.dress == 'log':
                        fa.log_wall(ax, at - .04, p, q, .40, top, **({'wood': g.wood} if g.wood else {}), gaps=gaps_of(ax, at, p, q))
                    else:
                        fa.board_wall(ax, at - .02, p, q, .38, top, wood=g.wood, gaps=gaps_of(ax, at, p, q), rails=(H - .1,) if top == H else ())
                for q in bare:
                    p0, p1, lo, hi = q[2:]
                    put, dim = k.spots(ax, at), M.oak.tinted(.44, .32, .24)        # what one sees through it while the house is shut: a warm dim room, not the lawn behind
                    for ring in ([put(p0, lo, -1.1), put(p1, lo, -1.1), put(p1, hi, -1.1), put(p0, hi, -1.1)], [put(p0, lo, 0), put(p1, lo, 0), put(p1, lo, -1.1), put(p0, lo, -1.1)],
                                 [put(p0, lo, 0), put(p0, lo, -1.1), put(p0, hi, -1.1), put(p0, hi, 0)], [put(p1, lo, -1.1), put(p1, lo, 0), put(p1, hi, 0), put(p1, hi, -1.1)]):
                        flat(ring if ax == 'z' else ring[::-1], dim)
                    lamp('B', put((p0 + p1) / 2, (lo + hi) / 2 + .1, -.55), 38, CANDLE, .3, note=False)
                    if hi < H - .05:
                        fa.lime_wall(ax, at - .04, p0, p1, hi, H, wall=g.lime, timbers=False)
                        beam(*(((p0 - .1, hi + .06, at), (p1 + .1, hi + .06, at)) if ax == 'z' else ((at, hi + .06, p0 - .1), (at, hi + .06, p1 + .1))), .22, .20, M.beam, sag=.01)
            if g.dress == 'stone':
                for x, z in {(g.XB, g.D) if g.wing_ else (g.W, g.D), (g.W, g.ZB if g.XB != g.W else g.D) if g.main_ else (g.XB, g.D)}:
                    for i in range(int((H - .02) / .285)):
                        w = (.40, .26)[i % 2]
                        stone_block(x - w, .0 + i * .285, z - (.26, .40)[i % 2], x + .06, .275 + i * .285, z + .06, M.mortar.tinted(1.0, .93, .82), (.5, .3), .012)
                if d0 > 0:
                    stones((d0, g.DH + .04, g.DZ), (1, 0, 0), (0, 1, 0), door_w, H - g.DH - .04, g.stone, (.4, .2), .05)
            elif d0 > 0:
                fa.lime_wall('z', g.DZ - .04, d0, d1, g.DH + .04, H, wall=g.lime, timbers=False) if g.dress == 'lime' else fa.board_wall('z', g.DZ - .02, d0, d1, g.DH + .04, H, wood=g.wood)
                for u in (d0 - .02, d1 + .02):
                    beam((u, -.05, g.DZ), (u, g.DH + .08, g.DZ), .17, .19, BEAM, sag=0)
            if d0 > 0:
                beam((d0 - .16, g.DH + .06, g.DZ + .02), (d1 + .16, g.DH + .06, g.DZ + .02), .18, .18, BEAM, sag=0)
            g.nook(-.1, H, *((M.mortar.tinted(.5, .47, .42), .12) if g.dress == 'stone' else (M.beam, .07)))
            for ax, at, m, w, lv, cu, q in full:
                g.hole(ax, at, m, w, lv, cu, **q)
        g.below = [(ax, at, m, min(w, 1.05)) for ax, at, m, w, *_ in full] + ([('z', g.DZ, g.DX, .95)] if d0 > 0 else [])
        if d0 < 0:
            return
        with part('front_door'):
            if door_w > 1.4:
                fa.great_door(d0, d1, g.DZ + .02, g.DH)
            else:
                door_leaf(d0, .03, g.DZ, door_w, 2.16, M.oak.tinted(*door_wood))
        with part('base'):
            o.steps(d0 - .22, d1 + .22, g.DZ, .05, 1, .55)
            for i in range(max(0, round((D + 4 - g.DZ) / .42))):
                rock((g.DX + math.sin(i * 1.3) * .30, -.10, g.DZ + .85 + i * .42), (R.uniform(.45, .7), .10, R.uniform(.38, .5)), M.mortar.tinted(.8, .74, .66))
        if hood:
            DX, z = g.DX, g.DZ
            with part('front_wall'):
                for q in (-1, 1):
                    beam((DX + q * .86, 2.27, z), (DX + q * .86, 2.27, z + .92), .12, .13, M.beam, sag=0)
                    beam((DX + q * .86, 1.55, z + .06), (DX + q * .86, 2.22, z + .76), .10, .11, M.beam)
                beam((DX - 1.0, 2.30, z + .88), (DX + 1.0, 2.30, z + .88), .12, .12, M.beam, sag=0)
                flat([(DX - 1.08, 2.80, z), (DX + 1.08, 2.80, z), (DX + 1.08, 2.28, z + 1.0), (DX - 1.08, 2.28, z + 1.0)], M.beam)
                flat([(DX + 1.02, 2.3, z), (DX + 1.02, 2.3, z + 1.0), (DX + 1.02, 2.88, z)], fa.BOARD)
                c.lantern(S, DX + .92, 1.55, z + .30, 70, 1.2, hang=.35)
            g.lay(DX - 1.12, DX + 1.12, (2.94, z - .02), (2.36, z + 1.10), 'front_wall', sag=0)
        S.spill((g.DX, .5, g.DZ - .5), 5.5)

    def _gable(g, ax, at, a, b, top, mid, tie=2.05, level=.85, win=(1.05, 1.0)):
        if g.gable == 'framed':
            fa.framed(ax, at, a, b, g.B, top, mid, min(tie, top(mid) - g.B - .7), wall=g.lime)
        elif g.gable == 'stone':
            put = k.spots(ax, at)
            n = max(4, round((b - a) / .4))
            us = [a + (b - a) * i / n for i in range(n + 1)]
            y, rows = g.B, max(3, round((top(mid) - g.B) / .30))
            step = (top(mid) - g.B) / rows
            for i in range(rows):
                lo, hi = g.B + i * step, g.B + (i + 1) * step
                in_ = [a + (b - a) * j / 80 for j in range(81) if top(a + (b - a) * j / 80) > (lo + hi) / 2]
                if in_:
                    p, q = in_[0], in_[-1]
                    stones(put(p, lo) if ax == 'z' else put(q, lo), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), q - p, step, g.stone, (.46, step), .05, mortar=k.DARK)
            ring = [put(a, g.B, -.04), put(b, g.B, -.04), put(b, top(b), -.04), put(mid, top(mid), -.04), put(a, top(a), -.04)]
            flat(ring if ax == 'z' else ring[::-1], EARTH)
        else:
            fa.boards(ax, at, a, b, g.B, top, mid, min(tie, top(mid) - g.B - .7))
        if win:
            window(ax, at + .05, mid, g.B + (.82 if ax == 'z' else .70), *win, level=level, curtain=.25, wood=M.oak.tinted(.62, .52, .42))

    def band(g, up_windows=()):
        """The outer walls from the floor upstairs to the eaves."""
        for ax, at, a, b in g.runs:
            gaps = tuple((m - w / 2 - .06, m + w / 2 + .06, g.H + .70, g.H + .80 + q) for x, t, m, w, q in up_windows if x == ax and t == at and a <= m <= b)
            if g.knee and g.dress == 'log':
                fa.log_wall(ax, at - .04, a, b, g.H, g.B + .05, **({'wood': g.wood} if g.wood else {}), gaps=gaps)
            elif g.knee and g.gable == 'stone':
                stones((a, g.H, at) if ax == 'z' else (at, g.H, b), (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 1, 0), b - a, g.B - g.H + .05, g.stone, (.46, .28), .055)
                put = k.spots(ax, at)
                ring = [put(a, g.H, -.05), put(b, g.H, -.05), put(b, g.B + .05, -.05), put(a, g.B + .05, -.05)]
                flat(ring if ax == 'z' else ring[::-1], EARTH)
            elif g.knee and g.gable == 'boards':
                fa.board_wall(ax, at - .02, a, b, g.H, g.B + .05, wood=g.wood, gaps=gaps)
            else:
                fa.lime_wall(ax, at - .04, a, b, g.H, g.B + .05, wall=g.lime, gaps=gaps)
            beam(*(((a - .06, g.H + .02, at + .04), (b + .06, g.H + .02, at + .04)) if ax == 'z' else ((at + .04, g.H + .02, a - .06), (at + .04, g.H + .02, b + .06))), .20, .22, M.beam, sag=0)

    def roofs(g, dormers=(), chimneys=(), win=(1.05, 1.0), side=(.95, 1.0), smoke=0, up_windows=()):
        """dormers: (middle, 'main' or 'wing', how far down the slope: the wall it stands on). chimneys: (x0, z0, x1, z1)."""
        S, W, H, lay, cap = g.S, g.W, g.H, g.lay, g.cap
        BOARD = fa.BOARD if g.gable == 'boards' else g.lime
        if g.B > g.H:                                                    # the outer walls above the floor. up_windows: (ax, at, middle, width, height)
            with part('up_front'):
                g.band(up_windows)
                for ax, at, m, w, q in up_windows:
                    window(ax, at + .02, m, H + .75, w, q, level=.7, curtain=.25, wood=M.oak.tinted(.62, .52, .42))
        with part('up_front'):
            if g.wing_:
                g._gable('z', g.GZ, g.XA - .02, g.XB + .02, lambda x: g.over(x) - .10, g.RX, win=win)
                flat([(g.XB, H - .05, g.GZ), (g.XB, H - .05, g.ZB), (g.XB, g.over(g.XB) - .05, g.ZB), (g.XB, g.over(g.XB) - .05, g.GZ)], BOARD)
                flat([(g.XA + .02, H - .1, g.ZB), (g.XA + .02, H - .1, g.D), (g.XA + .02, g.over(g.XA) - .05, g.D), (g.XA + .02, g.over(g.XA) - .05, g.ZB)], BOARD)
                if not g.main_:
                    flat([(g.XB, H - .1, .02), (g.XA, H - .1, .02), (g.RX, g.WTOP - .12, .02)], BOARD)
            if g.main_:
                g._gable('x', W, 0, g.ZB + .02, lambda z: g.main(z) - .10, g.RZ, tie=2.10, level=.6, win=side)
                flat([(W, H - .1, .02), (0, H - .1, .02), (0, g.main(0), .02), (W, g.main(0), .02)], BOARD)
                flat([(.02, H - .1, 0), (.02, H - .1, g.ZB), (.02, g.main(g.ZB) - .1, g.ZB), (.02, g.TOP - .12, g.RZ), (.02, g.main(0) - .1, 0)], BOARD)
        TOP, FOOT, WTOP, RX, RZ, HALF = g.TOP, g.FOOT, g.WTOP, g.RX, g.RZ, g.HALF
        if g.main_:
            lay(-.40, W + .38, (TOP, RZ), (FOOT, g.ZB + .48), 'roof_1', hidden=lambda x, t: g.wing_ and abs(x - RX) < HALF and g.over(x) > TOP + (FOOT - TOP) * t + .10)
            lay(-.40, W + .38, (TOP, RZ), (g.BE, -.45), 'roof_1', seg=1.2)
            with part('roof_1'):
                cap((-.45, TOP + .06, RZ), (W + .42, TOP + .06, RZ), .20)
                flat([(-.4, TOP - .05, RZ), (W + .35, TOP - .05, RZ), (W + .35, g.BE - .05, -.45), (-.4, g.BE - .05, -.45)], g.sheet)
                flat([(-.3, TOP - .18, RZ), (W + .25, TOP - .18, RZ), (W + .25, FOOT + .02, g.ZB + .2), (-.3, FOOT + .02, g.ZB + .2)][::-1], M.beam)
                for z, h in ((g.ZB + .48, FOOT), (-.45, g.BE)):
                    g._verge((W + .34, h + .02, z), (W + .34, TOP + .02, RZ))
        if g.wing_:
            z0 = RZ - .1 if g.main_ else -.40
            lay(z0, g.GZ + .42, (WTOP, RX), (FOOT, RX + HALF), 'roof_0', axis='z', sag=.04, hidden=lambda z, t: g.main(z) > WTOP + (FOOT - WTOP) * t + .10)
            with part('roof_0'):
                cap((RX, WTOP + .06, (RZ + .8) if g.main_ else -.42), (RX, WTOP + .06, g.GZ + .46), .19)
                flat([(RX, WTOP, z0), (RX, WTOP, g.GZ + .4), (RX - HALF, FOOT, g.GZ + .4), (RX - HALF, FOOT, z0)][::-1], g.sheet)
                low = .24 if g.thatched else .07                      # (the thatch sags: the boards under it lie deeper)
                flat([(RX, WTOP - .1 - low * .5, z0), (RX, WTOP - .1 - low * .5, g.GZ), (RX + HALF - .03, FOOT - low, g.GZ), (RX + HALF - .03, FOOT - low, g.ZB + .40 if g.main_ and g.XB == W else z0)], M.beam)      # (a wing at the east end: its sheet begins in the valley, or it hangs out beside the gable)
                for s in (-1, 1):
                    g._verge((RX + s * HALF, FOOT + .02, g.GZ + .36), (RX, WTOP + .02, g.GZ + .36))
        for u, on, v in dormers:
            g._dormer(u, on, v)
        with part('roof_0' if g.wing_ else 'roof_1'):
            for x0, z0, x1, z1 in chimneys:
                mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
                y = max(g.main(mz) if g.main_ else 0, g.over(mx) if g.wing_ and mz > g.RZ else 0)
                top = max(y + 1.25, min((TOP if g.main_ else WTOP) + .55, y + 2.4))
                stone_block(x0, H, z0, x1, top, z1, g.stone, (.36, .22), .05)
                o.chimney(x0, z0, x1, z1, top - .1, top + .15)
        if chimneys:
            x0, z0, x1, z1 = chimneys[smoke]
            S.fx('chimney_smoke', ((x0 + x1) / 2, top + .7, (z0 + z1) / 2))
            g.smoke = ((x0 + x1) / 2, top + .6, (z0 + z1) / 2)

    def _verge(g, p, q):
        fa.verge(p, q, .13) if g.thatched else beam((p[0], p[1] - .02, p[2]), q, .09, .27, BEAM, sag=.02)

    def _dormer(g, u, on, v, w=.82):
        BOARD, wood = fa.BOARD if g.gable == 'boards' else g.lime, M.oak.tinted(.62, .52, .42)
        with part('up_front'):
            if on == 'main':
                y = g.main(v)
                flat([(u - w, y, v), (u + w, y, v), (u + w, y + .92, v), (u, y + 1.55, v), (u - w, y + .92, v)], BOARD)
                window('z', v, u, y + .22, .85, .72, bars=(2, 2), level=.6, curtain=.3, wood=wood)
                flat([(u + w, y, v), (u + w, y + .92, v - .95), (u + w, y + .92, v)], BOARD)
            else:
                y = g.over(v)
                flat([(v, y, u + w), (v, y, u - w), (v, y + .92, u - w), (v, y + 1.55, u), (v, y + .92, u + w)], BOARD)
                window('x', v, u, y + .22, .85, .72, bars=(2, 2), level=.6, curtain=.3, wood=wood)
                flat([(v - .95, y + .92, u + w), (v, y, u + w), (v, y + .92, u + w)], BOARD)
        name = 'roof_1' if on == 'main' or not g.wing_ else 'roof_0'
        if on == 'main':
            g.lay(v - 1.7, v + .30, (y + 1.72, u), (y + .72, u + 1.08), name, axis='z', sag=0, thick=.14, seg=.5)
            with part(name):
                g.cap((u, y + 1.76, v - 1.7), (u, y + 1.76, v + .32), .12)
                flat([(u, y + 1.70, v - 1.7), (u, y + 1.70, v + .24), (u - 1.08, y + .70, v + .24), (u - 1.08, y + .70, v - 1.7)][::-1], g.sheet)
                for s in (-1, 1):
                    fa.verge((u + s * 1.05, y + .76, v + .24), (u, y + 1.74, v + .24), .08) if g.thatched else beam((u + s * 1.05, y + .74, v + .24), (u, y + 1.74, v + .24), .08, .18, BEAM, sag=0)
        else:
            g.lay(v - 1.7, v + .30, (y + 1.72, u), (y + .72, u + 1.08), name, sag=0, thick=.14, seg=.5)
            with part(name):
                g.cap((v - 1.7, y + 1.76, u), (v + .32, y + 1.76, u), .12)
                flat([(v - 1.7, y + 1.70, u), (v + .24, y + 1.70, u), (v + .24, y + .70, u - 1.08), (v - 1.7, y + .70, u - 1.08)], g.sheet)
                for s in (-1, 1):
                    beam((v + .24, y + .74, u + s * 1.05), (v + .24, y + 1.74, u), .08, .18, BEAM, sag=0)

    # --- the stair and the attic --------------------------------------------------------------------------------------------
    def stair(g):
        """The corner stair of the taverns, lowered as in the farmhouse, in the north-west corner. Under a sloping roof it begins at the north wall and climbs along the west
        wall towards the ridge: the other way round it came out under the eaves, and it and the hero stood through the roof (the owner, 30 December). HEAD: the least room over a head."""
        S = g.S
        g.T = T = building('farmhouse_yard').T
        g.turned = not isinstance(g, Fort) and g.ZB > 0     # (a gable to the street: the roof rises from the west wall, the stair climbs east along the north wall)
        if not g.turned:
            S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
            S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
            if not isinstance(g, Fort):
                roof = lambda x, z: max(g.main(z), g.over(x)) - .30
                way = [(i * T.UP, F + .45) for i in (7, 9)] + [(i * T.UP, T.SX + T.GO * (i - 9)) for i in range(10, 16)] + [(15 * T.UP, 2.7)]
                S.info['head'] = round(min(roof(x, F + .45) - h for h, x in way), 2)
            return T.stair(S)
        S.stairs([(1, 0), (0, 0), (0, 1)], (2, 0), (0, 2), 'W', 'S')
        S.floors[0]['stairs'].update({'foot_in': [2, 1], 'landing_in': [1, 2]})
        mirrored(lambda: T.stair(S))
        roof = lambda x, z: max(g.main(z), g.over(x)) - .30                              # its underside
        way = [(F + .45, i * T.UP, F + .45) for i in (7, 9)] + [(F + .45, i * T.UP, T.SX + T.GO * (i - 9)) for i in range(10, 16)] + [(F + .45, 15 * T.UP, 2.7)]
        S.info['head'] = round(min(roof(x, z) - h for x, h, z in way), 2)

    def attic(g, walls=(), looks=(), tint=(1.08, .96, .80), boards=(1.12, .92, .72), high=None, eaves=True):
        """The rooms under the roof, as in the farmhouse, the walls come down with the slope, as in the taverns. walls: like wall(): (ax, line, from, to, door, tint).
        looks: (ax, from, to, tint) for stretches of the outer walls. Gives back the floor's height."""
        S, T, U, W, D, ZB = g.S, g.T, g.H, g.W, g.D, g.ZB
        high = high or 2.30
        E = W - .28
        ends = lambda z: (F, E) if z < ZB - .25 else (g.XA + (F if g.XA > 0 or True else 0), (g.XB if g.XB < W else W) - .28)
        reach = lambda x, z: high if isinstance(g, Fort) or g.B - g.H > 1.5 else max(.34, min(high, S.roof_at(x, z) - U - .15))      # as high as the roof lets it be; the slates over the eaves close the rest
        dark, wood = M.beam, M.oak.tinted(.80, .66, .54)
        mat = M.planks_old.tinted(*boards)
        x9, z9 = T.SX + T.GO * 6, T.SZ + T.GO * 5
        turned = g.turned                                # (see stair())
        if turned:
            x9, z9 = z9, x9
        hole = lambda x, z: x < x9 and z < T.SZ or x < T.SX and z < z9
        solid = [[g.cell(x, z) for x in range(W)] for z in range(D)]
        for x, z in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0) if turned else (0, 2)):
            solid[z][x] = '#'

        def run_(ax, at, a, b, lime, gap=None, step=.3):
            put = k.spots(ax, at)
            top = (lambda u: reach(at, u)) if ax == 'x' else (lambda u: reach(u, at))
            core.SLABS.append([1, ax, at + .08, a, b, .16, high, [[*gap, 1.98]] if gap else [], [round(top(a + (b - a) * i / 40), 2) for i in range(41)]])
            n = max(1, round((b - a) / step))
            us = [a + (b - a) * i / n for i in range(n + 1)]
            if gap:
                us = sorted([u for u in us if not gap[0] - .05 < u < gap[1] + .05] + list(gap))
            for p, q in zip(us, us[1:]):
                low = U + 1.98 if gap and p >= gap[0] - .01 and q <= gap[1] + .01 else U
                if low < U + min(top(p), top(q)):
                    ring = [put(p, low, .08), put(q, low, .08), put(q, U + top(q), .08), put(p, U + top(p), .08)]
                    flat(ring if ax == 'z' else ring[::-1], lime)
                beam(put(p, U + top(p) + .04), put(q, U + top(q) + .04), .20, .15, dark, sag=0)
            for p, q in (((a, gap[0]), (gap[1], b)) if gap else ((a, b),)):
                beam(put(p, U + .09, .02), put(q, U + .09, .02), .16, .17, dark, sag=0)
            m = max(1, round((b - a) / 1.7))
            for i in range(m + 1):
                u = a + (b - a) * i / m
                if not (gap and gap[0] - .15 < u < gap[1] + .15):
                    beam(put(u, U, .02), put(u, U + top(u), .02), .15, .15, dark, sag=0)
            if gap:
                for u in (gap[0] - .03, gap[1] + .03):
                    beam(put(u, U), put(u, U + 2.0), .16, .16, wood, sag=0)
                beam(put(gap[0] - .13, U + 2.04), put(gap[1] + .13, U + 2.04), .21, .14, wood, sag=0)
        with part('up_in_room'):
            blocks = []
            if g.main_:
                blocks.append((F, F, E, ZB - .25 if g.wing_ else D - .1))
            if g.wing_:
                blocks.append((g.XA + F, (ZB - .25) if g.main_ else F, g.XB - .28, D - .1))
            under = M.planks_old.tinted(.30, .25, .20)
            for i, (x0, z0, x1, z1) in enumerate(blocks):
                planks(x0, z0, x1, z1, U + .02, mat, .34, under=False, skip=hole if i == 0 else None)
            x0, z0, x1, z1 = blocks[0]
            for q in ((x9, F, x1, T.SZ), (T.SX, T.SZ, x1, z9), (F, z9, x1, z1)) + tuple(blocks[1:]):
                flat([(q[0], U - .06, q[3]), (q[2], U - .06, q[3]), (q[2], U - .06, q[1]), (q[0], U - .06, q[1])], under)
            outer = [('z', F - .10, 0, W if g.main_ else g.XB), ('x', F - .10, .1, ZB - .1 if g.main_ and (g.XA > 0 or not g.wing_) else D - .1)]
            if g.main_ and g.XA > 0:
                outer.append(('w', g.XA + F - .10, g._west(walls, .62), D - .1))
            for ax, at, a, b in outer:
                u = a
                for _, p, q, tn in sorted(q for q in looks if q[0] == ax):
                    if p > u + .05:
                        run_('x' if ax == 'w' else ax, at, u, p, M.plaster.tinted(*tint))
                    run_('x' if ax == 'w' else ax, at, max(p, a), min(q, b), M.plaster.tinted(*tn))
                    u = min(q, b)
                if u < b - .05:
                    run_('x' if ax == 'w' else ax, at, u, b, M.plaster.tinted(*tint))
            ways = set()
            for i, (ax, line, a, b, door, tn) in enumerate(walls):
                at = line + .62
                u0, u1, _, p1, fill = g._span(walls, i, .62)
                run_(ax, at, u0, u1 - (.02 if p1 else 0), M.plaster.tinted(*tn), (door + .04, door + .94) if door is not None else None)
                for q, t, v0, v1 in fill:
                    run_(q, t, v0, v1 - .08, M.plaster.tinted(*tn))
                for u in range(a, b + 1):
                    z, x = (line, u) if ax == 'z' else (u, line)
                    solid[z][x] = '.' if u == door or (x, z) in ways else '#'
                    if u == door:
                        ways.add((x, z))  # (the next piece of the same line begins on this cell: dance_hall)
                if door is not None:
                    S.room_door((door, line) if ax == 'z' else (line, door), (door, line + 1) if ax == 'z' else (line + 1, door), floor=1)
            # the cut outer wall
            BOARD = fa.BOARD
            for ax, at, a, b in g.runs if not isinstance(g, Fort) else ():
                p, q = ((a, at - .10), (b, at - .10)) if ax == 'z' else ((at - .12, b), (at - .12, a))
                y = g.B - U if g.knee else .20
                g.knee or beam((p[0], U + .10, p[1]), (q[0], U + .10, q[1]), .24, .34, BOARD, sag=0)
                beam((p[0], U + y + .10, p[1]), (q[0], U + y + .10, q[1]), .28, .09, dark, sag=0)
            g.knee and g.band()
            y0 = U - 2.0                                  # the stairhead
            for q in ([(F, y0, z9), (x9, y0, z9), (x9, y0, F), (F, y0, F)], [(F, y0, F), (x9, y0, F), (x9, U - .02, F), (F, U - .02, F)], [(F, y0, z9), (F, y0, F), (F, U - .02, F), (F, U - .02, z9)]):
                flat(q, M.planks_old.tinted(.34, .28, .24))
            mirrored(lambda: T.steps(6)) if turned else T.steps(6)
            way = [(T.SX + .06, z9), (T.SX + .06, T.SZ + .06), (x9 + .06, T.SZ + .06), (x9 + .06, F + .05)] if turned else [(x9, T.SZ + .06), (T.SX + .06, T.SZ + .06), (T.SX + .06, z9 + .06), (F + .05, z9 + .06)]
            for a, b in zip(way, way[1:]):
                beam((a[0], U + .98, a[1]), (b[0], U + .98, b[1]), .08, .08, M.table, sag=0)
                beam((a[0], U + .06, a[1]), (b[0], U + .06, b[1]), .10, .12, dark, sag=0)
                m = max(2, round(math.dist(a, b) / .24))
                for i in range(m + 1):
                    x, z = a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m
                    beam((x, U + .05, z), (x, U + (1.10 if i in (0, m) else .96), z), *((.11, .11) if i in (0, m) else (.04, .04)), wood, sag=0)
        if eaves:                                         # the roof over the eaves stays in the picture
            e1, e2 = (g.TOP - g.FOOT) / (g.RZ + .48) if g.main_ else 1, (g.WTOP - g.FOOT) / g.HALF if g.wing_ else 1
            if g.main_:
                for a, b in ([(-.4, g.XA - .45)] if g.wing_ and g.XA > 0 else []) + ([(g.XB + .45, W + .38)] if g.wing_ and g.XB < W else []) + ([(-.4, W + .38)] if not g.wing_ else []):
                    g.lay(a, b, (g.FOOT + .52, ZB + .48 - .52 / e1), (g.FOOT, ZB + .48), 'up_in_room', sag=.03)
            if g.wing_:
                g.lay((ZB + .35) if g.main_ else -.4, g.GZ + .42, (g.FOOT + .52, g.RX + g.HALF - .52 / e2), (g.FOOT, g.RX + g.HALF), 'up_in_room', axis='z', sag=.02)
        S.floors[1]['solid'] = [''.join(r) for r in solid]
        g.reach = reach
        return U + .02

    def preview(g, props=()):
        """What the game adds, for pictures only: (model, x, h, z) on the tables, smoke."""
        with part('in_props'):
            for i, x, h, z in props:
                place(i, x, h, z, R.uniform(0, 360))
        if hasattr(g, 'smoke'):
            with part('roof_preview'):
                c.painted_smoke(*g.smoke, 4.5)


class Fort(House):
    """The approved castles' walls and flat roofs over the same plan: cut stone, slits, lancets, buttresses, battlements; nothing on the roof but chimneys (the owner, 27 December).
    tops: how high the roof of the main house and of the wing lies (one storey: just above the ceiling)."""
    def __init__(g, S, W, D, ash, tops=(3.0, 3.0), **kw):
        super().__init__(S, W, D, wall='castle', stone=ash, roof='slate', **kw)
        g.ash, g.tops = ash, tops
        g.main, g.over = lambda z: 99, lambda x: 99
        g.LOW = g.H + .25

    def outside(g, slits=(), lancets=(), piers=(), upper=(), door_wood=(.62, .48, .38), big=(.80, .42)):
        """slits, lancets, piers: (ax, at, middle), as in g.runs. upper: slits of the upper floor."""
        S, ash, runs = g.S, g.ash, []
        pick = lambda spots, ax, at, a, b: tuple(m for x, t, m in spots if x == ax and t == at and a <= m <= b)
        for ax, at, a, b in g.runs:
            wing = g.wing_ and (ax == 'z' and at == g.D or ax == 'x' and a >= g.ZB)
            top = g.tops[1 if wing or not g.main_ else 0]
            q = dict(ax=ax, at=at, a=a, b=b, slits=pick(slits, ax, at, a, b), piers=pick(piers, ax, at, a, b), lancets=pick(lancets, ax, at, a, b))
            if top > g.H + 1:
                q['top'] = top
            runs.append(q)
        if g.north is not None:                                         # the street lies to the north: a slit where the gate would be
            for q in runs:
                if q['ax'] == 'z' and q['at'] == g.DZ and q['a'] < g.DX < q['b']:
                    q['slits'] = tuple(q['slits']) + (g.DX,)
        k.shell(runs, g.H, ash, gate=(g.DX, g.DZ) if g.north is None else None, big=big)
        z, m = g.DZ, g.DX
        with part('front_wall'):
            for ax, at, a, b in g.runs:
                wing = g.wing_ and (ax == 'z' and at == g.D or ax == 'x' and a >= g.ZB)
                if g.tops[1 if wing or not g.main_ else 0] <= g.H + 1:
                    k.face(ax, at - .02, a, b, g.H, g.tops[1 if wing or not g.main_ else 0] - .05, ash, big, .05)
            if g.north is None:
                k.face('z', z - .02, m - .76, m + .76, 2.42, g.H, ash, (.5, .3), .05)
                for s in (-1, 1):
                    for i in range(5):
                        obox((m + s * .66, .20 + i * .40, z + .02), (.34 + .07 * (i % 2), .385, .34), k.PALE)
                k.arch('z', z + .10, m, 1.92, .52, n=9, w=.28, d=.34)
            g.nook(-.1, g.H, M.mortar.tinted(.42, .42, .42), .12)
            for x, zz in {(g.XB, g.D) if g.wing_ else (g.W, g.D), (g.W, g.ZB if g.XB != g.W else g.D)}:
                k.corner(x + .05, zz + .05, 0, g.H)
            c.lantern(S, m + .98, 1.62, z + .34, 70, 1.2, hang=.35)
        if g.north is not None:
            g.north_door(M.oak.tinted(*door_wood))
        with part('up_front'):
            for ax, at, u in upper:
                k.slit(ax, at, u, g.H + 1.15, 1.0, level=.75)
        if g.north is not None:
            return
        with part('front_door'):
            door_leaf(m - .50, .03, z + .02, 1.0, 2.05, M.oak.tinted(*door_wood))
        with part('base'):
            o.steps(m - .80, m + .80, z, .05, 1, .55, k.PALE)
        S.spill((m, .5, z - .5), 5.0)

    def roofs(g, chimneys=()):
        S, ash = g.S, g.ash
        a, b = g.tops
        with part('roof_1' if g.main_ else 'roof_0'):
            if g.main_:
                k.flat_roof(0, 0, g.W, g.ZB, a, ash, 'nsew')
        if g.wing_:
            with part('roof_0'):
                k.flat_roof(g.XA, g.ZB if g.main_ else 0, g.XB, g.D, b, ash, 'sew' if g.main_ else 'nsew')
        with part('roof_1' if g.main_ else 'roof_0'):
            for x0, z0, x1, z1 in chimneys:
                y = a if g.main_ and z1 <= g.ZB else b
                stone_block(x0, y - .1, z0, x1, y + 1.15, z1, ash, (.36, .24), .04)
                o.chimney(x0, z0, x1, z1, y + 1.05, y + 1.30)
                S.fx('chimney_smoke', ((x0 + x1) / 2, y + 1.6, (z0 + z1) / 2))
                g.smoke = ((x0 + x1) / 2, y + 1.5, (z0 + z1) / 2)


# --- small things that many of them use ------------------------------------------------------------------------------------

def bed(S, cell, size, x, z, way='S', tint=(1.0, .74, .60), by=(.95, .95, 1.16), fl=0.0, floor=0):
    place('bed', x, fl, z, way, tint, np.array(by))
    S.piece('bed', cell, size, way, 'bed', floor=floor, at=(x, z))


def bunk_row(S, fl, spots, screens, tag='bunk', wood=None):
    """Beds side by side along the north wall upstairs, a locker at the foot, board walls between them. spots: (cell x, middle, tint); screens: the board walls' x."""
    wood = wood or M.oak.tinted(.78, .58, .44)
    for cx, x, tint in spots:
        bed(S, (cx, 0), (1, 2), x, 1.30, tint=tint, by=(.88, .95, 1.16), fl=fl, floor=1)
        S.floors[1]['furniture'][-1]['tag'] = tag
    for x in screens:
        for i in range(5):
            beam((x, fl, F + .22 + i * .38), (x, fl + 1.40, F + .22 + i * .38), .05, .36, wood, sag=0, up=(0, 0, 1))
        beam((x, fl + 1.42, F), (x, fl + 1.42, 2.15), .10, .08, wood.tinted(.8, .8, .8), sag=0)


def wall_end(x, z, high, stone=False, wide=.33):
    """The finished end of a wall that stops in the open view: a post, or dressed stones where the house is of stone. x, z: its middle."""
    if stone:
        n = max(1, round(high / .29))
        for i in range(n):
            w = wide / 2 + (.0, .03)[i % 2]
            stone_block(x - w, high * i / n, z - w, x + w, high * (i + 1) / n - .012, z + w, k.PALE, (.5, .3), .012)
        stone_block(x - wide / 2 - .05, high, z - wide / 2 - .05, x + wide / 2 + .05, high + .09, z + wide / 2 + .05, k.PALE, (.6, .6), .012)
    else:
        beam((x, 0, z), (x, high + .08, z), wide, wide, M.beam, sag=0)


def books(S, cell, x, way='S', fl=0.0, floor=0, wide=.66):
    """A narrower bookcase beside a full one. x: its middle along the wall."""
    a, b = (x, cell[1] + .70) if way == 'S' else (cell[0] + .70, x)
    place('bookshelf', a, fl, b, way, scale=(wide, 1, 1)), S.piece('bookshelf', cell, (1, 1), way, floor=floor)


def linen(S, cell, x, z, fl=0.0, floor=0, rows=(.46, .96, 1.46), n=2, high=1.70):
    """A shelf with folded linen, as on the farmhouse's landing."""
    f.shelf(S, cell, (max(1, n // 2), 1), fl, floor, high=high, boards=3)
    x = cell[0] + max(1, n // 2) / 2 - .20 * (n - 1)                                        # in the middle of its boards
    for y in rows:
        for i in range(n):
            obox((x + i * .40, fl + y + .10, z), (.32, .15 + .04 * (i % 2), .30), M.cloth.tinted(*((.95, .90, .80), (.70, .42, .34), (.85, .82, .74), (.45, .52, .56))[(i + int(y * 2)) % 4]), ry=R.uniform(-6, 6))


def sign(S, trade, u, at, high=0.0, bracket=True):
    """The game's own hanging sign of a trade (sign_tailor, sign_bank ...) on a wall that looks south."""
    with part('front_wall'):
        place('sign_' + trade, u, -.35 + high, at + .02, 0, scale=1.45)
    S.sign((u, 2.3 + high, at + .55))


def greens(*spots):
    """Weeds at the foot of the walls: (x, z)."""
    with part('base'):
        for x, z in spots:
            o.foliage(x, .12, z, .36, 38, R.choice([M.leaves, M.leaves.tinted(.85, .8, .55)]))


def counter_l(S, x, z, n=2, m=1, way='S', ends='W', tint=None):
    """The shop's counter with a return: n double pieces along, m single ones back to the wall at the side `ends`, so that only one end is open."""
    for i in range(n):
        own(S, 'sn_counter_2' if i % 2 == 0 else 'sn_goods_2', x + i * 2.0, z, way, tint=tint)
    e = x - 1.0 + .26 if ends == 'W' else x + (n - 1) * 2.0 + 1.0 - .26
    for j in range(m):
        own(S, 'sn_counter', e, z - .76 - j * 1.0, 'E' if ends == 'E' else 'W', tint=tint)


def hammer(x, h, z, turn=0):
    a = math.radians(turn)
    q = lambda u: (x + u * math.cos(a), h, z - u * math.sin(a))
    beam(q(-.20), q(.12), .035, .035, M.oak, sag=0), obox(q(.14), (.09, .10, .20), M.iron.tinted(1.2, 1.15, 1.1), turn)


def round_shield(x, h, z, r=.30, lean=0, turn=0, mat=None):
    """A round shield of boards with an iron rim and boss: flat (lean 0) or upright (lean 90, facing turn)."""
    m = mat or M.oak.tinted(.80, .58, .42)
    lathe([(0, 0), (r, 0), (r, .03), (0, .045)], (x, h, z), m, 12, rx=lean, ry=turn)
    lathe([(r * .95, .0), (r * 1.03, .0), (r * 1.03, .05), (r * .95, .05)], (x, h, z), M.iron.tinted(1.1, 1.0, .95), 12, rx=lean, ry=turn, cap=False)
    lathe([(r * .26, .04), (r * .2, .09), (0, .11)], (x, h, z), M.iron.tinted(1.3, 1.2, 1.1), 9, rx=lean, ry=turn)


def staff(p, q, r=.022, mat=None):
    tube([p, tuple((a + b) / 2 for a, b in zip(p, q)), q], r, mat or M.oak.tinted(.95, .74, .54), 6)


def bow(p, q, bend, mat=None):
    """A bow between its two tips; bend: how far its middle stands off, (x, h, z); its string runs straight."""
    m = mat or M.oak.tinted(.72, .46, .30)
    pts = [tuple(a + (b - a) * t + d * math.sin(math.pi * t) for a, b, d in zip(p, q, bend)) for t in (0, .15, .35, .5, .65, .85, 1)]
    tube(pts, .017, m, 6), tube([p, q], .005, M.rope.tinted(1.3, 1.2, 1.1), 3)


def hung(name, way, at, u, h=0.0, scale=1.0, tint=None):
    """A home_..._wall piece, rail or board on the wall at `at`: its own height is in the model (0.7 to 1.4), its back lies half a metre behind its middle.
    way: 'S' on a north wall (u along x), 'E' on a west wall (u along z)."""
    q = at + .50 * scale + .02
    place(name, *((u, h, q) if way == 'S' else (q, h, u)), way, tint, scale)


def hearth(S, x, z, way='S', scale=1.0, preview=False, power=480, group='A'):
    """The stone fireplace of the farmhouse with its fire. x, z: the model's middle, half a metre from its wall."""
    dx, dz = {'S': (0, 1), 'E': (1, 0)}[way]
    with part('in_furniture'):
        own(S, 'fireplace', x, z, way, scale=scale, tag='fireplace')
        c.hearth_fire(S, x + dx * .24 * scale, .11, z + dz * .24 * scale, .26 * scale, power, (dx, 0, dz), group)
    if preview:
        with part('in_preview'):
            c.painted_fire(x + dx * .26 * scale, .12, z + dz * .26 * scale, .62 * scale)
