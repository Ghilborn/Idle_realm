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

W = old.wall3d
FACE = {s: st['T'] / 2 - .012 for s, st in W.STYLES.items()}  # from the middle of a wall to its plaster
BACK = .3  # how far behind the plaster a wall's own thickness is kept
_kept = {}


_cuts = W.course_cuts


def _calm(p, q, k, seed, lmin, lspread, offset=None):
    """Rubble without its smallest stones: a wall of them was more joints than stone, and too heavy for a phone."""
    return _cuts(p, q, k, seed, *((lmin * 1.45, lspread * .95) if offset is None and lspread == 2 * lmin else (lmin, lspread)), offset=offset)


W.course_cuts = _calm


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
        self.laid, lay_ = set(), R3.covering  # the slates or bundles of a roof, told from its boards and caps
        def covering(sp, j, p, poly, cv, seed, tone_seed, tag, out):
            n = len(out)
            lay_(sp, j, p, poly, cv, seed, tone_seed, tag, out)
            for q in out[n:]:
                self.laid.add(id(q))
                self.keep.append(q)
        self.keep, R3.covering = [], covering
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
    slates = [p for p in pr if id(p) in r.laid and len(p.poly) > 2]
    rest = [p for p in pr if id(p) not in r.laid]
    kind = COATS.get(r.cover, 0)
    if i.endswith('_rim'):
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
    old.TONE[:] = roof_tone, old.MATTE
    if i == 'hip_eave':
        rects = [(q[0], specs[0]['x1'] + .16, q[2], q[3]) for q in rects]
    wide = [p for p in rest if max(p.rgb) - min(p.rgb) < .6 * max(p.rgb)] if i.startswith('hip') else []  # caps and lead run across the corners of the cells
    for q in rects:
        old.solids([p for p in rest if not any(p is w for w in wide)], own=q, at=(cx, cy), up=up, near=.03, above=above, kind=kind or None)
        old.solids(wide, kind=kind or None, own=(q[0] - (.5 if i == 'hip_far_y_eave' else .1), q[1] + .1, q[2] - .1, q[3] + (.5 if i == 'hip_far_x_eave' else .1)), at=(cx, cy), up=up, near=.03, above=above)
        for p in slates:
            if not kind:
                old.face(p, own=q, at=(cx, cy), up=up, above=above)
        if kind:
            straw(r, specs, list(tags) if dorm else range(len(specs)), q, (cx, cy), up, above, '_cap' in i, tone, bool(dorm), '_cap_end' in i)
        else:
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
                    old.TONE[0] = roof_tone
    if dorm:
        old.TONE[:] = wall_tone, old.CALM
        dormer(r, cal, j, (cx, cy), up)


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


def dormer(r, cal, j, at, up):
    """Its front with the window, and its cheeks."""
    p, R3 = W.Part(), r.R3
    planes = [(pl[0], pl[1], pl[2] - (.22 if r.cover == 'thatch' else .05)) for pl in R3.spec_planes(cal.specs[-1])]
    cream = W.srgb_lin(W.STYLES['timber']['stucco'])
    face, plane, c, z, h, w = cal.dorm
    z += .07 if r.cover == 'thatch' else 0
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


def stony(style):
    return W.STYLES[style]['body'] in ('rubble', 'ashlar')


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


def mortar(style):
    return W.srgb_lin(W.STYLES[style]['mortar']) * JOINT


def cell(style, floor, hole=None):
    old.TONE[:] = wall_tone, old.CALM
    put_ = laid if W.STYLES[style]['body'] in ('rubble', 'ashlar') else put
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
    if W.STYLES[style].get('plinth') is None:
        seed = 3.0  # (its courses run on into the wall)
    (put if W.STYLES[style].get('plinth') else laid)(once(('plinth', style, seed), lambda: KW.plinth_run(style, 'L', seed)), (-.5, .5, -.65, BACK), (0, 0), 0, seen=outer)


def plinth_corner(style):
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
    if kind in ('door', 'window', 'upper_window') and own(style):
        x0, x1, y0, y1 = _doors().STONE_HOLES[kind.split('_')[-1]]
        return (x0, x1, y0, y1) if kind != 'upper_window' else (x0, x1, y0 - .27, y1 - .27)
    return HOLES[kind]


def window(style, floor):
    D = _doors()
    make_, z = (D.STYLES[style]['_window'], W.STYLES[style]['T'] / 2) if own(style) else (D.pane, FACE[style])
    shifted(lambda: make_(D.Set('faces')), (0, .71 if floor else .98, z))


