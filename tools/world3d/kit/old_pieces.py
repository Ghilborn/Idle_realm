"""The kit's pieces from the shapes of the kit before, with fine relief on them (the owner, 2026-12-25: "3 fine relief").

houses.py calls dress(): every model whose row stands in the old kit too (walls4_, addons4_, roofs_, chimneys4) is then made from the old
piece of the same name. Names, rows and places stay as they are; the plaster of a wall lies at z = 0 of its cell, as before.
old_house.py makes one whole house the same way, for the owner to judge a style by.
"""
import importlib, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pieces'))
import old_kit as old
from setkit import core
from setkit.core import PANE, PARTS, glow, part
import addon3d, chimney3d, kit4_walls as KW

W = old.wall3d
FACE = {s: st['T'] / 2 - .012 for s, st in W.STYLES.items()}  # from the middle of a wall to its plaster
BACK = .3  # how far behind the plaster a wall's own thickness is kept
_kept = {}


def once(key, make):
    if key not in _kept:
        _kept[key] = make()
    return _kept[key]


# ---- colours ----------------------------------------------------------------------------------------------------------------------
def roof_tone(rgb):
    """Slopes look into the sun."""
    return .5 * np.array((.85, 1, 1.2)) if rgb[2] > rgb[0] else .35 if max(rgb) - min(rgb) < .6 * max(rgb) else np.array((.8, 1, 1.3)) * .8


def wall_tone(rgb):
    """Walls stand steep to it and half of them in the shade."""
    return .78 if min(rgb) > .1 else np.array((.8, 1, 1.3)) * .9 if rgb[0] > 1.5 * rgb[2] and max(rgb) < .12 else .8


# ---- roofs ------------------------------------------------------------------------------------------------------------------------
class Roofs:
    """The old roof scripts for one pitch and cover: they read both when they are loaded, so each pair has its own copy of them."""
    def __init__(self, pitch, cover):
        os.environ.update(ROOF_SL=str({'steep': 1.0, 'shallow': .92}[pitch]), ROOF_N='3' if pitch == 'steep' else '6', ROOF_COVER='')
        for n in ('kit3_style', 'kit3_pieces', 'kit3_render', 'kit3_roofset', 'roof3d', 'kit4_roofset'):
            sys.modules.pop(n, None)
        self.RS, self.R3, self.R4 = (importlib.import_module(n) for n in ('kit3_roofset', 'roof3d', 'kit4_roofset'))
        self.cover, RS = cover, self.RS
        js = RS.plane_jobs('x') + RS.plane_jobs('y') + RS.hip_jobs() + RS.valley_jobs()
        js += [(j[0] + '_rim',) + tuple(j[1:6]) + ('rim',) for j in js if j[0][:1] == 'g']
        js += [RS.dormer_job('x'), RS.dormer_job('y'), RS.dormer_job('x', True), RS.dormer_job('y', True)]
        self.jobs = {j[0]: j for j in js}


def roofs(sheet, cover):
    pitch = 'shallow' if 'shallow' in sheet else 'steep'
    return once(('roofs', pitch, cover), lambda: Roofs(pitch, cover))


def snapped(own):
    return [round(o) if abs(o - round(o)) < .03 else o for o in own]  # (the old pieces overlap a little)


TOP_, RAIL = W.TOP, 1.07


def framed(style, cx, cy, z0, i):
    """A bay of a timber gable. The old ones shared their height out anew for every width, so rails and braces broke off from bay to bay: here
    the rails lie at the same height in all of them, and a brace stands in the first full bay on each side."""
    p = W.wall(style, (cx - 1.5, cy, 0), (1, 0, 0), (0, -1, 0), 3.0, z0, z0 + 8 * RAIL, [], (0.0, 0.0), seed=5.0)
    if i[3:] in ('up1', 'dn1', 'flat2'):
        wf, tw, face = W.WF((cx - .5, cy, 0), (1, 0, 0), (0, -1, 0)), .0425, W.STYLES[style]['T'] / 2
        a, b = np.array((tw, z0 + .085)), np.array((1 - tw, z0 + RAIL - tw))
        if i[3:] == 'up1':
            a[0], b[0] = b[0], a[0]
        u = (b - a) / np.linalg.norm(b - a)
        U = wf.U * u[0] + wf.Z * u[1]
        L, m = np.linalg.norm(b - a) / 2, (a + b) / 2
        p.solids.append(old.kit4_solid.Solid(wf.p(m[0], face + .015, m[1]), np.stack([U, np.cross(wf.N, U), wf.N]), [(-L, -.04), (L, -.04), (L, .04), (-L, .04)], .025, W.srgb_lin(W.STYLES[style]['timber']), old.K_WOOD, .3, bev=.0))
    return p


