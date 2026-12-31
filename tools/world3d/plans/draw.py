"""Hand-drawn ground plans (the owner, 29 December: real rooms, a clear way through, few things twice). plans/book.py holds the drawings; this turns
them into data/world3d/sets/<id>.json with "kit": true, which SetCatalogue reads like a finished building and KitHouse builds from the kit.

    python tools/world3d/plans/draw.py [id ...]        writes them and says what is wrong with them

A drawing: the outer wall is the ring of cells x = 0, y = 0, x = w - 1, y = h - 1. North (y = 0) and west (x = 0) are the tall walls in the picture, so a
thing against them stands IN that ring; rows of letters are the rooms inside it. The first room is the one open to the street. Between two rooms there is a
wall; before a side room at the back it is an open timber frame, before one at the front a full wall (KitHouse._put_walls)."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..')
DATA = os.path.join(ROOT, 'data', 'world3d')
D = {'N': (0, -1), 'E': (1, 0), 'S': (0, 1), 'W': (-1, 0)}
NEW = {'counter_turn': {'sizes': [[1, 1]]}, 'counter_gate': {'sizes': [[1, 1]], 'blocks': False}, 'bar_gate': {'sizes': [[1, 1]], 'blocks': False}, 'booth': {'sizes': [[3, 2]], 'role': 'seat'}}


# The owner has approved the finished building for these (30 December: "take out old and build 2 variations with different shapes. Do this for each building file once approved"):
# no town takes the drawn plan any more. Add the type here, run draw.py for its two ids.
RETIRED = ('stables', 'farmhouse', 'barn', 'fighting_pit', 'provisioner', 'shack', 'tailor', 'temple', 'warehouse', 'alchemist', 'brothel', 'fishmonger', 'hospital', 'scribe', 'bank', 'barracks', 'bowyer', 'carpenter', 'jail', 'mages_guild', 'manor', 'rangers_guild', 'shipwright', 'villa', 'warriors_guild')


def rules():
    out = {}
    for f in sorted(glob.glob(os.path.join(DATA, 'furnish', '*.json'))):
        for t, v in json.load(open(f, encoding='utf8')).get('pieces', {}).items():
            out.setdefault(t, v)
    for t, v in json.load(open(os.path.join(ROOT, 'data', 'settlement', 'furniture.json'), encoding='utf8'))['pieces'].items():
        out[t] = {**v, **out.get(t, {})}
    return {**out, **NEW, **json.load(open(os.path.join(HERE, 'pieces.json'), encoding='utf8'))}


def cells(p):
    (x, y), (w, h) = p['cell'], p['size']
    return [(x + i, y + k) for k in range(h) for i in range(w)]


def piece(line, R, bad):
    """'tag x y [facing] [LxD] [key=value]': L along its wall, D away from it. North wall: facing S, west wall: facing E, unless said."""
    w = line.split()
    tag, x, y = w[0], int(w[1]), int(w[2])
    rule = R.get(tag)
    if rule is None:
        bad.append('no piece ' + tag)
        rule = {}
    way = 'S' if y == 0 else 'E' if x == 0 else 'S'
    size = (rule.get('sizes') or [[1, 1]])[0]
    p = {'tag': tag, 'cell': [x, y]}
    for a in w[3:]:
        if a in D:
            way = a
        elif 'x' in a and a.replace('x', '').isdigit():
            size = [int(v) for v in a.split('x')]
        elif '=' in a:
            k, v = a.split('=')
            p[k] = json.loads(v)
    p.update(size=list(size) if way in 'NS' else [size[1], size[0]], facing=way)
    if rule.get('role'):
        p['role'] = rule['role']
    if not rule.get('blocks', True):
        p['blocks'] = False
    return p


def ground(plan, rows):
    """'.' floor, '#' building but no floor, ' ' outside (beside a wing)."""
    w, h = plan['size']
    out = plan.get('out', set())
    return [''.join(' ' if (x, y) in out else '.' if 0 < x < w - 1 and 0 < y < h - 1 and rows[y - 1][x - 1] != ' ' else '#' for x in range(w)) for y in range(h)]


def moved(stairs, plan):
    dx, dy = plan.get('move', (0, 0))
    return {k: [[a + dx, b + dy] for a, b in v] if k == 'cells' else [v[0] + dx, v[1] + dy] if isinstance(v, list) else v for k, v in stairs.items()}


def storey(plan, f, R, bad, front, level):
    w, h = plan['size']
    rows = f['rooms']
    if len(rows) != h - 2 or any(len(r) != w - 2 for r in rows):
        bad.append('storey %d: %d rows of %s, wanted %d of %d' % (level, len(rows), [len(r) for r in rows], h - 2, w - 2))
        return None
    at = {(x + 1, y + 1): c for y, r in enumerate(rows) for x, c in enumerate(r) if c != ' '}
    holes = {tuple(c) for c in (f.get('stairs') or {}).get('cells', []) + (f.get('below') or {}).get('cells', [])}
    rooms = [{'type': t, 'cells': [list(c) for c, l in at.items() if l == k and c not in holes], **({'public': True} if i == 0 and level == 0 else {})} for i, (k, t) in enumerate(f['names'].items())]
    doors = []
    for d in f.get('doors', []):
        x, y, way = d.split()
        a = (int(x), int(y))
        b = (a[0] + D[way][0], a[1] + D[way][1])
        if at.get(a) is None or at.get(b) is None or at[a] == at[b]:
            bad.append('door %s is not between two rooms' % d)
        doors.append({'cell': list(a), 'to': list(b)})
    keep = set()
    if level == 0:
        d = plan['door'] if front else plan['back']
        keep = {(d, h - 1), (d, h - 2)} if front else {(d, 0), (d, 1)}
    clear = keep | {tuple(d[k]) for d in doors for k in ('cell', 'to')} | {tuple(s[k]) for s in (f.get('stairs'), f.get('below')) if s for k in ('foot_in', 'landing_in', 'foot', 'landing') if k in s}
    full, put = {}, []
    for line in f['things']:
        p = piece(line, R, bad)
        c = cells(p)
        if any(q in keep for q in c) and p.get('blocks', True):
            if front:
                bad.append(line + ': in the way of the door')
            continue
        for q in c:
            if q not in at and (q in plan.get('out', set()) or not ((q[0] + 1, q[1]) in at or (q[0], q[1] + 1) in at or q[0] == 0 and 0 <= q[1] < h - 1 or q[1] == 0 and 0 <= q[0] < w - 1)):
                bad.append('%s: %s is no floor' % (line, q))
            if p.get('blocks', True):
                if q in full:
                    bad.append('%s stands in %s' % (line, full[q]))
                if q in clear or q in holes:
                    bad.append('%s: %s has to stay clear' % (line, q))
                full[q] = line
        if len({at[q] for q in c if q in at}) > 1:
            bad.append(line + ': goes through a wall')
        put.append(p)
    # everybody gets to every room, every seat and every bench
    gates = {(tuple(d['cell']), tuple(d['to'])) for d in doors}
    gates |= {(b, a) for a, b in gates}
    d = plan['door'] if front else plan['back']
    start = (d, h - 2 if front else 1) if level == 0 else tuple(f['below'].get('landing_in', f['below']['landing']))
    seen, todo = {start}, [start]
    while todo:
        a = todo.pop()
        for s in D.values():
            b = (a[0] + s[0], a[1] + s[1])
            if b in at and b not in seen and b not in full and b not in holes and (at[a] == at[b] or (a, b) in gates):
                seen.add(b)
                todo.append(b)
    for r in rooms:
        free = [tuple(c) for c in r['cells'] if tuple(c) not in full]
        if not any(c in seen for c in free):
            bad.append('nobody gets into the ' + r['type'])
    for p in put:
        if p.get('role') in ('seat', 'bed', 'workstation', 'counter'):
            if not any((q[0] + s[0], q[1] + s[1]) in seen for q in cells(p) for s in D.values()):
                bad.append('nobody gets to %s %s' % (p['tag'], p['cell']))
    out = {'rooms': rooms, 'doors': doors, 'furniture': put}
    if f.get('stairs'):
        out['stairs'] = f['stairs']
    if level > 0:
        out['solid'] = ground(plan, rows)
    return out


# the kit's turning flight in the back corner: up along the west wall, round the corner, off onto the north wall (words of InteriorLayout._pick_stairs_turn)
CORNER = {'cells': [[0, 1], [0, 0], [1, 0]], 'foot': [0, 2], 'foot_in': [1, 2], 'landing': [2, 0], 'landing_in': [2, 1], 'dir': 'N', 'turn': 'E'}


def write(id_, plan, R):
    bad = []
    w, h = plan['size']
    if len(plan['floors']) > 1:
        plan['floors'][0]['stairs'], plan['floors'][1]['below'] = moved(CORNER, plan), moved(CORNER, plan)
    out = {'types': plan.get('types', [id_]), 'kit': True, 'size': [w, h], 'stories': len(plan['floors']), 'since': 9, 'skins': {}, 'dress': ['common'],
           'solid': ground(plan, plan['floors'][0]['rooms'])}
    for k in ('style', 'biomes', 'waits', 'barn_door', 'floor', 'open_air'):
        if k in plan:
            out[k] = plan[k]
    out.setdefault('floor', 'planks')
    for name, front in (('front', True), ('back', False)):
        if not front and plan['back'] is None:
            continue
        b = []
        d = plan['door'] if front else plan['back']
        solid = [list(r) for r in out['solid']]
        solid[h - 1 if front else 0][d] = '.'
        out[name] = {'door': [d, h - 1 if front else 0], 'inside': [d, h - 2 if front else 1], 'solid': [''.join(r) for r in solid],
                     'floors': [storey(plan, f, R, b, front, i) for i, f in enumerate(plan['floors'])]}
        bad += [name + ': ' + x for x in b]
    json.dump(out, open(os.path.join(DATA, 'sets', id_ + '.json'), 'w', encoding='utf8', newline='\n'), separators=(',', ':'))
    print('PLAN', id_, 'OK' if not bad else 'BAD')
    for x in bad:
        print('   ', x)
    return not bad


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    from book import BOOK
    from wings import winged
    BOOK.update(winged(BOOK))
    for t in RETIRED:
        for i in (q for q in (t + '_drawn', t + '_wing_drawn') if q in BOOK):
            BOOK[i] = dict(BOOK[i], waits=True)
    R = rules()
    want = sys.argv[1:] or list(BOOK)
    sys.exit(0 if all([write(i, BOOK[i], R) for i in want]) else 1)
