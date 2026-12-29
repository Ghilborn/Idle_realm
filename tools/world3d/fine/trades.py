"""What the rooms of trades, jails and guilds lacked (the owner's answers of 29 December 2026, second round): display tables with bows, with wooden arms and with clothes, the grille
and gate of a cell, chains on a wall, stocks, a dancing stage, the fence of a fighting ring. The arms on them are the owner's. Life size, the front to -y. Tile 'show_a'."""
import math, os
import numpy as np
from shapes import *
import shapes
import home, hall, arms
from home import V, at, rot, P, lay, poses
from small import sculpt, block, mixc, soft, turned_
from arms import his, PLACE, REPO, TIERS

TAU = math.tau
RUST = dict(kind='iron', sides=5, dense=9, par=(-.5, .10, 0, .2), rough=.003)
IR = dict(kind='iron', chips=0, split=0, tone=0)


def show_table(w=1.56, d=.70, h=.80, kind='oak', cloth=None):
    home.legs(w - .14, d - .12, h - .06, .075, kind)
    for s in (-1, 1):
        P((-w / 2 + .08, s * (d / 2 - .07), h - .10), (w / 2 - .08, s * (d / 2 - .07), h - .10), .11, .030, kind=kind)
    P((-w / 2 + .1, 0, .20), (w / 2 - .1, 0, .20), d - .16, .03, up=(0, 0, 1), kind=kind)
    for i in range(3):
        y = -d / 2 + d / 6 + i * d / 3
        P((-w / 2, y, h - .02), (w / 2, y, h - .02), d / 3 - .006, .042, up=(0, 0, 1), kind=kind)
    if cloth:
        sculpt(lambda q: np.maximum(np.maximum(np.abs(q[:, 0]) - .60, np.abs(q[:, 1]) - .40), np.abs(q[:, 2] - h - .004) - .007 - .003 * noise(q * 8)), (-.62, -.42, h - .02), (.62, .42, h + .03), 'gown', cloth, 60, .008)
    return h + .012


def lay_down(name, x, y, z, turn, s=1.0, tris=360, roll=0):
    """One of his weapons flat on a table: its length across x, turned by so much."""
    import subprocess
    path = os.path.join(PLACE, name + '_t3.glb')
    if name == 'wooden_shield':  # (it has one look only)
        path = os.path.join(REPO, 'assets', 'hero3d', 'items', name + '.glb')
    elif not os.path.exists(path):
        for end in ('_col.webp', '_nrm.webp', '_orm.webp', '.glb'):
            with open(path[:-4] + end, 'wb') as f:
                subprocess.run(['git', '-C', REPO, 'show', '%s:assets/hero3d/items/%s_t3%s' % (TIERS, name, end)], stdout=f, check=True)

    def move(v):
        v = (v - (v.min(0) + v.max(0)) / 2) * s
        ext = v.max(0) - v.min(0)
        o = np.argsort(-ext)  # longest along x, thinnest up
        w = v[:, o]
        if np.linalg.det(np.eye(3)[:, o]) < 0:
            w = w * (1, -1, 1)
        w = w @ rot('x', roll).T @ rot('z', turn).T
        return w + V(x, y, z - w[:, 2].min())
    his(path, tris, move)


def bow_table():
    """A bowyer's table: three bows, one on a stand, a quiver, arrows in a row."""
    z = show_table(cloth=(.050, .085, .045, 1))
    lay_down('bow', -.08, -.18, z, 2, .92), lay_down('bow', .05, .02, z, -3, .84)
    lay_down('quiver', .52, .19, z, 8, .85, 420)
    for i in range(7):
        x = -.62 + .0 * i
        y = .13 + i * .024
        P((x, y, z + .006), (x + .66, y, z + .006), .009, .009, kind='maple', chips=0, split=0)
        P((x + .02, y, z + .008), (x + .10, y, z + .008), .020, .018, kind='maple', tone=.5, chips=0, split=0)
        P((x + .65, y, z + .006), (x + .69, y, z + .006), .016, .010, **IR)


def wood_table():
    """A carpenter's table: staves, a club, a round shield, a bow, a wand: all of wood."""
    z = show_table(kind='maple')
    lay_down('quarterstaff', 0, -.26, z, 1, .92), lay_down('magic_staff', -.02, -.10, z, -2, .86)
    lay_down('wooden_shield', -.45, .13, z, 20, .66, 500), lay_down('bow', .30, .10, z, 4, .66), lay_down('wand', .32, .27, z, -6, 1.0, 200)


