"""The kit's pieces from the shapes of the kit before, with fine relief on them (the owner, 2026-12-25: "3 fine relief").

houses.py calls dress(): every model whose row stands in the old kit too (walls4_, addons4_, roofs_, chimneys4) is then made from the old
piece of the same name. Names, rows and places stay as they are; the plaster of a wall lies at z = 0 of its cell, as before.
old_house.py makes one whole house the same way, for the owner to judge a style by.
"""
import copy, importlib, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pieces'))
import old_kit as old
from setkit.core import add
from setkit import core
from setkit.core import PANE, PARTS, glow, part
import addon3d, chimney3d, kit4_walls as KW
import log_house as LH
import sand_house as SH
import adobe_house as AH
import castle_house as CH

W = old.wall3d
FACE = {s: st['T'] / 2 - .012 for s, st in W.STYLES.items()}  # from the middle of a wall to its plaster
BACK = .3  # how far behind the plaster a wall's own thickness is kept
_kept = {}


_cuts = W.course_cuts


def _calm(p, q, k, seed, lmin, lspread, offset=None):
    """Rubble without its smallest stones: a wall of them was more joints than stone, and too heavy for a phone."""
    return _cuts(p, q, k, seed, *((lmin * 1.45, lspread * .95) if offset is None and lspread == 2 * lmin else (lmin, lspread)), offset=offset)


W.course_cuts = _calm


class Log(old.kit4_solid.Solid):
    """A log of a wall: a rod that knows which way it looks (log), the arc in sight, its free ends and what an opening leaves of it."""


LOG_R = .16


def log_(P0, P1, r, rgb, seed, N, arc=(-62, 62), ends=(), cuts=([],)):
    s = W.rod(P0, P1, r, rgb, old.K_WOOD, seed, n=8, up=(0, 0, 1))
    t = Log(s.o, s.R, s.poly, s.ht, s.rgb, s.kind, s.seed)
    t.log, t.arc, t.ends, t.cuts = np.asarray(N, float), arc, ends, cuts
    return t


def _body_log(wf, st, length, z0, z1, holes, ends, part, seed, phase=0.0):
    part.solids.append(LH.Logs(wf, length, z0, z1, holes, ends))


W.body_log = _body_log


def once(key, make):
    if key not in _kept:
        _kept[key] = make()
    return _kept[key]


COVER = {'fieldstone': 'thatch', 'thatch': 'thatch', 'clay': 'clay', 'log': 'log'}  # the last word of a roof sheet's name
COATS = {'thatch': 'thatch'}  # coverings that wear a face of the library


# ---- colours ----------------------------------------------------------------------------------------------------------------------
def roof_tone(rgb):
    if rgb[0] > 1.8 * rgb[2] and rgb[0] > .1:
        return STRAW
    """Slopes look into the sun."""
    return .5 * np.array((.85, 1, 1.2)) if rgb[2] > rgb[0] else .35 if max(rgb) - min(rgb) < .6 * max(rgb) else np.array((.8, 1, 1.3)) * .8


def board_tone(rgb):
    return np.array((.94, .88, .84)) * .60


def away(p, sp):
    """Which way the slope under a pole looks."""
    k = int(np.argmax(np.abs(p.R[2])))
    n = np.array((0, 0, 1.0))
    n[1 - k] = np.sign(p.o[1 - k] - sp['rc']) * sp['slope']
    return n / np.linalg.norm(n)


def roof_ridge(p, q, at, up, sp, tone, end):
    """The ridge of a log roof: a split log over it, and on the slopes the branches that hold the topmost boards."""
    e = np.asarray(p.R[2], float) * p.ht
    o, k = np.asarray(p.o, float), int(np.argmax(np.abs(e)))
    LH.branch(o - e, o + e, .088, q, at, up, np.array((0, 0, 1.0)), 0, .77 if tone == 4 else .43, tie=(0, -1, 0) if k == 0 else (1, 0, 0))
    g, down = sp['slope'], .62
    for sg in (-1,) if k == 0 else (1,):
        n = np.zeros(3)
        n[1 - k], n[2] = sg * g / math.hypot(g, 1), 1 / math.hypot(g, 1)
        c = o.copy()
        c[1 - k] += sg * down
        c[2] = sp['zeave'] + sp['hw'] * g - down * g
        c = c + n * .10
        wide = list(q)
        wide[2 - 2 * k], wide[3 - 2 * k] = o[1 - k] - 2, o[1 - k] + 2
        LH.branch(c - e, c + e, .070, wide, at, up, n, 1 if tone == 9 else 0, .57, sawn=True)


def purlin(p, q, at, up):
    """The end of a purlin under the verge."""
    along = np.asarray(p.R[2], float) * p.ht
    x = abs(along[0]) > abs(along[1])
    along = along if along.sum() * (1 if x else -1) > 0 else -along
    o, rad = np.asarray(p.o, float), max(math.hypot(*c) for c in p.poly) * 1.7
    U = along / np.linalg.norm(along)
    planes, dice = old.rect(q), abs(o[2]) * 3.7 % 1
    LH.pole([(o - along, rad), (o + along * (.9 + .2 * dice), rad * .93)], planes, at, up, dice, 1.0, 'beam_c', 8, np.array((1, -1, 1.0)))
    LH.round_end(o + along * (.9 + .2 * dice), U, U + LH.Z * .15, rad * .93, int(dice * 6), 1.0, planes, at, up, 9)


def timber(p, q, at, up, f=1.0):
    """A board of an old roof, hewn."""
    P = np.array(p.poly, float)
    lo, hi = P.min(0), P.max(0)
    R = np.asarray(p.R, float)
    half = [((hi[0] - lo[0]) / 2, R[0]), ((hi[1] - lo[1]) / 2, R[1]), (float(p.ht), R[2])]
    c = np.asarray(p.o, float) + R[0] * (lo[0] + hi[0]) / 2 + R[1] * (lo[1] + hi[1]) / 2
    (t, N), (b, B), (a, A) = sorted(half, key=lambda h: h[0])
    N = N if N @ (1, -1, 1.2) > 0 else -N
    B = B if B[2] > 0 else -B
    if .3 < abs(A[2]) < .95:  # a barge board: it ends where the other one meets it
        A = A if A[2] > 0 else -A
        s, w, cut = (P[:, 0], P[:, 1], []) if a == half[0][0] else (P[:, 1], P[:, 0], [])
        mid = (w.min() + w.max()) / 2
        for i in range(len(P)):  # how long it is along its middle: its ends are cut aslant
            j = (i + 1) % len(P)
            if (w[i] - mid) * (w[j] - mid) < 0:
                cut.append(s[i] + (s[j] - s[i]) * (mid - w[i]) / (w[j] - w[i]))
        if len(cut) == 2:
            L = R[0] if a == half[0][0] else R[1]
            t0, t1 = min(cut) - (s.min() + s.max()) / 2, max(cut) - (s.min() + s.max()) / 2
            if L[2] > 0:
                t1 -= b * .4
            else:
                t0 += b * .4
            c, a = c + L * (t0 + t1) / 2, (t1 - t0) / 2
    barge = .3 < abs(A[2]) < .95
    LH.bar(c - B * (.02 if barge else 0), A, B, N, a, b + (.045 if barge else .012), max(t, .036 if barge else .022), 'beam_a', abs(c[2]) * 3.1 % 1, LH.OAK if barge else (.62, .56, .5), .012, 'tbse', 1.0, old.rect(q), at, up)


