"""Furniture by its tag in data/settlement/furniture.json. Each word places the model and writes the plan entry in one go.

f.stool(S, (5, 3)) stands in the middle of cell (5, 3). facing: the way its front looks. Where MODELS.md has a model it is used;
the rest is made here. Tags still without a word raise an error that says so: they come with the first set that needs them.
"""
import math
import numpy as np
from .core import M, R, glow, lamp
from .build import beam, box, lathe, obox, tube
from .models import FACING, place

STEP = {'N': (0, -1), 'E': (1, 0), 'S': (0, 1), 'W': (-1, 0)}


def _mid(cell, size):
    return cell[0] + size[0] / 2, cell[1] + size[1] / 2


def booth(S, cell, facing='S', h=0.0, floor=0, off=(0, 0), tint=None, scale=1.0):
    """Two benches and a table, 3 x 2 cells. facing S: benches north and south of the table, open to the east side."""
    size = (2, 3) if facing in 'EW' else (3, 2)
    x, z = _mid(cell, size)
    place('booth', x + off[0], h, z + off[1], 0 if facing in 'EW' else 90, tint, scale)
    S.piece('booth', cell, size, facing, 'seat', floor=floor)
    S.prop_slot('table_top', (x + off[0], h + .79 * (1 if scale == 1 else scale * 1.01), z + off[1]), .5)
    return x + off[0], z + off[1]


def bar_counter(S, cell, length=5, facing='S', h=0.0, corner=None, floor=0, use=None, staff=None, back=None):
    """Straight pieces side by side; corner 'E' or 'W' ends the bar with the corner block. back: the counter then turns there and
    runs north to this z, so nobody walks round its end."""
    from .models import size as model_size
    w = model_size('bar_straight')[0]
    x0, x1, z = cell[0] + .02, cell[0] + length - .02, cell[1] + .5
    front = z + model_size('bar_straight')[2] / 2
    top = [M.table.tinted(*t) for t in ((1.0, .84, .7), (.92, .78, .66), (1.06, .9, .74))]
    if corner:
        c = model_size('bar_corner')[0]
        cx = x1 - c / 2 if corner == 'E' else x0 + c / 2
        place('bar_corner', cx, h, front - c / 2, 0 if corner == 'E' else -90)
        if back is not None:  # the return: panelled boards under the same worn top
            side = cx + (c / 2 - .60 if corner == 'E' else -c / 2)
            box(side + .06, h, back, side + .54, h + 1.08, front - c + .02, M.oak.tinted(.72, .56, .42))
            for k in range(4):  # battens and two rails, like the counter's front
                c_ = back + .06 + (front - c - back - .10) * k / 3
                beam((side + .56, h + .08, c_), (side + .56, h + 1.04, c_), .035, .075, M.oak.tinted(.55, .42, .32), sag=0)
            for y in (.12, .98):
                beam((side + .555, h + y, back), (side + .555, h + y, front - c + .02), .035, .09, M.oak.tinted(.55, .42, .32), sag=0)
            for i in range(2):
                beam((side + .15 + i * .30, h + 1.125, back - .02), (side + .15 + i * .30, h + 1.125, front - 1.09), .294, .075, top[i], sag=0)
        x0, x1 = (x0, x1 - c + .04) if corner == 'E' else (x0 + c - .04, x1)
    n = max(1, math.ceil((x1 - x0) / (w * .985) - .15))
    for i in range(n):
        place('bar_straight', x0 + (i + .5) * (x1 - x0) / n, h, z, FACING[facing])
    a, b = cell[0] - .05, cell[0] + length + .02  # one worn top over all of them, bowed a little by the years
    for i in range(4 if corner else 3):
        beam((a + R.uniform(-.03, .03), h + 1.125, front + .12 - (i + .5) * .29), (b + R.uniform(-.02, .02) if i < 3 else a + 1.35, h + 1.125, front + .12 - (i + .5) * .29), .284, .075, top[i % 3], sag=.012 if i < 3 else 0, segs=5)
    beam((a + .5, h + .16, z + .52), (b - .1, h + .16, z + .52), .045, .045, M.brass, sag=.01)
    for i in range(max(2, round(length / 1.5))):
        u = a + .6 + i * (b - a - .9) / max(1, round(length / 1.5) - 1)
        beam((u, h + .16, z + .40), (u, h + .16, z + .52), .035, .035, M.brass, sag=0)
    d = STEP[facing]
    S.piece('bar_counter', cell, (length, 1), facing, 'counter', use or (cell[0] + 1, cell[1] + d[1]), staff or (cell[0] + 1, cell[1] - d[1]), floor=floor)
    for i in range(3):
        S.prop_slot('bar_top', (cell[0] + length * (i + .5) / 3, h + 1.165, z), .34)


