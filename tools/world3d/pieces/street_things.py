"""The things of a street that no model of the owner covers (stages/stage_2.md, S2-11 step 2), in the look he approved on well, barrel and crates
(2026-12-25: "Yes, match them"): the shapes and colours of the old drawn kit in single boards, staves and stones with its sculpted faces.
street.py calls them; it makes each twice, once with LOW set: no chipped edges, no small things (the second level, for Medium and far off).

Plans are x to the east, y to the NORTH, z up, as the old scripts have them; the front looks south (-y).
"""
import math
import numpy as np
from street_tools import LOW, STONE, WOOD, c, chip, dice, disc, ring, rough, sector, solids, surface, turned
from kit4_solid import Solid, box, rod
from setkit.core import R


def frame(p, q, up=(0, 0, 1.)):
    """-> length and the frame (along, across, up) of a board from p to q."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    n = float(np.linalg.norm(d))
    d = d / n
    up = np.asarray(up, float)
    if abs(d @ up) > .95:
        up = np.array((0, 1., 0))
    across = np.cross(up, d)
    across /= np.linalg.norm(across)
    return n, np.stack([d, across, np.cross(d, across)])


def bar(p, q, wide, high, col='wood', tone=None, bev=.009, up=(0, 0, 1.)):
    """A squared timber from p to q."""
    n, f = frame(p, q, up)
    return box((np.asarray(p, float) + np.asarray(q, float)) / 2, (n, wide, high), c(col, dice(.10) if tone is None else tone), WOOD, R.random() * 9, R=f, bev=chip(bev))


def block(at, size, col='wood', tone=None, bev=.009, turn=0.0, kind=WOOD):
    """A block standing on the height at[2]."""
    a = math.radians(turn)
    f = np.array([(math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1)])
    return box((at[0], at[1], at[2] + size[2] / 2), size, c(col, dice(.10) if tone is None else tone), kind, R.random() * 9, R=f, bev=chip(bev))


def boards(x0, x1, y0, y1, z, thick, n, along='x', col='plank', gap=.006, bev=.008):
    """A floor of n boards, its top at z."""
    out = []
    for i in range(n):
        a, b = i / n, (i + 1) / n
        if along == 'x':
            u0, u1, v0, v1 = x0, x1, y0 + (y1 - y0) * a + gap / 2, y0 + (y1 - y0) * b - gap / 2
        else:
            u0, u1, v0, v1 = x0 + (x1 - x0) * a + gap / 2, x0 + (x1 - x0) * b - gap / 2, y0, y1
        size = (u1 - u0, v1 - v0, thick)
        out.append(box(((u0 + u1) / 2, (v0 + v1) / 2, z - thick / 2 + dice(.002)), size, c(col, dice(.16)), WOOD, R.random() * 9, bev=chip(bev)))
    return out


def round_(p, q, r, col='wood', tone=None, n=8, kind=None):
    k = WOOD if kind is None and col in ('wood', 'woodd', 'plank', 'barrel', 'bark') else kind or 0
    return rod(p, q, r, c(col, dice(.08) if tone is None else tone), k, R.random() * 9, n=5 if LOW[0] else n)


def small(items):
    """Things that the second level leaves out."""
    return [] if LOW[0] else items


# ---- for horses and carts ----------------------------------------------------------------------------------------------------
def hitching_post():
    """A rail on two stout posts with iron rings; horses stand before and behind it."""
    items = [bar((-.66, 0, .86), (.66, 0, .86), .10, .10, 'wood', .10, .014)]
    for x in (-.50, .50):
        items += [block((x, 0, 0), (.13, .13, 1.02), 'woodd', .16, .014), block((x, 0, 1.02), (.15, .15, .035), 'woodd', .26, .010)]
        items += small([block((x, 0, 0), (.24, .24, .07), 'stoned', None, .016, 12, STONE)])
        items += small([bar((x * .96, 0, .52), (x * .54, 0, .82), .06, .06, 'woodd', .10, .006)])
    solids(items)
    for x in (-.24, .24):
        ring((x, -.062, .80), .052, .010, surface('iron', .5))


def wheel(x, y, z, r, wide, spokes=8, turn=0.0):
    """A cart's wheel that rolls along x: felloes, spokes, nave, iron tyre."""
    items = []
    seg = 8 if LOW[0] else 12
    for i in range(seg):
        a, b = i * math.tau / seg + turn, (i + 1) * math.tau / seg + turn
        ax, az, bx, bz = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        out = [(ax * r, az * r), (bx * r, bz * r), (bx * r * .84, bz * r * .84), (ax * r * .84, az * r * .84)]
        items.append(Solid((x, y, z), np.array([(1., 0, 0), (0, 0, 1.), (0, -1., 0)]), out, wide / 2, c('wood', dice(.10)), WOOD, R.random() * 9, bev=0))
        items.append(Solid((x, y, z), np.array([(1., 0, 0), (0, 0, 1.), (0, -1., 0)]), [(p * (1.035 if k < 2 else 1.19), q * (1.035 if k < 2 else 1.19)) for k, (p, q) in enumerate(out)], wide * .42, c('iron', .28), 0, bev=0))
    for i in range(0, spokes, 2 if LOW[0] else 1):
        a = (i + .5) * math.tau / spokes + turn
        items.append(bar((x + math.cos(a) * r * .12, y, z + math.sin(a) * r * .12), (x + math.cos(a) * r * .86, y, z + math.sin(a) * r * .86), wide * .5, .038, 'wood', .10, 0, (0, 1., 0)))
    items.append(round_((x, y - wide * .85, z), (x, y + wide * .85, z), r * .17, 'woodd', .2, 8))
    return items


