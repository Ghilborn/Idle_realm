"""What the approved barn (sets/barn_porch.py) and the approved stables (sets/stables_yard.py) are made of, for stables and barns of other shapes: walls, stalls, racks,
the hay loft, the louvre on the ridge, the hay door in a gable. Nothing new is drawn here: the measures are arguments, that is all."""
import math
from . import castle as k, clutter as c, core, farm as fa, furniture as f, outside as o
from .bring import bring, swung
from .build import beam, box, flat, lathe, obox, planks, ridge, rock, stone_block, tube, window
from .core import CANDLE, M, R, lamp, part
from .models import place

F = .30
STONE = M.fieldstone.tinted(1.42, 1.27, 1.06)
HAY = M.hay.tinted(1.12, .96, .66)
OLD = fa.BOARD.tinted(*[v * q for v, q in zip(fa.BOARD.tint, (.92, .90, .86))])          # the barn's boards outside, and inside
INNER = fa.BOARD.tinted(*[v * q for v, q in zip(fa.BOARD.tint, (1.02, .96, .88))])
LOGS = fa.LOG.tinted(.92, .68, .48)                                                      # the stables' logs outside
SHINGLE = (1.05, .92, .80)                                                               # tint of the stables' shingles
BLUE, RED = (.28, .36, .56), (.62, .22, .18)
WALLS = ('stable', 'barn')


# --- walls (House.inside and House.wall ask for them by name) ----------------------------------------------------------
def outer(ax, at, a, b, H, look, gaps=()):
    """The outer wall as the animals see it: a foot of fieldstone, over it the logs of the stables or the boards of the barn."""
    g4, foot = tuple((p, q, 0, h) for p, q, h in gaps), .40 if look == 'stable' else .52
    u = a
    for p, q, _ in tuple(gaps) + ((b, b, 0),):                       # (no foot of stone across a doorway)
        k.face(ax, at, u, p, 0, foot, STONE.tinted(1.05, .92, .76), (.44, .24), .04)
        u = q
    if look == 'stable':
        fa.log_wall(ax, at, a, b, .38, H - .05, fa.LOG.tinted(1.0, .74, .52), crossed=False, gaps=g4)
    else:
        fa.board_wall(ax, at - .02, a, b, .50, H - .05, INNER, rails=(.56, 1.95) if not gaps else (), gaps=g4)
    beam(*(((at, H, a), (at, H, b)) if ax == 'x' else ((a, H, at), (b, H, at))), .30, .24, M.beam)


def inner(ax, at, a, b, H, gaps, look):
    """A wall between two rooms, as high as the outer ones, with a beam on it."""
    g4 = tuple((p, q, 0, h) for p, q, h in gaps)
    if look == 'stable':
        fa.log_wall(ax, at, a, b, 0, H - .06, fa.LOG.tinted(.96, .72, .52), gaps=g4, crossed=False)
    else:
        fa.board_wall(ax, at, a, b, 0, H - .06, INNER, rails=(.30, 1.95) if not gaps else (), gaps=g4, back=False)
    core.SLABS.append([0, ax, at, a, b, .24, H, [list(q) for q in gaps]])
    put = k.spots(ax, at)
    beam(put(a, H, -.10), put(b, H, -.10), .36, .14, M.beam, sag=0)
    dark = M.beam.tinted(.45, .40, .36)                                                  # its back, which only the shadows see
    u = a
    for p, q, h in sorted(gaps) + [(b, b, 0)]:
        for v0, v1, y0 in ((u, p, 0), (p, q, h)):
            if v1 - v0 > .03:
                ring = [put(v0, y0, -.24), put(v1, y0, -.24), put(v1, H - .06, -.24), put(v0, H - .06, -.24)]
                flat(ring[::-1] if ax == 'z' else ring, dark)
        u = q


# --- the floor ----------------------------------------------------------------------------------------------------------
def earth(*beds):
    """Beaten earth, a little uneven: (x0, z0, x1, z1) of each bed."""
    from .core import add, solid
    soil = M.dirt.tinted(.86, .74, .62)
    with part('in_floor'):
        for x0, z0, x1, z1 in beds:
            n, m = max(1, round((x1 - x0) / .55)), max(1, round((z1 - z0) / .55))
            v, fs, uv = [], [], []
            for j in range(m + 1):
                for i in range(n + 1):
                    v.append((x0 + (x1 - x0) * i / n, 0 if i in (0, n) or j in (0, m) else R.uniform(-.013, .013), z0 + (z1 - z0) * j / m))
            for j in range(m):
                for i in range(n):
                    a = j * (n + 1) + i
                    fs.append([a + n + 1, a + n + 2, a + 1, a])
                    uv += [(v[q][0] / soil.span, -v[q][2] / soil.span) for q in fs[-1]]
            add(v, fs, uv, solid(soil), True)