STRAW = np.array((.40, .395, .33))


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
        self.cover, RS, R3 = cover, self.RS, self.R3
        if cover == 'thatch':  # bundles as wide as a hand, five courses to a cell: the straws are in their surface
            R3.COVERS['thatch'].update(unit='slab', e_n=4, lk=1.5, w=(.24, .14), th=.05, gap=.0, tone=.14)
            R3.cap = lambda *a: None  # (the coat itself turns over a hip, and a ridge has its cap from straw())
        if cover == 'log':  # hand-split boards
            R3.COVERS['log'].update(unit='slab', lk=1.6, w=(.19, .14), th=.045, gap=.012, tone=.34, boards=True, purlins=False)
            trim_ = R3.trim
            def trim(specs, si, sp, fac, cv, bbox, tag, out):  # barge boards, as on the other roofs, and the ends of the purlins under them
                trim_(specs, si, sp, fac, cv, bbox, tag, out)
                more = []
                trim_(specs, si, sp, fac, dict(cv, purlins=True, boards=False), bbox, tag, more)
                out += [p for p in more if len(p.poly) == 10 and p.ht > .2 and max(math.hypot(*q) for q in p.poly) < .057]
            R3.trim, R3.valleys = trim, lambda *a: None  # (the boards are cut to each other in a crease)
        self.laid, lay_ = set(), R3.covering  # the slates or bundles of a roof, told from its boards and caps
        def covering(sp, j, p, poly, cv, seed, tone_seed, tag, out):
            n = len(out)
            lay_(sp, j, p, poly, cv, seed, tone_seed, tag, out)
            poles = poles_(R3, sp, p, poly, tag) if cover == 'log' and not tag else []
            for q in out[n:]:
                self.laid.add(id(q))
                self.keep.append(q)
            out += poles
        self.keep, R3.covering = [], covering
        js = RS.plane_jobs('x') + RS.plane_jobs('y') + RS.hip_jobs() + RS.valley_jobs()
        js += [(j[0] + '_rim',) + tuple(j[1:6]) + ('rim',) for j in js if j[0][:1] == 'g']
        js += [RS.dormer_job('x'), RS.dormer_job('y'), RS.dormer_job('x', True), RS.dormer_job('y', True)]
        self.jobs = {j[0]: j for j in js}


def poles_(R3, sp, p, poly, tag):
    """Weight poles across the boards of a log roof."""
    out, g = [], math.hypot(p[0], p[1])
    if g < 1e-6:
        return out
    k = 0 if abs(p[0]) < 1e-6 else 1  # the plan axis along the eaves
    n = np.array((-p[0], -p[1], 1.0)) / math.hypot(g, 1)
    zs = [R3.pz(p, *v[0]) for v in poly]
    for z in (sp['zeave'] + g * .65,):  # (right before the foot of a dormer; the second one belongs to the ridge)
        if min(zs) < z < max(zs) - .15:
            ends = []
            for a, b, za, zb in zip(poly, poly[1:] + poly[:1], zs, zs[1:] + zs[:1]):
                if (za - z) * (zb - z) < 0:
                    t = (z - za) / (zb - za)
                    ends.append(np.array((a[0][0] + (b[0][0] - a[0][0]) * t, a[0][1] + (b[0][1] - a[0][1]) * t, z)) + n * .10)
            if len(ends) == 2:
                R3.rod(ends[0], ends[1], .045, R3.albedo('#6b4a2e'), tag, out, n=8, up=n)
    return out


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


def lay(r, i, tone=4, reach=.02, cut=(), logs=False):
    """A piece of a covering, drawn at its own place and height. cut: plan rectangles that other pieces cover."""
    RS, R3 = r.RS, r.R3
    j = r.jobs[i]
    _, cal, own, (cx, cy), shift, excl, src = j[:7]
    if r.cover == 'clay' and len(j) > 7:
        big, sp, y = '2' not in i, cal.specs[-1], cal.dorm[1]
        main = R3.spec_planes(j[7].specs[0])[0][:3]
        z = main[0] * sp['rc'] + main[1] * y + main[2]
        return SH.dormer(main, sp['rc'], y, z, sp['zeave'] - z, sp['hw'] - .08, sp['slope'], big, (cx, cy), shift * RS.SL)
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
    slates = [p for p in pr if id(p) in r.laid and len(p.poly) > 2]
    rest = [p for p in pr if id(p) not in r.laid]
    clay = r.cover == 'clay'
    if clay:  # (the tiles, the ridge and the covers along the gable: sand_house.py)
        slates = []
        rest = [] if '_cap' in i or i in ('val_mid', 'val_top') else rest
        for p in rest:
            p.rgb = R3.albedo('#7a5636') if p.rgb[0] < .06 or p.ht < .02 else p.rgb
    kind = COATS.get(r.cover, 0)
    wood = old.K_WOOD if r.cover == 'log' else 0
    if i.endswith('_rim') and not wood or wood and '_cap' in i:
        slates = []  # (the slope behind the ridge is never seen: only its boards are)
    if r.cover == 'thatch':
        rest = [p for p in rest if np.ptp(np.array(p.poly), 0).min() > .03 and not (dorm and .001 < p.ht < .05)]  # (without the thin rods)
    if r.cover == 'thatch' and (i.startswith('val') or i == 'hip_eave'):
        rest = []  # (straw turns a corner by itself, without gutter or board)
    if 'hip' in i and 'eave' in i and r.cover in ('slate', 'clay'):  # the old script mixes up the edges at the foot of a hip: its board is laid here
        sp = specs[0]
        rest = [p for p in rest if not (p.ht < .02 and p.rgb[0] > 2 * p.rgb[2] and _crooked(p))]
        z = np.array((0, 0, sp['zeave']))
        a, b, out = ((sp['x1'], own[2] - 1, 0), (sp['x1'], own[3] + 1, 0), (1., 0, 0)) if sp['ridge'] == 'x' else ((own[0] - 1, sp['y0'], 0), (own[1] + 1, sp['y0'], 0), (0, -1., 0))
        if i == 'hip_eave':
            a = (a[0], sp['y0'], 0)
        boards, out = [], np.array(out)
        R3.strip(np.array(a, float) + z + out * .012, np.array(b, float) + z + out * .012, out, np.array((0, 0, -1.)), .10, .03, 0., R3.albedo((R3.D, 'timber'), -.02), 0., 0, boards, inset=-.004)
        rest += boards
    if wood:  # its poles, purlins and ridge are logs too
        rods = [p for p in rest if len(p.poly) >= 5 and p.ht > .05 and np.ptp(np.array(p.poly), 0).max() < .2]
        rest = [p for p in rest if not any(p is q for q in rods)]
        for p in rest:
            p.rgb = R3.albedo('#8a6440') * .55 if p.ht > .04 else R3.albedo('#7a5636') * 1.15
        branches = [p for p in rods if len(p.poly) == 8 and not dorm and not i.endswith('_rim')]
        ridge = sorted((p for p in rods if '_cap' in i and len(p.poly) != 8), key=lambda p: -p.o[2])[:1]
        rods = [] if dorm or i.endswith('_rim') or '_cap' in i else [p for p in rods if len(p.poly) != 8]
    tone_ = board_tone if wood else roof_tone
    old.TONE[:] = tone_, old.MATTE
    if i == 'hip_eave':
        rects = [(q[0], specs[0]['x1'] + .16, q[2], q[3]) for q in rects]
    wide = [p for p in rest if max(p.rgb) - min(p.rgb) < .6 * max(p.rgb)] if i.startswith('hip') else []  # caps and lead run across the corners of the cells
    for q in rects:
        if wood:
            for p in rest:
                timber(p, (q[0] - .3, q[1] + .3, q[2] - .3, q[3] + .3) if dorm else q, (cx, cy), up)
            wide = []
        else:
            old.solids([p for p in rest if not any(p is w for w in wide)], own=q, at=(cx, cy), up=up, near=.03, above=above, kind=kind or wood or None)
        old.solids(wide, kind=kind or wood or None, own=(q[0] - .1, q[1] + .1, q[2] - .1, q[3] + .1), at=(cx, cy), up=up, near=.03, above=above)
        for p in slates:
            if not kind and not wood:
                old.face(p, own=q, at=(cx, cy), up=up, above=above)
        if wood:
            if '_cap' not in i:
                LH.shakes(r, specs, list(tags) if dorm else range(len(specs)), q, (cx, cy), up, above, tone, bool(dorm), i.endswith('_rim'), LH.VAR[0] if (i[:3] in ('rx_', 'ry_') or dorm) and LH.VAR[0] >= 0 else None)
            for p in rods:
                purlin(p, q, (cx, cy), up)
            for p in branches:
                e = np.asarray(p.R[2], float) * p.ht
                LH.branch(np.asarray(p.o) - e, np.asarray(p.o) + e, .078, q, (cx, cy), up, away(p, specs[0]), {4: 1, 17: 1, 9: 2}.get(tone, 0), .31)
            for p in ridge:
                roof_ridge(p, q, (cx, cy), up, specs[0], tone, i.endswith('_end'))
            old.TONE[0] = tone_
        if kind:
            straw(r, specs, list(tags) if dorm else range(len(specs)), q, (cx, cy), up, above, '_cap' in i, tone, bool(dorm), '_cap_end' in i)
        elif clay:
            SH.tiles(r, specs, list(tags) if dorm else range(len(specs)), q, (cx, cy), up, above, bool(dorm), i.endswith('_rim'), '_cap' in i)
            if '_cap' in i or dorm:
                SH.ridge(specs[-1] if dorm else specs[0], q, (cx, cy), up, tone, i.endswith('_end') or dorm, above, .66 if dorm else 1.0)
            if i.startswith('val_') and len(specs) == 2:
                a, b = sorted(specs, key=lambda sp: sp['ridge'])
                SH.valley(R3.spec_planes(a)[0][:3], R3.spec_planes(b)[1][:3], q, (cx, cy), up)
        elif not wood:
            edges(slates, q, (cx, cy), up, above)
        if dorm or kind:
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
                    old.flat(pts, (cx, cy), up, old.surface((.03, .04, .07) if r.cover == 'slate' else (.09, .06, .03)))
                    old.TONE[0] = tone_
    if dorm:
        old.TONE[:] = wall_tone, old.CALM
        dormer(r, cal, j, (cx, cy), up, logs)