def cart():
    """A two-wheeled cart, tipped onto its shafts, half full of sacks and a crate."""
    items, lean = [], -.10
    h = lambda x: .62 + lean * x
    for i, y in enumerate((-.42, -.21, 0, .21, .42)):
        items.append(bar((-.78, y, h(-.78)), (.80, y, h(.80)), .200, .035, 'plank', dice(.14)))
    for s in (-1, 1):
        for k, z in enumerate((.12, .27)):
            items.append(bar((-.80, s * .54, h(-.80) + z), (.82, s * .54, h(.82) + z), .035, .135, 'plank', dice(.12)))
        for x in (-.70, .02, .72):
            items.append(bar((x, s * .575, h(x) - .06), (x, s * .575, h(x) + .38), .06, .05, 'woodd', .15, 0, (0, 1., 0)))
        items += [bar((-.20, s * .38, h(0) - .055), (2.05, s * .40, h(2.05) - .055), .07, .08, 'woodd', .18, .012)]
        items += wheel(-.05, s * .72, .50, .50, .075, 10, .2 * s)
    for k, z in enumerate((.12, .27)):
        items.append(bar((-.80, -.52, h(-.8) + z), (-.80, .52, h(-.8) + z), .035, .135, 'plank', dice(.12)))
    items.append(round_((-.05, -.80, .50), (-.05, .80, .50), .035, 'iron', .2, 6, 0))
    items += [bar((1.30, s * .39, h(1.3) - .10), (1.36, s * .42, 0), .05, .05, 'woodd', .1, 0) for s in (-1, 1)]  # the props that hold it level
    solids(items)
    for x, y, s in ((-.45, -.18, 1.0), (-.40, .22, .92), (.02, .05, 1.05), (.44, .24, .85)):
        sack(x, y, h(x) + .02, s)


def barrow():
    """A wheelbarrow."""
    items = []
    n = 3
    for i in range(n):
        y = -.20 + .40 * (i + .5) / n
        items.append(bar((-.34, y, .34), (.34, y, .42), .125, .028, 'plank', dice(.14)))
    for s in (-1, 1):
        items.append(bar((-.95, s * .30, .52), (.62, s * .09, .22), .05, .05, 'wood', .10, .008))
        items.append(bar((-.36, s * .235, .47), (.36, s * .225, .54), .026, .20, 'plank', dice(.12), .006))
        items.append(bar((-.28, s * .26, 0), (-.22, s * .23, .40), .05, .05, 'woodd', .15, 0))
    items.append(bar((.36, -.22, .53), (.36, .22, .53), .026, .22, 'plank', dice(.12), .006))
    items += wheel(.60, 0, .20, .20, .05, 6)
    solids(items)


# ---- to sit, to read, to show the way ----------------------------------------------------------------------------------------
def bench():
    """A plank bench with a back."""
    items = boards(-.70, .70, -.22, .16, .47, .05, 3)
    for x in (-.54, .54):
        items += [bar((x, .14, 0), (x, .30, .98), .07, .06, 'woodd', .16, .010, (0, 1., 0)), bar((x, -.17, 0), (x, -.16, .42), .07, .07, 'woodd', .16, .010, (0, 1., 0)),
                  bar((x, -.20, .39), (x, .18, .39), .06, .07, 'woodd', .12, 0)]
    items += [bar((-.74, .205, .70), (.74, .205, .70), .034, .13, 'plank', dice(.1)), bar((-.74, .245, .89), (.74, .245, .89), .034, .13, 'plank', dice(.1))]
    solids(items)


def signpost():
    """A post with three pointing boards, a little roof over them. No letters: a mark is burnt into each."""
    items = [block((0, 0, 0), (.15, .15, 2.35), 'woodd', .18, .016), block((0, 0, 0), (.42, .40, .10), 'stoned', None, .02, 20, STONE), block((.10, .06, .08), (.24, .22, .08), 'stone', None, .02, 50, STONE)]
    for z, turn, long, col in ((2.02, 8, .80, 'plank'), (1.72, 188, .72, 'wood'), (1.42, 100, .66, 'plank')):
        a = math.radians(turn)
        f = np.array([(math.cos(a), math.sin(a), 0), (0, 0, 1.), (math.sin(a), -math.cos(a), 0)])
        o = np.array((0, 0, z)) + f[2] * .092
        items.append(Solid(o, f, [(-.20, -.105), (long - .12, -.105), (long, 0), (long - .12, .105), (-.20, .105)], .020, c(col, dice(.1) + .12), WOOD, R.random() * 9, bev=chip(.008)))
        mark = o + f[0] * (long * .40) + f[2] * .022
        items += small([Solid(mark, f, [(-.16, -.016), (.05, -.016), (.05, -.05), (.13, 0), (.05, .05), (.05, .016), (-.16, .016)], .003, c('woodd', -.35), WOOD, bev=0)])
        items += small([box(o - f[0] * .02 + f[2] * .022, (.030, .030, .012), c('iron', .3), 0, R=f, bev=0)])
    for s in (-1, 1):
        items.append(bar((0, 0, 2.52), (s * .24, 0, 2.36), .40, .035, 'woodd', .22, .008, (0, 1., 0)) if False else Solid((s * .115, 0, 2.43), np.stack([(s * .83, 0, -.55), (0, s * 1., 0), (.55 * s, 0, .83)]), [(-.15, -.19), (.15, -.19), (.15, .19), (-.15, .19)], .018, c('plank', .05), WOOD, R.random() * 9, bev=chip(.008)))
    solids(items)


