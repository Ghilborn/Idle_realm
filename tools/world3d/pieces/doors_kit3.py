"""The door and the window of the old drawn kit's common houses (tools/blender/kit3_style.py: door(), window(), DOOR, WIN, _common_frame) as
real 3D pieces: its own sizes, parts and colours, with real depth. Two versions: "plain", one calm colour to each board and stone, the
colours of the approved stairs (tools/world3d/kit/old_kit.py), and "faces", with the sculpted stone and timber of library_faces.json.

  w3 blender tools/world3d/pieces/doors_kit3.py        then bake_piece.py on build/world3d/pieces/doors_kit3.blend as doors.py says

How they lie, in units: x along the wall, 0 the middle of its cell; y from the ground; z = 0 the outer face of the plaster, + to the street.
  dr_common          the leaf. Its hinge is its own x = 0, its foot y = 0, its middle z = 0. Hang it at HINGE; it opens to the inside, -90 degrees
  dr_common_frame    jambs, head, the two old side posts (up to the plate of the wall), stone over the door, the step of four stones
  dr_common_window   frame, glass, bars, head and sill. 0, 0 is the middle of the glass' foot: put it at WINDOW_AT
The wall needs a hole of DOOR_HOLE and WINDOW_HOLE (x0, x1, y0, y1). ..._f are the same pieces with faces. Both are drawn with
SetLibrary.outside(SetLibrary.set_material()), as the houses are.
"""
import copy, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'kit')]
import json
import numpy as np
import doors as D
import old_kit as old
from doors import face, obox, rect, slab
from setkit.core import LAYERS, PARTS, R, Surface, add, part, solid
from setkit.build import flat, tube

W, H, SILL, TOP = .66, 1.62, 7 / 22, 54 / 22  # the opening; how high it lies over the ground (the plinth); the wall's top
HINGE = (-W / 2 + .006, SILL, -.130)
WINDOW_AT = (0, .98, 0)
WIN_W, WIN_H = .52, .78
DOOR_HOLE = (-.38, .38, 0, SILL + H + .05)
WINDOW_HOLE = (-WIN_W / 2 - .035, WIN_W / 2 + .035, .98 - .035, .98 + WIN_H + .035)
T = .040  # half the thickness of the leaf

PALETTE = json.load(open(os.path.join(HERE, '..', '..', '..', 'docs', 'art', 'style_v3_palette.json')))
PALETTE = {**PALETTE['shared'], **PALETTE['common']}
GLASS = (62, 1, (.24, .215, .19), (.5, .5))  # the shader draws glass itself: blue-grey by day, amber when the lamps are lit
FACES = {'timber': ('face_timber', 'beam'), 'door': ('face_timber', 'door'), 'plaster': ('face_plaster', 'common'), 'stone': ('face_stone', 'common'), 'step': ('face_stone', 'step')}


class Look(Surface):
    """One part of the old kit's look: a colour, and a face or none."""
    def __init__(self, version, n):
        if n == 'glass':
            layer, span, tint, spot = GLASS
        elif version == 'faces' and n in FACES:
            f, colour = FACES[n]
            layer, span, tint, spot = LAYERS[f]['layer'], LAYERS[f]['span'], tuple(LAYERS[f]['tints'][colour]), None
        else:  # the colour as the stairs wear it, from the same calm point of the library
            m = old.surface(old.wall3d.srgb_lin(PALETTE[n]), old.K_WOOD if n in ('timber', 'door') else 0)
            layer, span, tint, spot = m['layer'], 1, tuple(m['tint']), old.CALM[1:3]
        super().__init__('castle', tint, '_k3%s_%s' % (version[0], n))
        self.layer, self.span, self.spot = layer, span, spot

    def pick(self):
        m = super().pick()
        if self.spot:
            m['spot'] = self.spot
        return m


class Set:
    def __init__(self, version):
        self.version = version

    def __getattr__(self, n):
        return Look(self.version, n)


def toned(mat, k, name=''):
    """The same surface a little darker or lighter."""
    s = copy.copy(mat)
    s.tint, s.key = tuple(v * k for v in mat.tint), mat.key + 'x%03d' % round(k * 100)
    return s


D.shade = toned  # (tinted() would lose the point)


def still():
    """Parts of one still colour take it from one point of the picture."""
    for p in PARTS.values():
        i = 0
        for f, m in zip(p.f, p.m):
            spot = m.get('spot')
            for k in range(len(f)):
                if spot:
                    p.uv[i + k] = tuple(spot)
            i += len(f)


def bar(x0, y0, x1, y1, z0, z1, mat, k=1.0, c=.008, grain=None, edge=1.22, back=False, side=2.4, up=1.0):
    """A squared timber or stone. side: its flank away from the sun is this much lighter, or it would be black and not dark brown; up: its top, deep in a window."""
    p = now()
    n = len(p.f)
    slab(rect(x0, y0, x1, y1), z0, z1, toned(mat, k), c, grain or ('h' if y1 - y0 > x1 - x0 else 'x'), edge=edge, back=back)
    if side != 1.0:
        v, light, top = np.concatenate(p.v), solid(warm(toned(mat, k * side))), solid(warm(toned(mat, k * up)))
        for i in range(n, len(p.f)):
            q = v[p.f[i]]
            across = np.cross(q, np.roll(q, -1, 0)).sum(0)
            if across[0] > .8 * np.linalg.norm(across):
                p.m[i] = light
            elif up != 1.0 and across[1] > .8 * np.linalg.norm(across):
                p.m[i] = top