def plank_door(S, x, z0, z1, h=0.0, high=1.95, part_name='in_store_door'):
    """A boarded door in a wall that runs north and south, its face to the east; the leaf is a part of its own. Hinge at (x, z0)."""
    from .core import part
    pale, rail = M.oak.tinted(.92, .70, .50), M.oak.tinted(.55, .42, .32)
    n = 5
    with part(part_name):
        for i in range(n):
            c_ = z0 + .02 + (z1 - z0 - .04) * (i + .5) / n
            beam((x, h + .03, c_), (x, h + high, c_), .05, (z1 - z0 - .04) / n - .010, pale, sag=0, up=(1, 0, 0))
        for y in (.35, high - .30):
            beam((x + .04, h + y, z0 + .05), (x + .04, h + y, z1 - .05), .04, .12, rail, sag=0)
            beam((x + .065, h + y, z0 + .03), (x + .065, h + y, z0 + .45), .015, .05, M.iron, sag=0)
        beam((x + .04, h + .42, z1 - .10), (x + .04, h + high - .38, z0 + .10), .035, .10, rail, sag=0)
        tube([(x + .05, h + 1.05, z1 - .14), (x + .10, h + .99, z1 - .14), (x + .05, h + .93, z1 - .14)], .014, M.iron, 4)


def bar_end(S, cell, h=0.0, floor=0):
    """One more length of counter beyond the swinging door, up to a wall."""
    x, z = _mid(cell, (1, 1))
    place('bar_straight', x, h, z)
    for i in range(3):
        beam((x - .50, h + 1.125, z + .365 - i * .29), (x + .50, h + 1.125, z + .365 - i * .29), .284, .075, M.table.tinted(*((1.0, .84, .7), (.92, .78, .66), (1.06, .9, .74))[i]), sag=0)
    S.piece('table', cell, (1, 1), floor=floor)


def bar_gate(S, x0, x1, z, h=0.0, part_name='in_bar_door', ajar=9):
    """The barkeeper's swinging door in the line of the counter, as high as the counter, facing the street. The leaf is a part of its
    own, so that the game can swing it about its hinge at (x1, z)."""
    from .core import part
    for x in (x0 + .05, x1 - .05):  # the two posts it hangs between
        beam((x, h, z), (x, h + 1.24, z), .11, .11, M.beam, sag=0)
        obox((x, h + 1.26, z), (.16, .05, .16), M.brass)
    a = math.radians(ajar)
    L, n = x1 - x0 - .24, 6
    p = lambda u, y, v=0: (x1 - .12 - u * math.cos(a) + v * math.sin(a), h + y, z + u * math.sin(a) + v * math.cos(a))
    pale, rail = M.oak.tinted(1.0, .78, .58), M.oak.tinted(.62, .46, .34)
    with part(part_name):
        for i in range(n):  # upright boards, their tops cut to a shallow bow, daylight under them
            u = L * (i + .5) / n
            beam(p(u, .18), p(u, 1.12 - .11 * math.sin(math.pi * (i + .5) / n)), L / n - .012, .045, pale, sag=0, up=(math.sin(a), 0, math.cos(a)))
        for y in (.32, .84):
            beam(p(.02, y, .04), p(L - .02, y, .04), .04, .10, rail, sag=0)
            beam(p(0, y, .066), p(.36, y, .066), .015, .05, M.brass, sag=0)  # long hinges
        beam(p(L - .08, .38, .04), p(.08, .78, .04), .035, .09, rail, sag=0)
        tube([p(L - .09, .66, .05), p(L - .12, .60, .10), p(L - .09, .54, .05)], .013, M.brass, 4)