def straw(r, specs, only, q, at, up, above, ridge=False, dice=0, small=False, both=False):
    """Thatch: one coat of coarse straw down the slope, a little uneven, with two layers showing at the eaves. ridge: the flat cap instead, two
    layers of straw folded over the ridge, on both slopes. small: a dormer's roof, with both."""
    R3, hsh = r.R3, old.kit4_solid.hsh
    rgb = np.asarray(R3.albedo(R3.COVERS['thatch']['mat']))
    clip0 = old.rect(q) + [(-a, -b, 1, -c) for a, b, c in above]
    f = .5 if small else 1.0
    for si, sp in enumerate(specs):
        if si not in only:
            continue
        for _, p, poly in R3.refine(specs, si, R3.facets(sp, (q[0] - .6, q[1] + .6, q[2] - .6, q[3] + .6))):
            if math.hypot(p[0], p[1]) < 1e-6:
                continue
            k = 0 if abs(p[0]) < 1e-6 else 1  # the plan axis along the eaves
            sg = np.sign(p[1 - k])  # up the slope
            e0 = (sp['zeave'] - p[2]) / p[1 - k]  # where its eaves lie
            top = sp['hw'] if p[3] != 'hip' else 1e9
            seen = both or (sg > 0) == (k == 0)
            coat = [(-9, .015), (.07 * f, .015), (.085 * f, .05 * f), (.17 * f, .05 * f), (.185 * f, .085 * f), (99, .085 * f)]
            cap = [(top - .46 * f, .06 * f), (top - .44 * f, .165 * f), (top - .24 * f, .165 * f), (top - .22 * f, .21 * f), (99, .21 * f)]
            jobs = [] if ridge else [(coat, [1, .42, .92, .42, 1], clip0)]
            if (ridge or small) and top < 99:
                clip = clip0
                if ridge:
                    q_ = list(q)
                    q_[2 - 2 * k], q_[3 - 2 * k] = sp['rc'] - .5, sp['rc'] + .5
                    clip = old.rect(q_)
                jobs.append((cap, [.42, .95, .42, 1.05], clip))
            xs, ys = [v[0][k] for v in poly], [(v[0][1 - k] - e0) * sg for v in poly]
            verge = sp['x1'] if sp['ridge'] == 'x' else sp['y0']  # the gable in sight
            pts0 = [np.array((v[0][0], v[0][1], 0.0)) for v in poly]

            def place(u, d, h):
                """A point of the coat: h over the slope, with the swell of the straw under it."""
                w = e0 + d * sg
                a0, b0 = math.floor(u * 4 + 1e-6), math.floor(w * 2 + 1e-6)
                a, b = u * 4 - a0, w * 2 - b0
                swell = 0 if small else sum((hsh((a0 + x) % 4, (b0 + y) % 2, 9 + k) - .5) * (a if x else 1 - a) * (b if y else 1 - b) for x in (0, 1) for y in (0, 1)) * .026
                v = (u, w) if k == 0 else (w, u)
                return np.array((v[0], v[1], p[0] * v[0] + p[1] * v[1] + p[2] + h + swell))

            def put_(pts, m, clip):
                pts = old._clip(pts, clip)
                if not pts:
                    return
                if np.cross(pts[1] - pts[0], pts[2] - pts[0])[2] < 0:
                    pts = pts[::-1]
                add([(v[0] - at[0], v[2] + up, -(v[1] - at[1])) for v in pts], [list(range(len(pts)))], [(v[k] / 4, -v[1 - k] * sg) for v in pts], m, False)
                for a, b in zip(pts, pts[1:] + pts[:1]):  # its thickness, at the gable in sight
                    g = 0 if sp['ridge'] == 'x' else 1
                    if abs(a[g] - verge) < 1e-4 and abs(b[g] - verge) < 1e-4 and k == g:
                        lo = lambda v: np.array((v[0], v[1], p[0] * v[0] + p[1] * v[1] + p[2] - .02))
                        side = [b, a, lo(a), lo(b)]
                        if np.cross(side[1] - side[0], side[2] - side[0])[g] * (1 if g == 0 else -1) < 0:
                            side = side[::-1]
                        old.flat(side, at, up, old.surface(rgb * .7, 'thatch'), 'thatch', None)

            for lift, shade, clip in jobs:
                wob = lambda i, n: (hsh(i % 4, n, 3 + k, len(lift)) - .5) * .028 * f
                step = 1 if lift is coat else 0  # (both edges of a step wander alike)
                line = lambda i, n: (lambda u: wob(i, (n + step) // 2) + (wob(i + 1, (n + step) // 2) - wob(i, (n + step) // 2)) * (u * 4 - i))
                first = 0 if lift is coat else -1
                for i in range(math.floor(min(xs) * 4), math.ceil(max(xs) * 4)):
                    for n in range(0 if seen or lift is coat else 2, len(lift) - 1):
                        (d0, h0), (d1, h1) = lift[n], lift[n + 1]
                        w0, w1 = line(i, n) if n > first else lambda u: 0, line(i, n + 1) if n + 2 < len(lift) else lambda u: 0
                        cuts = [d0] + [c / 2 for c in range(math.floor(max(d0, min(ys)) * 2) + 1, math.ceil(min(d1, max(ys)) * 2))] + [d1] if d1 - d0 > .3 else [d0, d1]
                        for a, b in zip(cuts, cuts[1:]):
                            if b < min(ys) - .1 or a > max(ys) + .1:
                                continue
                            half = []
                            for g_, v, s_ in ((w0 if a == d0 else lambda u: 0, a, 1), (w1 if b == d1 else lambda u: 0, b, -1)):  # d >= a + lo(u), d <= b + hi(u)
                                g = (g_((i + 1) / 4) - g_(i / 4)) * 4
                                c0 = v + g_(i / 4) - g * i / 4
                                pl = [0, 0, 0, -s_ * (c0 + e0 * sg)]
                                pl[k], pl[1 - k] = -s_ * g, s_ * sg
                                half.append(pl)
                            for v, s_ in ((i / 4, 1), ((i + 1) / 4, -1)):
                                pl = [0, 0, 0, -s_ * v]
                                pl[k] = s_
                                half.append(pl)
                            pts = old._clip(pts0, half)
                            if not pts:
                                continue
                            out = []
                            for v in pts:
                                u, d = v[k], (v[1 - k] - e0) * sg
                                t = 0 if h0 == h1 else min(max((d - d0 - w0(u)) / max(d1 + w1(u) - d0 - w0(u), 1e-6), 0), 1)
                                out.append(place(u, d, h0 + (h1 - h0) * t))
                            put_(out, old.surface(rgb * shade[n], 'thatch'), clip)
                if not seen:
                    continue
                # the straws themselves, coarse: slivers that lift a little at their lower end, light ones and the dark between them
                hp = [(-a_, -b_, 0, -c_) for a_, b_, c_, _ in R3.poly_halfplanes(poly)]
                for i in range(math.floor(min(xs)), math.ceil(max(xs))):
                    for g in range(1) if lift is cap else range(math.floor(min(ys)), math.ceil(max(ys))):
                        for m in range(STRAWS):
                            free = m % 4  # (three of four differ from piece to piece and keep inside their cell)
                            z = lambda n: hsh(m, n, 31 + k, dice if free else 0)
                            long_, wide, lean = .18 + .20 * z(1), .013 + .015 * z(2), (z(3) - .5) * .10
                            u = i + (.03 + .94 * z(4) if free else z(4))
                            row = (m + z(5)) / STRAWS
                            d = g + (row * (1 - long_) if free else row)
                            if lift is cap:
                                if g or m >= 18:
                                    continue
                                lay_ = m % 2
                                long_ = (.07 + .08 * z(1)) * f
                                d = top - (.43 - .06 * z(5) if lay_ else .21 - .06 * z(5)) * f
                                h = (.165 if lay_ else .21) * f
                            else:
                                if d < .2 * f:
                                    continue
                                h = .085 * f
                            mid = d + long_ * .35
                            dark = m % 5 < 3
                            a, b, c, e = place(u - wide, d, h + .010), place(u + wide, d, h + .010), place(u + wide * .7 + lean * long_, d + long_, h + .003), place(u - wide * .7 + lean * long_, d + long_, h + .003)
                            put_([a, b, c, e], old.surface(rgb * (.36 + .18 * z(6) if dark else 1.2 + .25 * z(6)), 'thatch'), clip + hp)


STRAWS = 36  # to a cell


def edges(slates, q, at, up, above, kind=0):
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
            old.flat(pts, at, up, old.surface(np.mean([p.rgb for _, p in row], 0) * (.6 if kind else 1), kind), kind, flat_)


def dormer(r, cal, j, at, up, logs=False):
    """Its front with the window, and its cheeks. logs: on a log house, which has boards there under any roof."""
    p, R3 = W.Part(), r.R3
    planes = [(pl[0], pl[1], pl[2] - (.22 if r.cover == 'thatch' else .05)) for pl in R3.spec_planes(cal.specs[-1])]
    cream = W.srgb_lin(W.STYLES['timber']['stucco'] if r.cover != 'clay' else '#cdb083')
    face, plane, c, z, h, w = cal.dorm
    z += {'thatch': .07, 'log': .05, 'clay': .06}.get(r.cover, 0)
    a, b, lo, hi = c - w / 2 - .035, c + w / 2 + .035, z - .035, z + h + .035
    for n, (x0, x1, y0, y1, z0) in enumerate(cal.fills):
        x = face == '-y'
        s0, s1 = (x0, x1) if x else (y0, y1)
        if n:  # the cheeks start behind the front, which is as wide as they are
            y0, x1 = (cal.fills[0][3], x1) if x else (y0, cal.fills[0][0])
        else:
            s0, s1 = s0 - .091, s1 + .091
        if r.cover == 'thatch':  # (its roof is thick: the walls keep under it)
            f0, f1 = (cal.fills[0][0], cal.fills[0][1]) if x else (cal.fills[0][2], cal.fills[0][3])
            s0, s1 = max(s0, f0 + .03), min(s1, f1 - .03)
            if not n:
                y0, x1 = (y0 + .03, x1) if x else (y0, x1 - .03)
            if n:
                x0, x1, y0, y1 = (s0, s1, y0, y1) if x else (x0, x1, s0, s1)
        for u0, u1, v0, v1 in ((s0, a, z0, z0 + 1.4), (b, s1, z0, z0 + 1.4), (a, b, z0, lo), (a, b, hi, z0 + 1.4)) if not n else ((s0, s1, z0, z0 + 1.4),):
            q = (u0, u1, y0, y1) if x else (x0, x1, u0, u1)
            if r.cover == 'log' or logs:
                LH.siding(q, v0, v1, [(a_, b_, -1, c_) for a_, b_, c_ in planes], at, up, n * .3 + u0, (True, True) if not n and (u1 == s1 if x else u0 == s0) else (x, not x) if not n else (not x, x))
                continue
            p.solids.append(old.kit4_solid.box(((q[0] + q[1]) / 2, (q[2] + q[3]) / 2, (v0 + v1) / 2), (q[1] - q[0], q[3] - q[2], v1 - v0), cream, 3))
    wf = W.WF(*(((0, plane, 0), (1, 0, 0), (0, -1, 0)) if face == '-y' else ((plane, 0, 0), (0, 1, 0), (1, 0, 0))))
    put(p, None, at, up, planes)
    D = _doors()
    make_ = D.STYLES['common']['_dormer2' if h < .35 else '_dormer']
    here = np.asarray(wf.p(c, 0, z), float)
    shifted(lambda: make_(D.Set('faces')), (here[0] - at[0], here[2] + up, -(here[1] - at[1])), 0 if face == '-y' else 90)
    if r.cover == 'log':  # those of a log house are larger: they grow from the spot where their front stands on the slope
        pl = min((q[:3] for q in R3.spec_planes(j[7].specs[0])), key=lambda q: q[0] * here[0] + q[1] * here[1] + q[2])
        foot = np.array((here[0] - at[0], pl[0] * here[0] + pl[1] * here[1] + pl[2] + up, -(here[1] - at[1])))
        part = PARTS[core._now[-1]]
        part.v[:] = [foot + (np.asarray(v, float) - foot) * 1.24 for v in part.v]


# ---- walls ------------------------------------------------------------------------------------------------------------------------
def put(p, own, at, up, below=(), seen=None, want=None):
    for s in p.solids:
        if isinstance(s, SH.Blocks):
            SH.draw(s, own, at, up, below)
    if any(isinstance(s, SH.Blocks) for s in p.solids):
        p, q = W.Part(), p
        p.solids, p.sheets, p.glow = [s for s in q.solids if not isinstance(s, SH.Blocks)], q.sheets, q.glow
    if any(isinstance(s, (Log, LH.Logs)) for s in p.solids):
        for s in p.solids:
            if isinstance(s, Log):  # the log along an upper floor
                e = np.asarray(s.R[2], float)
                e = e if e.sum() > 0 else -e
                o, planes = np.asarray(s.o, float), (old.rect(own) if own else []) + [(a, b, -1, c) for a, b, c in below]
                rad = max(math.hypot(*c) for c in s.poly)
                LH.pole([(o - e * s.ht, rad), (o + e * s.ht, rad)], planes, at, up, 0, 1.0, 'beam_c', 8, s.log + LH.Z)
                if s.ends:
                    LH.round_end(o + e * s.ht, e, e, rad, 3, 1.0, planes, at, up)
        for s in p.solids:
            if isinstance(s, LH.Logs):
                (LH.gable_boards if below and own else LH.draw)(s, own, at, up, below)
        p, q = W.Part(), p
        p.solids, p.sheets, p.glow = [s for s in q.solids if not isinstance(s, (Log, LH.Logs))], q.sheets, q.glow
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


def stony(style):
    return W.STYLES[style]['body'] in ('rubble', 'ashlar') and style != 'sandstone'  # (that one has makers of its own: sand_house.py)


def outer(n):
    return n[2] > -.5


JOINT = np.array((1.75, 1.78, 1.75))  # (the mortar lies near the faces, only a little darker than they are)
for st in ('fieldstone', 'castlestone'):
    W.STYLES[st]['recess'] = .016


GREY = np.array((.75, .79, .85))  # (their old grey: the sun of the 3D world is warmer)


def grey_tone(rgb):
    return GREY if max(rgb) - min(rgb) < .45 * max(rgb) and max(rgb) < .5 else wall_tone(rgb)


def laid(p, own, at, up, below=(), seen=None, want=None):
    """A wall of stones: each shows its face and the worn edge along its top, before one sheet of mortar."""
    old.TONE[:] = grey_tone, old.CALM
    stones = [s for s in p.solids if s.bev and s.kind == old.K_STONE and len(s.poly) >= 4 and s.ht < .2]
    old.stones(stones, own=own, at=at, up=up, below=below)
    q = W.Part()
    q.sheets, q.glow = p.sheets, p.glow
    for s in p.solids:
        if not any(s is t for t in stones):
            s = copy.copy(s)
            if s.kind == old.K_STONE:
                s.rgb = np.asarray(s.rgb) * JOINT  # deep in the joints
            q.solids.append(s)
    put(q, own, at, up, below, seen, want)


def in_sight(s, n):
    """The camera never turns: it looks from the south-east and from above. What stands turned one way only shows it these sides."""
    return s.bev == 0 and s.seed == .3 or n[0] > .3 or n[1] < -.3 or n[2] > .3


def quoins(style, floor):
    """The corner of a stone house: the courses of its walls run round it. floor: -1 the footing."""
    st, hsh, k = W.STYLES[style], old.kit4_solid.hsh, 0
    seed, z, z1 = {-1: (10.0, 0, W.PL), 0: (3.0, W.PL, W.TOP), 1: (5.0, W.TOP, W.TOP + W.STOREY)}[floor]
    k, up, r = int(hsh(seed, 3) * 7), -W.TOP if floor > 0 else 0, st['T'] / 2 - FACE['timber'] + .003
    old.TONE[:] = grey_tone, old.CALM
    out = [old.kit4_solid.box((0, 0, (z + z1) / 2), (2 * r - .05, 2 * r - .05, z1 - z), mortar(style), old.K_STONE, .3, bev=0.0)]
    while z < z1 - .02:
        h = (.11 + hsh(k, seed, 1) * .13) * st.get('rscale', 1.0) if st['body'] == 'rubble' else st['course'][0] + (hsh(k, seed, 1) - .5) * st['course'][1]
        h = z1 - z if z1 - z - h < .06 else h
        out.append(old.kit4_solid.box((0, 0, z + h / 2), (2 * r, 2 * r, h - .02), W.srgb_lin(st['stone'], (hsh(k, 3) - .5) * .2), old.K_STONE, k * .37, bev=0.0))
        z, k = z + h, k + 1
    old.solids(out, up=up, want=in_sight)


def crossing(floor, which=''):
    """The corner of a log house."""
    z0, z1 = (KW.ground_z0('log'), W.TOP) if not floor else (W.TOP, W.TOP + W.STOREY)
    LH.corner(z0, z1, -W.TOP if floor else 0, FACE['timber'], which)


def band_log(s, free):
    """The log that lies along an upper floor, from the old rod."""
    along, x = np.asarray(s.R[2], float) * s.ht, abs(s.R[2][0]) > .5
    along = along if along.sum() > 0 else -along
    o = np.array((s.o[0], s.o[1], W.TOP - .04))
    return log_(o - along, o + along, .1, s.rgb, s.seed * .37 % 1, (0, -1, 0) if x else (1, 0, 0), (-75, 115), (1,) if free else ())


def mortar(style):
    return W.srgb_lin(W.STYLES[style]['mortar']) * JOINT


def cell(style, floor, hole=None):
    old.TONE[:] = wall_tone, old.CALM
    if style == 'sandstone' and floor:
        SH.band()
    put_ = laid if stony(style) else put
    put_(once(('wall', style, floor, hole), lambda: wall(style, floor, hole)), (-.5, .5, -.65, BACK), (0, 0), -W.TOP if floor else 0, seen=outer)


def shifted(make, by, turn=0.0):
    """What make() adds, moved by (x, h, z) after a turn about the upright axis."""
    own = PARTS[core._now[-1]]
    n = len(own.v)
    make()
    a = math.radians(turn)
    M = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])  # (rows times this)
    for k in range(n, len(own.v)):
        own.v[k] = np.asarray(own.v[k], float).reshape(-1, 3) @ M + np.asarray(by, float)
        if k in own.nor:
            own.nor[k] = own.nor[k] @ M