# ---- to keep things in ---------------------------------------------------------------------------------------------------------
def sack(x=0.0, y=0.0, z=0.0, s=1.0, col='sack'):
    """A tied sack of grain that has sat down: broad below, slack at the shoulders, its mouth a frill over the string."""
    seg = 8 if LOW[0] else 12
    t = [dice(.05) for _ in range(seg)]
    o = R.random() * 6
    prof = [(.20, 0), (.225, .2), (.10, .40), (.09, .48)] if LOW[0] else [(.175, 0), (.225, .05), (.240, .15), (.225, .26), (.165, .345), (.085, .385), (.048, .405), (.095, .455), (.105, .475)]
    turned([(r * s, z + h * s) for r, h in prof], x, y, lambda i, k: surface(col, t[k] + (-.10, -.02, .02, .06, .02, -.16, .04, .10)[min(i, 7)]), seg, smooth=True, wave=(.10, o))
    disc(.100 * s, z + (.47 if not LOW[0] else .475) * s, x, y, surface(col, -.45), seg)
    if not LOW[0]:
        turned([(.056 * s, z + .390 * s), (.064 * s, z + .404 * s), (.056 * s, z + .418 * s)], x, y, lambda i, k: surface('rope', -.1), 7, smooth=True)


def sacks():
    sack(-.20, .10, 0, 1.0)
    sack(.24, .06, 0, .92)
    sack(.03, -.24, 0, .86)


def bucket(x=0.0, y=0.0, z=0.0, s=1.0, full=True):
    seg = 7 if LOW[0] else 10
    t = [dice(.14) for _ in range(seg)]
    turned([(.115 * s, z), (.150 * s, z + .27 * s)], x, y, lambda i, k: surface('barrel', t[k] + .1), seg)
    turned([(.136 * s, z + .27 * s), (.128 * s, z + .20 * s)], x, y, lambda i, k: surface('barrel', -.3), seg, True)
    turned([(.150 * s, z + .27 * s), (.136 * s, z + .27 * s)], x, y, lambda i, k: surface('barrel', .2), seg)
    disc(.129 * s, z + .205 * s, x, y, surface('water' if full else 'woodd', -.1), seg)
    if not LOW[0]:
        for u in (.055, .195):
            r = .115 + .035 * u / .27
            turned([(r * s + .001, z + u * s), (r * s + .008, z + u * s), (r * s + .012, z + (u + .03) * s), (r * s + .003, z + (u + .03) * s)], x, y, lambda i, k: surface('iron', .35), seg)
        solids([rod((x - .15 * s, y, z + .26 * s), (x - .10 * s, y - .10 * s, z + .36 * s), .007, c('iron', .3), 0, n=4), rod((x - .10 * s, y - .10 * s, z + .36 * s), (x + .10 * s, y - .10 * s, z + .36 * s), .007, c('iron', .3), 0, n=4),
                rod((x + .10 * s, y - .10 * s, z + .36 * s), (x + .15 * s, y, z + .26 * s), .007, c('iron', .3), 0, n=4)])


def tub():
    """Half a barrel full of earth, for flowers (things.json sets a small rose bush into it)."""
    seg = 9 if LOW[0] else 14
    t = [dice(.16) for _ in range(seg)]
    turned([(.225, 0), (.262, .17), (.275, .34)], 0, 0, lambda i, k: surface('barrel', t[k] + .05), seg)
    turned([(.275, .34), (.248, .34), (.246, .29)], 0, 0, lambda i, k: surface('barrel', t[k] + (.2 if i == 0 else -.2)), seg)
    disc(.247, .30, 0, 0, surface('earth'), seg)
    for a, b, r in ((.05, .10, .238), (.24, .29, .268)):
        turned([(r, a), (r + .012, a), (r + .018, b), (r + .006, b)], 0, 0, lambda i, k: surface('iron', .35), seg)


# ---- round a yard ------------------------------------------------------------------------------------------------------------
def paling(x0, x1, y=0.0, broken=()):
    items = []
    n = max(1, round((x1 - x0) / .165))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        h = .92 + dice(.05)
        lean = dice(.012)
        if i in broken:
            h *= .45
        f = np.array([(1., 0, lean), (-lean, 0, 1.), (0, -1., 0)])
        items.append(Solid((x, y - .034, h / 2 + .03), f, [(-.055, -h / 2), (.055, -h / 2), (.055, h / 2 - .05), (0, h / 2 + .02), (-.055, h / 2 - .05)], .013, c('grey', dice(.16)), WOOD, R.random() * 9, bev=chip(.006)))
    for z in (.30, .70):
        items.append(bar((x0, y, z), (x1, y, z), .04, .075, 'greyd', dice(.08) + .1, .008))
    return items


def post(x, y=0.0, h=1.08):
    return [block((x, y, 0), (.11, .11, h), 'greyd', .06 + dice(.05), .014)]


def fence():
    """One cell of paling, a post at its west end: lay them side by side; fence_corner or a post ends the row."""
    solids(paling(-.5, .5) + post(-.5))


def fence_broken():
    solids(paling(-.5, .5, broken=(1, 2, 4)) + post(-.5))


def fence_corner():
    solids(post(0))


def fence_gate():
    """A gate of one cell, a little open."""
    solids(post(-.5, 0, 1.22) + post(.5, 0, 1.22))
    items = paling(-.42, .42, 0)
    items.append(bar((-.40, .01, .30), (.40, .01, .70), .035, .07, 'wood', .05, 0))
    solids(items)
    ring((.34, -.06, .60), .05, .009, surface('iron', .5))


def wall_low():
    """A dry stone wall, knee high, one cell long."""
    items = []
    for j, (h, n) in enumerate(((.20, 3), (.18, 4), (.16, 3))):
        z = (0, .20, .38)[j]
        cuts = np.cumsum([0] + [R.uniform(.75, 1.25) for _ in range(n)])
        cuts = cuts / cuts[-1] - .5
        for a, b in zip(cuts, cuts[1:]):
            d = .36 - .035 * j + dice(.02)
            items.append(box(((a + b) / 2, dice(.012), z + h / 2), (b - a - .012, d, h - .008), c('stoned' if R.random() < .4 else 'stone', dice(.14)), STONE, R.random() * 9, bev=chip(.024)))
    a = -.5
    for b in (-.17, .14, .5):
        items.append(box(((a + b) / 2, 0, .575), (b - a - .012, .40, .07), c('stonel', dice(.1)), STONE, R.random() * 9, bev=chip(.020)))
        a = b
    solids(items)