def stool(S, cell, h=0.0, floor=0, off=(0, 0)):
    x, z = _mid(cell, (1, 1))
    place('stool', x + off[0], h, z + off[1], R.uniform(0, 360))
    S.piece('stool', cell, (1, 1), 'N', 'seat', floor=floor)


def round_table(S, cell, h=0.0, kind='table_round', chairs='NESW', floor=0, out=.98, skew=14, off=(0, 0), scale=1.0):
    """A round table in the middle of `cell` with chairs on the cells beside it. kind: table_round or table_gambling."""
    x, z = _mid(cell, (1, 1))
    x, z = x + off[0], z + off[1]
    place(kind, x, h, z, R.uniform(0, 360), scale=(scale, 1, scale) if scale != 1 else 1.0)
    S.piece('round_table', cell, floor=floor)
    S.prop_slot('table_top', (x, h + (.81 if kind == 'table_round' else .92), z), .5)
    for c in chairs:
        d = STEP[c]
        back = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}[c]  # the chair looks at the table
        o = out * R.uniform(.96, 1.10)
        p = x + d[0] * o + R.uniform(-.05, .05), z + d[1] * o + R.uniform(-.05, .05)
        place('chair', p[0], h, p[1], FACING[back] + R.uniform(-skew, skew))
        S.piece('taproom_chair', (cell[0] + d[0], cell[1] + d[1]), (1, 1), back, 'seat', floor=floor, at=p)
    return x, z


def small_table(S, cell, chairs='NS', h=0.0, floor=0, out=.74, mat=None, turn=0, off=(0, 0)):
    """A square table for two, its chairs on the cells beside it."""
    x, z = _mid(cell, (1, 1))
    x, z = x + off[0], z + off[1]
    top, T = mat or M.table, np.array([[math.cos(math.radians(turn)), 0, math.sin(math.radians(turn))], [0, 1, 0], [-math.sin(math.radians(turn)), 0, math.cos(math.radians(turn))]])
    p = lambda a, b, c: tuple(np.array((x, h, z)) + T @ np.array((a, b, c)))
    for i in range(4):
        c = -.33 + i * .22
        beam(p(-.44, .745, c), p(.44, .745, c), .212, .055, top, sag=.003)
    for a in (-.34, .34):
        for c in (-.32, .32):
            beam(p(a, 0, c), p(a, .72, c), .085, .085, M.oak, sag=0)
        beam(p(a, .22, -.32), p(a, .22, .32), .05, .07, M.oak, sag=0)
    S.piece('table', cell, (1, 1), floor=floor)
    S.prop_slot('table_top', (x, h + .775, z), .27)
    for c in chairs:
        d, back = STEP[c], {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}[c]
        o = out * R.uniform(.96, 1.12)
        p = x + d[0] * o + R.uniform(-.04, .04), z + d[1] * o + R.uniform(-.04, .04)
        place('chair', p[0], h, p[1], FACING[back] + turn + R.uniform(-12, 12))
        S.piece('chair', (cell[0] + d[0], cell[1] + d[1]), (1, 1), back, 'seat', floor=floor, at=p)
    return x, z


taproom_chair = None  # placed by round_table


def chair(S, cell, facing='S', h=0.0, floor=0, off=(0, 0)):
    x, z = _mid(cell, (1, 1))
    place('chair', x + off[0], h, z + off[1], FACING[facing] + R.uniform(-8, 8))
    S.piece('chair', cell, (1, 1), facing, 'seat', floor=floor, at=(x + off[0], z + off[1]))