# --- stalls: 2.2 wide and 3.5 deep, for a horse 2.6 long --------------------------------------------------------------------
def row(S, way, lines, deep=3.80, down=1, blanket=None, cloth=BLUE, ends=(False, True), first='stall'):
    """A row of stalls. way 'S': along the north wall, open to the south, lines = the x of their sides; 'E': along the west wall, open to the east, lines = the z.
    down: the stall whose bar is let down. blanket: the side a blanket hangs over. ends: is there a side at the first and at the last line, too, or a wall?
    Where the last stall has neither (the front wall is cut away), its bar rests on a post."""
    wood = M.oak.tinted(.85, .66, .50)
    north = way == 'S'
    turned = (lambda x: lambda a, h, b: (x - b, h, a)) if north else None
    with part('in_furniture'):
        for i, u in enumerate(lines):
            if i == 0 and not ends[0] or i == len(lines) - 1:
                continue
            if north:
                swung(lambda: fa.stall_side(F + .02, deep, 0), turned(u))
            else:
                fa.stall_side(F + .02, deep, u)
        if ends[1]:
            u = lines[-1] - .10
            lathe([(.095, 0), (.085, 1.28), (.105, 1.32), (.085, 1.40), (0, 1.43)], (u, 0, deep - .04) if north else (deep - .04, 0, u), M.oak.tinted(.70, .54, .42), 9)
        for i, (a, b) in enumerate(zip(lines, lines[1:])):
            m = (a + b) / 2
            put = (lambda u, h, d: (u, h, d)) if north else (lambda u, h, d: (d, h, u))
            if north:
                fa.litter(m, 2.2, 1.85, 2.9, n=24)
                swung(lambda: fa.hay_rack(-.66, .66, 0), lambda p, h, q: (m - .30 - q * .72, h, F + .04 + p))
                bring('out_trough_feed', m + .55, 0, .62, 90, (.62, .78, .72), wear=M.oak.tinted(.86, .68, .52))
                S.piece(first if i == 0 else 'stall', (int(a + .2), 0), (2, 4), 'S')
            else:
                fa.litter(2.2, m, 2.9, 1.85, n=24)
                fa.hay_rack(m - .72, m + .72, F + .02)
                bring('out_trough_feed', .62, 0, m, 0, (.70, .82, .92), wear=M.oak.tinted(.86, .68, .52))
                S.piece(first if i == 0 else 'stall', (0, int(a + .2)), (4, 2), 'E')
            if i != down:
                beam(put(a + .08, .98, deep - .04), put(b - .08, .98, deep - .04), .07, .09, wood, sag=.03)
            else:
                beam(put(a + .08, .98, deep - .04), put(a + .75, .06, deep + 1.35), .07, .09, wood, sag=0)
    if blanket is not None:
        with part('in_props'):
            u, q = lines[blanket], M.cloth.tinted(*cloth)
            gold = M.cloth.tinted(1.0, .82, .45)
            if north:
                obox((u, 1.36, 2.3), (.20, .035, .86), q, rx=5), obox((u + .115, 1.10, 2.3), (.025, .52, .86), q, rx=5)
                for y in (1.24, .92):
                    obox((u + .13, y, 2.3), (.02, .06, .86), gold, rx=5)
            else:
                obox((2.3, 1.36, u + .02), (.86, .035, .20), q, rz=-5), obox((2.3, 1.10, u + .115), (.86, .52, .025), q, rz=-5)
                for y in (1.24, .92):
                    obox((2.3, y, u + .13), (.86, .06, .02), gold, rz=-5)


def bales(S, spots, cells, way='E'):
    """spots: (x, h, z, turn); cells: (cell, size) for the plan."""
    with part('in_furniture'):
        for x, h, z, t in spots:
            bring('out_hay_bale', x, h, z, t, .92, wear=HAY)
        for cell, size in cells:
            S.piece('hay', cell, size, way)