def ladder():
    """Leans back against a wall behind it, 2.3 high."""
    items = []
    top = lambda t: (0, .62 * t, 2.36 * t)
    for s in (-1, 1):
        items.append(bar((s * .22, 0, 0), (s * .19, .62, 2.36), .05, .06, 'wood', .08, .010, (0, 1., 0)))
    for i in range(7):
        t = (i + .8) / 7.6
        _, y, z = top(t)
        items.append(round_((-.24, y, z), (.24, y, z), .020, 'plank', dice(.1), 6))
    solids(items)


def laundry():
    """A line between two posts, with a sheet, a shirt and trousers on it."""
    items = []
    for s in (-1, 1):
        items += [block((s * 1.20, 0, 0), (.10, .10, 1.98), 'woodd', .16, .012), bar((s * 1.20, -.22, 1.90), (s * 1.20, .22, 1.90), .06, .06, 'woodd', .2, .008)]
    solids(items)
    sag = lambda x: 1.86 - .10 * (1 - (x / 1.2) ** 2)
    n = 4 if LOW[0] else 8
    solids([rod((-1.2 + 2.4 * i / n, 0, sag(-1.2 + 2.4 * i / n)), (-1.2 + 2.4 * (i + 1) / n, 0, sag(-1.2 + 2.4 * (i + 1) / n)), .009, c('rope'), 0, n=4) for i in range(n)])
    cloth(-1.02, -.30, .78, 'linen', sag)
    for x0, x1, h, col in ((-.16, .30, .56, 'red'), (.50, .92, .70, 'blue')):
        cloth(x0, x1, h, col, sag)
    cloth(-.32, -.16, .24, 'red', sag)
    cloth(.30, .46, .24, 'red', sag)


def cloth(x0, x1, h, col, sag, waves=2.0):
    """Hangs in folds from the line; both sides."""
    from setkit.core import add
    nx, nz = (3, 1) if LOW[0] else (max(3, round((x1 - x0) / .09)), 3)
    o = R.random() * 6
    v = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, w = i / nx, j / nz
            x = x0 + (x1 - x0) * u
            v.append((x, sag(x) + .012 - h * w, -(.05 * w * math.sin(o + u * waves * math.tau) + .012 * math.sin(3 * o + w * 5))))
    f = [[j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1] for j in range(nz) for i in range(nx)]
    k = len(v)
    v = v + [(x, y, z - .004) for x, y, z in v]
    f = f + [[i + k for i in q[::-1]] for q in f]
    m = surface(col)
    from street_tools import CALM
    add(v, f, [CALM] * sum(map(len, f)), m, True)


def coop():
    """A hen house on legs, with a ramp and a shingled roof."""
    items = []
    for x in (-.42, .42):
        for y in (-.26, .26):
            items.append(block((x, y, 0), (.07, .07, 1.0), 'woodd', .16, .010))
    items += boards(-.46, .46, -.30, .30, .40, .035, 3)
    for s in (-1, 1):
        for i in range(3):
            items.append(bar((-.44, s * .29, .48 + i * .165), (.44, s * .29, .48 + i * .165), .028, .155, 'grey', dice(.14), .006))
            items.append(bar((s * .45, -.28, .48 + i * .165), (s * .45, .28, .48 + i * .165), .028, .155, 'grey', dice(.14), .006))
    items += small([box((-.14, -.312, .57), (.24, .010, .30), c('woodd', -.55), WOOD, bev=0)])
    n, f = frame((-.14, -.30, .41), (-.14, -.92, .02))
    items.append(box((-.14, -.61, .215), (n, .20, .024), c('plank', .1), WOOD, R=f, bev=chip(.006)))
    items += small([box((-.14, -.36 - .11 * i, .390 - .069 * i), (.20, .022, .022), c('woodd', .1), WOOD, bev=0) for i in range(5)])
    items += roof(.56, .44, 1.0, 38, 3, 5, 'grey')
    solids(items)


def roof(half_long, half, z, pitch, rows, n, col, thick=.022, gable=True):
    """Two slopes of shingles along x, the eaves at height z, half the span to a side."""
    items = []
    t = math.radians(pitch)
    top = z + half * math.tan(t)
    L = half / math.cos(t)
    for s in (-1, 1):
        down, nor = np.array([0, s * math.cos(t), -math.sin(t)]), np.array([0, s * math.sin(t), math.cos(t)])
        along = np.array([float(s), 0, 0])
        for j in range(rows):
            w = [R.uniform(.8, 1.2) for _ in range(max(1, n - j % 2) if not LOW[0] else 2)]
            cut = np.cumsum([0] + w) / sum(w) * 2 * half_long - half_long
            for a, b in zip(cut, cut[1:]):
                l = L / rows + .05
                lift = .055
                q = nor * math.cos(lift) + down * math.sin(lift)
                mid = np.array((0, 0, top)) + down * (L * (j + 1) / rows - l / 2 + .01 + dice(.008)) + nor * .014
                items.append(box(mid + along * s * (a + b) / 2, (b - a - .006, l, thick), c(col, dice(.18)), WOOD, R.random() * 9, R=np.stack([along, np.cross(q, along), q]), bev=0))
    items.append(bar((-half_long - .01, 0, top + .02), (half_long + .01, 0, top + .02), .09, .04, 'woodd', .2, .008))
    if gable:
        for s in (-1, 1):
            x = s * (half_long - .08)
            items.append(Solid((x, 0, z), np.array([(0, 1., 0), (0, 0, 1.), (1., 0, 0)]), [(-half * .72, -.02), (half * .72, -.02), (0, half * math.tan(t) - .05)], .014, c('grey', dice(.1)), WOOD, 2.0, bev=0))
    return items