def gable(r, i, style):
    """A column of a gable wall, as high as the roof lets it."""
    _, cal, own, (cx, cy), shift = r.jobs[i][:5]
    planes = [(pl[0], pl[1], pl[2] - r.R4.GABLE_CUT) for sp in cal.specs for pl in r.R3.spec_planes(sp)]
    own = snapped(own)
    if W.STYLES[style]['body'] == 'timber' and i[1] == 'y':
        g = framed(style, cx, cy, TOP_ - .12, i)
    else:
        g = once(('gable', style, id(cal)), lambda: r.R4.gable3d(cal, style, None))
    if i[1] == 'x':
        own[1] += .42
    else:
        own[2] -= .42
    # (one piece keeps to its storeys: what stands lower belongs to the wall below)
    return g, own, (cx, cy), shift * r.RS.SL, planes


def _crooked(p):
    P = np.array([p.o + a * p.R[0] + b * p.R[1] for a, b in p.poly])
    d = np.ptp(P, 0)
    return d[2] > .3 or d[2] < .05


def lay(r, i, tone=4, reach=.02, cut=()):
    """A piece of a covering, drawn at its own place and height. cut: plan rectangles that other pieces cover."""
    RS, R3 = r.RS, r.R3
    j = r.jobs[i]
    _, cal, own, (cx, cy), shift, excl, src = j[:7]
    first, up = own, shift * RS.SL
    own = snapped(own)
    if src == 'rim':
        k = 1 if i[1] == 'x' else 2
        own[k] += .42 if k == 1 else -.42
    if '_end' in i and i[:2] in ('rx', 'ry'):
        k = 1 if i[1] == 'x' else 2
        own[k] += .35 if k == 1 else -.35
    specs = list(cal.specs)
    for sp in specs:
        for k, key, sg in ((0, 'x0', -1), (1, 'x1', 1), (2, 'y0', -1), (3, 'y1', 1)):
            if abs(first[k] - sp[key]) < 1e-3 and abs(own[k] - first[k]) < .04:
                own[k] += sg * .16
    dorm, tags, above = len(j) > 7, {}, []
    if dorm:  # its roof runs on into the slope
        n = len(j[7].specs)
        tags = {k: 1 for k in range(n, len(specs))}
        sp = specs[-1] = dict(specs[-1])
        if sp['ridge'] == 'y':
            sp['y1'] += .8
            own[3] += .8
        else:
            sp['x0'] -= .8
            own[0] -= .8
        above = [R3.spec_planes(j[7].specs[0])[0 if sp['ridge'] == 'y' else 1][:3]]
    box = (own[0] - .5, own[1] + .5, own[2] - .6, own[3] + .7)  # (uneven: a crease through the very corner of the box gets no cap)
    pr = once(('laid', id(r), i, tone), lambda: [p for p in R3.build(specs, box, r.cover, seed=4, tone_seed=tone, tags=tags) if p.tag == bool(dorm)])
    rects = [tuple(own)]
    for e in list(excl) + list(cut):
        rects = R3.rects_sub(rects, e)
    slates = [p for p in pr if r.cover == 'slate' and p.ht < .017 and p.rgb[2] > p.rgb[0] and len(p.poly) > 2]
    rest = [p for p in pr if not any(p is q for q in slates)]
    if 'hip' in i and 'eave' in i:  # the old script mixes up the edges at the foot of a hip: its board is laid here
        sp = specs[0]
        rest = [p for p in rest if not (p.ht < .02 and p.rgb[0] > 2 * p.rgb[2] and _crooked(p))]
        z = np.array((0, 0, sp['zeave']))
        a, b, out = ((sp['x1'], own[2] - 1, 0), (sp['x1'], own[3] + 1, 0), (1., 0, 0)) if sp['ridge'] == 'x' else ((own[0] - 1, sp['y0'], 0), (own[1] + 1, sp['y0'], 0), (0, -1., 0))
        if i == 'hip_eave':
            a = (a[0], sp['y0'], 0)
        boards, out = [], np.array(out)
        R3.strip(np.array(a, float) + z + out * .012, np.array(b, float) + z + out * .012, out, np.array((0, 0, -1.)), .10, .03, 0., R3.albedo((R3.D, 'timber'), -.02), 0., 0, boards, inset=-.004)
        rest += boards
    old.TONE[:] = roof_tone, old.MATTE
    if i == 'hip_eave':
        rects = [(q[0], specs[0]['x1'] + .16, q[2], q[3]) for q in rects]
    wide = [p for p in rest if max(p.rgb) - min(p.rgb) < .6 * max(p.rgb)] if i.startswith('hip') else []  # caps and lead run across the corners of the cells
    for q in rects:
        old.solids([p for p in rest if not any(p is w for w in wide)], own=q, at=(cx, cy), up=up, near=.03, above=above)
        old.solids(wide, own=(q[0] - (.5 if i == 'hip_far_y_eave' else .1), q[1] + .1, q[2] - .1, q[3] + (.5 if i == 'hip_far_x_eave' else .1)), at=(cx, cy), up=up, near=.03, above=above)
        for p in slates:
            old.face(p, own=q, at=(cx, cy), up=up, above=above)
        edges(slates, q, (cx, cy), up, above)
        if dorm:
            continue
        for sp in specs:  # a dark ground under the joints
            own_ = [(1, 0, 0, -max(q[0] - reach, sp['x0'] + .04)), (-1, 0, 0, min(q[1] + reach, sp['x1'] - .04)), (0, 1, 0, -max(q[2] - reach, sp['y0'] + .04)), (0, -1, 0, min(q[3] + reach, sp['y1'] - .04))]
            pls = R3.spec_planes(sp)
            for pl in pls:
                pts = [np.array((x, y, pl[0] * x + pl[1] * y + pl[2] - .02)) for x, y in ((q[0] - 1, q[2] - 1), (q[1] + 1, q[2] - 1), (q[1] + 1, q[3] + 1), (q[0] - 1, q[3] + 1))]
                half = [(o[0] - pl[0], o[1] - pl[1], 0, o[2] - pl[2]) for o in pls if o is not pl]
                half += [(pl[0] - o[0], pl[1] - o[1], 0, pl[2] - o[2]) for s2 in specs if s2 is not sp for o in R3.spec_planes(s2)[:1] if False]
                pts = old._clip(pts, own_ + half)
                if pts:
                    old.TONE[0] = .3
                    old.flat(pts, (cx, cy), up, old.surface((.03, .04, .07)))
                    old.TONE[0] = roof_tone
    if dorm:
        old.TONE[:] = wall_tone, old.CALM
        dormer(r, cal, j, (cx, cy), up)