def table(S, cell, size=(2, 1), h=0.0, floor=0, mat=None, off=(0, 0)):
    """A plain trestle table."""
    x, z = _mid(cell, size)
    x, z = x + off[0], z + off[1]
    L, D = size[0] * .88, size[1] * .82
    n = 4
    for i in range(n):
        b = (i + .5) / n * D - D / 2
        beam((x - L / 2 + R.uniform(-.03, .03), h + .74, z + b), (x + L / 2 + R.uniform(-.03, .03), h + .74, z + b), D / n - .008, .06, mat or M.table, sag=.004)
    for s in (-1, 1):
        beam((x + s * L * .36, h + .04, z - D * .4), (x + s * L * .36, h + .04, z + D * .4), .1, .08, M.oak, sag=0)
        beam((x + s * L * .36, h + .06, z), (x + s * L * .36, h + .72, z), .1, .24, M.oak, sag=0, up=(1, 0, 0))
    beam((x - L * .36, h + .28, z), (x + L * .36, h + .28, z), .06, .1, M.oak)
    S.piece('table', cell, size, floor=floor)
    S.prop_slot('table_top', (x, h + .775, z), .32)
    return x, z


def bench(S, cell, size=(2, 1), facing='S', h=0.0, floor=0, plan=True, off=(0, 0)):
    x, z = _mid(cell, size)
    x, z = x + off[0], z + off[1]
    L = max(size) * .86
    along = (0, 1) if size[0] < size[1] or size[0] == size[1] and facing in 'EW' else (1, 0)
    p = lambda u, y, v=0: (x + along[0] * u + along[1] * v, h + y, z + along[1] * u + along[0] * v)
    for v in (-.09, .09):
        beam(p(-L / 2, .45, v), p(L / 2, .45, v), .17, .055, M.oak)
    for u in (-L * .38, L * .38):
        beam(p(u, 0), p(u, .43), .28, .07, M.oak, sag=0, up=(along[0], 0, along[1]))
    if plan:
        S.piece('bench', cell, size, facing, 'seat', floor=floor)


def long_table(S, cell, size=(1, 4), h=0.0, floor=0, off=(0, 0), out=.76):
    """A long table that runs north and south, two benches on each of its long sides (on the cells east and west of it)."""
    x, z = _mid(cell, size)
    x, z = x + off[0], z + off[1]
    L, D = size[1] * .96, .82
    for i in range(4):  # worn boards with uneven ends
        c = -D / 2 + (i + .5) * D / 4
        a, b = z - L / 2 + R.uniform(-.05, .03), z + L / 2 + R.uniform(-.03, .05)
        beam((x + c, h + .745, a), (x + c, h + .745, b), D / 4 - .008, .065, M.table.tinted(*(R.uniform(.70, .84) * k_ for k_ in (1, .94, .88))), sag=.006, segs=3)
    for k in (-.41, 0, .41):  # crossed trestles under a cross beam
        u = z + L * k
        beam((x - D * .44, h + .68, u), (x + D * .44, h + .68, u), .10, .08, M.oak, sag=0)
        beam((x - D * .40, h, u), (x + D * .26, h + .66, u), .09, .09, M.oak, sag=0)
        beam((x + D * .40, h, u + .09), (x - D * .26, h + .66, u + .09), .09, .09, M.oak, sag=0)
    beam((x, h + .33, z - L * .41), (x, h + .33, z + L * .41), .06, .11, M.oak, sag=0)
    S.piece('table', cell, size, floor=floor)
    for k in (-.34, 0, .34):
        S.prop_slot('table_top', (x, h + .78, z + L * k), .36)
    half = size[1] // 2
    for s, face in ((-1, 'E'), (1, 'W')):
        for i in range(2):
            at = (cell[0] + s, cell[1] + i * half)
            bench(S, at, (1, half), face, h, floor, off=(off[0] - s * (1 - out) + (-.10 if s < 0 else 0) + R.uniform(-.03, .03), off[1] + (i - .5) * .10))
    return x, z