def outhouse():
    """A privy: a hut of boards, a door with a moon cut in it."""
    items = []
    for x in (-.44, .44):
        for y in (-.44, .44):
            items.append(block((x, y, 0), (.10, .10, 2.0), 'woodd', .16, .012))
    for i in range(5):
        a = -.39 + .78 * (i + .5) / 5
        for s in (-1, 1):
            items.append(block((s * .45, a, .06), (.032, .150, 1.92), 'grey', dice(.16), .006))
        items.append(block((a, .45, .06), (.150, .032, 1.92), 'grey', dice(.16), .006))
    for i in range(4):
        a = -.34 + .68 * (i + .5) / 4
        items.append(block((a, -.462, .10), (.164, .030, 1.78), 'grey', dice(.14) + .16, .008))
    items += [bar((-.44, -.46, 1.95), (.44, -.46, 1.95), .06, .10, 'woodd', .15, .010), block((0, -.56, 0), (.80, .24, .10), 'stoned', None, .02, 0, STONE)]
    items += [bar((-.32, -.484, z), (.32, -.484, z), .018, .09, 'woodd', .2, 0) for z in (.45, 1.50)]
    items += roof(.62, .66, 2.0, 30, 3, 5, 'greyd')
    solids(items)
    if not LOW[0]:
        from setkit.core import add
        from street_tools import CALM
        a = [(math.cos(t) * .085, math.sin(t) * .085) for t in np.linspace(1.9, 4.4 + .0, 7)]
        b = [(math.cos(t) * .070 + .040, math.sin(t) * .070) for t in np.linspace(4.2, 2.1, 7)]
        p = [(x + .02, 1.66 + y, .4785) for x, y in a + b]
        add(p, [[i, 13 - i, 12 - i, i + 1][::1] for i in range(6)], [CALM] * 24, surface('woodd', -.7))
        ring((.24, -.482, 1.02), .040, .009, surface('iron', .5))


# ---- on squares ----------------------------------------------------------------------------------------------------------------
def fountain():
    """Two basins round a pillar, water in both; 3.4 across."""
    n = 16
    items, seg = [], 10 if LOW[0] else 16
    for k in range(n):  # the step round it
        items.append(sector(1.40, 1.78, k * math.tau / n + .008, (k + 1) * math.tau / n - .008, 0, .13, c('stoned', dice(.12)), .020, 1))
    for j, (z0, z1) in enumerate(((.13, .36), (.36, .57))):
        for k in range(n):
            a = (k + .5 * j) * math.tau / n
            items.append(sector(1.22, 1.46, a + .008, a + math.tau / n - .008, z0 + .004, z1 - .004, c('stoned' if R.random() < .3 else 'stone', dice(.12)), .018, 1))
    for k in range(12):
        items.append(sector(1.16, 1.54, k * math.tau / 12 + .007, (k + 1) * math.tau / 12 - .007, .57, .67, c('stonel', dice(.07)), .020, 2))
    solids(items)
    turned([(1.235, .60), (1.235, .30)], 0, 0, lambda i, k: surface('stoned', -.15), seg, True)
    disc(1.24, .52, 0, 0, surface('water', .05), seg)
    st = lambda i, k: surface('stone', (.05, -.03, .06, 0)[(i + k) % 4])
    turned([(.36, .40), (.36, .62), (.24, .70), (.19, .84), (.19, 1.10), (.27, 1.20), (.64, 1.36), (.70, 1.44), (.70, 1.51), (.62, 1.51), (.56, 1.44)], 0, 0, st, seg)
    disc(.60, 1.475, 0, 0, surface('water', .15), seg)
    turned([(.15, 1.44), (.12, 1.62), (.10, 1.84), (.17, 1.92), (.19, 2.00), (.11, 2.09), (.06, 2.20), (.0, 2.26)], 0, 0, lambda i, k: surface('stonel', (.03, -.03)[(i + k) % 2]), 8 if LOW[0] else 10)
    if not LOW[0]:  # four spouts let the water fall from the upper basin into the lower
        solids([box((math.cos(a) * .72, math.sin(a) * .72, 1.47), (.14, .10, .06), c('stoned', .1), STONE, R=np.array([(math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1.)]), bev=0) for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)])
        from setkit.core import add
        from street_tools import CALM
        for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4):
            path = [(.79 + .10 * t ** .5 * 1.3, 1.49 - .97 * t * t) for t in np.linspace(0, 1, 6)]
            v = []
            for r, z in path:
                for s in (-1, 1):
                    x, y = math.cos(a) * r - math.sin(a) * .032 * s, math.sin(a) * r + math.cos(a) * .032 * s
                    v.append((x, z, -y))
            f = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(5)]
            add(v + v, f + [[i + 12 for i in q[::-1]] for q in f], [CALM] * 40, surface('spray'), True)