def clothes_table():
    """A tailor's table: folded shirts in stacks, a gown laid out, a hat, a roll of ribbon."""
    z = show_table(w=1.70, d=.76)
    cols = [(.17, .030, .026, 1), (.045, .075, .16, 1), (.30, .24, .14, 1), (.050, .11, .060, 1), (.22, .13, .045, 1), (.13, .045, .11, 1), (.40, .37, .31, 1)]
    k = 0
    for x, y, n in ((-.66, .16, 4), (-.66, -.18, 3), (-.32, .18, 3), (.64, .18, 5), (.36, .20, 2)):
        for i in range(n):
            c = V(x + rnd(.012), y + rnd(.012), z + .020 + i * .036)
            t = rnd(5.0)
            m = rot('z', t)
            f = lambda q, c=c, m=m: (lambda o: block(o, (0, 0, 0), (.112, .092, .004), .001) - .017 - .005 * noise(o * 9 + i) - .004 * np.sin(o[:, 0] * 9 + i))((q - c) @ m)
            hem = lambda v, c=c, col=cols[k % 7]: mixc(soft(noise(v * 26), -.5, .6), tuple(np.array(col[:3]) * .72) + (1,), col)
            sculpt(f, c - V(.18, .16, .05), c + V(.18, .16, .05), 'gown', hem, 44, .006)
            k += 1

    def tunic(q):  # laid out flat, its arms a little down
        o = q - V(.13, -.12, z + .012)
        a = np.abs(o[:, 0])
        body = np.maximum(a - .13 - .10 * np.clip(-o[:, 1] / .3 + .2, 0, 1), np.abs(o[:, 1]) - .235)
        arm = np.maximum(np.abs(o[:, 1] - .16 + .45 * (a - .12)) - .055, np.maximum(a - .34, .05 - a))
        neck = .055 - np.hypot(o[:, 0], (o[:, 1] - .235))
        return np.maximum(np.maximum(np.minimum(body, arm), neck), np.abs(o[:, 2]) - .014 - .005 * noise(q * 9)) * .8
    gold = lambda v: mixc(((np.abs(np.abs(v[:, 1] + .12) - .218) < .010) | (np.abs(v[:, 0] - .13) < .009)) * 1.0, (.035, .080, .15, 1), (.46, .30, .08, 1))
    sculpt(tunic, (-.25, -.40, z - .01), (.51, .15, z + .05), 'gown', gold, 220, .006)
    with at((.70, -.20, z)):
        turned_([(.135, 0), (.140, .008), (.080, .016), (.076, .075), (.055, .098), (0, .102)], 'gown', (.10, .055, .028, 1), 14, dense=.005, lo_rows=[0, 1, 2, 3, 4, 5])


def links(p, n, down=.060, s=1.0):
    a = np.arange(12) * TAU / 12
    for i in range(n):
        o = np.stack([np.cos(a) * .021 * s, 0 * a, np.sin(a) * .042 * s], 1)
        if i % 2:
            o = o[:, [1, 0, 2]]
        sweep(o + V(*p) - V(0, 0, i * down * s), .0085 * s, closed=True, low_every=3, **{**RUST, 'sides': 4})


def cuff(p, r=.052):
    a = np.arange(16) * TAU / 16
    for dz in (-.016, .016):
        sweep(np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a + dz], 1) + V(*p), .013, closed=True, low_every=2, **{**RUST, 'sides': 4})


def chains():
    """Shackles for two on a wall: rings in iron plates, chains, cuffs; a longer one with a collar in the middle."""
    y = .455
    for x, z, n in ((-.52, 1.62, 5), (-.22, 1.62, 6), (.24, 1.62, 6), (.54, 1.62, 5), (0, 1.30, 9)):
        P((x, .488, z - .06), (x, .488, z + .06), .10, .018, **IR)
        links((x, y, z), n)
        cuff((x, y - .02, z - n * .060 - .030), .052 if x else .085)


def stocks():
    """Stocks for a prisoner's neck and hands between two posts, with a lock."""
    for x in (-.62, .62):
        P((x, 0, 0), (x, 0, 1.46), .14, .13, kind='log_oak', wear=1.0, chips=.5, segs=2), P((x, -.36, .06), (x, .36, .06), .13, .11, up=(0, 0, 1), kind='log_oak', wear=1.0)
        for s in (-1, 1):
            P((x, s * .30, .10), (x, s * .05, .52), .075, .06, up=(1, 0, 0), kind='oak')
    hole = lambda q: np.minimum(np.hypot(q[:, 0], q[:, 2] - 1.12) - .085, np.minimum(np.hypot(q[:, 0] - .30, q[:, 2] - 1.12), np.hypot(q[:, 0] + .30, q[:, 2] - 1.12)) - .044)
    for z in (.985, 1.255):
        f = lambda q, z=z: np.maximum(block(q, (0, 0, z), (.56, .035, .130), .012), -hole(q)) + .003 * noise(q * V(6, 40, 40))
        sculpt(f, (-.60, -.06, z - .16), (.60, .06, z + .16), 'maple', (0, .5, 0, .5), 170, .010)
    for x in (-.46, .46):
        P((x, -.045, .90), (x, -.045, 1.36), .045, .010, **IR)
    sculpt(lambda q: block(q, (.46, -.075, 1.12), (.040, .020, .050), .010), (.40, -.12, 1.04), (.52, -.03, 1.20), 'iron', (-.4, .1, 0, .2), 24, .007)


