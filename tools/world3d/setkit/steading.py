"""What the approved farmhouse (farmhouse_yard.py) keeps about it, for its other shapes: the kitchen garden, the hen coop, things hung to dry."""
from .core import M, R, part
from .build import beam, flat, tube
from . import farm as fa, outside as o, clutter as c, castle as k
from .bring import bring
from .models import place

LIME, WARM, BLUE = (1.02, .96, .84), (1.10, .92, .72), (.86, .94, 1.04)
QUIET = (1.5, 1.42, 1.34)


def garden(x0, z0, x1, z1, kinds=('green', 'roots', 'red', 'beans'), poles=True):
    """A bed of dark earth between boards, a row of each."""
    n = len(kinds)
    step = (z1 - z0 - .48) / max(1, n - 1)
    with part('base'):
        flat([(x0, .02, z1), (x1, .02, z1), (x1, .02, z0), (x0, .02, z0)], M.mud.tinted(.80, .66, .52))
        for i in range(n):
            z = z0 + .24 + i * step
            tube([(x0 + .06, .02, z), (x0 + (x1 - x0) * .35, .05, z + .02), (x0 + (x1 - x0) * .7, .04, z - .02), (x1 - .06, .02, z)], .13, M.mud.tinted(.92, .76, .60), 6)
        for a, b in (((x0, z0), (x1, z0)), ((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1))):
            beam((a[0], .06, a[1]), (b[0], .06, b[1]), .07, .26, fa.BOARD, sag=0)
        for i, kind in enumerate(kinds):
            z, big = z0 + .24 + i * step, kind in ('green', 'red')
            m = max(3, round((x1 - x0) / (.42 if big else .30)))
            for j in range(m):
                x = x0 + .25 + j * (x1 - x0 - .5) / (m - 1) + R.uniform(-.04, .04)
                if big:
                    fa.cabbage(x, .08, z, R.uniform(.80, 1.1), kind == 'red')
                elif kind == 'roots':
                    o.foliage(x, .16, z, .11, 9, M.leaves.tinted(.9, 1.1, .6), 1.5, .10)
        for j in range(int((x1 - x0) / .62) if poles else 0):
            x = x0 + .4 + j * .6
            tube([(x, .0, z1 - .22), (x + .02, .72, z1 - .22)], .016, M.bark, 4)
            o.foliage(x, .36, z1 - .22, .16, 14, M.leaves.tinted(.85, 1.0, .55), 1.9, .085)


def coop(x, z, turn=25):
    with part('front_wall'):
        bring('st_coop_lo', x, -.08, z, turn, .95)


def hanging(x0, x1, z, y=2.42, n=4):
    """A beam under the ceiling with herbs and a ham."""
    beam((x0, y, z), (x1, y, z), .16, .16, M.beam, sag=.01)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .7) / (n + .4)
        fa.ham(x, y - .08, z) if i == n - 2 else c.herbs(x, y - .08, z, R.uniform(.8, 1.1))


def boots(x, z, turn=0):
    from .build import lathe, obox
    for d in (0, .17):
        lathe([(.055, 0), (.05, .22), (.06, .26)], (x + d, .02, z), M.leather.tinted(.62, .5, .4), 7, cap=False), obox((x + d, .05, z - .07), (.09, .08, .19), M.leather.tinted(.62, .5, .4), ry=turn)


def split_logs(x, z, n=9, row=4, along='z', h=-.08):
    """Split logs in a neat pile against a wall that looks south (along 'z') or east ('x')."""
    for i in range(n):
        y, q = divmod(i, row)
        u, v = q * .28 + .13 * (y % 2), h + .15 + y * .23
        a, b = ((x + u, v, z + .10), (x + u, v, z + .72)) if along == 'z' else ((x + .10, v, z + u), (x + .72, v, z + u))
        beam(a, b, .25, .25, M.logs.tinted(*[R.uniform(.8, 1.05)] * 3), sag=0)


def cabbages(x0, z0, nx=2, nz=4):
    flat([(x0 - .45, -.09, z0 + nz * .68 + .1), (x0 + nx * .75, -.09, z0 + nz * .68 + .1), (x0 + nx * .75, -.09, z0 - .42), (x0 - .45, -.09, z0 - .42)], M.dirt.tinted(.95, .82, .66))
    for j in range(nx):
        for i in range(nz):
            o.foliage(x0 + j * .75, .04, z0 + i * .68, .20, 12, M.leaves.tinted(.78, 1.05, .62))