def statue(kind):
    """A hero of old in stone on a pedestal: a knight leaning on a sword, or a robed scholar with a book."""
    items = [block((0, 0, 0), (1.30, 1.30, .14), 'stoned', 0, .025, 0, STONE), block((0, 0, .14), (1.06, 1.06, .14), 'stone', .04, .025, 0, STONE), block((0, 0, .28), (.78, .78, .72), 'stone', -.02, .02, 0, STONE), block((0, 0, 1.0), (.94, .94, .12), 'stonel', 0, .03, 0, STONE)]
    items += small([box((0, -.395, .64), (.46, .016, .34), c('stonel', .05), STONE, bev=.006)])
    solids(items)
    z = 1.12
    seg = 7 if LOW[0] else 10
    s_ = lambda i, k: surface('stonel', (.02, -.05, .05)[(i * 2 + k) % 3])
    if kind == 'scholar':
        turned([(.27, z), (.25, z + .3), (.20, z + .75), (.23, z + 1.05), (.24, z + 1.28), (.10, z + 1.42)], 0, 0, s_, seg, smooth=True, wave=(.06, 1.0))
    else:
        for x in (-.11, .11):
            turned([(.11, z), (.10, z + .10), (.085, z + .35), (.12, z + .62), (.13, z + .78)], x, 0, s_, max(6, seg - 3), smooth=True)
        turned([(.24, z + .55), (.19, z + .82), (.25, z + 1.12), (.25, z + 1.30), (.09, z + 1.40)], 0, 0, s_, seg, smooth=True)
    turned([(.05, z + 1.36), (.105, z + 1.46), (.115, z + 1.57), (.085, z + 1.68), (0, z + 1.72)], 0, -.01, s_, seg, smooth=True)
    arms = [((-.27, 0, 1.24), (-.32, -.10, .98)), ((-.32, -.10, .98), (-.05, -.27, .88)), ((.27, 0, 1.24), (.32, -.10, .98)), ((.32, -.10, .98), (.05, -.27, .88))]
    up = np.array((0, 0, z))
    solids([rod(np.array(p) + up, np.array(q) + up, .068, c('stonel', dice(.04)), STONE, n=6) for p, q in arms])
    if kind == 'scholar':
        solids([Solid((x, -.30, z + .92), np.array([(1., 0, k), (0, .55, .83), (-k, -.83, .55)]), [(-.13, -.15), (.13, -.15), (.13, .15), (-.13, .15)], .022, c('stonel', .08), STONE, bev=chip(.008)) for x, k in ((-.12, .2), (.12, -.2))])
    else:
        solids([bar((0, -.29, z + .01), (0, -.29, z + .82), .085, .026, 'stonel', .06, 0, (0, 1., 0)), bar((-.15, -.29, z + .82), (.15, -.29, z + .82), .04, .045, 'stoned', .1, 0), rod((0, -.29, z + .82), (0, -.29, z + 1.0), .024, c('stoned', .1), STONE, n=6)])


def gallows():
    """The platform of boards on a square, with steps, a post, an arm and a brace. The rope is coiled over the arm: nobody hangs here."""
    items = boards(-.92, .92, -.92, .92, .78, .05, 8, 'y')
    for x in (-.84, .84):
        for y in (-.84, .84):
            items.append(block((x, y, 0), (.13, .13, .74), 'woodd', .16, .014))
    for s in (-1, 1):
        items += [bar((-.90, s * .86, .68), (.90, s * .86, .68), .07, .11, 'wood', .06, .010), bar((s * .86, -.90, .68), (s * .86, .90, .68), .07, .11, 'wood', .06, .010)]
        items += small([bar((s * .84, -.80, .10), (s * .84, .80, .62), .05, .07, 'woodd', .1, 0), bar((-.80, s * .84, .10), (.80, s * .84, .62), .05, .07, 'woodd', .1, 0)])
    for i in range(3):
        items.append(box((.30, -1.02 - .22 * i, .54 - .20 * i), (.62, .24, .045), c('plank', dice(.1)), WOOD, 1.0 + i, bev=chip(.008)))
    for x in (.0, .60):
        items.append(bar((x, -.90, .66), (x, -1.62, .02), .045, .10, 'woodd', .12, .008))
    items += [block((-.55, .40, .78), (.15, .15, 2.30), 'woodd', .18, .016), bar((-.68, .40, 3.02), (.62, .40, 3.02), .13, .13, 'woodd', .2, .016), bar((-.50, .40, 2.42), (.02, .40, 2.96), .08, .09, 'wood', .1, .010)]
    solids(items)
    for i in range(1 if LOW[0] else 4):
        ring((.30 + i * .030, .40, 3.0 - .010 * i), .115, .016, surface('rope', dice(.08)), 'x')


def brazier():
    """An iron basket of coals on three legs, for forts, graves and watchmen."""
    solids([rod((math.cos(a) * .27, math.sin(a) * .27, 0), (math.cos(a) * .13, math.sin(a) * .13, .66), .022, c('iron', .4), 0, n=5) for a in (.5, 2.6, 4.7)])
    seg = 8 if LOW[0] else 12
    turned([(.10, .60), (.24, .68), (.30, .84)], 0, 0, lambda i, k: surface('iron', .30 + .12 * (k % 2)), seg)
    turned([(.30, .84), (.33, .85), (.33, .89), (.285, .89), (.26, .78)], 0, 0, lambda i, k: surface('iron', .5), seg)
    disc(.27, .80, 0, 0, surface('coal'), seg)
    from street_tools import ember
    for i in range(4 if LOW[0] else 13):
        a, r = i * 2.4, .20 * math.sqrt((i + .3) / (4 if LOW[0] else 13))
        ember(math.cos(a) * r, math.sin(a) * r, .85 - .8 * r * r, R.uniform(.040, .060) * (1.6 if LOW[0] else 1))


