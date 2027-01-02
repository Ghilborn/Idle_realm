#!/usr/bin/env python3
"""The set gate: PASS or FAIL for a set, one line per rule of GUIDE.md 8.2, so nobody has to judge what a script can.

  python tools/world3d/check_set.py <id> [...] | --all [--json=<file>] [--no-critic] [--no-bake] [--quiet]

--json checks another json in place of the set's own (for the tests of this gate); --no-bake and --no-critic leave out what needs the
baked files and the open night picture (build_set.py <id> --quick makes it). Exit code 1 if a set fails.
"""
import json, math, os, re, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GODOT = os.environ.get('GODOT', 'A:/Tools/godot/godot.exe')
OPT = dict((a[2:].split('=', 1) + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
IDS = [a for a in sys.argv[1:] if not a.startswith('--')]
# by the size of the stored light (GUIDE.md 6.3): most triangles, most from outside, most parts from outside, fire lamps
BUDGET = {512: (14000, 6000, 4, (1, 3)), 768: (30000, 10000, 5, (3, 6)), 1536: (60000, 22000, 8, (8, 20)), 2048: (90000, 22000, 8, (8, 20))}
# a castle stands once in a city and fills the screen by itself: more stones outside and more rooms upstairs (which show without the ground floor)
CASTLE = {'out': 28000, 'parts': 10, 'up': 36000}
NAME = re.compile(r'^(base|stub|front|roof_\d|in_|up_front|up_base|up_in_|up[23]_(in_|front|base))[a-z0-9_]*$')  # GUIDE.md 3.5
OUTSIDE = re.compile(r'^(base|stub|front|roof_|up_front|up_base|up[23]_(front|base))')
WALK_OVER = ('carpet', 'banner', 'ring')
# what a finished castle holds: the three the owner approved on 2026-12-29 (building_types.json still describes the drawn castle of old towns, with a
# great hall, a storeroom and bunks). Every castle has the first rooms; the second ones are the owner's choice, but not empty where they are. Banners hang on walls: no cells.
CASTLE_ROOMS = {'throne_room': ('throne', 'carpet', 'column', 'brazier'), 'entrance': (), 'kitchen': ('cooking_pot', 'kitchen_table', 'shelf'), 'barracks_room': ('bed', 'round_table', 'stove'),
                'meeting_room': ('map_table', 'armchair'), 'library': ('bookshelf',), 'dining_room': ('table', 'chair', 'fireplace'), 'study': ('desk',), 'bedroom': ('bed', 'wardrobe'),
                'royal_chambers': ('bed', 'wardrobe', 'chest', 'fireplace')}
CASTLE_MORE = {'gatehouse': ('statue', 'bench'), 'armoury': ('weapon_rack', 'armour_stand'), 'treasury': ('strongbox', 'open_chest'), 'chapel': ('altar', 'bench')}
STATIONS = ('forge', 'anvil', 'smelter', 'oven', 'loom', 'spinning_wheel', 'cooking_pot', 'cauldron')


def glb(path):
    """name -> triangles, and what each mesh lacks."""
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    d = json.loads(b[20:20 + n])
    out, lack = {}, []
    for node in d.get('nodes', []):
        if 'mesh' not in node:
            continue
        t = 0
        for p in d['meshes'][node['mesh']]['primitives']:
            t += d['accessors'][p['indices']]['count'] // 3
            lack += ['%s has no %s' % (node['name'], a) for a in ('COLOR_0', 'TEXCOORD_0', 'TEXCOORD_1') if a not in p['attributes']]
        out[node['name']] = t
    return out, sorted(set(lack))


def png_size(path):
    return struct.unpack('>II', open(path, 'rb').read(24)[16:24])


def cells(e):
    return [(e['cell'][0] + i, e['cell'][1] + j) for i in range(e['size'][0]) for j in range(e['size'][1])]


def flood(d, plan, solid):
    """Every floor cell that can be walked to from the door."""
    open_ = {(x, z) for z, r in enumerate(solid) for x, c in enumerate(r) if c == '.'}
    ground = plan['floors'][0]
    for e in ground['furniture']:
        if e.get('role') != 'seat' and e['tag'] not in WALK_OVER:
            open_ -= set(cells(e))
    open_ -= {tuple(c) for c in ground.get('stairs', {}).get('cells', [])}
    seen, todo = set(), [tuple(plan['inside'])]
    while todo:
        c = todo.pop()
        if c in seen or c not in open_:
            continue
        seen.add(c)
        todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
    return seen


def needs(kind):
    """What data/settlement/building_types.json asks of a type, in its newest layout: rooms and furniture of each."""
    t = json.load(open(os.path.join(ROOT, 'data', 'settlement', 'building_types.json'), encoding='utf-8'))['types'].get(kind)
    if t is None:
        return None
    for v in sorted(t.get('from_version', {}), key=int):
        t = {**t, **t['from_version'][v]}
    return t


def check(sid):
    bad = []

    def rule(ok, name, text=''):
        if not ok:
            bad.append(name)
        if not ok or 'quiet' not in OPT:
            print('%s %s %s' % ('PASS' if ok else 'FAIL', name, text), flush=True)
        return ok

    path = OPT.get('json') or os.path.join(ROOT, 'data', 'world3d', 'sets', sid + '.json')
    if not rule(os.path.isfile(path), 'json', os.path.basename(path)):
        return bad
    d = json.load(open(path, encoding='utf-8'))
    w, h = d['size']
    res = d.get('res', 512)
    most, most_out, most_parts, lamps = BUDGET[res]
    most_up = most // 3
    if d['types'] == ['castle']:
        most_out, most_parts, most_up = CASTLE['out'], CASTLE['parts'], CASTLE['up']
    if d['types'] == ['toy']:  # the test room shows every kind of part
        most_parts = 8
    plans = [p for p in ('front', 'back') if p in d]
    rule('front' in plans, 'plans', ', '.join(plans))

    for p in plans:
        plan = d[p]
        at = p + ': '
        solid = plan.get('solid', d['solid'])
        ok = rule(len(solid) == h and all(len(r) == w for r in solid), at + 'solid', '%d rows of %s for %d x %d' % (len(solid), sorted({len(r) for r in solid}), w, h))
        if not ok:
            continue
        inside_box = lambda c: 0 <= c[0] < w and 0 <= c[1] < h
        rule(all(inside_box(plan[k]) and solid[plan[k][1]][plan[k][0]] == '.' for k in ('door', 'inside')), at + 'door', 'door %s, inside %s' % (plan['door'], plan['inside']))
        seen = flood(d, plan, solid)
        ground = plan['floors'][0]['furniture']
        lost = ['%s of %s at %s' % (k, e['tag'], e[k]) for e in ground for k in ('use', 'staff') if e.get(k) and tuple(e[k]) not in seen]
        lost += ['seat %s at %s' % (e['tag'], e['cell']) for e in ground if e.get('role') == 'seat' and not any(
            c in seen or any((c[0] + a, c[1] + b) in seen for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) for c in cells(e))]
        lost += ['room %s' % r['type'] for r in plan['floors'][0]['rooms'] if r['cells'] != 'auto' and not any(tuple(c) in seen for c in r['cells'])]
        stair = plan['floors'][0].get('stairs', {})
        foot = stair.get('foot_in', stair.get('foot'))  # (a stair flush on the wall stands in the wall's row: one steps on from the cell beside it)
        if foot and tuple(foot) not in seen:
            lost.append('foot of the stair at %s' % foot)
        rule(not lost, at + 'reach', 'every seat, use, staff cell, room and stair' if not lost else 'cannot be reached: ' + '; '.join(lost))
        out = ['%s at %s' % (e['tag'], e['cell']) for f in plan['floors'] for e in f['furniture'] if not all(inside_box(c) for c in cells(e))]
        taken, twice = {}, []
        for e in ground:
            if e['tag'] in WALK_OVER:
                continue
            for c in cells(e):
                if c in taken:
                    twice.append('%s and %s at %s' % (taken[c], e['tag'], list(c)))
                taken[c] = e['tag']
        rule(not out and not twice, at + 'furniture', '%d pieces, none outside, none in another' % len(ground) if not out and not twice else '; '.join(['outside: ' + o for o in out] + ['in each other: ' + t for t in twice]))
        # nothing in the front row, but for a bench tight in a front corner (the owner, 2026-12-24)
        front_ = [x for x, c in enumerate(solid[h - 1]) if c != ' '] or [0, w - 1]   # (a wing may stop short of the plan's corners)
        row = [e for e in ground if e['tag'] not in WALK_OVER and any(c[1] == h - 1 for c in cells(e))
               and not (e.get('role') == 'seat' and any(c[0] in (front_[0], front_[-1]) for c in cells(e)))]
        rule(not row, at + 'front row', 'free' if not row else ', '.join('%s at %s' % (e['tag'], e['cell']) for e in row))

        # what the type needs
        tags = {}
        for f in plan['floors']:
            for e in f['furniture']:
                tags[e['tag']] = tags.get(e['tag'], 0) + 1
        rooms = [r['type'] for f in plan['floors'] for r in f['rooms']]
        for kind in d['types']:
            t = needs(kind)
            if t is None:
                continue
            there = lambda r: not r.get('optional') and r.get('floor') != 'cellar' and not (r.get('floor') == 'upper' and len(plan['floors']) == 1)  # one storey: no guest rooms
            # (a tavern has one or two bedrooms, the owner 2026-12-29; the drawn houses of old towns still ask for three)
            gone = ['room ' + r['type'] for r in t['rooms'] if rooms.count(r['type']) < (1 if (kind, r['type']) == ('tavern', 'guest_room') else r.get('count', 1) if isinstance(r.get('count', 1), int) else r['count'][0]) and there(r)]
            gone += sorted({q for r in t['rooms'] if there(r) for q in t['furniture'].get(r['type'], []) if not tags.get(q)})
            if kind == 'castle':
                gone = ['room ' + r for r in CASTLE_ROOMS if r not in rooms]
                gone += sorted({q for r, of in {**CASTLE_ROOMS, **CASTLE_MORE}.items() if r in rooms for q in of if not tags.get(q)})
            if kind == 'tavern':  # the owner's rules, GUIDE.md 6.4
                gone += ['%d of %s' % (n, q) for q, n in (('booth', 3), ('round_table', 2), ('taproom_chair', 8), ('stool', 4)) if tags.get(q, 0) < n]
                gone += [] if 'storeroom' in rooms else ['room storeroom']
            rule(not gone, at + 'needs of a ' + kind, 'all there' if not gone else 'missing: ' + ', '.join(gone))
        more = ['%s x %d' % (q, tags[q]) for q in STATIONS if tags.get(q, 0) > 1]
        rule(not more, at + 'stations', 'one of each' if not more else ', '.join(more))

        if 'no-bake' in OPT:
            continue
        name = '%s_%s' % (sid, p)
        base = os.path.join(ROOT, 'assets', 'world3d', 'sets', sid, name)
        files = [base + e for e in ('.glb', '.json', '_a.png', '_b.png', '_m.png')]
        if not rule(all(os.path.isfile(f) for f in files), at + 'files', 'all five' if all(os.path.isfile(f) for f in files) else 'missing: ' + ', '.join(os.path.basename(f) for f in files if not os.path.isfile(f))):
            continue
        parts, lack = glb(files[0])
        info = json.load(open(files[1], encoding='utf-8'))
        rule(info['light_used'] > .35, at + 'bake', 'light map in use %d%%, more than 35 needed' % round(info['light_used'] * 100))
        sizes = {png_size(f) for f in files[2:]}
        rule(sizes in ({(res, res)}, {(min(res, 1024),) * 2}), at + 'light size', '%s for %d' % (sorted(sizes), res))
        wrong = [n for n in parts if not NAME.match(n)]
        rule(not wrong, at + 'part names', '%d parts' % len(parts) if not wrong else 'not in GUIDE.md 3.5: ' + ', '.join(wrong))
        rule(not lack, at + 'layers', 'every part has its layer, tint and both UV maps' if not lack else '; '.join(lack))
        tris, outer = sum(parts.values()), {n: t for n, t in parts.items() if OUTSIDE.match(n)}
        up = sum(t for n, t in parts.items() if re.match('up[23]?_in_', n))  # never drawn together with the ground floor
        rule(tris - up <= most, at + 'triangles', '%d of %d' % (tris - up, most))
        rule(up <= most_up, at + 'triangles upstairs', '%d of %d' % (up, most_up))  # (furnished rooms with full walls; the ground floor's are off while they show)
        rule(sum(outer.values()) <= most_out, at + 'triangles from outside', '%d of %d' % (sum(outer.values()), most_out))
        rule(len(outer) <= most_parts, at + 'parts from outside', '%d of %d' % (len(outer), most_parts))

    focal = d.get('focal')
    near = [l for l in d['lamps'] if l['group'] in 'AC' and focal and math.dist(l['at'], focal) < 2.0]
    rule(near, 'focal light', 'a lamp of group %s at the focal' % near[0]['group'] if near else 'no lamp of group A or C within 2 units of %s' % focal)
    rule(all(l['power'] <= max(q['power'] for q in near) for l in d['lamps'] if l['group'] == 'B') if near else False, 'one light wins', 'no lamp of group B is stronger than the focal')
    if d['types'] == ['toy']:
        print('---- critic is not asked of the test room: it stands alone in the dark')
    elif 'no-critic' not in OPT:
        pic = os.path.join(ROOT, 'build', 'world3d', sid, 'open_night.png')
        if rule(os.path.isfile(pic), 'night picture', os.path.relpath(pic, ROOT)):
            r = subprocess.run([GODOT, '--headless', '--path', ROOT, '--script', 'res://tools/world3d/critic.gd', '--', '--kind=night'] + (['--logs'] if d.get('logs') else []) + [pic], capture_output=True, text=True, encoding='utf-8', errors='replace')
            line = re.findall(r'^(?:PASS|FAIL) .*$', r.stdout, re.M)
            rule(bool(line) and line[-1].startswith('PASS'), 'critic', re.sub(r'\s+', ' ', line[-1][5:]) if line else 'no answer')
    return bad


def main():
    ids = IDS or ([f[:-5] for f in sorted(os.listdir(os.path.join(ROOT, 'data', 'world3d', 'sets'))) if f.endswith('.json') and os.path.isfile(os.path.join(ROOT, 'assets', 'world3d', 'sets', f[:-5], f[:-5] + '_front.glb'))] if 'all' in OPT else [])  # (the drawn plans of 30 December have no model)
    if not ids:
        sys.exit(__doc__)
    fails = 0
    for sid in ids:
        if len(ids) > 1:
            print('--', sid)
        bad = check(sid)
        fails += len(bad)
        print('GATE PASS' if not bad else 'GATE FAIL (%d)' % len(bad), sid, flush=True)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