def clipped(make, planes):
    """What make() adds, cut by half spaces a x + b h + c z + d >= 0 (or by those that planes(its corners) names); the pictures on its faces run on."""
    p = PARTS[core._now[-1]]
    f0, u0, v0 = len(p.f), len(p.uv), len(p.v)
    make()
    V = np.concatenate([np.asarray(v, float).reshape(-1, 3) for v in p.v])
    if callable(planes):
        planes = planes(np.concatenate([np.asarray(v, float).reshape(-1, 3) for v in p.v[v0:]]))
    faces, mats, soft, uvs = p.f[f0:], p.m[f0:], p.s[f0:], [np.asarray(q, float) for q in p.uv[u0:]]
    del p.f[f0:], p.m[f0:], p.s[f0:], p.uv[u0:], p.v[v0:]
    p.n = sum(len(np.asarray(v).reshape(-1, 3)) for v in p.v)
    k = 0
    for f, m, s in zip(faces, mats, soft):
        poly = [np.concatenate((V[i], uvs[k + j])) for j, i in enumerate(f)]
        k += len(f)
        for a, b, c, d in planes:
            at = [a * q[0] + b * q[1] + c * q[2] + d for q in poly]
            out = []
            for q, r, dq, dr in zip(poly, poly[1:] + poly[:1], at, at[1:] + at[:1]):
                if dq >= -1e-7:
                    out.append(q)
                if (dq > 1e-7 and dr < -1e-7) or (dq < -1e-7 and dr > 1e-7):
                    out.append(q + (r - q) * dq / (dq - dr))
            poly = out
            if len(poly) < 3:
                break
        if len(poly) > 2:
            add([q[:3] for q in poly], [list(range(len(poly)))], [tuple(q[3:]) for q in poly], m, s)


