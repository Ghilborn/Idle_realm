"""The doors, windows and shop fronts of the kit's houses in the look of the old drawn kit, with fine relief (the owner, 2026-12-25: "3 fine
relief"): its own sizes, parts and colours (tools/blender/kit3_style.py: door(), window(), DOOR, WIN, _common_frame; wall3d.py), real depth, the
sculpted stone and timber of library_faces.json.

  w3 blender tools/world3d/pieces/doors_kit3.py [-- --plain]      writes build/world3d/pieces/doors_kit3.blend and data/world3d/pieces/doors_kit.json
  then bake_piece.py on it, out to build/world3d/doors_kit3; copy dr_* from there to assets/world3d/pieces. Pictures: doors_look.gd, SHOT k3_...
  --plain makes the finish that was not chosen: one calm colour for each board and stone

How they lie, in units: x along the wall, 0 the middle of its cell; y from the ground (upper storeys: from their floor); z = 0 the outer face of
the wall, + to the street. Pieces whose name ends in _in stand in a room: z = 0 is the inner face, + into the room.
  a leaf             its hinge is its own x = 0, its foot y = 0, its middle z = 0. It opens to the inside, +90 degrees about the upright axis
  a window           0, 0 is the middle of the glass' foot
doors_kit.json has for each kind the hole that the wall needs (x0, x1, y0, y1), where the leaf hangs, and where a window goes. ..._lo is the
second level, for Medium. All are drawn with SetLibrary.outside(SetLibrary.set_material()), as the houses are.
"""
import copy, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'kit')]
import json
import numpy as np
import doors as D
import old_kit as old
from doors import face, obox, rect
from setkit.core import LAYERS, PARTS, R, Surface, add, part, solid
from setkit.build import flat
from setkit import build as B, core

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
        elif n == 'glass_in':
            layer, span, tint, spot = LAYERS['window_dark']['layer'], 1, (1, 1, 1), (.5, .5)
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


LOW = [False]  # the second level, for Medium: no bevels, no nails, only what is seen from afar
_slab, _nail = D.slab, D.nail


def slab(p, z0, z1, mat, c=.010, grain='h', back=True, front=True, edge=1.0):
    if not LOW[0]:
        return _slab(p, z0, z1, mat, c, grain, back, front, edge)
    q = now()
    n, u = len(q.f), len(q.uv)
    _slab(p, z0, z1, mat, 0, grain, back, front, 1.0)
    v, faces, uv, at = np.concatenate(q.v), [], [], u
    for f in q.f[n:]:
        w = v[f]
        across = np.cross(w, np.roll(w, -1, 0)).sum(0)
        if np.linalg.norm(across) > 1e-7 and across[1] > -.5 * np.linalg.norm(across):
            faces.append(f)
            uv += q.uv[at:at + len(f)]
        at += len(f)
    m = q.m[n]
    q.f[n:], q.uv[u:], q.m[n:], q.s[n:] = faces, uv, [m] * len(faces), [False] * len(faces)


def nail(*a, **k):
    LOW[0] or _nail(*a, **k)


def tube(*a, **k):
    LOW[0] or B.tube(*a, **k)


D.slab, D.nail = slab, nail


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
    LOW[0] or obox((w / 2, (foot + top) / 2, 0), (w - .03, top - foot - .05, .022), toned(m.timber, .5))  # no light falls through between the boards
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
    """Dark timber deep into the wall, the posts beside it, one pale stone across the top, two steps of stone."""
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
    rise = SILL / 2
    for i in (1, 0):  # two steps like every other house (owner, 2026-12-27), the lower one wider and further out
        y1, wide, out = SILL - i * rise, .45 + .05 * i, .16 + .17 * i
        slab(rect(-wide, y1 - rise, wide, y1), .002 if i == 0 else .10, out, toned(m.step, 1.0 - .05 * i), .014, 'x', edge=1.14, back=False)