def edges(slates, q, at, up, above):
    """The lower edges of a course of slates, as one strip."""
    rows = {}
    for p in slates:
        v = p.R[1] if p.R[1][2] < 0 else -p.R[1]  # down the slope
        low = max(np.dot(a * p.R[0] + b * p.R[1], v) for a, b in p.poly)
        c = p.o + v * low
        key = (tuple(np.round(v, 0)), round(c[2] / .02))
        rows.setdefault(key, []).append((c, p))
    for (_, _), row in rows.items():
        c0, p0 = row[0]
        flat_ = np.array((p0.R[0][0], p0.R[0][1], 0.0))
        flat_ = np.array((round(flat_[0]), round(flat_[1]), 0.0))
        ts = [c @ flat_ + s * max(abs(a) for a, _ in p.poly) for c, p in row for s in (-1, 1)]
        c = c0 - flat_ * (c0 @ flat_)
        n = p0.R[2] * p0.ht
        pts = [c + flat_ * min(ts) - n, c + flat_ * max(ts) - n, c + flat_ * max(ts) + n, c + flat_ * min(ts) + n]
        out = p0.R[1] if p0.R[1][2] < 0 else -p0.R[1]
        if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ out < 0:
            pts = pts[::-1]
        pts = old._clip(pts, old.rect(q) + [(-a, -b, 1, -d) for a, b, d in above])
        if pts:
            old.flat(pts, at, up, old.surface(np.mean([p.rgb for _, p in row], 0)))