def _seat(p, W, D, arm, back, slats, wood):
    """Frame of an armchair or a settle at p(u, y, v): u along the seat, v to the front."""
    dark = wood.tinted(.78, .72, .68)
    n = 3
    for i in range(n):
        v = D * (i / (n - 1) - .5) * .80 + .03
        beam(p(-W / 2 + .04, .43, v), p(W / 2 - .04, .43, v), D * .80 / (n - 1) * .86, .05, wood, sag=.004)
    for u in (-W / 2, W / 2):
        beam(p(u, 0, D / 2 - .03), p(u, arm, D / 2 - .03), .075, .075, dark, sag=0)
        beam(p(u, 0, -D / 2 + .05), p(u, back, -D / 2 - .06), .08, .08, dark, sag=0)
        beam(p(u, arm + .02, -D / 2 - .02), p(u, arm + .02, D / 2 + .06), .10, .05, wood, sag=0)  # the arm
        beam(p(u, .20, -D / 2 + .05), p(u, .20, D / 2 - .03), .05, .06, dark, sag=0)
    for v in (-D / 2 + .03, D / 2 - .04):
        beam(p(-W / 2, .34, v), p(W / 2, .34, v), .05, .10, dark, sag=0)
    beam(p(-W / 2 - .03, back + .01, -D / 2 - .065), p(W / 2 + .03, back + .01, -D / 2 - .065), .07, .13, wood, sag=-.02, segs=4)  # the bowed head rail
    beam(p(-W / 2, .60, -D / 2 - .005), p(W / 2, .60, -D / 2 - .005), .045, .08, dark, sag=0)
    for i in range(slats):
        u = -W / 2 + W * (i + .5) / slats
        beam(p(u, .60, -D / 2 - .005), p(u, back - .03, -D / 2 - .06), W / slats * .55, .03, wood, sag=0)


def _turned(x, h, z, turn):
    a = math.radians(turn)  # as place(): 0 looks south
    return lambda u, y, v=0: (x + u * math.cos(a) + v * math.sin(a), h + y, z - u * math.sin(a) + v * math.cos(a))


def armchair(S, cell, facing='S', h=0.0, floor=0, off=(0, 0), turn=0):
    """A broad chair with arms and a high slatted back."""
    x, z = _mid(cell, (1, 1))
    _seat(_turned(x + off[0], h, z + off[1], FACING[facing] + turn), .64, .58, .68, 1.14, 4, M.oak.tinted(1.0, .80, .62))
    S.piece('chair', cell, (1, 1), facing, 'seat', floor=floor, at=(x + off[0], z + off[1]))


def settle(S, cell, size=(1, 2), facing='W', h=0.0, floor=0, off=(0, 0), turn=0):
    """A wooden settle: a bench for two with arms and a slatted back."""
    x, z = _mid(cell, size)
    _seat(_turned(x + off[0], h, z + off[1], FACING[facing] + turn), max(size) * .86, .56, .66, 1.04, 11, M.oak.tinted(.95, .74, .58))
    S.piece('bench', cell, size, facing, 'seat', floor=floor, at=(x + off[0], z + off[1]))


def low_table(S, cell, h=0.0, floor=0, off=(0, 0), size=(.62, 1.10)):
    """A low table for the seats by a fire."""
    x, z = _mid(cell, (1, 1))
    x, z = x + off[0], z + off[1]
    w, d = size
    for i in range(3):
        c = x - w / 2 + (i + .5) * w / 3
        beam((c, h + .43, z - d / 2 + R.uniform(-.02, .02)), (c, h + .43, z + d / 2 + R.uniform(-.02, .02)), w / 3 - .008, .055, M.table.tinted(.62, .52, .44), sag=.003)
    for a in (-1, 1):
        for b in (-1, 1):
            beam((x + a * w * .38, h, z + b * d * .40), (x + a * w * .38, h + .41, z + b * d * .40), .07, .07, M.oak, sag=0)
        beam((x + a * w * .38, h + .16, z - d * .40), (x + a * w * .38, h + .16, z + d * .40), .04, .05, M.oak, sag=0)
    S.piece('table', cell, (1, 1), floor=floor)
    S.prop_slot('table_top', (x, h + .46, z), .28)
    return x, z