def loft(S, x0, x1, ladder_x, z1=1.72, y=2.12):
    """Hay up on the loft along the north wall, the ladder beside it. What stands under it is the building's own."""
    with part('in_beams'):
        planks(x0, F, x1, z1, y, M.planks_old.tinted(1.05, .84, .64), .26, under=True)
        beam((x0, y - .12, z1 - .04), (x1, y - .12, z1 - .04), .18, .20, M.beam, sag=.01)
        for x, s in ((x0 + .1, 1), (x1 - .1, -1)):
            beam((x, 0, z1 - .06), (x, y - .1, z1 - .06), .18, .18, M.beam, sag=0)
            beam((x + s * .05, 1.55, z1 - .06), (x + s * .6, y - .16, z1 - .06), .11, .12, M.beam)
        m = (x0 + x1) / 2
        bring('out_hay_stack', m - 1.05, y - .05, .98, 20, (1.15, .84, 1.02), wear=HAY)
        for x, h, z, t in ((m + .30, 0, .82, 88), (m + 1.30, 0, .90, 97), (m + .75, .58, .80, 84)):
            bring('out_hay_bale', x, y + h, z, t, .92, wear=HAY)
        for x in (m - 1.6, m - .6, m + .5):
            fa.litter(x, z1 - .12, .7, .35, y + .02, 10)
    with part('in_furniture'):
        ladder(ladder_x, 1.45, y + .55, .72)
        S.piece('ladder', (int(ladder_x), 0), (1, 1), 'S')


def ladder(x, z, high, lean, w=.48):
    wood = M.oak.tinted(1.05, .82, .60)
    p = lambda s, t: (x + s * w / 2, high * t, z - lean * t)
    for s in (-1, 1):
        beam(p(s, 0), p(s, 1), .06, .08, wood, sag=0)
    for i in range(1, 9):
        beam(p(-1, i / 9), p(1, i / 9), .045, .045, wood.tinted(.85, .78, .7), sag=0, segs=1)


# --- outside ---------------------------------------------------------------------------------------------------------------
def flaps(g, spots, wood):
    """The barn's shutters pushed up over its windows. spots: (ax, at, middle, width, top)."""
    with part('front_wall'):
        for ax, at, m, w, hi in spots:
            put = k.spots(ax, at - .02)
            s0, s1 = put(m - w / 2, hi + .22, .06), put(m + w / 2, hi + .22, .06)
            d = (0, 0, .42) if ax == 'z' else (.42, 0, 0)
            ring = [(s0[0] + d[0], s0[1] - .13, s0[2] + d[2]), (s1[0] + d[0], s1[1] - .13, s1[2] + d[2]), s1, s0]
            flat(ring if ax == 'z' else ring[::-1], wood), beam(ring[0], ring[1], .05, .05, M.beam, sag=0)


def gate_dress(S, g, w=3.2, lamps=1.3):
    """The frame of the great doors, a horseshoe over them, a lantern on either side."""
    x, z, h = g.DX, g.DZ, g.DH
    with part('front_wall'):
        for s in (-1, 1):
            beam((x + s * (w / 2 + .10), -.05, z + .04), (x + s * (w / 2 + .10), h + .10, z + .04), .26, .26, M.beam, sag=0)
        beam((x - w / 2 - .40, h + .14, z + .07), (x + w / 2 + .40, h + .14, z + .07), .30, .28, M.beam)
        if g.wing_ and z == g.D:                       # (under a gable; under an eave it stuck out of the roof)
            bring('sn_horseshoes', x, h - .06, z + .24, 0, 1.0)                     # on the beam: above it is only the eave
        for s in (-1, 1):
            c.lantern(S, x + s * (w / 2 + .50), 1.95, z + .34, 78, lamps, hang=.35, note=s < 0)
    with part('base'):                                                                    # two ruts of worn stone and earth
        for i in range(12):
            rock((x + (-.62, .62)[i % 2] + R.uniform(-.1, .1), -.10, z + .5 + i * .30), (R.uniform(.45, .7), .09, R.uniform(.38, .5)), M.dirt.tinted(.9, .8, .7) if i % 3 else M.mortar.tinted(.8, .74, .66))