def over_corner(foot, out):
    """Where the board of a gable ends at its foot, if there is no roof to be seen on it: over the corner post (.12 past the corner of the house) as the
    camera sees it, so it stops as much sooner as it stands out from the wall. foot, out: the axes and signs of its foot and of the street."""
    n = np.asarray(foot, float)
    return lambda V: [(*-n, .62 - (V @ np.asarray(out, float)).max())]


def valley_end(sheet, style, way):
    """The foot of a valley whose main roof ends right there at a gable (KitHouse._crease_at_gable), one cell: the main slope runs on down to the
    wing's eave with its verge, the wing's slope begins at the crease x = z. way: along which axis the main ridge runs."""
    x = way == 'x'
    main, wing = ([(1, 0, -1, 0.)], [(-1, 0, 1, 0.)]) if x else ([(-1, 0, 1, 0.)], [(1, 0, -1, 0.)])
    r = roofs(sheet, COVER.get(sheet.split('_')[-1], 'slate'))
    LH.VAR[0] = 0
    clipped(lambda: _make(sheet, 'r%s_eave_end' % way, style, 0), main)
    LH.VAR[0] = -1 if r.cover == 'log' else 0  # (as in every valley: its shakes don't run on from cell to cell)
    clipped(lambda: turned_slope(sheet, 'mid', style, 1, x), wing)
    if r.cover == 'slate':
        flashing(r, -.43, .995, 5)


def turned_slope(sheet, kind, style, k, east_):
    """A piece of a slope that looks south, or the same one turned to look east, as KitHouse turns it: so it meets its neighbours."""
    shifted(lambda: _make(sheet, 'rx_' + kind, style, k), (0, 0, 0), 90 if east_ else 0)


def flashing(r, a, b, n):
    """A strip of lead in that valley, n sheets from a up the crease down to b. Each cell of the valley has its own (KitHouse._crease_at_gable), and each
    runs a hand's breadth over the one below it."""
    old.TONE[:] = roof_tone, old.MATTE
    grey, wide, p = r.R3.albedo(('shared', 'lead'), -.05), .060, r.RS.SL
    up = 2.41 + .132 + .92 * p  # (how high both slopes lie over the crease at x = 0, with their slates)
    ts = [a + (b - a) * i / n for i in range(n + 1)]
    for s, e in zip(ts, ts[1:]):
        for east_ in (0, 1):  # each sheet lies on the one below it; in the old kit's axes, y = -z
            q = lambda t, w, lap=0.: np.array((t, w - t, up + (w - t) * p + lap) if east_ else (t - w, -t, up + (w - t) * p + lap))
            pts = [q(s, 0), q(e, 0, .010), q(e, wide, .010), q(s, wide)]
            nor = np.array((0, -p, 1.) if east_ else (p, 0, 1.))
            if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ nor < 0:
                pts = pts[::-1]
            old.flat(pts, (0, 0), 0, old.surface(np.asarray(grey) * (1.0 + .12 * east_)))


def outside(make):
    """A piece on the plaster of its wall, which the kit keeps at z = 0."""
    shifted(make, (0, 0, -FACE['timber']))