def warm(mat):
    """Wood in the shade, where only the blue sky lights it."""
    s = copy.copy(mat)
    s.tint, s.key = tuple(v * w for v, w in zip(mat.tint, (1.12, .98, .74))), mat.key + 'w'
    return s


def now():
    from setkit import core
    return PARTS[core._now[-1]]


def panes(x0, y0, x1, y1, across, up, z, s, glass, wood, w=.024, deep=.024):
    """Leaded panes, each its own tone; real bars before them."""
    for i in range(across):
        for j in range(up):
            a, b = x0 + (x1 - x0) * i / across, x0 + (x1 - x0) * (i + 1) / across
            c, d = y0 + (y1 - y0) * j / up, y0 + (y1 - y0) * (j + 1) / up
            q = [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]
            flat(q if s > 0 else q[::-1], toned(glass, (1.06, .90, 1.0, .94, 1.10, .98)[(i + j * across) % 6]))
    for i in range(1, across):
        x = x0 + (x1 - x0) * i / across
        slab(rect(x - w / 2, y0, x + w / 2, y1), *sorted((z - .004 * s, z + deep * s)), wood, .005)
    for j in range(1, up):
        y = y0 + (y1 - y0) * j / up
        slab(rect(x0, y - w / 2, x1, y + w / 2), *sorted((z - .004 * s, z + (deep - .003) * s)), wood, .005, 'x')


# ---- the door ----------------------------------------------------------------------------------------------------------------
def leaf(m):
    """Six boards, two iron straps, a small window of two panes high up, an iron pull. The same on both sides."""
    w, foot, top = W - .012, .012, H - .008
    obox((w / 2, (foot + top) / 2, 0), (w - .03, top - foot - .05, .022), toned(m.timber, .5))  # no light falls through between the boards
    px0, px1, py0, py1 = w / 2 - .14, w / 2 + .14, .66 * H, .86 * H
    cuts, tones = (0, .100, px0, w / 2, px1, w - .100, w), (.95, 1.07, .97, 1.05, .93, 1.02)
    for i in range(6):
        a, b = cuts[i], cuts[i + 1]
        for y0, y1 in ((foot, py0), (py1, top)) if i in (2, 3) else ((foot, top),):
            slab(rect(a + .0015, y0, b - .0015, y1), -T, T, toned(m.door, tones[i]), .008, edge=.72)
    f = toned(m.timber, 1.15)
    e = .018
    for x0, y0, x1, y1, g in ((px0 - .006, py0 - .006, px1 + .006, py0 + e, 'x'), (px0 - .006, py1 - e, px1 + .006, py1 + .006, 'x'), (px0 - .006, py0 + e, px0 + e, py1 - e, 'h'), (px1 - e, py0 + e, px1 + .006, py1 - e, 'h')):
        slab(rect(x0, y0, x1, y1), -T - .005, T + .005, f, .004, g)
    for s in (1, -1):
        panes(px0 + e, py0 + e, px1 - e, py1 - e, 2, 1, .014 * s, s, m.glass, f, w=.024, deep=.024)
        for k in (.20, .72):  # the upper one crosses the small window, as in the old picture
            y = k * H
            face(rect(.004, y - .021, w - .115, y + .021), (T + .003) * s, s, .013, m.iron, .004)
            for x in (.06, .28, .50):
                D.nail(x, y, (T + .016) * s, s, .009, .007, toned(m.iron, 1.7))
        x = w * .82
        face(rect(x - .024, .45 * H, x + .024, .50 * H + .02), T * s, s, .009, m.iron, .004)
        tube([(x, .45 * H + .085, (T + .008) * s), (x, .45 * H + .078, (T + .036) * s), (x, .45 * H + .027, (T + .036) * s), (x, .45 * H + .020, (T + .008) * s)], .008, toned(m.iron, 1.4), 5)