def bars(x0, x1, n, h=2.02):
    for i in range(n):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        sweep([(x, 0, .05), (x, 0, h / 2), (x, 0, h)], .017, **RUST)
    for z in (.32, 1.10, 1.86):
        P((x0 - .03, 0, z), (x1 + .03, 0, z), .055, .022, **IR)


def cell_grille():
    """One pace of the front of a cell: bars as thick as a thumb through three bands, a stone sill, a beam above."""
    P((-.5, 0, .055), (.5, 0, .055), .22, .11, up=(0, 0, 1), kind='log_oak', wear=1.0), P((-.5, 0, 2.05), (.5, 0, 2.05), .15, .13, kind='log_oak', wear=1.0)
    P((-.5, 0, .05), (-.5, 0, 2.12), .13, .15, kind='log_oak', wear=1.0)
    bars(-.36, .40, 7)


def cell_gate():
    """The gate of a cell, a hand's breadth open: its own frame, a lock plate, hinges."""
    P((-.5, 0, 2.05), (.5, 0, 2.05), .15, .13, kind='log_oak', wear=1.0)
    for x in (-.45, .45):
        P((x, 0, 0), (x, 0, 2.0), .10, .15, kind='log_oak', wear=1.0)
    with at((-.40, 0, 0), rot('z', -68)):
        with at((.40, 0, 0)):
            bars(-.36, .36, 6, 1.92)
            P((-.38, 0, .10), (-.38, 0, 1.94), .04, .03, **IR), P((.38, 0, .10), (.38, 0, 1.94), .04, .03, **IR)
            sculpt(lambda q: block(q, (.33, 0, 1.0), (.070, .030, .10), .008), (.24, -.05, .88), (.42, .05, 1.12), 'iron', (-.4, .1, 0, .2), 24, .008)


def stage():
    """(made at .7 of its size, so that it has room on the tile)"""
    with at((0, 0, 0), np.eye(3) * .7):
        stage_()


def stage_():
    """A dancing stage three paces by two: boards on a low frame, a red curtain on a rail at its back, two footlights' trays."""
    for i in range(8):
        y = -.92 + i * .245 + .06
        P((-1.46, y, .285), (1.46, y, .285), .238, .040, up=(0, 0, 1), kind='oak')
    P((-1.46, -.95, .14), (1.46, -.95, .14), .26, .035, kind='dark')
    for x in (-1.45, 1.45):
        P((x, -.95, .14), (x, .95, .14), .26, .035, up=(1, 0, 0), kind='dark'), P((x, .88, .25), (x, .88, 2.20), .10, .10, kind='dark')
    P((-1.5, .88, 2.16), (1.5, .88, 2.16), .09, .09, kind='dark')
    for s in (-1, 1):  # two curtains drawn to the sides
        f = lambda q, s=s: np.maximum(np.maximum(np.abs(np.abs(q[:, 1] - .84) + 0 * q[:, 0] - 0) * 0 + np.abs(q[:, 1] - .84 - .040 * np.sin(q[:, 0] * 34 + 1.2 * np.sin(q[:, 2] * 1.6))) - .016, np.abs(q[:, 0] - s * (1.02 - .10 * np.sin((q[:, 2] - .3) * 1.7))) - .40), np.abs(q[:, 2] - 1.22) - .90) * .6
        red = lambda v: mixc(soft(np.sin(v[:, 0] * 34 + 1.2 * np.sin(v[:, 2] * 1.6)), -.9, .9), (.30, .018, .022, 1), (.090, .006, .010, 1))
        sculpt(f, (s * 1.02 - .55, .74, .28), (s * 1.02 + .55, .94, 2.16), 'gown', red, 420, .012)
    P((-1.44, .80, 2.02), (1.44, .80, 2.02), .26, .03, kind='dark', tone=.2)
    P((-.45, -1.12, .07), (.45, -1.12, .07), .28, .14, up=(0, 0, 1), kind='oak')


def ring_rail():
    """One pace of the fence round a fighting ring: two rails and a rope between posts."""
    P((-.5, 0, 0), (-.5, 0, 1.06), .12, .12, kind='log_oak', wear=1.1, chips=.6)
    for z in (.42, .90):
        P((-.5, 0, z), (.5, 0, z), .11, .05, kind='oak', wear=1.0, chips=.4)


def ring_gate():
    P((-.5, 0, 0), (-.5, 0, 1.06), .12, .12, kind='log_oak', wear=1.1, chips=.6)


SHOW = ['bow_table', 'wood_table', 'clothes_table', 'chains', 'stocks', 'cell_grille', 'cell_gate', 'stage', 'ring_rail', 'ring_gate']
home.OTHER.update({n: globals()[n] for n in SHOW})


def build(mesh, join, paint, spec):
    arms.HIS.clear()
    lay(SHOW)
    v, f, sm = join(shapes.LO)
    return list(arms.HIS), mesh('show_a', v, f, sm)


THINGS = {'show_a': {**hall._all, 'build': build, 'poses': poses(SHOW), 'seed': 141, 'cage': .020, 'reach': .055, 'tile': 2048, 'shade': .25}}
THINGS['show_a'].pop('make', None)