def louvre(x, y, z, roof, wood, name='roof_1', r=.46):
    """A little roofed louvre on the ridge that lets the hay breathe. y: the ridge."""
    y -= .25
    with part(name):
        for q in range(4):
            v = y + .42 + q * .13
            beam((x - r, v, z + r), (x + r, v, z + r), .05, .10, wood, sag=0, segs=1), beam((x + r, v, z - r), (x + r, v, z + r), .05, .10, wood, sag=0, segs=1)
        box(x - r + .05, y, z - r + .05, x + r - .05, y + .92, z + r - .05, M.beam.tinted(.35, .32, .3))
        for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            beam((x + a * r, y - .1, z + b * r), (x + a * r, y + .98, z + b * r), .11, .11, M.beam, sag=0)
        t, g = (x, y + 1.62, z), r + .20
        ring = [(x - g, y + .92, z + g), (x + g, y + .92, z + g), (x + g, y + .92, z - g), (x - g, y + .92, z - g)]
        for i in range(4):
            flat([ring[i], ring[(i + 1) % 4], t], roof)
        tube(ring[:3], .06, roof, 6), lathe([(.05, 0), (.06, .06), (.02, .20), (0, .34)], (x, y + 1.56, z), M.oak, 6)


def hay_door(ax, at, mid, y, wood, name='up_front', w=1.10, high=1.33):
    """The hay door in a gable: one leaf open, hay behind it, a beam with its rope over it. y: its sill."""
    put, e = k.spots(ax, at), .035
    s = 1 if ax == 'z' else -1                                                            # along the wall as the street sees it
    a, b, top = mid - w / 2, mid + w / 2, y + high
    with part(name):
        ring = [put(a, y, e), put(b, y, e), put(b, top, e), put(a, top, e)]
        flat(ring if ax == 'z' else ring[::-1], HAY)
        q, r = put(mid, y - .02, .10), put(mid, y + .50, -.05)
        bring('out_hay_bale', *q, 94 if ax == 'z' else 4, .86, wear=HAY)
        bring('out_hay_stack', *r, 0, (.62, .52, .55) if ax == 'z' else (.55, .52, .62), wear=HAY)
        beam(put(mid, y + 1.80, -.1), put(mid, y + 1.80, .95), .14, .16, M.beam, sag=0), tube([put(mid, y + 1.72, .80), put(mid, y + .93, .80)], .014, M.rope, 4)
        for i in range(12):
            u, h = R.uniform(a + .1, b - .1), R.uniform(y, y + .5)
            beam(put(u, h, e), put(u + R.uniform(-.1, .1), h - R.uniform(.05, .2), e + R.uniform(.12, .26)), .02, .014, M.straw.tinted(1.1, .9, .6), sag=0, segs=1, ends=False)
        for p, q in (((a, y), (b, y)), ((a, top), (b, top)), ((a, y), (a, top)), ((b, y), (b, top))):
            beam(put(*p, e + .03), put(*q, e + .03), .10, .12, M.beam, sag=0)
        for i in range(3):                                                                # the open leaf
            u = (b + .10 + .15 * i) if ax == 'x' else (a - .10 - .15 * i)
            up = (.80, 0, -.60) if ax == 'x' else (.60, 0, .80)
            beam(put(u, y + .02, e + .12 + .11 * i), put(u, top - .02, e + .12 + .11 * i), .17, .045, wood, sag=0, up=up, segs=1)


def paddock(x0, z0, x1, z1, posts, trough, stack, turn=90):
    """A muddy yard with a rail fence, a water trough and a stack of hay. posts: the fence's corners."""
    with part('base'):
        flat([(x0, -.07, z1), (x1, -.07, z1), (x1, -.07, z0), (x0, -.07, z0)], M.mud.tinted(1.0, .86, .70))
        for line in posts:
            fa.rail_fence(line, -.08)
        bring('out_trough_water', trough[0], -.06, trough[1], turn, .95, wear=M.oak.tinted(.8, .64, .5)), bring('out_hay_stack', stack[0], -.06, stack[1], 40, .92, wear=HAY)
        fa.litter(stack[0] - .4, stack[1] + .4, 1.7, 1.2, -.05, 20)


def back_light(*spots):
    """(x, z, power): what the walls throw back."""
    with part('in_props'):
        for x, z, power in spots:
            lamp('B', (x, 2.3, z), power, CANDLE, .9, note=False)