def post(floor):
    """The oak post that closes a corner of the house, the same on all four sides."""
    z0, z1 = (KW.ground_z0('timber'), W.TOP) if not floor else (0.0, W.STOREY)
    old.TONE[:] = wall_tone, old.CALM
    old.solids([old.kit4_solid.box((0, 0, (z0 + z1) / 2), (z1 - z0, .122, .122), W.srgb_lin(W.STYLES['timber']['timber'], .04), old.K_WOOD, .7, R=np.array(((0, 0, 1.0), (1, 0, 0), (0, 1, 0))), bev=.012)])


def plinth(style, seed):
    if style == 'log':
        return LH.footing(-.5, .5, LH.VAR[0], FOOT)
    if style == 'sandstone':
        return SH.plinth(LH.VAR[0])
    old.TONE[:] = wall_tone, old.CALM
    if W.STYLES[style].get('plinth') is None:
        seed = 3.0  # (its courses run on into the wall)
    (put if style == 'timber' else laid)(once(('plinth', style, seed), lambda: KW.plinth_run(style, 'L', seed)), (-.5, .5, -.65, BACK), (0, 0), 0, seen=outer)


FOOT = .13  # how far before the middle of a log wall its field stones begin


def plinth_corner(style):
    if style == 'log':
        return LH.footing_corner(FOOT)
    if style == 'sandstone':
        return SH.plinth_corner()
    if W.STYLES[style].get('plinth') is None:
        return quoins(style, -1)
    old.TONE[:] = wall_tone, old.CALM
    r, grey = W.STYLES[style]['T'] / 2 + .03 - FACE[style] + .012, '#8d867a'
    old.solids([old.kit4_solid.box((0, 0, z), (2 * r, 2 * r, h - .012), W.srgb_lin(grey, t), old.K_STONE, t, bev=.014) for z, h, t in ((W.PL * .3, W.PL * .6, -.06), (W.PL * .8, W.PL * .4, .05))])


def _doors():
    import doors_kit3
    return doors_kit3


def own(style):
    """Has the style doors and windows of its own (S2-35)?"""
    return '_window' in _doors().STYLES.get(style, ()) and style != 'common'


def hole(style, kind):
    if style == 'sandstone' and 'window' in kind:
        w, h, low, high = SH.WINDOW
        return (-w / 2, w / 2, high, high + h) if kind == 'upper_window' else (-w / 2, w / 2, low, low + h)
    if kind in ('door', 'window', 'upper_window') and own(style):
        x0, x1, y0, y1 = _doors().STONE_HOLES[kind.split('_')[-1]]
        if style == 'log':  # (boards close the ends of the logs all round)
            x0, x1, y1 = x0 - .045, x1 + .045, y1 + .045
        return (x0, x1, y0, y1) if kind != 'upper_window' else (x0, x1, y0 - .27, y1 - .27)
    return HOLES[kind]


def front(style):
    """Where its own doors and windows stand: before round logs they come a little further out."""
    return W.STYLES[style]['T'] / 2 if style != 'log' else .205


def window(style, floor):
    D = _doors()
    if style == 'log':
        m = D.Set('faces')
        glass = lambda z: shifted(lambda: D.glass(m, D.WIN_W / 2, D.WIN_H, .012, 0, 1, m.glass), (0, 0, z))
        return shifted(lambda: LH.window(D.WIN_W, D.WIN_H, front(style), glass, floor), (0, .71 if floor else .98, 0))
    if style == 'sandstone':
        w, h, low, high = SH.WINDOW
        return SH.window(w, h, high if floor else low, dice=LH.VAR[0] + 4 * floor)
    make_, z = (D.STYLES[style]['_window'], front(style)) if own(style) else (D.pane, FACE[style])
    shifted(lambda: make_(D.Set('faces')), (0, .71 if floor else .98, z))


def door(style, opened):
    D, mine = _doors(), own(style)
    x0, x1, _, top = hole(style, 'door')
    cell(style, 0, hole(style, 'door'))
    if style == 'sandstone':
        SH.surround(SH.place(), D.DW, D.SILL + D.DH, 0, 9, D.SILL, 5, False)
        SH.plinth(0, (x0 - .165, x1 + .165))
    base = once(('plinth', style, 3.0), lambda: KW.plinth_run(style, 'L', 3.0))
    for a, b in () if style == 'sandstone' else ((-.5, x0), (x1, .5)) if mine else ((-.5, -.44), (.44, .5)):
        LH.footing(a, b, 1, FOOT) if style == 'log' else (laid if stony(style) else put)(base, (a, b, -.65, BACK), (0, 0), 0, seen=outer)
    def rest():
        if style == 'log':
            LH.door_frame(D.DW, D.DH, D.SILL, 0)
            LH.step_stones(D.DW, D.SILL)
            LH.cull(PARTS[core._now[-1]], (LH.WAY[0],))
            made = lambda: LH.leaf(D.DW - 2 * D.RIM - .008, .008, D.DH - D.RIM - .006)
        else:
            (D.STYLES[style]['_frame'] if mine else D.frame)(D.Set('faces'))
            made = lambda: (D.plank if mine else D.leaf)(D.Set('faces'))
        shifted(made, D.ABOUT[style]['door']['hinge'] if mine else D.HINGE, -90 if opened else 0)
        z, m = (-.40, glow('B', level=.16)) if opened else (-.24, old.surface((.03, .02, .012)))
        old.flat([(x0, -z, D.SILL), (x1, -z, D.SILL), (x1, -z, top), (x0, -z, top)], (0, 0), 0, m)
    shifted(rest, (0, 0, front(style) if mine else FACE[style]))


def shop(style, opened):
    D = _doors()
    cell(style, 0, HOLES['shop'])
    shifted(lambda: (D.shop if opened else D.shop_shut)(D.Set('faces')), (0, 0, FACE[style]))


def upper_door(style):
    """The glazed door to a balcony."""
    D = _doors()
    cell(style, 1, HOLES['upper_door'])
    if style == 'sandstone':
        SH.surround(SH.place(), .76, 1.75, 0, 5, .05, 5, False, broad=(.10, .15))
    def rest():
        D.LOW[0] = style == 'sandstone'  # (without nails and bevels: it hangs high and is seen from one side)
        D.balcony_frame(D.Set('faces'))
        shifted(lambda: D.balcony(D.Set('faces')), (D.HINGE[0], 0, D.HINGE[2]))
        D.LOW[0] = False
    shifted(rest, (0, 0, FACE[style] if style != 'sandstone' else front(style) - .06))  # (its lintel of stone stands before the frame's head)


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
            return (n[0] > .5 or n[1] < -.5) and n @ s.o > .8 * max(abs(n[0] * s.o[0]), abs(n[1] * s.o[1])) > .08
        return s.kind != 0 or abs(n[2]) < .5 or s.ht < .013
    old.TONE[:] = wall_tone, old.CALM
    old.solids([core_] + keep, at=(-.28, .28), up=.27, want=want)  # (its foot stands before the ridge, in sight, as in the old pictures)


def jetty_stone(style):
    """The band under an upper floor of stone, round the corner."""
    r, old.TONE[:] = W.STYLES[style]['T'] / 2 + .144 - FACE['timber'], (grey_tone, old.CALM)
    old.solids([old.kit4_solid.box((0, 0, W.TOP - .01), (2 * r, 2 * r, .14), W.srgb_lin(W.STYLES[style]['stone'], .06), old.K_STONE, .4, bev=.014)])


ROOFED = ('porch_roof', 'porch_long', 'lean_roof', 'lean_to')  # what stands beside a house under a roof of its own


def shed_straw(x0, x1, out, lo, g):
    """The coat of straw on a porch."""
    r = roofs('roofs_steep_thatch', 'thatch')
    sp = dict(x0=x0, x1=x1, y0=-out, y1=.3, ridge='x', slope=g, zeave=lo - .02, hw=out + .3, rc=.3, verge=('x0', 'x1'))
    straw(r, [sp], (0,), (x0, x1, -out, .02), (0, 0), 0, [], dice=3)
    rgb = np.asarray(r.R3.albedo(r.R3.COVERS['thatch']['mat']))
    z = lambda y: lo + g * (y + out)
    old.TONE[:] = roof_tone, old.MATTE
    for x, way in ((x0, 1), (x1, -1)):  # how thick it is at both ends, and along its edge
        side = [np.array(v) for v in ((x, .02, z(.02) - .03), (x, -out, z(-out) - .03), (x, -out, z(-out) + .02), (x, -out + .18, z(-out + .18) + .06), (x, .02, z(.02) + .06))]
        old.flat(side[::way], (0, 0), 0, old.surface(rgb * .7, 'thatch'), 'thatch', None)
    old.flat([np.array(v) for v in ((x0, -out, lo - .05), (x1, -out, lo - .05), (x1, -out, lo + .02), (x0, -out, lo + .02))], (0, 0), 0, old.surface(rgb * .6, 'thatch'), 'thatch', None)


