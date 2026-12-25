"""One planned building in the look of the kit before, as one model: for the owner to judge before the kit's pieces are remade that way (S2-31 step 2).

  blender -b --python tools/world3d/kit/old_house.py -- --plain --house=timber/8-45      -> build/world3d/kit/houses_0.blend with piece_sample_...

Every piece of the plan (ids.gd keeps the plans) is made from the old kit's own shapes, where the game puts it.
"""
import glob, json, math, os, sys
from collections import Counter
import bpy
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OPT = dict(a[2:].split('=', 1) for a in sys.argv if a.startswith('--') and '=' in a)
from setkit.core import BUILD, PARTS, PANE, build, glow, part
import old_kit as old
import addon3d, chimney3d, kit3_roofset as RS, kit4_roofset as R4, kit4_walls as KW, roof3d as R3

UP = 39.191835  # Iso3D.PX_UP
COVER = {'timber': 'slate', 'fieldstone': 'thatch', 'sandstone': 'clay', 'log': 'log', 'adobe': 'clay', 'castlestone': 'slate'}
WALL, ROOF = float(OPT.get('wall', .78)), float(OPT.get('roof', .5))  # (walls stand steep to the sun and half of them in the shade, slopes look into it)


def roof_tone(rgb):
    return ROOF * np.array((.85, 1, 1.2)) if rgb[2] > rgb[0] else ROOF * .7 if max(rgb) - min(rgb) < .6 * max(rgb) else np.array((.8, 1, 1.3)) * .8


def wall_tone(rgb):
    return WALL if min(rgb) > .1 else np.array((.8, 1, 1.3)) * .9 if rgb[0] > 1.5 * rgb[2] and max(rgb) < .12 else .8


_jobs, _built, count = {}, {}, Counter()


def jobs(sheet):
    if sheet not in _jobs:
        style = sheet.split('_')[-1]
        if sheet.startswith('walls4_'):
            _jobs[sheet] = {j[0]: j for j in KW.jobs(style)}
        elif sheet.startswith('roofs_'):
            js = RS.plane_jobs('x') + RS.plane_jobs('y') + RS.hip_jobs() + RS.valley_jobs()
            js += [(j[0] + '_rim',) + tuple(j[1:6]) + ('rim',) for j in js if j[0][:1] == 'g']
            js += [RS.dormer_job('x'), RS.dormer_job('y'), RS.dormer_job('x', True), RS.dormer_job('y', True)]
            _jobs[sheet] = {j[0]: j for j in js}
    return _jobs[sheet]


def once(key, make):
    if key not in _built:
        _built[key] = make()
    return _built[key]


posts, laid, RECT = {}, [], []


def put(p, own, at, up, below=()):
    old.solids(p.solids, own=own, at=at, up=up, below=below, coats=p.sheets)
    old.sheets(p.sheets, own=own, at=at, up=up, below=below)
    old.solids(p.glow, own=own, at=at, up=up, below=below, mat=glow('B', level=1.0, shown=PANE), seen=lambda n: abs(n[1]) < .5)


spots = []  # doors and windows, models of their own (tools/world3d/pieces/doors_kit3.py): [name, x, h, z, turn]
HALF = old.wall3d.STYLES['timber']['T'] / 2 - .012  # from the middle of a wall to its plaster


def _wall(style, A, U, N, length, z0, z1, openings=(), *a, **k):
    ops = []
    for o in openings:
        s, z = (o['s0'] + o['s1']) / 2, (o['z0'] + o['z1']) / 2
        ops.append(dict(o, s0=s - .38, s1=s + .38, z1=1.988) if o['kind'][:4] == 'door' else dict(o, s0=s - .295, s1=s + .295, z0=z - .425, z1=z + .425))
    return WALL_MAKER(style, A, U, N, length, z0, z1, ops, *a, **k)


WALL_MAKER, old.wall3d.wall = old.wall3d.wall, _wall
old.wall3d.window = old.wall3d.door = lambda *a, **k: None