def door(style, opened):
    D, mine = _doors(), own(style)
    x0, x1, _, top = hole(style, 'door')
    cell(style, 0, hole(style, 'door'))
    base = once(('plinth', style, 3.0), lambda: KW.plinth_run(style, 'L', 3.0))
    for a, b in ((-.5, x0), (x1, .5)) if mine else ((-.5, -.44), (.44, .5)):
        (laid if stony(style) else put)(base, (a, b, -.65, BACK), (0, 0), 0, seen=outer)
    def rest():
        (D.STYLES[style]['_frame'] if mine else D.frame)(D.Set('faces'))
        shifted(lambda: (D.plank if mine else D.leaf)(D.Set('faces')), D.ABOUT[style]['door']['hinge'] if mine else D.HINGE, -90 if opened else 0)
        z, m = (-.40, glow('B', level=.16)) if opened else (-.24, old.surface((.03, .02, .012)))
        old.flat([(x0, -z, D.SILL), (x1, -z, D.SILL), (x1, -z, top), (x0, -z, top)], (0, 0), 0, m)
    shifted(rest, (0, 0, W.STYLES[style]['T'] / 2 if mine else FACE[style]))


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
            return (n[0] > .5 or n[1] < -.5) and n @ s.o > .8 * max(abs(n[0] * s.o[0]), abs(n[1] * s.o[1])) > .08
        return s.kind != 0 or abs(n[2]) < .5 or s.ht < .013
    old.TONE[:] = wall_tone, old.CALM
    old.solids([core_] + keep, at=(-.28, .28), up=.27, want=want)  # (its foot stands before the ridge, in sight, as in the old pictures)


def jetty_stone(style):
    """The band under an upper floor of stone, round the corner."""
    r, old.TONE[:] = W.STYLES[style]['T'] / 2 + .144 - FACE['timber'], (grey_tone, old.CALM)
    old.solids([old.kit4_solid.box((0, 0, W.TOP - .01), (2 * r, 2 * r, .14), W.srgb_lin(W.STYLES[style]['stone'], .06), old.K_STONE, .4, bev=.014)])


def addon(style, i):
    old.TONE[:] = grey_tone if stony(style) else wall_tone, old.CALM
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
            return post(floor) if not stony(style) else quoins(style, floor)
        if i.startswith('shop'):
            return outside(lambda: shop(style, 'closed' not in i))
        if i.startswith('upper_door'):
            return outside(lambda: upper_door(style))
        if 'door' in i:
            return outside(lambda: door(style, 'open' in i))
        if 'window' in i:
            return outside(lambda: (cell(style, floor, hole(style, 'upper_window' if floor else 'window')), window(style, floor)))
        return outside(lambda: cell(style, floor))
    if sheet.startswith('addons4_'):
        if i == 'jetty_corner' and stony(style):
            return jetty_stone(style)
        if i == 'jetty_corner':
            old.TONE[:] = wall_tone, old.CALM
            return old.solids([old.kit4_solid.box((0, 0, z), (2 * r, 2 * r, h), W.srgb_lin(W.STYLES[style]['timber'], t), old.K_WOOD, t, bev=.012) for z, h, r, t in ((W.TOP - .02, .16, .134, .02), (W.TOP - .11, .04, .144, -.12))])
        return outside(lambda: addon(style, i))
    if sheet == 'chimneys4':
        return chimney(int(i[7:] or 1) - 1)
    r = roofs(sheet, COVER.get(sheet.split('_')[-1], 'slate'))
    if '_gables_' in sheet:
        old.TONE[:] = wall_tone, old.CALM
        g, own, at, up, planes = gable(r, i, style)
        return outside(lambda: (laid if stony(style) else put)(g, own, at, up, planes, seen=outer))
    cut = []
    if i.endswith('_rim'):  # the slope towards the viewer has its own end pieces: only the one behind the ridge is left
        rc = r.jobs[i][1].specs[0]['rc']
        cut = [(-99, 99, -99, rc + r.RS.CAPW) if i[1] == 'x' else (rc - r.RS.CAPW, 99, -99, 99)]
    return lay(r, i, (4, 9, 17)[k % 3], cut=cut)


STYLES = ('timber', 'fieldstone') + tuple(q[8:] for q in sys.argv if q.startswith('--style='))
SHEETS = {'roofs_steep': 'timber', 'roofs_shallow': 'timber', 'chimneys4': 'timber'}  # sheet -> its style
for q in STYLES:
    SHEETS.update({a + q: q for a in ('walls4_', 'addons4_', 'roofs_steep_gables_', 'roofs_shallow_gables_')})
    if q == 'fieldstone':
        SHEETS.update(roofs_steep_thatch=q, roofs_shallow_thatch=q)
KEEP = ('interior_', 'stub_', 'lean_post', 'rx_deck', 'ry_deck')  # hand made in houses.py, in the same surfaces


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
            if '_cap' in i:
                up -= .064  # (the plan names a cap twice, and the first, which counts, lies that much lower than its slopes)
            high.add(mesh)
            pieces[mesh] = lambda sheet=sheet, i=i, k=k, turn=turn, up=up: shifted(lambda: make(sheet, i, SHEETS[sheet], k), (0, -up, 0), -turn)
    return done