PORCH = (.67, 2.14, .26)  # how far a porch reaches from the middle of the wall, how high its edge lies, how steep it is: high and shallow, or it would hide the door below it


def porch(style, i):
    """The little roof along the cells of a wall, or one of the posts under it (porch_post, _a: the one at its left end, _b: at its right). The posts are
    pieces of their own, because KitHouse.porch_posts leaves out the one that would stand before the door."""
    p, (depth, lo, slope) = W.Part(), PORCH
    wood, y, z = addon3d._wood(style), -depth + .10, lo - .07
    if 'post' in i:
        addon3d._posts_along([0], y, z, style, p)
        for s in (-1, 1):
            if not i.endswith('_a' if s < 0 else '_b'):
                addon3d._brace((s * .02, y, z - .36), (s * .28, y, z - .02), .06, wood, p, 6.0 + s)
        return put(p, (-.5, .5, -1.0, .2), (0, 0), 0, want=units)
    n = int(''.join(c for c in i if c.isdigit()) or 1)
    x0, x1 = (-.62, .62) if n == 1 else (-.56, n - .44)
    addon3d._roof(style, x0, x1, depth, lo, slope, p, seed=4 + n)
    addon3d._beam((x0 + .02, y, z), (x1 - .02, y, z), .11, .11, wood, p, 3.0)
    back = -addon3d._T(style) / 2
    for x in (x0 + .08, x1 - .08):
        addon3d._brace((x, y, z + .02), (x, back, z + .02 + (-y + back) * slope), .08, wood, p, 4.0)
        if n == 1:  # it hangs on two brackets: a post on either side would stand before the door
            addon3d._brace((x, back, z - .44), (x, y + .03, z - .02), .075, wood, p, 5.0 + x)
    put(p, (x0 - .1, x1 + .1, -1.0, .2), (0, 0), 0, want=units)


def addon(style, i):
    old.TONE[:] = grey_tone if stony(style) else wall_tone, old.CALM
    if i.startswith('porch_') and 'steps' not in i:
        return porch(style, i[:-2])
    p, own = addon3d.piece(style, i)
    if style == 'log' and i.startswith('jetty'):
        p.solids = [band_log(s, i == 'jetty_corner') if len(s.poly) == 12 else s for s in p.solids]
    if i.startswith('jetty'):
        own = (-.5, .5) + tuple(own[2:])
    put(p, own, (0, 0), 0, seen=outer if i.startswith('jetty') else None, want=units)


def make(sheet, i, style, k):
    LH.VAR[0], LH.WAY[0] = k, int(east(sheet, i))
    _make(sheet, i, style, k)
    if style == 'log' and ('door' not in i or 'hood' in i) or i.startswith('chimney_rough'):
        turns = (0,) if i.startswith(('chimney', 'post', 'plinth_corner', 'jetty_corner')) else (0,) if 'gables' in sheet else (LH.WAY[0],) if sheet == 'walls4_log' and not i.startswith(('plinth', 'door_hood', 'firewood', 'loft')) else (0, 1)  # (a gable is turned later)
        LH.cull(PARTS[core._now[-1]], turns + ((2,) if i == 'ry_cap_end' else ()))
    if (style == 'sandstone' or i.endswith('_sandstone')) and 'wall_door' not in i and '_cap' not in i:  # (a leaf swings; the end of a ridge stands other ways)
        LH.cull(PARTS[core._now[-1]], (0,) if i.startswith(('chimney', 'post', 'plinth_corner', 'jetty_corner', 'hip', 'val')) else (0, 1))


def east(sheet, i):
    """A wall of logs that looks east: its logs lie half a log higher than those of the others."""
    return sheet == 'walls4_log' and i.endswith('_R') and not i.startswith(('plinth', 'door_hood', 'firewood', 'loft')) or sheet.endswith('gables_log') and i.startswith('gx')


def _make(sheet, i, style, k):
    """The old piece i of a sheet at its own place, y counted as the old kit does. k: which of its variants."""
    if sheet.startswith('walls4_'):
        floor = int(i.startswith('upper') or '_upper' in i)
        if i.startswith('door_hood'):
            return outside(LH.hood)
        if i.startswith('loft'):
            return outside(LH.loft)
        if i.startswith('firewood'):
            return outside(LH.firewood)
        if i.startswith('plinth_corner'):
            return plinth_corner(style)
        if i.startswith('plinth'):
            return outside(lambda: plinth(style, (3.0, 8.0)[k % 2]))
        if i.startswith('post_outer'):
            if style == 'sandstone':
                return SH.corner(floor, i[-3:] if i[-3:] in ('_sw', '_ne') else '')
            return crossing(floor, i[-3:]) if style == 'log' else post(floor) if not stony(style) else quoins(style, floor)
        if i.startswith('shop'):
            return outside(lambda: shop(style, 'closed' not in i))
        if i.startswith('upper_door'):
            return outside(lambda: upper_door(style))
        if 'door' in i:
            return outside(lambda: door(style, 'open' in i))
        if 'window' in i:
            return outside(lambda: (cell(style, floor, hole(style, 'upper_window' if floor else 'window')), window(style, floor)))
        return outside(lambda: cell(style, floor))
    if sheet == 'addons4_sandstone' and i.startswith('balcony'):
        return outside(SH.balcony)
    if sheet == 'addons4_log' and i.startswith('porch_post'):
        return outside(lambda: LH.porch_post(PORCH, [s for s in (-1, 1) if not i[:-2].endswith('_a' if s < 0 else '_b')]))
    if sheet == 'addons4_log' and i.startswith(ROOFED):
        n, lean = int(''.join(c for c in i if c.isdigit()) or 1), i.startswith('lean')
        outside(lambda: LH.shed(n, lean, shed_straw if 'straw' in i else None, PORCH))
        if lean and n > 1:  # its last cell keeps the firewood dry
            shifted(LH.firewood, (n - 1.05, 0, -FACE['timber']))
        return
    if sheet.startswith('addons4_'):
        if i == 'jetty_corner' and (stony(style) or style == 'sandstone'):
            return jetty_stone(style)
        if i == 'jetty_corner' and style != 'log':
            old.TONE[:] = wall_tone, old.CALM
            return old.solids([old.kit4_solid.box((0, 0, z), (2 * r, 2 * r, h), W.srgb_lin(W.STYLES[style]['timber'], t), old.K_WOOD, t, bev=.012) for z, h, r, t in ((W.TOP - .02, .16, .134, .02), (W.TOP - .11, .04, .144, -.12))])
        return outside(lambda: addon(style, i))
    if sheet == 'chimneys4' and i.startswith('chimney_rough'):
        return LH.chimney(int(i[13:] or 1) - 1)
    if sheet == 'chimneys4' and i.endswith('_sandstone'):
        return SH.chimney(int(i[7:8].replace('_', '') or 1) - 1)
    if sheet == 'chimneys4':
        return chimney(int(i[7:] or 1) - 1)
    if i == 'val_lead':
        return flashing(roofs(sheet, 'slate'), -.43, .57, 4)
    if i.startswith('val_end'):
        return valley_end(sheet, style, i[-1])
    if i.endswith('_eave_val'):  # the eave of the wing beside it, cut at the same crease
        return clipped(lambda: turned_slope(sheet, 'eave', style, k, i[1] == 'y'), [(1, 0, -1, 1.) if i[1] == 'x' else (-1, 0, 1, 1.)])
    r = roofs(sheet, COVER.get(sheet.split('_')[-1], 'slate'))
    if '_gables_' in sheet:
        old.TONE[:] = wall_tone, old.CALM
        g, own, at, up, planes = gable(r, i, style)
        if style == 'adobe':
            return AH.gable(own, at, up, planes)
        if style == 'castlestone':
            return CH.gable(own, at, up, planes)
        SH.ATTIC[0] = SH.attic(i, r.RS.SL, min(q.z0 for q in g.solids if isinstance(q, SH.Blocks))) if style == 'sandstone' else None
        return outside(lambda: (laid if stony(style) else put)(g, own, at, up, planes, seen=outer))
    if i.endswith('_dn0_rim'):  # the board ends over the corner of the house: there is no roof to be seen on it
        return clipped(lambda: _make(sheet, i + '_on', style, k), over_corner(*((0, 0, -1), (1, 0, 0)) if i[1] == 'x' else ((-1, 0, 0), (0, 0, 1))))
    i = i.replace('_rim_on', '_rim')  # (another roof's eave goes on beside that corner: it runs on into it)
    cut = []
    if i.endswith('_rim'):  # the slope towards the viewer has its own end pieces: only the one behind the ridge is left
        rc = r.jobs[i][1].specs[0]['rc']
        cut = [(-99, 99, -99, rc + r.RS.CAPW) if i[1] == 'x' else (rc - r.RS.CAPW, 99, -99, 99)]
    return lay(r, i.replace('_log', ''), (4, 9, 17, 25)[k % 4], cut=cut, logs='_log' in i)


