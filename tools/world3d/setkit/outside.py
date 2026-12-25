"""What stands in front of a building: steps, woodpiles, benches, chimneys, tubs, vines."""
import math
from .core import CANDLE, PANE, M, R, glow, lamp
from .build import beam, box, flat, lathe, obox, rock, stone_block, stones, tube
from . import clutter


def steps(x0, x1, z, rise, n=2, deep=.34, mat=None):
    """Stone steps up to a door in the south wall; z: the wall's face."""
    for i in range(n):
        h = rise * (n - i) / n
        stone_block(x0 - .06 * i, -.06, z, x1 + .06 * i, h - .015, z + deep * (i + 1), mat or M.mortar, (.55, .3), .02)


def chimney(x0, z0, x1, z1, h0, h1, mat=None):
    """A stone stack with a lip and two clay pots."""
    stone_block(x0, h0, z0, x1, h1, z1, mat, (.32, .2), .045)
    stone_block(x0 - .07, h1 - .02, z0 - .07, x1 + .07, h1 + .14, z1 + .07, mat, (.4, .16), .03)
    for t in (.3, .72):
        lathe([(.12, 0), (.10, .26), (.125, .30), (.09, .30), (.08, .2)], (x0 + (x1 - x0) * t, h1 + .14, (z0 + z1) / 2), M.terracotta.tinted(.8, .7, .65), 8, cap=False)


def tub(x, z, h=0.0, s=1.0, flowers=True):
    """Half a barrel with flowers."""
    lathe([(.22 * s, 0), (.27 * s, .30 * s), (.25 * s, .30 * s), (.24 * s, .26 * s), (0, .26 * s)], (x, h, z), M.oak.tinted(.7, .6, .5), 10, cap=False)
    lathe([(.262 * s, .20 * s), (.272 * s, .24 * s)], (x, h, z), M.iron, 10, cap=False)
    foliage(x, h + .32 * s, z, .26 * s, 34, M.flowers if flowers else M.leaves)


def foliage(x, h, z, r, n=40, mat=None, squash=.8, leaf=.12):
    """A clump of single leaves."""
    import numpy as np
    from .core import add
    from .build import unit
    mat = mat or M.leaves
    for i in range(n):
        d = unit(np.array([R.gauss(0, 1), R.gauss(.35, 1), R.gauss(0, 1)]))
        p = np.array((x, h, z)) + d * r * R.uniform(.55, 1) * (1, squash, 1)
        a = unit(np.cross(d, unit(np.array([R.gauss(0, 1) for _ in range(3)]))))
        b = np.cross(d, a)
        s = leaf * R.uniform(.7, 1.25)
        q = [p - a * s, p + b * s * .55, p + a * s, p - b * s * .55]
        t = R.random()
        if np.cross(q[1] - q[0], q[2] - q[0]) @ d < 0:
            q.reverse()
        add(q, [[0, 1, 2, 3]], [(t, t), (t + .06, t + .03), (t + .12, t), (t + .06, t - .03)], mat.pick())


def vine(ax, at, u0, h0, u1, h1, wide=.35, n=90):
    """A climber along a line on a wall: ax 'z' looks south, 'x' looks east."""
    import numpy as np
    put = (lambda a, b, d: (a, b, at + d)) if ax == 'z' else (lambda a, b, d: (at + d, b, a))
    path = [(u0 + (u1 - u0) * t + math.sin(t * 7) * .08, h0 + (h1 - h0) * t) for t in [i / 8 for i in range(9)]]
    tube([put(a, b, .03) for a, b in path], [.03 * (1 - .8 * i / 8) for i in range(9)], M.bark, 4)
    from .core import add
    for i in range(n):
        t = R.random() ** .8
        a = u0 + (u1 - u0) * t + math.sin(t * 7) * .08 + R.gauss(0, wide * .4)
        b = h0 + (h1 - h0) * t + R.gauss(0, wide * .4)
        s, w, d = R.uniform(.06, .11), R.uniform(0, 6.28), R.uniform(.03, .12)
        q = [put(a + math.cos(w + k * 1.571) * s * (1, .6)[k % 2], b + math.sin(w + k * 1.571) * s * (1, .6)[k % 2], d + (.03 if k == 0 else 0)) for k in range(4)]
        t = R.random()
        add(q if ax == 'z' else q[::-1], [[0, 1, 2, 3]], [(t, t), (t + .06, t + .03), (t + .12, t), (t + .06, t - .03)], M.leaves.pick())


def wall_lamp(S, ax, at, u, h, power=30, group='B', note=True):
    """The owner's wall lantern with a lit core and its lamp."""
    from .models import place
    x, z = (u, at + .10) if ax == 'z' else (at + .10, u)
    place('lantern_wall', x, h, z, 'S' if ax == 'z' else 'E')
    x, z = (u, at + .13) if ax == 'z' else (at + .13, u)
    obox((x, h + .20, z), (.10, .17, .10), glow(group, shown=PANE))
    lamp(group, (x + (0 if ax == 'z' else .16), h + .12, z + (.16 if ax == 'z' else 0)), power, CANDLE, .07, note=note)