def hang(i, u, v, up):
    right = i.endswith('_R')
    at = lambda x, h, z: (u + z + HALF, up + h, v - x) if right else (u + x, up + h, v + z + HALF)
    turn = 90 if right else 0
    if 'window' in i:
        mid = (KW.WIN['z0'] + KW.WIN['z1']) / 2 if i.startswith('wall') else 1.10
        spots.append(['dr_common_window', *at(0, mid - .39, 0), turn])
    elif 'door' in i:
        spots.append(['dr_common_frame', *at(0, 0, 0), turn])
        spots.append(['dr_common', *at(-.324, .318, -.130), turn])


def round_(q, p):
    """A corner piece is made for the corner towards the viewer: turned for the two at the sides."""
    u, v = round(q['u'] - .5), round(q['v'] - .5)
    turn = -90 if u < RECT[0] else 90 if v < RECT[1] else 0
    return once((id(p), turn), lambda: old.turned(p, turn)) if turn else p


def piece(q, cu, cv, style):
    sheet, i = q['sheet'].split('/')[-1], q['id']
    u, v, z = q['u'] - cu, q['v'] - cv, q['z'] / UP
    if sheet.startswith('walls4_'):
        j = jobs(sheet)[i]
        hang(i, u, v, z)
        c = j[5] if len(j) > 5 else (0, 0)
        own = list(j[2])
        if j[4] == 'edge':  # a corner piece keeps its own corner
            k = 0 if i.endswith('_L') else 2
            for e, side in ((0, -.5), (1, .5)):
                if posts.get((round(q['u'] + (side if not k else 0), 2), round(q['v'] - (side if k else 0), 2), round(q['z']), i.startswith('plinth'))):
                    own[k + e] = c[k // 2] + side - math.copysign(.22, side)
        put((round_(q, once((sheet, i), j[1])) if j[4] == 'vertex' else once((sheet, i), j[1])), own, (c[0] - u, c[1] + v), z - j[3])
    elif sheet.startswith('addons4_'):
        if i == 'jetty_corner':
            p, own = once((sheet, i), lambda: KW_corner(style))
            p = round_(q, p)
        else:
            p, own = once((sheet, i), lambda: addon3d.piece(style, i))
        put(p, own, (-u, v), z - (old.wall3d.TOP if q['z'] > 1 and i.startswith(('jetty', 'balcony')) else 0))
    elif sheet.startswith('chimneys4'):
        put(once(i, lambda: chimney3d.chimney(int(i[7:] or 1) - 1)), None, (-u, v + .4), z + .15)  # (the old picture showed its foot too, over the slates)
    elif '_gables_' in sheet:
        _, cal, own, (cx, cy), shift = jobs(sheet)[i][:5]
        planes = [(pl[0], pl[1], pl[2] - R4.GABLE_CUT) for sp in cal.specs for pl in R3.spec_planes(sp)]
        g = once(('gable', id(cal)), lambda: R4.gable3d(cal, style, None))
        put(g, R4.gable_own(i, own), (cx - u, cy + v), z + shift * RS.SL, planes)
    else:
        j = jobs(sheet)[i]
        _, cal, own, (cx, cy), shift, excl, src = j[:7]
        if src == 'rim':
            own = R4.gable_own(i, own)
        own = [round(o) if abs(o - round(o)) < .03 else o for o in own]  # (the old pieces overlap a little)
        if '_end' in i and i[:2] in ('rx', 'ry'):
            if i[1] == 'x':
                own[1] += .35
            else:
                own[2] -= .35
        for sp in cal.specs:
            for k, key, sg in ((0, 'x0', -1), (1, 'x1', 1), (2, 'y0', -1), (3, 'y1', 1)):
                if abs(j[2][k] - sp[key]) < 1e-3 and abs(own[k] - j[2][k]) < 1e-3:
                    own[k] += sg * .16
        dorm = len(j) > 7
        box = (own[0] - .5, own[1] + .5, own[2] - .5, own[3] + .5)
        tags = {k: 1 for k in range(len(j[7].specs), len(cal.specs))} if dorm else {}
        specs = list(cal.specs)
        if dorm:  # its roof runs on into the slope
            sp = specs[-1] = dict(specs[-1])
            if sp['ridge'] == 'y':
                sp['y1'] += .8
                own[3] += .8
            else:
                sp['x0'] -= .8
                own[0] -= .8
            box = (own[0] - .5, own[1] + .5, own[2] - .5, own[3] + .5)
        pr = once((sheet, i), lambda: R3.build(specs, box, COVER[style], seed=4, tone_seed=9 if i.endswith('_mid2') else 4, tags=tags))
        slope = R3.spec_planes(j[7].specs[0])[:1] if dorm else []
        if dorm:
            pr = [p for p in pr if p.tag == 1]
        rects = [tuple(own)]
        for e in excl:
            rects = R3.rects_sub(rects, e)
        if not dorm:
            here = lambda r, s=1: (r[0] + s * (u - cx), r[1] + s * (u - cx), r[2] - s * (cy + v), r[3] - s * (cy + v))
            if src == 'rim':
                for r in laid:
                    rects = R3.rects_sub(rects, here(r, -1))
            else:
                laid.extend(here(r) for r in rects)
        for r in rects:
            k = 0 if cal.specs[-1]['ridge'] == 'x' else 2
            plain = src != 'rim' and '_end' not in i and not dorm  # (nobody sees into the joints of slates)
            old.solids(pr, own=r, at=(cx - u, cy + v), up=z + shift * RS.SL, near=.03, above=[pl[:3] for pl in slope], seen=(lambda n: abs(n[k]) < .7) if plain else None)
            for pl in [] if dorm or src == 'rim' else R3.spec_planes(cal.specs[0]):  # a dark ground under the joints
                rc = cal.specs[0]['rc']
                x = i[1] == 'x'
                sp = cal.specs[0]
                r = [max(r[0] - .02, sp['x0'] + .04), min(r[1] + .02, sp['x1'] - .04), max(r[2] - .02, sp['y0'] + .04), min(r[3] + .02, sp['y1'] - .04)]
                lo, hi = (r[2], r[3]) if x else (r[0], r[1])
                near_ = (pl[1] if x else pl[0]) > 0
                lo, hi = (lo, min(hi, rc)) if near_ else (max(lo, rc), hi)
                if hi - lo > .01:
                    old.TONE[0] = .3
                    pts = [(r[0], lo), (r[1], lo), (r[1], hi), (r[0], hi)] if x else [(lo, r[2]), (hi, r[2]), (hi, r[3]), (lo, r[3])]
                    pts = [(px, py, pl[0] * px + pl[1] * py + pl[2] - .02) for px, py in pts]
                    old.add([(p[0] - cx + u, p[2] + z + shift * RS.SL, -(p[1] - cy - v)) for p in pts], [[0, 1, 2, 3]], [old._spot(p) for p in pts], old.surface((.03, .04, .07)), False)
                    old.TONE[0] = roof_tone
        if dorm:
            old.TONE[:] = (wall_tone, old.CALM)
            dormer(cal, j, cx - u, cy + v, z + shift * RS.SL, style)


def dormer(cal, j, ax, ay, up, style):
    """Its front with the window, and its cheeks."""
    W, p = old.wall3d, old.wall3d.Part()
    sp = cal.specs[-1]
    planes = [(pl[0], pl[1], pl[2] - .05) for pl in R3.spec_planes(sp)]
    f = cal.fills[0]
    cream = W.srgb_lin(W.STYLES[style].get('stucco', '#d6c29e'))
    for fx0, fx1, fy0, fy1, z0 in cal.fills:
        p.solids.append(old.kit4_solid.box(((fx0 + fx1) / 2, (fy0 + fy1) / 2, z0 + .7), (fx1 - fx0, fy1 - fy0, 1.4), cream, 3))
    face, plane, uc, wz0, wh, ww = cal.dorm
    A, U, N = ((0, plane, 0), (1, 0, 0), (0, -1, 0)) if face == '-y' else ((plane, 0, 0), (0, 1, 0), (1, 0, 0))
    wf = W.WF(A, U, N)
    dark, pane = W.srgb_lin('#3e2817'), W.srgb_lin('#3a4656')
    for a, b, c, d in ((uc - ww / 2 - .05, uc - ww / 2, wz0 - .05, wz0 + wh + .05), (uc + ww / 2, uc + ww / 2 + .05, wz0 - .05, wz0 + wh + .05), (uc - ww / 2, uc + ww / 2, wz0 - .05, wz0),
                       (uc - ww / 2, uc + ww / 2, wz0 + wh, wz0 + wh + .05), (uc - .012, uc + .012, wz0, wz0 + wh), (uc - ww / 2, uc + ww / 2, wz0 + wh / 2 - .012, wz0 + wh / 2 + .012)):
        p.solids.append(wf.blk(a, b, c, d, 0, .035, dark, 1))
    p.glow.append(wf.blk(uc - ww / 2, uc + ww / 2, wz0, wz0 + wh, 0, .012, pane, 5))
    put(p, None, (ax, ay), up, planes)


def KW_corner(style):
    p = old.wall3d.Part()
    if hasattr(addon3d, 'jetty_corner'):
        p = addon3d.jetty_corner(style)
    return p, None


def main():
    want = OPT['house']
    style, key = want.split('/')
    s = next(s for f in glob.glob(os.path.join(BUILD, 'kit', 'ids_*.json')) for s in json.load(open(f))['samples'] if s['style'] == style and '%d-%d' % (s['seed'], s['sid']) == key)
    r = s['rect']
    RECT[:] = r
    cu, cv = r[0] + r[2] / 2 - .5, r[1] + r[3] / 2 - .5
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    name = 'sample_%s_%s' % (style, key) + OPT.get('as', '')
    old.SCULPTED[0] = 'faces' in OPT
    with part('in_' + name):
        own = None
        full = s['views']['full']
        full = [q for k, q in enumerate(full) if not any(p['id'] == q['id'] and (p['u'], p['v']) == (q['u'], q['v']) and 0 <= q['z'] - p['z'] < 4 for p in full[:k])]  # (a ridge cap is there for each slope)
        for q in full:
            if 'post_outer' in q['id'] or q['id'] == 'plinth_corner':
                posts[(round(q['u'], 2), round(q['v'], 2), round(q['z']), q['id'].startswith('plinth'))] = 1
        0 and print('OLD posts', list(posts)[:3], [(q['id'], q['u'], q['v'], q['z']) for q in full if q['id'] in ('wall_plain_L', 'plinth_L', 'upper_plain_R')][:3])
        for q in sorted(full, key=lambda q: '_rim' in q['id']):
            roof = q['sheet'].split('/')[-1].startswith('roofs_') and '_gables_' not in q['sheet']
            old.TONE[:] = (roof_tone, old.MATTE) if roof else (wall_tone, old.CALM)
            own = PARTS['in_' + name]
            n = len(own.f)
            piece(q, cu, cv, style)
            count[q['sheet'].split('/')[-1] + ' ' + q['id']] += sum(len(f) - 2 for f in own.f[n:])
    print('OLD', name, sum(count.values()), 'triangles;', count.most_common(14))
    with part('in_' + name):  # its floor, under the door
        a, b = r[2] / 2 - .1, r[3] / 2 - .1
        old.TONE[0] = None
        old.add([(-a, .31, b), (a, .31, b), (a, .31, -b), (-a, .31, -b)], [[0, 1, 2, 3]], [old._spot((0, 0, 0))] * 4, old.surface((.03, .02, .012)), False)
    with open(os.path.join(BUILD, 'kit', name + '.json'), 'w') as f:
        json.dump([[n + ('_f' if old.SCULPTED[0] else ''), *q] for n, *q in spots], f)
    o = build(PARTS['in_' + name])
    o.users_collection[0].name = 'piece_' + name
    o.users_collection[0]['high'] = 1
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'kit', name + '.blend'), copy=True)


main()