def pane(m, w=WIN_W, h=WIN_H, across=2, up=3, sill=True, fw=.035, deep=.095):
    """Panes deep in a timber frame, a timber head, a stone sill."""
    a = w / 2
    for x0, y0, x1, y1, k in ((-a - fw, -fw, a + fw, 0, 1.05), (-a - fw, h, a + fw, h + fw, .97), (-a - fw, 0, -a, h, 1.0), (a, 0, a + fw, h, 1.03)):
        bar(x0, y0, x1, y1, -deep - .06, .030, m.timber, k, c=.007, up=1.3 if y1 == 0 else 1.0)
    panes(-a, 0, a, h, across, up, -deep, 1, m.glass, toned(m.timber, 1.12), .026, .028)
    bar(-a - .07, h + fw, a + .07, h + fw + .05, -.02, .048, m.timber, 1.06)
    bar(-a - .065, -fw - .050, a + .065, -fw + .006, -.02, .092, m.stone if sill else m.timber, .97, c=.010, edge=1.14, side=1.3 if sill else 2.4)


def pane_in(m, w=WIN_W, h=WIN_H, across=2, up=3):
    """The same window seen from the room: a flat frame, a board to put things on."""
    a, fw = w / 2, .050
    for x0, y0, x1, y1, k in ((-a - fw, h, a + fw, h + fw, .97), (-a - fw, 0, -a, h, 1.0), (a, 0, a + fw, h, 1.03)):
        bar(x0, y0, x1, y1, -.06, .022, m.timber, k, c=.006)
    panes(-a, 0, a, h, across, up, -.045, 1, m.glass_in, toned(m.timber, 1.12), .026, .028)
    bar(-a - .08, -.045, a + .08, 0, -.06, .075, m.timber, 1.08, c=.008, up=1.2)


def casing(m, w=W, foot=SILL, head=SILL + H):
    """The lining of a doorway on the room's side."""
    for s, k in ((-1, 1.0), (1, .96)):
        a, b = sorted((s * (w / 2 - .004), s * (w / 2 + .070)))
        bar(a, foot, b, head, -.020, .026, m.timber, k, c=.007)
    bar(-w / 2 - .095, head - .004, w / 2 + .095, head + .075, -.020, .034, m.timber, 1.05, c=.008)


# ---- the door to a balcony ---------------------------------------------------------------------------------------------------
BAL_H = 1.70


def balcony(m):
    """A leaf of glass over a boarded foot."""
    w, foot, top, st = W - .012, .012, BAL_H - .008, .075
    low = .56
    for x0, x1, k in ((0, st, 1.0), (w - st, w, .95)):
        slab(rect(x0, foot, x1, top), -T, T, toned(m.door, k), .008, edge=1.18)
    for y0, y1, k in ((foot, foot + .10, .95), (low - .04, low + .04, 1.05), (top - st, top, 1.0)):
        slab(rect(st, y0, w - st, y1), -T + .002, T - .002, toned(m.door, k), .007, 'x', edge=1.18)
    n = 4
    for i in range(n):
        a, b = st + (w - 2 * st) * i / n, st + (w - 2 * st) * (i + 1) / n
        slab(rect(a + .001, foot + .10, b - .001, low - .04), -T * .55, T * .55, toned(m.door, (.93, 1.04, .97, 1.02)[i]), .006, edge=.75)
    for s in (1, -1):
        panes(st, low + .04, w - st, top - st, 2, 3, .008 * s, s, m.glass, toned(m.door, 1.0), .024, .024)
        for y in (.30, 1.44):
            face(rect(.004, y - .032, st - .008, y + .032), T * s, s, .010, m.iron, .004)
            for dy in (-.018, .018):
                nail(st / 2, y + dy, (T + .009) * s, s, .008, .006, toned(m.iron, 1.7))
        x, y = w - st / 2, .86
        face(rect(x - .020, y - .06, x + .020, y + .06), T * s, s, .009, m.iron, .004)
        tube([(x, y + .035, (T + .008) * s), (x, y + .03, (T + .034) * s), (x, y - .03, (T + .034) * s), (x, y - .035, (T + .008) * s)], .008, toned(m.iron, 1.4), 5)