def standing_stone():
    """An old upright stone, taller than a man, hewn by the weather, moss at its foot and on its shoulder."""
    from setkit.core import add
    from street_tools import lay
    seg, rows = (6, 5) if LOW[0] else (9, 9)
    j = [R.uniform(.80, 1.18) for _ in range(seg)]
    wide = lambda t: .32 * (1 - .10 * t - .55 * max(0, t - .72) ** 1.2 * 2.2)
    v = []
    for i in range(rows):
        t = i / (rows - 1)
        for k in range(seg):
            a = k * math.tau / seg
            r = wide(t) * j[k] * R.uniform(.93, 1.07)
            v.append((math.cos(a) * r * 1.15 + .05 * t, -.05 + 2.05 * t + (.10 * math.cos(a) if i == rows - 1 else dice(.03)), -math.sin(a) * r * .70))
    f, uv, ms = [], [], []
    for i in range(rows - 1):
        for k in range(seg):
            q = [i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k]
            f += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if (i + k) % 2 else [[q[0], q[1], q[3]], [q[1], q[2], q[3]]]
            ms += [surface('moss', dice(.10) - .1) if R.random() < (.55 if i == 0 else .12 if i == 1 else 0) else surface('stoned', dice(.05) - .04) for _ in (0, 1)]
            m = ms[-1]
            for tri in f[-2:]:
                uv += lay(m, [(v[a][1], (a % seg if not (a % seg == 0 and k == seg - 1) else seg) * .24) for a in tri], .3 + i * .01)
    top = [(rows - 1) * seg + k for k in range(seg)]
    add(v, f + [top], uv + lay(surface('stoned'), [(v[a][0], v[a][2]) for a in top], .7), ms + [surface('stoned', .08)])


# ---- by the water ----------------------------------------------------------------------------------------------------------------
def boat(k=1.0, oars=True, deck=0):
    """A clinker-built rowing boat drawn up on the shore, oars in it. Its bow looks east. k: how many times larger. deck: boards at this
    height from side to side (a boat that lies in the water: none of it shows inside)."""
    n = 6 if LOW[0] else 10
    ribs = np.sin(np.linspace(-.9, math.pi / 2, n + 1))
    ribs = (ribs - ribs[0]) / (1 - ribs[0]) * 2 - 1
    half = lambda u: .52 * (max(0, 1 - u ** 2.1) ** .72 if u > 0 else 1 - .42 * abs(u) ** 2.2)
    keel = lambda u: .06 + .30 * max(0, u - .35) ** 1.6 + .10 * max(0, -u - .55) ** 1.5
    top = lambda u: .50 + .17 * abs(u) ** 2.4
    rows = 4
    from setkit.core import add
    from street_tools import CALM, lay
    for s in (-1, 1):
        for j in range(rows):
            m, inner = surface('plank', dice(.14) + (.10 if j == rows - 1 else 0)), surface('wood', dice(.08) - .1)
            v = []
            for u in ribs:
                for t, out in ((j / rows, .014), ((j + (1.16 if j < rows - 1 else 1)) / rows, 0)):  # (each board lies over the one below it)
                    w = half(u) * math.sin(t * math.pi / 2) ** .62 + out * (u < .97)
                    v.append((u * 1.45 * k, (keel(u) + (top(u) - keel(u)) * t ** 1.25) * k, -s * w * k))
            f = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1][::s] for i in range(n)]
            uv = lambda m_: [p for q in f for p in lay(m_, [(v[a][0], v[a][1]) for a in q], j * .3 + s)]
            add(v, f, uv(m), m, True)
            add([(x, y, z + s * .034) for x, y, z in v], [q[::-1] for q in f], [p for q in f for p in lay(inner, [(v[a][0], v[a][1]) for a in q[::-1]], j * .3)], inner, True)
    items = []
    big = lambda q: q if k == 1 else Solid(np.asarray(q.o) * k, q.R, [(a * k, b * k) for a, b in q.poly], q.ht * k, q.rgb, q.kind, q.seed, bev=q.bev)
    prof = [(math.sin(t * math.pi / 2) ** .62 * half(-1), keel(-1) + (top(-1) - keel(-1)) * t ** 1.25) for t in (0, .25, .5, .75, 1)]
    items.append(Solid((-1.45, 0, 0), np.array([(0, 1., 0), (0, 0, 1.), (1., 0, 0)]), [(-w, z) for w, z in prof[::-1]] + [(w, z) for w, z in prof[1:]], .022, c('plank', .05), WOOD, 1.0, bev=0))  # the transom
    for i in range(n):
        for s in (-1, 1):
            u, w = ribs[i], ribs[i + 1]
            items.append(bar((u * 1.45, s * half(u), top(u) + .01), (w * 1.45, s * half(w), top(w) + .01), .055, .040, 'woodd', .22, 0))
    wide = lambda x, h: half(x / 1.45) * math.sin(max(0, (h - keel(x / 1.45)) / (top(x / 1.45) - keel(x / 1.45))) ** .8 * math.pi / 2) ** .62
    for x in (-.62, .10, .72):
        w = min(wide(x - .1, .33), wide(x + .1, .33))
        items.append(bar((x, -w, .36), (x, w, .36), .20, .035, 'plank', dice(.1), .008))
    if deck:
        cuts = np.linspace(-1.43, 1.30, 4 if LOW[0] else 12)
        for a, b in zip(cuts, cuts[1:]):
            w = min(wide(a, deck), wide(b, deck))
            items.append(bar(((a + b) / 2, -w, deck), ((a + b) / 2, w, deck), b - a - .006, .02, 'plank', dice(.10) - .12, 0))
    else:
        items += [bar((-1.10, 0, .10), (1.0, 0, .10), .30, .03, 'plank', -.1, 0)]
    for s in (-1, 1) if oars else ():
        items.append(round_((-1.10, s * .16, .45), (.62, s * .10, .47), .020, 'plank', .2, 6))
        items.append(bar((.60, s * .10, .47), (1.02, s * .085, .475), .10, .018, 'plank', .24, 0))
    solids([big(q) for q in items])