STYLES = ('timber', 'fieldstone', 'log', 'sandstone') + tuple(q[8:] for q in sys.argv if q.startswith('--style='))
SHEETS = {'roofs_steep': 'timber', 'roofs_shallow': 'timber', 'chimneys4': 'timber'}  # sheet -> its style
for q in STYLES:
    SHEETS.update({a + q: q for a in ('walls4_', 'addons4_', 'roofs_steep_gables_', 'roofs_shallow_gables_')})
    if q == 'fieldstone':
        SHEETS.update(roofs_steep_thatch=q, roofs_shallow_thatch=q)
    if q == 'log':
        SHEETS.update(roofs_steep_log=q, roofs_shallow_log=q)
    if q == 'sandstone':
        SHEETS.update(roofs_steep_clay=q, roofs_shallow_clay=q)
KEEP = ('interior_', 'stub_', 'lean_post', 'rx_deck', 'ry_deck')  # hand made in houses.py, in the same surfaces


def dress(pieces, high, kit):
    """Puts the old kit's shapes behind the names of the kit. -> the names"""
    done = {}
    for i in ('post_outer', 'post_outer_upper'):  # (KitHouse.corner_of)
        for c in ('_sw', '_ne'):
            q = kit['walls4_log/' + i]
            kit['walls4_log/' + i + c] = dict(q, mesh=q['mesh'] + c)
    if 'adobe' in STYLES:
        AH.dress(pieces, high, kit, done)
    CH.field_roof(pieces, kit, done)
    if 'castlestone' in STYLES:
        CH.dress(pieces, high, kit, done)
    if 'sandstone' in STYLES:
        for i in ('post_outer', 'post_outer_upper'):
            for c in ('_sw', '_ne'):
                q = kit['walls4_sandstone/' + i]
                kit['walls4_sandstone/' + i + c] = dict(q, mesh=q['mesh'] + c)
        for key in [q for q in kit if q.startswith(('roofs_steep_clay/', 'roofs_shallow_clay/'))]:  # (adobe keeps the clay roof that it had: its models, pantile_*.glb, are no longer made here)
            old_ = lambda m: 'pantile' + m[4:] if m.startswith('clay_') else m
            m = kit[key]['mesh']
            kit[key.replace('_clay/', '_adobe_clay/')] = dict(kit[key], mesh=[old_(q) for q in m] if isinstance(m, list) else old_(m))
        for k in ('', '2', '3'):  # (KitHouse: what a style has of its own)
            kit['chimneys4/chimney%s_sandstone' % k] = dict(kit['chimneys4/chimney' + k], mesh='sandstone_chimney' + k)
        for s in 'LR':
            kit['addons4_sandstone/balcony_' + s]['mesh'] = 'sandstone_balcony'
        for key in [q for q in kit if q.startswith('walls4_sandstone/') or '_gables_sandstone/' in q]:
            i = key.partition('/')[2]
            if i.startswith(('wall_', 'upper_')) or i[:2] in ('gx', 'gy'):  # the joints of a wall run on from cell to cell: a model for each quarter of the sheet
                m = kit[key]['mesh'][0] if isinstance(kit[key]['mesh'], list) else kit[key]['mesh']
                m = 'sandstone_wall' if i.startswith('wall_plain') else 'sandstone_upper' if i.startswith('upper_plain') else m[:-2] if m.endswith('_a') else m
                kit[key].update(mesh=[m + '_' + c for c in 'abcd'], walk=True)
    for i, part_ in (('door_hood', 'front_wall'), ('firewood', 'base'), ('loft', 'roof')):  # (KitHouse.put_right hangs and stacks them)
        for s in 'LR':
            kit['walls4_log/%s_%s' % (i, s)] = {'mesh': 'log_' + i, 'part': part_, 'turn': 'wall', **({'up': 2.41} if i == 'loft' else {})}
    for key in [q for q in kit if q.startswith('addons4_log/') and q.partition('/')[2].startswith(ROOFED)]:  # (KitHouse.of_logs)
        row = kit[key]
        row['mesh'] = 'log_' + row['mesh'].replace('_roof', '_1')
        kit['%s_straw%s' % (key[:-2], key[-2:])] = dict(row, mesh=row['mesh'] + '_straw')
    for q in [q for q in kit if q.startswith('addons4_log/porch_post')]:
        kit[q]['mesh'] = 'log_' + kit[q]['mesh']
    for key in [q for q in kit if '_thatch/dormer' in q]:
        kit['%s_log%s' % (key[:-2], key[-2:])] = dict(kit[key], mesh='log_' + kit[key]['mesh'])
    for key in sorted(kit, key=lambda q: (q.startswith('addons4_') and not q.startswith('addons4_timber'), q.endswith('_R'), str(kit[q]['turn']) not in ('0', 'wall'), '/r' in q and '_mid2' in q, q)):
        sheet, _, i = key.partition('/')
        row = kit[key]
        if sheet not in SHEETS or i.startswith(KEEP) or not row['mesh']:
            continue
        if i.startswith(('post_inner', 'plinth_corner_inner')):  # two walls that meet in an inner corner close it themselves
            row['mesh'] = ''
            continue
        if sheet == 'walls4_log' and i.startswith('plinth_') and 'corner' not in i:
            row.update(mesh=['log_plinth_' + c for c in 'abcd'], walk=True)
        if sheet.startswith('roofs_') and sheet.endswith('_log') and i[:3] in ('rx_', 'ry_') and i[3:] in ('mid', 'mid2', 'peak', 'eave', 'end', 'eave_end', 'peak_end', 'eave_val'):
            name = row['mesh'][0][:-2] if isinstance(row['mesh'], list) else row['mesh']
            row.update(mesh=[name.replace('_mid', '_slope') + '_' + c for c in 'abcd'], walk=True)
        for k, mesh in enumerate(row['mesh'] if isinstance(row['mesh'], list) else [row['mesh']]):
            if sheet.endswith('_log') and i.startswith('dormer2'):  # one that a log house can carry
                row['mesh'] = kit[key.replace('dormer2', 'dormer')]['mesh']
                continue
            if sheet.endswith('_log') and i == 'ry_cap_end':  # (its slope in sight is the other one)
                row['mesh'] = mesh = mesh.replace('_cap_end', '_cap_end_y')
            if east(sheet, i):
                mesh += '_r'
                if isinstance(row['mesh'], list):
                    row['mesh'] = row['mesh'][:k] + [mesh] + row['mesh'][k + 1:]
                else:
                    row['mesh'] = mesh
            if mesh in done:
                continue
            done[mesh] = key
            turn, up = 0 if isinstance(row['turn'], str) else row['turn'], row.get('up', 0.0)
            if '_cap' in i:
                up -= .064  # (the plan names a cap twice, and the first, which counts, lies that much lower than its slopes)
            high.add(mesh)
            pieces[mesh] = lambda sheet=sheet, i=i, k=k, turn=turn, up=up: shifted(lambda: make(sheet, i, SHEETS[sheet], k), (0, -up, 0), -turn)
    used = {m for row in kit.values() for m in (row['mesh'] if isinstance(row['mesh'], list) else [row['mesh']])}
    for n in [n for n in pieces if n.startswith('log_shallow_') and n not in used]:  # (houses.py makes these too)
        del pieces[n]
    return done