def dormer(r, cal, j, at, up):
    """Its front with the window, and its cheeks."""
    p, R3 = W.Part(), r.R3
    planes = [(pl[0], pl[1], pl[2] - .05) for pl in R3.spec_planes(cal.specs[-1])]
    cream = W.srgb_lin(W.STYLES['timber']['stucco'])
    face, plane, c, z, h, w = cal.dorm
    a, b, lo, hi = c - w / 2 - .035, c + w / 2 + .035, z - .035, z + h + .035
    for n, (x0, x1, y0, y1, z0) in enumerate(cal.fills):
        x = face == '-y'
        s0, s1 = (x0, x1) if x else (y0, y1)
        if n:  # the cheeks start behind the front, which is as wide as they are
            y0, x1 = (cal.fills[0][3], x1) if x else (y0, cal.fills[0][0])
        else:
            s0, s1 = s0 - .091, s1 + .091
        for u0, u1, v0, v1 in ((s0, a, z0, z0 + 1.4), (b, s1, z0, z0 + 1.4), (a, b, z0, lo), (a, b, hi, z0 + 1.4)) if not n else ((s0, s1, z0, z0 + 1.4),):
            q = (u0, u1, y0, y1) if x else (x0, x1, u0, u1)
            p.solids.append(old.kit4_solid.box(((q[0] + q[1]) / 2, (q[2] + q[3]) / 2, (v0 + v1) / 2), (q[1] - q[0], q[3] - q[2], v1 - v0), cream, 3))
    wf = W.WF(*(((0, plane, 0), (1, 0, 0), (0, -1, 0)) if face == '-y' else ((plane, 0, 0), (0, 1, 0), (1, 0, 0))))
    put(p, None, at, up, planes)
    D = _doors()
    make_ = D.STYLES['common']['_dormer2' if h < .35 else '_dormer']
    here = np.asarray(wf.p(c, 0, z), float)
    shifted(lambda: make_(D.Set('faces')), (here[0] - at[0], here[2] + up, -(here[1] - at[1])), 0 if face == '-y' else 90)


# ---- walls ------------------------------------------------------------------------------------------------------------------------
def put(p, own, at, up, below=(), seen=None, want=None):
    old.solids(p.solids, own=own, at=at, up=up, below=below, coats=p.sheets, seen=seen, want=want)
    old.sheets(p.sheets, own=own, at=at, up=up, below=below)
    old.solids(p.glow, own=own, at=at, up=up, below=below, mat=glow('B', level=1.0, shown=PANE), seen=lambda n: abs(n[1]) < .5)


HOLES = {'door': (-.38, .38, 0, 1.988), 'shop': (-.46, .46, .398, 2.075), 'upper_door': (-.38, .38, 0, 1.75), 'window': (-.295, .295, .945, 1.795), 'upper_window': (-.295, .295, .675, 1.525)}  # over the ground, or over the upper floor


def wall(style, floor, hole=None):
    """The part of a wall three cells long, its middle one with a hole (x0, x1, y0, y1): old kit's walls, new kit's openings."""
    z0, z1 = (KW.ground_z0(style), W.TOP) if not floor else (W.TOP, W.TOP + W.STOREY)
    base = 0 if not floor else W.TOP
    ops = [] if hole is None else [dict(kind='hole', s0=hole[0] + 1.5, s1=hole[1] + 1.5, z0=max(hole[2] + base, z0), z1=hole[3] + base)]
    keep = W.window, W.door
    W.window = W.door = lambda *a, **k: None  # (they are models of S2-35)
    try:
        return W.wall(style, (-1.5, 0, 0), (1, 0, 0), (0, -1, 0), 3.0, z0, z1, ops, (0.0, 0.0), seed=3.0 if not floor else 5.0)
    finally:
        W.window, W.door = keep


def outer(n):
    return n[2] > -.5


def cell(style, floor, hole=None):
    old.TONE[:] = wall_tone, old.CALM
    put(once(('wall', style, floor, hole), lambda: wall(style, floor, hole)), (-.5, .5, -.65, BACK), (0, 0), -W.TOP if floor else 0, seen=outer)


def shifted(make, by, turn=0.0):
    """What make() adds, moved by (x, h, z) after a turn about the upright axis."""
    own = PARTS[core._now[-1]]
    n = len(own.v)
    make()
    a = math.radians(turn)
    M = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])  # (rows times this)
    for k in range(n, len(own.v)):
        own.v[k] = np.asarray(own.v[k], float).reshape(-1, 3) @ M + np.asarray(by, float)


def outside(make):
    """A piece on the plaster of its wall, which the kit keeps at z = 0."""
    shifted(make, (0, 0, -FACE['timber']))


