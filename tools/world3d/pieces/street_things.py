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


# ---- to sit, to read, to show the way ----------------------------------------------------------------------------------------
def bench():
    """A plank bench with a back."""
    items = boards(-.70, .70, -.22, .16, .47, .05, 3)
    for x in (-.54, .54):
        items += [bar((x, .14, 0), (x, .30, .98), .07, .06, 'woodd', .16, .010, (0, 1., 0)), bar((x, -.17, 0), (x, -.16, .42), .07, .07, 'woodd', .16, .010, (0, 1., 0)),
                  bar((x, -.20, .39), (x, .18, .39), .06, .07, 'woodd', .12, 0)]
    items += [bar((-.74, .205, .70), (.74, .205, .70), .034, .13, 'plank', dice(.1)), bar((-.74, .245, .89), (.74, .245, .89), .034, .13, 'plank', dice(.1))]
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


# ---- round a yard ------------------------------------------------------------------------------------------------------------
def post(x, y=0.0, h=1.08):
    return [block((x, y, 0), (.11, .11, h), 'greyd', .06 + dice(.05), .014)]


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


# ---- by the water ----------------------------------------------------------------------------------------------------------------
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


MADE = {'cart': cart, 'bench': bench, 'sack': sack, 'sacks': sacks, 'bucket': bucket, 
        'wall_low': wall_low, 'ladder': ladder,
        'coop': coop, 'fountain': fountain, 'statue_knight': lambda: statue('knight'), 'statue_scholar': lambda: statue('scholar'),
        'lamp_post': lamp_post}
