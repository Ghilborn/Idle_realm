#!/usr/bin/env python3
"""Can one walk to everything? Both floors of a set's plan (check_set.py looks at the ground floor only).

  python tools/world3d/build_set.py <id> --data --plan=front;  python tools/world3d/set_reach.py <id> [front|back]

LOST: seats, beds and the like nobody can get to, and rooms nobody can enter: must be empty. `unreached`: free cells behind furniture; one or two are fine.
Exit code 1 when something is lost."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


def main():
    path = os.path.join(ROOT, 'data', 'world3d', 'sets', sys.argv[1] + '.json')
    d = json.load(open(path, encoding='utf-8'))
    p = d[sys.argv[2] if len(sys.argv) > 2 else 'front']
    stair, bad = p['floors'][0].get('stairs', {'cells': []}), False
    for n, f in enumerate(p['floors']):
        rows = f.get('solid') or p.get('solid', d.get('solid'))
        free = {(x, z) for z, r in enumerate(rows) for x, c in enumerate(r) if c == '.'}
        cells = lambda e: {(e['cell'][0] + i, e['cell'][1] + j) for i in range(e['size'][0]) for j in range(e['size'][1])}
        whole, used = len(free), set()
        for e in f['furniture']:
            if e['tag'] != 'carpet':
                used |= cells(e)
                if e.get('role') != 'seat':
                    free -= cells(e)
        free -= {tuple(c) for c in stair['cells']}
        if n:
            free |= {tuple(q['cell']) for q in f['doors']}
        seen, todo = set(), [tuple(p['inside']) if n == 0 else tuple(stair.get('landing_in', stair.get('landing')))]
        while todo:
            c = todo.pop()
            if c in seen or c not in free:
                continue
            seen.add(c)
            todo += [(c[0] + a, c[1] + b) for a, b in SIDES]
        near = lambda cs: any(q in seen or any((q[0] + a, q[1] + b) in seen for a, b in SIDES) for q in cs)
        lost = [(e['tag'], e['cell']) for e in f['furniture'] if (e.get('role') in ('seat', 'bed') or e['tag'] in ('tub', 'wardrobe', 'washstand', 'chest')) and not near(cells(e))]
        rooms = [r['type'] for r in f['rooms'] if r['cells'] != 'auto' and not any(tuple(c) in seen for c in r['cells'])]
        count = lambda key, what: sum(e.get(key) == what for e in f['furniture'])
        print('floor %d: %d cells, %d pieces, %d seats, %d beds, %d%% filled, LOST %s, rooms %s, unreached %s' % (
            n, whole, sum(e['tag'] != 'carpet' for e in f['furniture']), count('role', 'seat'), count('tag', 'bed'), 100 * len(used & {(x, z) for z, r in enumerate(rows) for x, c in enumerate(r) if c == '.'}) / whole, lost, rooms, sorted(free - seen)))
        bad = bad or bool(lost or rooms)
    print('REACH', 'FAIL' if bad else 'PASS')
    sys.exit(bad)


main()