def balcony_frame(m):
    for s, k in ((-1, 1.0), (1, .96)):
        a, b = sorted((s * (W / 2 - .008), s * (W / 2 + .05)))
        bar(a, 0, b, BAL_H, -.088, .030, m.timber, k)
        a, b = sorted((s * W / 2, s * (W / 2 + .05)))
        bar(a, 0, b, BAL_H, -.215, -.088, m.timber, k * .9, c=.004, back=True)
    bar(-W / 2 - .05, BAL_H - .008, W / 2 + .05, BAL_H + .05, -.088, .030, m.timber, 1.02)
    bar(-W / 2 - .05, BAL_H, W / 2 + .05, BAL_H + .05, -.215, -.088, m.timber, .9, c=.004, back=True)
    bar(-W / 2 - .09, BAL_H + .05, W / 2 + .09, BAL_H + .11, -.02, .055, m.timber, 1.06)
    bar(-W / 2 - .05, -.02, W / 2 + .05, .022, -.215, .045, m.timber, 1.1, c=.006, grain='x', up=1.2)


# ---- the shop front ----------------------------------------------------------------------------------------------------------
SHOP = (-.40, .40, .92, 2.02)


def thing(hex_, kind=0, k=1.0):
    """The plain surface of small goods."""
    m = old.surface(old.wall3d.srgb_lin(hex_), kind)
    m['spot'] = old.CALM[1:3]
    return m


def shop_frame(m):
    a, b, lo, hi = SHOP
    for s, k in ((-1, 1.0), (1, .96)):
        x0, x1 = sorted((s * b, s * (b + .060)))
        bar(x0, SILL + .08, x1, hi + .055, -.10, .044, m.timber, k)
    bar(a, hi, b, hi + .055, -.10, .044, m.timber, 1.03)
    for i in range(4):  # a boarded front under the counter
        x0, x1 = a + (b - a) * i / 4, a + (b - a) * (i + 1) / 4
        slab(rect(x0 + .0015, SILL + .08, x1 - .0015, lo - .02), -.03, .018, toned(m.door, (.93, 1.05, .98, 1.02)[i]), .008, edge=.74, back=False)
    bar(a - .02, SILL + .02, b + .02, SILL + .09, -.03, .034, m.timber, 1.02)