def frame(m):
    """Dark timber deep into the wall, the posts beside it, one pale stone across the top, a step of four stones."""
    head = SILL + H
    for s, k in ((-1, 1.0), (1, .96)):
        a, b = sorted((s * (W / 2 - .008), s * (W / 2 + .05)))
        bar(a, SILL, b, head, -.088, .030, m.timber, k)
        a, b = sorted((s * W / 2, s * (W / 2 + .05)))
        bar(a, SILL, b, head, -.215, -.088, m.timber, k * .9, c=.004, back=True)  # behind the stop that the leaf strikes
        a, b = sorted((s * .3815, s * .4530))
        bar(a, SILL - .004, b, TOP - .085, -.02, .044, m.timber, 1.04 if s < 0 else 1.0)
    bar(-W / 2 - .05, head - .008, W / 2 + .05, head + .05, -.088, .030, m.timber, 1.02)
    bar(-W / 2 - .05, head, W / 2 + .05, head + .05, -.215, -.088, m.timber, .9, c=.004, back=True)
    bar(-W / 2 - .09, head + .05, W / 2 + .09, head + .124, -.02, .070, m.stone, 1.0, c=.010, edge=1.12, side=1.3)
    bar(-W / 2 - .05, SILL - .06, W / 2 + .05, SILL, -.215, .002, m.step, .92, c=.006, grain='x', edge=1.05)
    cuts = (-.45, -.27, .0, .27, .45)
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):  # each stone its own tone, the tread rounded by feet
        slab(rect(a + .0005, 0, b - .0005, SILL + (.001, -.001, .001, 0)[i]), .002, .160 + (-.001, .002, .0, .001)[i], toned(m.step, (1.0, .93, 1.07, .96)[i]), .009, 'x', edge=1.14)


# ---- the window --------------------------------------------------------------------------------------------------------------
def pane(m):
    """Two by three panes deep in a timber frame, a timber head, a stone sill."""
    a, h, fw, deep = WIN_W / 2, WIN_H, .035, .095
    for x0, y0, x1, y1, k in ((-a - fw, -fw, a + fw, 0, 1.05), (-a - fw, h, a + fw, h + fw, .97), (-a - fw, 0, -a, h, 1.0), (a, 0, a + fw, h, 1.03)):
        bar(x0, y0, x1, y1, -deep - .06, .030, m.timber, k, c=.007, up=1.3 if y1 == 0 else 1.0)
    panes(-a, 0, a, h, 2, 3, -deep, 1, m.glass, toned(m.timber, 1.12), .026, .028)
    bar(-a - .07, h + fw, a + .07, h + fw + .05, -.02, .048, m.timber, 1.06)
    bar(-a - .065, -fw - .050, a + .065, -fw + .006, -.02, .092, m.stone, .97, c=.010, edge=1.14, side=1.3)


# ---- the old wall round each, one cell, only for the picture ------------------------------------------------------------------
def wall(m, kind):
    z0, z1 = SILL, TOP
    holes = [DOOR_HOLE if kind == 'door' else WINDOW_HOLE]
    x0, x1, y0, y1 = holes[0]
    for a, b, c, d in ((-.5, x0, z0, z1), (x1, .5, z0, z1), (x0, x1, y1, z1)) + (((x0, x1, z0, y0),) if y0 > z0 else ()):
        nx, ny = max(1, round((b - a) / .10)), max(1, round((d - c) / .10))
        for i in range(nx):  # soft patches, each its own tone, as the old plaster has them
            for j in range(ny):
                q = [(a + (b - a) * (i + u) / nx, c + (d - c) * (j + v) / ny, 0) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
                add(q, [[0, 1, 2, 3]], [(x / m.plaster.span, y / m.plaster.span) for x, y, _ in q], solid(toned(m.plaster, 1.0)))
    slab(rect(.495, z0, .5, z1), -.182, 0, m.plaster, .001)
    t = lambda a, b, c, d, k=1.0: bar(a, c, b, d, -.01, .035, m.timber, k)
    t(-.5, -.46, z0, z1), t(.46, .5, z0, z1, .96)
    t(-.46, .46, z1 - .085, z1, 1.04)
    if kind == 'door':
        t(-.46, -.45, z0, z0 + .08), t(.45, .46, z0, z0 + .08)
    else:
        t(-.46, .46, z0, z0 + .08, .97)
        for a, b in ((-.46, -.36), (-.31, .31), (.36, .46)):
            t(a, b, .85, .92)
        t(-.36, -.31, z0 + .08, z1 - .085, 1.03), t(.31, .36, z0 + .08, z1 - .085)
        t(-.025, .025, z0 + .08, .85, 1.05)
    slab(rect(-.5, z1, .5, z1 + .015), -.182, .035, toned(m.plaster, 1.0), .002, 'x')
    if kind == 'door':
        slab(rect(-.5, 0, .5, z0 - .002), -.182, .0, toned(m.stone, .75), .004, 'x')


def floor(m):
    flat([(-6, 0, 6), (6, 0, 6), (6, 0, -6), (-6, 0, -6)], toned(m.stone, .42))


def main():
    D.clean()
    for version, end in (('plain', ''), ('faces', '_f')):
        m = Set(version)
        for k, make in {'dr_common': leaf, 'dr_common_frame': frame, 'dr_common_window': pane, 'k3_floor': floor, 'k3_wall_door': lambda m: wall(m, 'door'), 'k3_wall_window': lambda m: wall(m, 'window')}.items():
            R.seed(k)
            with part('in_' + k + end):
                make(m)
    still()
    import bpy
    sizes = D.pieces()
    print('DOORS', {i: n for i, (_, n) in sizes.items()}, flush=True)
    D.save('doors_kit3.blend')


if __name__ == '__main__':
    main()