def post(floor):
    """The oak post that closes a corner of the house, the same on all four sides."""
    z0, z1 = (KW.ground_z0('timber'), W.TOP) if not floor else (0.0, W.STOREY)
    old.TONE[:] = wall_tone, old.CALM
    old.solids([old.kit4_solid.box((0, 0, (z0 + z1) / 2), (z1 - z0, .122, .122), W.srgb_lin(W.STYLES['timber']['timber'], .04), old.K_WOOD, .7, R=np.array(((0, 0, 1.0), (1, 0, 0), (0, 1, 0))), bev=.012)])


def plinth(style, seed):
    old.TONE[:] = wall_tone, old.CALM
    put(once(('plinth', style, seed), lambda: KW.plinth_run(style, 'L', seed)), (-.5, .5, -.65, BACK), (0, 0), 0, seen=outer)


def plinth_corner(style):
    old.TONE[:] = wall_tone, old.CALM
    r, grey = W.STYLES[style]['T'] / 2 + .03 - FACE[style] + .012, '#8d867a'
    old.solids([old.kit4_solid.box((0, 0, z), (2 * r, 2 * r, h - .012), W.srgb_lin(grey, t), old.K_STONE, t, bev=.014) for z, h, t in ((W.PL * .3, W.PL * .6, -.06), (W.PL * .8, W.PL * .4, .05))])


def _doors():
    import doors_kit3
    return doors_kit3


def window(floor):
    shifted(lambda: _doors().pane(_doors().Set('faces')), (0, .71 if floor else .98, FACE['timber']))


def door(style, opened):
    D = _doors()
    cell(style, 0, HOLES['door'])
    base = once(('plinth', style, 3.0), lambda: KW.plinth_run(style, 'L', 3.0))
    for a, b in ((-.5, -.44), (.44, .5)):
        put(base, (a, b, -.65, BACK), (0, 0), 0, seen=outer)
    def leaf():
        shifted(lambda: D.leaf(D.Set('faces')), D.HINGE, -90 if opened else 0)
    def rest():
        D.frame(D.Set('faces'))
        leaf()
        z, m = (-.40, glow('B', level=.16)) if opened else (-.24, old.surface((.03, .02, .012)))
        old.flat([(-.38, -z, D.SILL), (.38, -z, D.SILL), (.38, -z, D.SILL + D.H + .05), (-.38, -z, D.SILL + D.H + .05)], (0, 0), 0, m)
    shifted(rest, (0, 0, FACE[style]))


def shop(style, opened):
    D = _doors()
    cell(style, 0, HOLES['shop'])
    shifted(lambda: (D.shop if opened else D.shop_shut)(D.Set('faces')), (0, 0, FACE[style]))


def upper_door(style):
    """The glazed door to a balcony."""
    D = _doors()
    cell(style, 1, HOLES['upper_door'])
    def rest():
        D.balcony_frame(D.Set('faces'))
        shifted(lambda: D.balcony(D.Set('faces')), (D.HINGE[0], 0, D.HINGE[2]))
    shifted(rest, (0, 0, FACE[style]))


def units(s, n):
    """Slates and shingles show their upper sides alone; the few that end a roof have a board before them."""
    return hasattr(s, 'kind') or s.ht > .02 or n[2] > .3


def chimney(k):
    """Only what shows: the outer sides of the bricks before one block of mortar, from the foot in the slates to the pots."""
    p = chimney3d.chimney(k)
    st, foot = W.STYLES['brick'], 2.51 - .62
    top = max(s.o[2] + s.ht for s in p.solids if s.kind == old.K_STONE and s.bev == 0 and s.ht < .1 and s.o[2] < 90)
    keep, core_ = [], p.solids[0]
    core_.rgb = W.srgb_lin(st['mortar'])
    for s in p.solids[1:]:
        if s.kind == old.kit4_mat.K_BRICK:
            if s.o[2] < foot:
                continue
            q = np.array(s.poly)
            (a0, b0), (a1, b1) = q.min(0), q.max(0)
            s.poly = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        elif s.kind == old.K_STONE and s.bev == 0 and s.ht * 2 < .3 and np.ptp(np.array(s.poly), 0).min() < .1 and s.o[2] < top:
            continue  # the joints between them
        keep.append(s)
    def want(s, n):
        if s.kind == old.kit4_mat.K_BRICK:
            return abs(n[2]) < .5 and n @ s.o > .8 * max(abs(n[0] * s.o[0]), abs(n[1] * s.o[1])) > .08
        return s.kind != 0 or abs(n[2]) < .5 or s.ht < .013
    old.TONE[:] = wall_tone, old.CALM
    old.solids([core_] + keep, at=(-.28, .28), up=.27, want=want)  # (its foot stands before the ridge, in sight, as in the old pictures)