def shop(m):
    """Open: a counter to the street with goods on it, the shutter raised over it, lit shelves behind."""
    a, b, lo, hi = SHOP
    shop_frame(m)
    d = -.40
    dark = toned(m.timber, 1.0)  # a cupboard round the goods, whole from the room too
    slab(rect(a, lo - .03, b, hi), d - .02, d, toned(m.door, .8), .001, 'x')
    for x0, x1 in ((a - .02, a), (b, b + .02)):
        slab(rect(x0, lo - .03, x1, hi + .02), d - .02, -.03, dark, .001)
    slab(rect(a, hi, b, hi + .02), d - .02, -.03, dark, .001, 'x')
    for y in (1.26, 1.61):
        bar(a, y, b, y + .026, d + .005, d + .15, m.door, .9, c=.004, up=1.3)
        x, i = a + .07, 0
        while x < b - .05 and not LOW[0]:
            h, r = R.uniform(.10, .18), R.uniform(.032, .048)
            B.lathe([(r * .8, 0), (r, h * .45), (r * .62, h * .85), (r * .7, h)], (x, y + .026, d + .08), thing(('#8d4e35', '#c9bc9e', '#6a4630', '#5f6f62')[i % 4]), 7)
            x, i = x + R.uniform(.12, .17), i + 1
    slab(rect(a - .075, lo - .030, b + .075, lo + .025), d, .270, toned(m.door, 1.12), .010, 'x', edge=1.15)  # the counter
    for x in (a + .07, b - .07):  # its brackets
        slab([(x - .024, lo - .28), (x + .024, lo - .28), (x + .024, lo - .03), (x - .024, lo - .03)], .018, .060, m.timber, .006, back=False)
        core_ = [(x, lo - .25, .05), (x, lo - .05, .22)]
        LOW[0] or B.beam(*core_, .042, .05, m.timber, sag=0, segs=1, chamfer=.008, ends=False)
    if not LOW[0]:  # apples in a tray, loaves, a basket of pears
        for x, w in ((-.24, .105), (.02, .115)):
            for p in (rect(x - w, lo + .025, x + w, lo + .060),):
                slab(p, .040, .240, toned(m.door, .8), .005, 'x', back=False)
        for i in range(8):
            B.lathe([(.018, -.030), (.036, .002), (.022, .026), (.004, .024)], (-.24 + (i % 4 - 1.5) * .050, lo + .078 + .004 * (i % 3), .095 + (i // 4) * .088), thing(('#9a3a2c', '#a8482e')[i % 2]), 6)
        for i in range(3):
            B.lathe([(.012, -.070), (.040, -.035), (.044, .02), (.012, .070)], (-.055 + i * .077, lo + .090, .14), thing(('#a8773e', '#b98a4e', '#9c6a36')[i]), 6, rx=90)
        B.lathe([(.075, 0), (.105, .085), (.112, .088)], (.27, lo + .025, .14), thing('#a08448'), 9)
        for i in range(5):
            t = i * math.tau / 5
            B.lathe([(.016, -.026), (.032, 0), (.014, .034)], (.27 + math.cos(t) * .052, lo + .118, .14 + math.sin(t) * .052), thing(('#8f9a48', '#a5a350')[i % 2]), 6)
    x, y, z, r = -.26, lo + .025, -.07, .040  # a lantern beside them: its panes shine at night as the windows do
    B.lathe([(r + .012, 0), (r + .012, .016)], (x, y, z), toned(m.iron, 1.3), 4)
    B.lathe([(r, .016), (r * .9, .110)], (x, y, z), toned(m.glass, 1.2), 4)
    B.lathe([(r + .014, .110), (.010, .150)], (x, y, z), toned(m.iron, 1.3), 4)
    lean = math.radians(24)  # the shutter: boards on two ledges, hung from the head and held up by two rods
    L = .56
    at = lambda u, v, w: (-u, hi + .035 + v * math.sin(lean) * -1 + w * math.cos(lean), .050 + v * math.cos(lean) + w * math.sin(lean))
    q = now()
    for i in range(5):
        n = len(q.v)
        x0, x1 = a - .03 + (b - a + .06) * i / 5, a - .03 + (b - a + .06) * (i + 1) / 5
        slab(rect(x0 + .001, 0, x1 - .001, L), -.016, .016, toned(m.door, (1.0, .92, 1.06, .96, 1.03)[i]), .006, edge=.78)
        q.v[n:] = [np.array([at(x, y, z) for x, y, z in k]) for k in q.v[n:]]
    for v in (.10, .44):
        n = len(q.v)
        slab(rect(a, v, b, v + .055), .016, .036, m.timber, .005, 'x', back=False)
        q.v[n:] = [np.array([at(x, y, z) for x, y, z in k]) for k in q.v[n:]]
    for s in (-1, 1):
        tube([(-s * .36, 1.58, .046), at(s * .36, .46, -.02)], .009, toned(m.iron, 1.3), 4)


def shop_shut(m):
    """Closed: the shutter down behind two iron bars."""
    a, b, lo, hi = SHOP
    shop_frame(m)
    for i in range(5):
        x0, x1 = a + (b - a) * i / 5, a + (b - a) * (i + 1) / 5
        slab(rect(x0 + .0015, lo + .02, x1 - .0015, hi), -.03, .016, toned(m.door, (1.0, .92, 1.06, .96, 1.03)[i]), .008, edge=.74, back=False)
    for y in (lo + .20, hi - .24):
        face(rect(a + .01, y, b - .01, y + .044), .018, 1, .014, m.iron, .004)
        for x in (-.32, -.11, .11, .32):
            nail(x, y + .022, .032, 1, .010, .008, toned(m.iron, 1.7))
    slab(rect(a - .075, lo - .030, b + .075, lo + .025), -.05, .120, toned(m.door, 1.12), .010, 'x', edge=1.15)


# ---- the houses of stone, logs and adobe: wall3d.py window(), door() -----------------------------------------------------------
DW, DH, RIM = old.wall3d.DOOR_W, old.wall3d.DOOR_H, .055  # the hole in the wall, and the frame that stands in it
WALLS = {  # style -> its stone (steps, sill, head), its timber
    'fieldstone': ('fieldstone', '#867f72', None), 'log': (None, old.wall3d.SILL, None), 'sandstone': ('sandstone', '#c4a46c', None),
    'adobe': (None, old.wall3d.SILL, '#5a3d25'), 'castlestone': ('castlestone', '#7d7a74', None)}


COOL = {'castlestone': (.80, .90, 1.05)}  # style -> what its stone is multiplied with (the sun of the 3D world is warmer: castle_house.STONE), the others: .80


class Stone(Surface):
    """The sculpted stone in a colour of the old kit, as the walls wear it."""
    def __init__(self, hex_, tone=0.0, k=.80):
        was, old.SCULPTED[0] = old.SCULPTED[0], True
        m = old.surface(old.wall3d.srgb_lin(hex_, tone), old.K_STONE)
        old.SCULPTED[0] = was
        super().__init__('castle', tuple(v * float(q) for v, q in zip(m['tint'], np.broadcast_to(k, 3))), '_st%s%+03d' % (hex_[1:], round(tone * 100)))
        self.layer, self.span, self.spot = LAYERS['face_stone']['layer'], LAYERS['face_stone']['span'], None


def plank(m):
    """Four broad boards, three iron straps with studs, a ring on its plate. The same on both sides; all five styles wear it."""
    w, foot, top, t = DW - 2 * RIM - .008, .008, DH - RIM - .006, .0245
    LOW[0] or obox((w / 2, (foot + top) / 2, 0), (w - .03, top - foot - .05, .016), toned(m.timber, .5))
    for i in range(4):
        slab(rect(w * i / 4 + .0015, foot, w * (i + 1) / 4 - .0015, top), -t, t, toned(m.door, (.94, 1.06, .98, 1.04)[i]), .008, edge=.72)
    for s in (1, -1):
        for y in (foot + .22, (foot + top) / 2, top - .28):
            face(rect(.004, y - .024, w - .070, y + .024), t * s, s, .011, m.iron, .004)
            for x in (.04, .165, .290, .415, .53):
                nail(x, y, (t + .011) * s, s, .009, .007, toned(m.iron, 1.7))
        x, y = w - .082, (foot + top) / 2 - .05
        face(rect(x - .030, y + .012, x + .030, y + .092), t * s, s, .009, m.iron, .004)
        tube([(x + math.sin(q) * .034, y + .016 - math.cos(q) * .034, (t + .020) * s) for q in (i * math.tau / 8 for i in range(9))], .0075, toned(m.iron, 1.5), 4)


def frame_of(style):
    name, hex_, wood = WALLS[style]

    def make(m):
        head = SILL + DH
        oak = m.timber
        for s, k in ((-1, 1.0), (1, .96)):
            a, b = sorted((s * (DW / 2 - RIM), s * (DW / 2 + .02)))
            bar(a, SILL, b, head, -.150, -.025, oak, k)
        bar(-DW / 2 - .02, head - RIM, DW / 2 + .02, head + .02, -.150, -.025, oak, 1.02)
        if style == 'log':  # boards that close the ends of the logs, as round its window
            for s in (-1, 1):
                a, b = sorted((s * (DW / 2 - .004), s * (DW / 2 + .055)))
                bar(a, SILL, b, head, -.24, .020, oak, .97)
            bar(-DW / 2 - .055, head - .004, DW / 2 + .055, head + .055, -.24, .024, oak, 1.05)
        rise = SILL / 2
        for i in (1, 0):  # two steps, the lower one wider and further out
            y1, wide, out = SILL - i * rise, DW / 2 + .06 + .05 * i, .16 + .17 * i
            stone = Stone(hex_, .05 - .04 * i if name else -.03 * i, COOL.get(style, .80))
            back = -old.wall3d.STYLES[style]['T'] if i == 0 else .10  # the upper one is the threshold too
            slab(rect(-wide, y1 - rise, wide, y1), back, out, stone, .014, 'x', edge=1.12, back=False)
    return make


def window_of(style, w=WIN_W, h=WIN_H):
    """A timber frame .07 behind the wall's face, a cross in it, four lights of leaded glass; sill and head of the wall's stone, or timber."""
    name, hex_, wood = WALLS[style]

    def make(m):
        a, fw, oak = w / 2, .04, m.timber
        stone = Stone(hex_, .08, COOL.get(style, .80))
        glass(m, a, h, fw, -.075, 1, m.glass)
        for x0, y0, x1, y1, k in ((-a - .03, -.03, a + .03, fw, 1.05), (-a - .03, h - fw, a + .03, h + .03, .97), (-a - .03, fw, -a + fw, h - fw, 1.0), (a - fw, fw, a + .03, h - fw, 1.03)):
            bar(x0, y0, x1, y1, -.150, -.048, oak, k, c=.006, up=1.3 if y0 < 0 else 1.0)
        timber = style == 'log'
        bar(-a - .05, -.045, a + .05, .005, -.10, .045, oak if timber else stone, 1.0, c=.009, edge=1.14, side=2.4 if timber else 1.3)
        if name:
            bar(-a - .07, h, a + .07, h + .12, -.10, .014, stone, 1.03, c=.010, edge=1.12, side=1.3)
        elif style == 'adobe':
            bar(-a - .07, h, a + .07, h + .09, -.10, .022, toned(oak, 1.15), 1.0, c=.010)
        else:
            for s in (-1, 1):
                x0, x1 = sorted((s * a, s * (a + .055)))
                bar(x0, -.005, x1, h, -.22, .020, oak, .97)
            bar(-a - .055, h, a + .055, h + .055, -.22, .024, oak, 1.05)
    return make


def glass(m, a, h, fw, z, s, pane_):
    """Four lights, the upper ones lower, with leading; a mullion and a transom before them."""
    mid = h * .62
    for i, (x0, x1) in enumerate(((-a + fw, 0), (0, a - fw))):
        for j, (y0, y1) in enumerate(((fw, mid), (mid, h - fw))):
            q = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
            flat(q[::s], toned(pane_, (1.06, .92, .96, 1.08)[i + 2 * j]))
            if LOW[0]:
                continue
            d, lead = z + .003 * s, toned(m.iron, .9)
            for k in (1, 2):
                x = x0 + (x1 - x0) * k / 3
                flat([(x - .004, y0, d), (x + .004, y0, d), (x + .004, y1, d), (x - .004, y1, d)][::s], lead)
            n = max(1, round((y1 - y0) / .13))
            for k in range(1, n):
                y = y0 + (y1 - y0) * k / n
                flat([(x0, y - .004, d), (x1, y - .004, d), (x1, y + .004, d), (x0, y + .004, d)][::s], lead)
    slab(rect(-.014, fw, .014, h - fw), *sorted((z - .002 * s, z + .034 * s)), toned(m.timber, 1.10), .005)
    slab(rect(-a + fw, mid - .013, a - fw, mid + .013), *sorted((z - .002 * s, z + .030 * s)), toned(m.timber, 1.15), .005, 'x')


def plank_window_in(m, w=WIN_W, h=WIN_H):
    """That window from the room, for a wall of any of the five."""
    a, fw = w / 2, .045
    for x0, y0, x1, y1, k in ((-a - fw, h, a + fw, h + fw, .97), (-a - fw, 0, -a, h, 1.0), (a, 0, a + fw, h, 1.03)):
        bar(x0, y0, x1, y1, -.05, .022, m.timber, k, c=.006)
    glass(m, a, h, 0, -.035, 1, m.glass_in)
    bar(-a - .08, -.045, a + .08, 0, -.06, .075, m.timber, 1.08, c=.008, up=1.2)


# ---- the old wall round each, one cell, only for the picture ------------------------------------------------------------------
def wall(m, kind, hole):
    z0, z1 = SILL, TOP
    x0, x1, y0, y1 = hole
    y0 = max(y0, z0)
    if kind == 'balcony':
        y0, y1 = z0, y1 + SILL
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
    if kind == 'window':
        t(-.46, .46, z0, z0 + .08, .97)
        for a, b in ((-.46, -.36), (-.31, .31), (.36, .46)):
            t(a, b, .85, .92)
        t(-.36, -.31, z0 + .08, z1 - .085, 1.03), t(.31, .36, z0 + .08, z1 - .085)
        t(-.025, .025, z0 + .08, .85, 1.05)
    slab(rect(-.5, z1, .5, z1 + .015), -.182, .035, toned(m.plaster, 1.0), .002, 'x')
    if kind != 'window':
        slab(rect(-.5, 0, .5, z0 - .002), -.182, .0, toned(m.stone, .75), .004, 'x')


def floor(m):
    flat([(-6, 0, 6), (6, 0, 6), (6, 0, -6), (-6, 0, -6)], toned(m.stone, .42))


def old_wall(style, kind):
    """A cell of the old kit's wall with the hole that the pieces need."""
    x0, x1, y0, y1 = STONE_HOLES[kind]
    was, old.SCULPTED[0], tone, old.TONE[0] = old.SCULPTED[0], True, old.TONE[0], .8
    leave, old.wall3d.window, old.wall3d.door = (old.wall3d.window, old.wall3d.door), lambda *a, **k: None, lambda *a, **k: None
    p = old.wall3d.wall(style, (-.5, 0, 0), (1, 0, 0), (0, -1, 0), 1.0, 0, TOP, [dict(kind=kind, s0=.5 + x0, s1=.5 + x1, z0=y0 or SILL, z1=y1)], seed=3.0, lit=False)
    old.wall3d.window, old.wall3d.door = leave
    half = old.wall3d.STYLES[style]['T'] / 2
    old.solids(p.solids, own=(-.5, .5, -9, 9), at=(0, -half), coats=p.sheets)
    old.sheets(p.sheets, own=(-.5, .5, -9, 9), at=(0, -half))
    old.SCULPTED[0], old.TONE[0] = was, tone


HOLE = {'balcony': (-.38, .38, 0, BAL_H + .05), 'shop': (SHOP[0] - .06, SHOP[1] + .06, SILL + .08, SHOP[3] + .055),
        'dormer': (-.255, .255, -.035, .435), 'dormer2': (-.195, .195, -.035, .315)}
STONE_HOLES = {'door': (-DW / 2, DW / 2, 0, SILL + DH), 'window': (-WIN_W / 2, WIN_W / 2, .98, .98 + WIN_H)}
STYLES = {  # style -> piece -> how it is made
    'common': {'': leaf, '_frame': frame, '_window': pane, '_window_in': pane_in, '_door_in': casing,
               '_balcony': balcony, '_balcony_frame': balcony_frame, '_balcony_in': lambda m: casing(m, W, 0, BAL_H),
               '_dormer': lambda m: pane(m, .44, .40, 2, 2, False), '_dormer2': lambda m: pane(m, .32, .28, 2, 2, False), '_shop': shop, '_shop_shut': shop_shut},
    'plank': {'': plank, '_window_in': plank_window_in, '_door_in': lambda m: casing(m, DW - .01, SILL, SILL + DH)},
    **{q: {'_frame': frame_of(q), '_window': window_of(q)} for q in WALLS},
}
ABOUT = {
    'common': {'door': {'leaf': '', 'frame': '_frame', 'in': '_door_in', 'hinge': HINGE, 'opens': 90, 'hole': DOOR_HOLE},
               'balcony': {'leaf': '_balcony', 'frame': '_balcony_frame', 'in': '_balcony_in', 'hinge': (HINGE[0], 0, HINGE[2]), 'opens': 90, 'hole': HOLE['balcony']},
               'window': {'piece': '_window', 'in': '_window_in', 'at': WINDOW_AT, 'upper': (0, .71, 0), 'hole': WINDOW_HOLE},
               'dormer': {'piece': '_dormer', 'hole': HOLE['dormer']}, 'dormer2': {'piece': '_dormer2', 'hole': HOLE['dormer2']},
               'shop': {'piece': '_shop', 'shut': '_shop_shut', 'hole': HOLE['shop']}},
}
for q_ in WALLS:  # leaf and room sides are the same for the five; balcony, dormer and shop front are the timber house's
    ABOUT[q_] = {'door': {'leaf': 'plank', 'frame': '_frame', 'in': 'plank_door_in', 'hinge': (-DW / 2 + RIM + .004, SILL, -.0850), 'opens': 90, 'hole': STONE_HOLES['door']},
                 'window': {'piece': '_window', 'in': 'plank_window_in', 'at': WINDOW_AT, 'upper': (0, .71, 0), 'hole': STONE_HOLES['window']}}


def main():
    D.clean()
    plain = '--plain' in sys.argv
    m, end = Set('plain' if plain else 'faces'), '' if plain else '_f'
    for style, made in STYLES.items():
        for k, make in made.items():
            for low in (False, True):
                LOW[0] = low
                R.seed('dr_' + style + k)
                with part('in_dr_' + style + k + end + ('_lo' if low else '')):
                    make(m)
    LOW[0] = False
    for k, h in {'door': DOOR_HOLE, 'window': WINDOW_HOLE, **{q: HOLE[q] for q in ('balcony', 'shop')}, 'dormer': (-.255, .255, .965, 1.435), 'dormer2': (-.195, .195, .965, 1.315)}.items():
        R.seed('k3_wall_' + k)
        with part('in_k3_wall_' + k + end):
            wall(m, k, h)
    if not plain:
        for q in WALLS:
            for k in ('door', 'window'):
                with part('in_k3_%s_%s' % (q, k)):
                    old_wall(q, k)
    with part('in_k3_floor' + end):
        floor(m)
    still()
    import bpy
    sizes = D.pieces()
    name = lambda style, k: 'dr_' + (style if k[:1] in ('', '_') else '') + k + end
    book = {}
    for style, kinds in ABOUT.items():
        book[style] = {}
        for kind, d in kinds.items():
            book[style][kind] = {q: (name(style, v) if q in ('leaf', 'frame', 'in', 'piece', 'shut') else [round(x, 4) for x in v] if isinstance(v, tuple) else v) for q, v in d.items()}
    if not plain:
        with open(os.path.join(HERE, '..', '..', '..', 'data', 'world3d', 'pieces', 'doors_kit.json'), 'w', newline='\n') as f:
            f.write('{\n' + ',\n'.join('\t"%s": {\n%s\n\t}' % (s, ',\n'.join('\t\t"%s": %s' % (k, json.dumps(v)) for k, v in q.items())) for s, q in book.items()) + '\n}\n')
    print('DOORS', {i[3:]: n for i, (_, n) in sizes.items()}, flush=True)
    D.save('doors_kit3.blend')


if __name__ == '__main__':
    main()