def fishing_boat():
    """A fishing boat of two men, 5.8 long: a mast with its sail furled on the yard, a barrel and a heap of net."""
    boat(2.0, False, .23)
    items = [round_((.55, 0, .15), (.55, 0, 4.0), .070, 'woodd', .25, 8), round_((.55, 0, 2.55), (-2.1, 0, 2.95), .045, 'wood', .1, 6)]
    n = 3 if LOW[0] else 7
    for i in range(n):  # the furled sail, tied to the yard
        a, b = i / n, (i + 1) / n
        p = lambda t: (.40 - 2.35 * t, 0, 2.60 + .355 * t)
        items.append(rod(p(a), p(b), .115 + dice(.012) - .03 * a, c('linen', dice(.06) - .1), 0, n=5 if LOW[0] else 7))
        items += small([rod(tuple(np.array(p(b)) - (.02, 0, 0)), tuple(np.array(p(b)) + (.02, 0, 0)), .125 - .03 * a, c('rope', -.1), 0, n=6)])
    for q in ((2.55, 0, 1.36), (-2.35, .50, 1.18), (-2.35, -.50, 1.18)):
        items += small([rod((.55, 0, 3.85), q, .012, c('rope', -.2), 0, n=3)])
    solids(items)


def net_rack():
    """Poles with a fishing net spread over them to dry, floats along its edge."""
    items = []
    for x in (-.80, .80):
        for s in (-1, 1):
            items.append(round_((x, s * .34, 0), (x, -s * .03, 1.52), .034, 'woodd', .2 + dice(.1), 6))
    items.append(round_((-.98, 0, 1.42), (.98, 0, 1.42), .034, 'wood', .1, 6))
    solids(items)
    from setkit.core import add
    from street_tools import CALM
    m = surface('rope', -.12)
    nx, nz = (8, 5) if LOW[0] else (14, 8)
    at = lambda u, w: np.array((-.84 + 1.68 * u, 1.46 - w * 1.12 - .05 * math.sin(u * 9) * w, .03 + w * .30 + .04 * math.sin(u * 7 + w * 4)))
    v, f = [], []
    strands = [(at(i / nx, j / nz), at((i + 1) / nx, (j + 1) / nz)) for i in range(nx) for j in range(nz)] + [(at((i + 1) / nx, j / nz), at(i / nx, (j + 1) / nz)) for i in range(nx) for j in range(nz)]
    for p, q in strands:  # one flat strand seen from the south, a second skin behind is not needed: the back lies in its own shade
        d = q - p
        e = np.cross(d, (0, .2, 1.))
        e = e / np.linalg.norm(e) * .0075
        k = len(v)
        v += [tuple(p - e), tuple(q - e), tuple(q + e), tuple(p + e)]
        f.append([k, k + 1, k + 2, k + 3] if np.cross(d, e)[2] > 0 else [k + 3, k + 2, k + 1, k])
    add(v, f, [CALM] * (4 * len(f)), m)
    if not LOW[0]:
        for i in range(6):
            p = at((i + .5) / 6, 1.0)
            turned([(.0, -.045 + p[1]), (.045, p[1]), (.0, .045 + p[1])], p[0], -p[2], lambda a, b: surface('red', -.1), 6, smooth=True)


def ore_heap():
    """Broken ore, thrown on a heap."""
    items, n = [], 10 if LOW[0] else 22
    for i in range(n):
        a, r = i * 2.4, .56 * math.sqrt((i + .5) / n)
        size = R.uniform(.24, .36) * (1.3 if LOW[0] else 1)
        items.append(rough((math.cos(a) * r, math.sin(a) * r, .34 * (1 - (r / .62) ** 1.6) + .05), size, ('stoned', 'rust', 'stoned', 'stone')[i % 4], -.14))
    solids(items)


def lamp_post():
    """A tall oak post with an arm and a hanging lantern, for streets where the owner's lamp would stand too close to the next."""
    items = [block((0, 0, 0), (.34, .34, .16), 'stone', 0, .03, 0, STONE), block((0, 0, .16), (.14, .14, 2.34), 'woodd', .2, .018), bar((0, .10, 2.36), (0, -.62, 2.36), .08, .09, 'woodd', .24, .010), bar((0, -.02, 1.98), (0, -.36, 2.34), .055, .06, 'wood', .1, 0)]
    solids(items)
    lantern_at(0, -.50, 1.92)


def lantern_at(x, y, z):
    """An iron lantern hanging, its foot at z: four panes that shine by night."""
    from setkit.core import add
    from street_tools import CALM, PANE
    r, h = .095, .24
    solids([rod((x, y, z + h + .09), (x, y, z + h + .20), .010, c('iron', .5), 0, n=4), box((x, y, z + .015), (.23, .23, .03), c('iron', .4), 0, bev=0), box((x, y, z + h + .015), (.25, .25, .03), c('iron', .4), 0, bev=0), box((x, y, z + h + .055), (.13, .13, .055), c('iron', .5), 0, bev=0)]
           + small([box((x + a * .098, y + b * .098, z + h / 2 + .01), (.022, .022, h - .02), c('iron', .5), 0, bev=0) for a in (-1, 1) for b in (-1, 1)]))
    p = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        add([(x + a[0] * r, z + .03, -(y + a[1] * r)), (x + b[0] * r, z + .03, -(y + b[1] * r)), (x + b[0] * r, z + h, -(y + b[1] * r)), (x + a[0] * r, z + h, -(y + a[1] * r))], [[0, 1, 2, 3]], [CALM] * 4, PANE)


MADE = {'hitching_post': hitching_post, 'cart': cart, 'barrow': barrow, 'bench': bench, 'signpost': signpost, 'sack': sack, 'sacks': sacks, 'bucket': bucket, 'tub': tub,
        'fence': fence, 'fence_broken': fence_broken, 'fence_corner': fence_corner, 'fence_gate': fence_gate, 'wall_low': wall_low, 'ladder': ladder, 'laundry': laundry,
        'coop': coop, 'outhouse': outhouse, 'fountain': fountain, 'statue_knight': lambda: statue('knight'), 'statue_scholar': lambda: statue('scholar'), 'gallows': gallows,
        'brazier': brazier, 'standing_stone': standing_stone, 'boat': boat, 'fishing_boat': fishing_boat, 'net_rack': net_rack, 'ore_heap': ore_heap, 'lamp_post': lamp_post}