def barrel(S, cell=None, at=None, h=0.0, s=1.0, floor=0, plan=True, lying=None, tag='barrel'):
    """An oak barrel with three iron hoops. lying 'S' or 'E': on its side, the head that way."""
    x, z = at if at else (_mid(cell, (1, 1)))
    ry, rx = {None: (R.uniform(0, 360), 0), 'S': (0, 90), 'E': (90, 90)}[lying]
    pr = [(r * s, y * s) for r, y in ((.25, 0), (.30, .16), (.335, .42), (.30, .68), (.25, .84))]
    lathe(pr, (x, h, z), M.oak.tinted(.80, .72, .62), 12, ry, rx, cap=False)
    lathe([(.245 * s, .80 * s), (.0, .80 * s)], (x, h, z), M.oak.tinted(.62, .55, .48), 12, ry, rx, cap=False)
    for r, y in ((.268, .06), (.332, .30), (.332, .50), (.268, .74)):
        lathe([((r + .012) * s, y * s), ((r + .012) * s, (y + .05) * s)], (x, h, z), M.iron.tinted(.55, .52, .5), 12, ry, rx, cap=False)
    if plan and cell:
        S.piece(tag, cell, floor=floor)


def keg(S, cell, h=0.0, floor=0, lying='S', two=True):
    """A cask on its cradle against the north wall, tap to the front, a smaller one on top. All of it stands in front of the wall."""
    x, z = _mid(cell, (1, 1))
    back = z - .5 + .34  # just clear of the drawn wall
    for u in (-.24, .24):
        beam((x + u, h + .12, back), (x + u, h + .12, back + .70), .1, .24, M.beam, sag=0)
    for w in (.10, .58):
        beam((x - .36, h + .20, back + w), (x + .36, h + .20, back + w), .09, .10, M.beam, sag=0)
    barrel(S, at=(x, back), h=h + .53, s=.86, lying='S', plan=False)
    beam((x, h + .38, back + .70), (x, h + .38, back + .80), .04, .04, M.brass)
    beam((x, h + .36, back + .78), (x, h + .46, back + .78), .025, .03, M.brass)
    if two:
        barrel(S, at=(x + .02, back + .04), h=h + 1.06, s=.66, lying='S', plan=False)
    S.piece('keg', cell, floor=floor)


def crate(S, cell=None, at=None, h=0.0, s=.6, floor=0, plan=True, turn=None):
    x, z = at if at else _mid(cell, (1, 1))
    ry = R.uniform(-14, 14) if turn is None else turn
    from .build import turned
    import numpy as np
    T = turned(ry)
    obox((x, h + s * .46, z), (s * .92, s * .9, s * .92), M.planks_old.tinted(.72, .6, .48), ry)
    p = lambda a, b, c: tuple(np.array((x, h, z)) + T @ np.array((a, b, c)))
    k = s / 2
    for a, c in ((-k, k), (k, k), (k, -k)):
        beam(p(a, 0, c), p(a, s * .94, c), .065, .065, M.oak, sag=0)
    for y in (.04, .88):
        beam(p(-k, s * y, k), p(k, s * y, k), .05, .07, M.oak, sag=0)
        beam(p(k, s * y, k), p(k, s * y, -k), .05, .07, M.oak, sag=0)
    if plan and cell:
        S.piece('crate', cell, floor=floor)