def addon(style, i):
    old.TONE[:] = wall_tone, old.CALM
    p, own = addon3d.piece(style, i)
    if i.startswith('jetty'):
        own = (-.5, .5) + tuple(own[2:])
    put(p, own, (0, 0), 0, seen=outer if i.startswith('jetty') else None, want=units)


def make(sheet, i, style, k):
    """The old piece i of a sheet at its own place, y counted as the old kit does. k: which of its variants."""
    if sheet.startswith('walls4_'):
        floor = int(i.startswith('upper') or i.endswith('_upper'))
        if i.startswith('plinth_corner'):
            return plinth_corner(style)
        if i.startswith('plinth'):
            return outside(lambda: plinth(style, (3.0, 8.0)[k % 2]))
        if i.startswith('post_outer'):
            return post(floor)
        if i.startswith('shop'):
            return outside(lambda: shop(style, 'closed' not in i))
        if i.startswith('upper_door'):
            return outside(lambda: upper_door(style))
        if 'door' in i:
            return outside(lambda: door(style, 'open' in i))
        if 'window' in i:
            return outside(lambda: (cell(style, floor, HOLES['upper_window' if floor else 'window']), window(floor)))
        return outside(lambda: cell(style, floor))
    if sheet.startswith('addons4_'):
        if i == 'jetty_corner':
            old.TONE[:] = wall_tone, old.CALM
            return old.solids([old.kit4_solid.box((0, 0, z), (2 * r, 2 * r, h), W.srgb_lin(W.STYLES[style]['timber'], t), old.K_WOOD, t, bev=.012) for z, h, r, t in ((W.TOP - .02, .16, .134, .02), (W.TOP - .11, .04, .144, -.12))])
        return outside(lambda: addon(style, i))
    if sheet == 'chimneys4':
        return chimney(int(i[7:] or 1) - 1)
    r = roofs(sheet, 'slate')
    if '_gables_' in sheet:
        old.TONE[:] = wall_tone, old.CALM
        g, own, at, up, planes = gable(r, i, style)
        return outside(lambda: put(g, own, at, up, planes, seen=outer))
    cut = []
    if i.endswith('_rim'):  # the slope towards the viewer has its own end pieces: only the one behind the ridge is left
        rc = r.jobs[i][1].specs[0]['rc']
        cut = [(-99, 99, -99, rc + r.RS.CAPW) if i[1] == 'x' else (rc - r.RS.CAPW, 99, -99, 99)]
    return lay(r, i, (4, 9, 17)[k % 3], cut=cut)


SHEETS = ('walls4_timber', 'addons4_timber', 'roofs_steep', 'roofs_shallow', 'roofs_steep_gables_timber', 'roofs_shallow_gables_timber', 'chimneys4')
KEEP = ('interior_', 'stub_', 'lean_post')  # hand made in houses.py, in the same surfaces


def dress(pieces, high, kit):
    """Puts the old kit's shapes behind the names of the kit. -> the names"""
    done = {}
    for key in sorted(kit, key=lambda q: (q.endswith('_R'), str(kit[q]['turn']) not in ('0', 'wall'), '/r' in q and '_mid2' in q, q)):
        sheet, _, i = key.partition('/')
        row = kit[key]
        if sheet not in SHEETS or i.startswith(KEEP) or not row['mesh']:
            continue
        if i.startswith(('post_inner', 'plinth_corner_inner')):  # two walls that meet in an inner corner close it themselves
            row['mesh'] = ''
            continue
        for k, mesh in enumerate(row['mesh'] if isinstance(row['mesh'], list) else [row['mesh']]):
            if mesh in done:
                continue
            done[mesh] = key
            turn, up = 0 if isinstance(row['turn'], str) else row['turn'], row.get('up', 0.0)
            high.add(mesh)
            pieces[mesh] = lambda sheet=sheet, i=i, k=k, turn=turn, up=up: shifted(lambda: make(sheet, i, 'timber', k), (0, -up, 0), -turn)
    return done
