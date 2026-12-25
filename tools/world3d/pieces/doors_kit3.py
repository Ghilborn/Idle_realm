"""The doors and windows of the old drawn kit (tools/blender/kit3_style.py: door(), window(), DOOR, WIN) as real 3D pieces: the same
parts in the same places and the same colours (measured from its pictures), laid out for the openings of doors.py.

  w3 blender tools/world3d/pieces/doors_kit3.py        then bake_piece.py on build/world3d/pieces/doors_kit3.blend as doors.py says
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import doors as D
from doors import FOOT, H, T, W, core, face, rect, slab
from setkit.core import R, Surface, add, part, solid
from setkit.build import flat, tube

# What a surface must be tinted to look, on a wall that faces south at noon, like the same part in the old picture. Measured in the game's own
# light and film (the film darkens and warms, so the palette's own numbers come out nearly black). part: (picture, tint, finer grain by).
# The door lies deep in the shade of its frame and is tinted brighter for it.
OLD = {'common': {
    'timber': ('table', (.120, .172, .330), .8),  # 36261d in the picture
    'door': ('table', (.225, .290, .450), .8),  # 4f3322
    'plaster': ('sandstone', (.61, .79, 1.0), .5),  # c1ab8a
    'stone': ('castle', (.72, .70, .65), 1.0),  # 918678
    'step': ('castle', (.92, .92, .86), 1.0),  # 9c9385
    'iron': ('iron', (.20, .20, .205), 1.5),  # 2b2826
    'glass': ('glow_b', (.24, .215, .19), 1.0)}}  # the shader draws glass itself: dark blue by day, amber when the lamps are lit


AIR = 1.06  # the bake darkens every corner a little


class Set:
    """The surfaces of one district of the old kit."""
    def __init__(self, d):
        self.d = d

    def __getattr__(self, n):
        name, tint, fine = OLD[self.d][n]
        s = Surface(name, tuple(v * AIR for v in tint), '_k3_%s_%s' % (self.d, n))
        s.span = s.span / fine
        return s


def toned(mat, k, name=''):
    """The same surface a little darker or lighter, the same every time (no dice)."""
    s = Surface(mat.name, tuple(v * k for v in mat.tint), mat.key + 'x%03d' % round(k * 100))
    s.span = mat.span
    return s


D.shade = toned  # (tinted() would lose the finer grain)


def panes(x0, y0, x1, y1, across, up, z, s, glass, bar, frame, w=.034, deep=.030):
    """Leaded panes: each a hair of its own angle and tone, brighter in the middle; real bars before them."""
    for i in range(across):
        for j in range(up):
            a, b = x0 + (x1 - x0) * i / across, x0 + (x1 - x0) * (i + 1) / across
            c, d = y0 + (y1 - y0) * j / up, y0 + (y1 - y0) * (j + 1) / up
            r = math.hypot(((a + b) / 2 - (x0 + x1) / 2) / (x1 - x0), ((c + d) / 2 - (y0 + y1) / 2) / (y1 - y0)) * 2
            q = [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]
            flat(q if s > 0 else q[::-1], toned(glass, 1.22 - .34 * r + R.uniform(-.16, .16)))
    for i in range(1, across):
        x = x0 + (x1 - x0) * i / across
        slab(rect(x - w / 2, y0, x + w / 2, y1), *sorted((z - .004 * s, z + deep * s)), bar, .006)
    for j in range(1, up):
        y = y0 + (y1 - y0) * j / up
        slab(rect(x0, y - w / 2, x1, y + w / 2), *sorted((z - .004 * s, z + (deep - .004) * s)), bar, .006, 'x')


def ledge(half, y0, y1, z0, z1, mat, n=1, c=.014):
    """A stone across an opening (lintel, sill, step), or n of them side by side, each its own tone."""
    cuts = np.cumsum([0] + [R.uniform(.88, 1.12) for _ in range(n)])
    cuts = -half + cuts / cuts[-1] * 2 * half
    for a, b in zip(cuts, cuts[1:]):
        g = .003 if n > 1 else 0
        slab(rect(a + g, y0, b - g, y1 + R.uniform(-.004, .004)), z0, z1 + R.uniform(-.006, .006), toned(mat, R.uniform(.91, 1.09)), c, 'x', edge=1.18)


# ---- the door of the common houses -------------------------------------------------------------------------------------------
def common_leaf():
    """Broad brown planks, two iron straps, a small window of two panes high up, an iron pull."""
    m = Set('common')
    core(W, H)
    n = 6
    px0, px1, py0, py1 = W / 2 - .205, W / 2 + .205, FOOT + .655 * (H - FOOT), FOOT + .855 * (H - FOOT)
    tones = [.93, 1.09, .98, 1.12, .90, 1.03]
    cuts = (.004, .150, px0, W / 2 - .008, px1, .835, W)  # the small window sits between two joints
    for i in range(n):
        a, b = cuts[i], cuts[i + 1]
        fields = [(a, FOOT, b, py0), (a, py1, b, H)] if i in (2, 3) else [(a, FOOT, b, H)]
        for x0, y0, x1, y1 in fields:
            slab(rect(x0 + .0015, y0, x1 - .0015, y1), -T, T, toned(m.door, tones[i]), .011, edge=.62)
    f = toned(m.timber, 1.15)
    for x0, y0, x1, y1, g in ((px0 - .012, py0 - .012, px1 + .012, py0 + .022, 'x'), (px0 - .012, py1 - .022, px1 + .012, py1 + .012, 'x'), (px0 - .012, py0 + .022, px0 + .022, py1 - .022, 'h'), (px1 - .022, py0 + .022, px1 + .012, py1 - .022, 'h')):
        slab(rect(x0, y0, x1, y1), -T - .006, T + .006, f, .005, g)
    for s in (1, -1):
        panes(px0 + .022, py0 + .022, px1 - .022, py1 - .022, 2, 1, .016 * s, s, m.glass, f, f, w=.032, deep=.034)
        for k in (.20, .72):  # the upper one crosses the small window, as in the old picture
            y = FOOT + k * (H - FOOT)
            face(rect(.0, y - .036, W - .15, y + .036), (T + .003) * s, s, .016, m.iron, .006)
            for x in (.10, .40, .70):
                D.nail(x, y, (T + .019) * s, s, .013, .009, toned(m.iron, 1.8))
        face(rect(W - .155, .96, W - .085, 1.12), T * s, s, .012, m.iron, .005)
        tube([(W - .12, 1.085, (T + .010) * s), (W - .12, 1.075, (T + .052) * s), (W - .12, 1.005, (T + .052) * s), (W - .12, .995, (T + .010) * s)], .011, toned(m.iron, 1.5), 5)


def common_frame():
    """Dark timber posts and head, one pale stone across the top, a step of three stones."""
    m = Set('common')
    for s in (-1, 1):
        a, b = sorted((s * .5, s * .635))
        slab(rect(a, .0, b, 2.10), -.17, .17, toned(m.timber, R.uniform(.95, 1.08)), .014, edge=1.25)
    slab(rect(-.635, 2.10, .635, 2.215), -.17, .17, m.timber, .014, 'x', edge=1.25)
    for s in (1, -1):
        ledge(.70, 2.215, 2.335, *sorted((.06 * s, .205 * s)), m.stone)
    D.stops(.5, 2.10, toned(m.timber, .85))
    ledge(.5, .0, .040, -.17, .17, m.step, 1, .008)
    cuts = (-.68, -.25, .21, .68)
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):  # a squared course of three stones, each its own tone, the tread rounded by feet
        h, out = .205 + (.004, -.003, .001)[i], .462 + (-.004, .006, .0)[i]
        slab(rect(a + .003, 0, b - .003, h), .172, out, toned(m.step, (.94, 1.05, .98)[i]), .018, 'x', edge=1.12)


# ---- the window of the common houses -----------------------------------------------------------------------------------------
def common_window():
    """Two by three panes deep in a timber frame, a timber head, a stone sill. The middle of its foot is at 0, 0."""
    m = Set('common')
    w, h, fw, deep = .63, .95, .055, .150
    a, z1 = w / 2, .118
    f = m.timber
    for x0, y0, x1, y1, g in ((-a - fw, -fw, a + fw, 0, 'x'), (-a - fw, h, a + fw, h + fw, 'x'), (-a - fw, 0, -a, h, 'h'), (a, 0, a + fw, h, 'h')):
        slab(rect(x0, y0, x1, y1), -.075, z1, toned(f, R.uniform(.95, 1.08)), .010, g, edge=1.25, back=False)
    panes(-a, 0, a, h, 2, 3, z1 - deep, 1, m.glass, toned(f, 1.1), f, .036, .036)
    slab(rect(-a - .10, h + fw, a + .10, h + fw + .070), .0, z1 + .020, toned(f, 1.05), .012, 'x', edge=1.25, back=False)
    slab(rect(-a - .125, -fw - .080, a + .125, -fw + .012), .0, z1 + .075, m.stone, .014, 'x', edge=1.18, back=False)


# ---- a piece of the old wall round each, only for the picture -----------------------------------------------------------------
def wall_common(kind):
    m = Set('common')
    half, top = (1.0, 2.75) if kind == 'door' else (.62, 2.75)
    hole = (-.60, .60, 0, 2.2) if kind == 'door' else (-.35, .35, 1.16, 2.2)
    for x0, x1, y0, y1 in ((-half, hole[0], 0, top), (hole[1], half, 0, top), (hole[0], hole[1], hole[3], top)) + (((hole[0], hole[1], 0, hole[2]),) if hole[2] else ()):
        nx, ny = max(1, round((x1 - x0) / .11)), max(1, round((y1 - y0) / .13))
        for i in range(nx):
            for j in range(ny):
                a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
                for s in (1, -1):
                    q = [(a, c, .10 * s), (b, c, .10 * s), (b, d, .10 * s), (a, d, .10 * s)]
                    c0 = (R.random(), R.random())  # one still tone to each small patch, as the old plaster has it
                    add(q if s > 0 else q[::-1], [[0, 1, 2, 3]], [(.31, .27)] * 4, solid(toned(m.plaster, .97 + .06 * c0[0])))
    t = lambda x0, y0, x1, y1, g: slab(rect(x0, y0, x1, y1), -.142, .142, toned(m.timber, R.uniform(.92, 1.1)), .012, g, edge=1.25)
    t(-half, 0, -half + .10, top, 'h'), t(half - .10, 0, half, top, 'h')
    t(-half + .10, top - .10, half - .10, top, 'x')
    if kind == 'door':
        t(-half + .10, 0, -.65, .10, 'x'), t(.65, 0, half - .10, .10, 'x')
    else:
        t(-half + .10, 0, half - .10, .10, 'x'), t(-half + .10, .93, half - .10, 1.02, 'x')
        t(-.045, .10, .045, .93, 'h')
    slab(rect(-half - .02, top, half + .02, top + .05), -.17, .17, toned(m.plaster, 1.0), .012, 'x')


def floor():
    """Plain ground for the picture: no paving but the old game's is wanted."""
    m = toned(Set('common').stone, .42)
    for i in range(12):
        for j in range(12):
            a, b = -6 + i, -6 + j
            flat([(a, 0, b + 1), (a + 1, 0, b + 1), (a + 1, 0, b), (a, 0, b)], m)


def main():
    D.clean()
    made = {'dr_common': common_leaf, 'dr_common_frame': common_frame, 'dr_common_window': common_window, 'k3_floor': floor, 'k3_wall_door': lambda: wall_common('door'), 'k3_wall_window': lambda: wall_common('window')}
    for k, make in made.items():
        R.seed(k)
        with part('in_' + k):
            make()
    import bpy
    sizes = D.pieces()
    for c in bpy.data.collections:  # (baked without the ground: that takes half the light from every upright face)
        c['high'] = True
    print('DOORS', {i: n for i, (_, n) in sizes.items()}, flush=True)
    D.save('doors_kit3.blend')


if __name__ == '__main__':
    main()