def sack(S, cell=None, at=None, h=0.0, s=1.0, floor=0, plan=True, rz=0):
    x, z = at if at else _mid(cell, (1, 1))
    lathe([(.17 * s, 0), (.24 * s, .10 * s), (.23 * s, .28 * s), (.15 * s, .42 * s), (.05 * s, .48 * s), (.09 * s, .56 * s)], (x, h, z), M.canvas.tinted(.78, .66, .5), 9, R.uniform(0, 360), 0, rz, squash=.8)
    if plan and cell:
        S.piece('sack', cell, floor=floor)


def shelf(S, cell, size=(2, 1), h=0.0, floor=0, mat=None, high=1.9, boards=4, fill=None):
    """An open shelf against the north wall. fill(x, h, z, width) puts things on each board."""
    x0, x1, z = cell[0] + .06, cell[0] + size[0] - .06, cell[1] + .49
    for x in (x0, x1):
        beam((x, h, z), (x, h + high, z), .07, .32, mat or M.beam, sag=0, up=(1, 0, 0))
    for i in range(boards):
        y = h + .30 + i * (high - .35) / (boards - 1)
        beam((x0, y, z), (x1, y, z), .32, .045, mat or M.beam, sag=.006)
        if fill:
            fill(x0 + .08, y + .023, z, x1 - x0 - .16)
    S.piece('shelf', cell, size, floor=floor)


def bookshelf(S, cell, facing='S', h=0.0, floor=0, along=0.0):
    x, z = _mid(cell, (1, 1))
    d = STEP[facing]
    place('bookshelf', x + d[0] * .20 + abs(d[1]) * along, h, z + d[1] * .20 + abs(d[0]) * along, facing)  # its back on the drawn wall
    S.piece('bookshelf', cell, (1, 1), facing, floor=floor)


def bed(S, cell, facing='S', h=0.0, floor=0, tint=None):
    size = (1, 2) if facing in 'NS' else (2, 1)
    x, z = _mid(cell, size)
    place('bed', x, h, z, facing, tint, scale=.92)
    S.piece('bed', cell, size, facing, 'bed', floor=floor)


def chest(S, cell, facing='S', h=0.0, floor=0, off=(0, 0)):
    """A plain iron-bound chest (the owner's `chest` takes its place once it is converted)."""
    x, z = _mid(cell, (1, 1))
    x, z = x + off[0], z + off[1]
    ry = FACING[facing]
    try:
        place('chest', x, h, z, ry)
    except KeyError:
        obox((x, h + .2, z), (.8, .4, .46), M.oak.tinted(.8, .66, .5), ry)
        obox((x, h + .47, z), (.82, .14, .48), M.oak.tinted(.9, .75, .55), ry, taper=.82)
        for u in (-.27, .27):
            c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry))
            obox((x + u * c, h + .275, z - u * s), (.07, .56, .50), M.iron.tinted(.6, .55, .5), ry)
    S.piece('chest', cell, (1, 1), facing, floor=floor)


def cooking_pot(S, cell, h=0.0, floor=0, use=None, at=None, plan=True):
    """An iron pot on a chain."""
    x, z = at if at else _mid(cell, (1, 1))
    lathe([(.10, 0), (.20, .05), (.24, .17), (.20, .28), (.215, .31), (.19, .31), (.17, .25), (.0, .23)], (x, h, z), M.iron.tinted(.5, .47, .45), 12, cap=False)
    tube([(x - .2, h + .29, z), (x - .12, h + .45, z), (x, h + .52, z), (x + .12, h + .45, z), (x + .2, h + .29, z)], .012, M.iron, 4)
    if plan:
        S.piece('cooking_pot', cell, role='workstation', use=use, floor=floor)


def carpet(S, x, z, h=0.0, turn=0, scale=1.0, tint=None, cell=None, size=(3, 2), floor=0):
    place('carpet', x, h, z, turn, tint, scale)
    if cell:
        S.piece('carpet', cell, size, floor=floor)


def __getattr__(tag):
    raise AttributeError('the set kit has no "%s" yet: add it to setkit/furniture.py with the first set that needs it' % tag)
