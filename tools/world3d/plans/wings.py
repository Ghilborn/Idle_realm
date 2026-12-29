"""Second shapes of the drawn buildings (the owner, 29 December: they vary in size and shape): a wing with a room of its own on one side makes an L, a T
or a cross of the rectangle. WINGS[type] = [(side, lo, hi, depth, [(room, its door, things) per storey]) ...] in the numbers of the drawing in book.py:
rows lo..hi for a wing to the east or west, columns lo..hi to the north. What stood against the wall that is now open goes. The things of a wing are in
its own numbers: 0 is its north (and west) wall, 1 the first floor cell."""
import copy

KITCHEN = 'stove 1 0, hutch 2 0, jar_shelf 3 0 1x1, kitchen_isle 2 3 S'
STORE = 'crate_stack 1 0, barrel_stack 2 0, shelf 3 0 1x1'
BED = 'bed 2 0 S, nightstand 3 0, wardrobe 1 0'
BUNKS = 'chest 1 0, row_bunk 2 0 S, nightstand 3 0, row_bunk 4 0 S'
BOOKS = 'bookshelf 1 0, desk 2 0, bookshelf 3 0'
SIT = 'sideboard 1 0 1x1, couch 2 0, bookshelf 3 0'
CHAPEL = 'stand_flag 1 0, altar 2 1 S, stand_flag 4 0'
WASH = 'washstand 1 0, folding_screen 2 0, tub 3 0'

WINGS = {
    'bowyer': [('E', 4, 7, 4, [('kitchen', 4, KITCHEN)])],
    'tailor': [('E', 3, 7, 4, [('kitchen', 3, KITCHEN + ', chest 4 5 W')])],
    'alchemist': [('E', 2, 5, 4, [('bedroom', 3, BED + ', chest 4 4 W')])],
    'carpenter': [('E', 3, 8, 4, [('storeroom', 4, STORE + ', timber_stack 2 6 S')])],
    'provisioner': [('E', 1, 4, 4, [('kitchen', 4, KITCHEN)])],
    'fishmonger': [('E', 3, 7, 3, [('storeroom', 3, STORE + ', grain_barrel 3 5')])],
    'shipwright': [('E', 4, 8, 4, [('storeroom', 6, STORE + ', rope_coil 4 5')])],
    'jeweler': [('E', 3, 7, 4, [('kitchen', 3, KITCHEN)])],
    'scribe': [('E', 1, 4, 4, [('library', 2, BOOKS + ', globe 4 0, reading_chair 4 3 W')])],
    'bank': [('E', 1, 4, 4, [('library', 4, BOOKS + ', reading_chair 4 3 W')])],
    'jail': [('N', 3, 6, 4, [('office', 5, 'bookshelf 1 0, desk 2 0, weapon_rack 3 0, chest 4 0'), ('bunk_room', 5, BUNKS)])],
    'barracks': [('W', 6, 9, 4, [('kitchen', 8, KITCHEN.replace('2 3 S', '1 3 S')), ('bunk_room', 8, 'chest 1 0, row_bunk 2 0 S, nightstand 3 0')])],
    'hospital': [('W', 5, 9, 4, [('kitchen', 8, KITCHEN), ('bedroom', 8, BED)])],
    'brothel': [('W', 1, 3, 4, [('kitchen', 3, 'stove 1 0, hutch 2 0, jar_shelf 3 0 1x1, cask_rack 4 0')])],
    'warehouse': [('E', 3, 6, 4, [('bedroom', 5, BED)])],
    'warriors_guild': [('W', 8, 11, 4, [('kitchen', 9, KITCHEN)])],
    'mages_guild': [('W', 8, 11, 4, [('lounge', 10, SIT), ('library', 10, BOOKS)])],
    'rangers_guild': [('W', 8, 11, 4, [('kitchen', 9, KITCHEN)])],
    'temple': [('E', 5, 8, 4, [('sacristy', 8, CHAPEL), ('bedroom', 8, WASH)]), ('W', 5, 8, 4, [('sacristy', 8, CHAPEL), ('library', 8, BOOKS)])],
    'stables': [('E', 5, 9, 4, [('storeroom', 5, 'hay_bales 1 0, sack_pile 3 0')])],
    'barn': [('E', 3, 8, 4, [('storeroom', 7, 'hay_bales 1 0, sack_pile 3 0, crate_stack 4 5 W')])],
    'farmhouse': [('W', 5, 7, 4, [('kitchen', 6, 'stove 1 0, hutch 2 0, jar_shelf 3 0 1x1'), ('bedroom', 6, BED)])],
    'villa': [('W', 7, 9, 4, [('library', 8, BOOKS), ('bedroom', 8, WASH)])],
    'manor': [('W', 8, 12, 5, [('lounge', 9, SIT + ', reading_chair 4 4 W'), ('bedroom', 9, BED + ', chest 4 0')])],
    'inn': [('W', 7, 10, 4, [('guest_room', 9, BED)])],
    'castle': [('E', 13, 18, 5, [('kitchen', 16, KITCHEN), ('bedroom', 16, BED + ', chest 4 0')]), ('W', 13, 18, 5, [('chapel', 16, CHAPEL), ('bedroom', 16, BED + ', chest 4 0')])],
    'shack': [('E', 3, 5, 3, [('storeroom', 3, 'crate_stack 1 0, sack_pile 2 0')])],
}
LETTERS = 'ABCDEFGH'


def shift(line, dx, dy):
    w = line.split()
    if w[1] == '0' and w[2] != '0' and not any(a in ('N', 'E', 'S', 'W') for a in w[3:]):
        w.insert(3, 'E')  # (against a west wall: draw.py reads that from the 0, which goes)
    return ' '.join([w[0], str(int(w[1]) + dx), str(int(w[2]) + dy)] + w[3:])


def add(plan, wing, n):
    side, lo, hi, deep, rooms = wing
    p = copy.deepcopy(plan)
    w, h = p['size']
    dx, dy = (deep if side == 'W' else 0), (deep if side == 'N' else 0)
    W, H = w + (deep if side in 'EW' else 0), h + dy
    p['size'] = (W, H)
    p['door'] += dx
    if side == 'N':
        p['back'] = None  # (its north end is the wing's: no street door there)
    else:
        p['back'] += dx
    p['move'] = (p.get('move', (0, 0))[0] + dx, p.get('move', (0, 0))[1] + dy)
    out = {(x + dx, y + dy) for x, y in p.get('out', set())}
    for y in range(H):
        for x in range(W):
            if side == 'E' and x >= w and not lo - 1 <= y <= hi + 1 or side == 'W' and x < deep and not lo - 1 <= y <= hi + 1 or side == 'N' and y < deep and not lo - 1 <= x <= hi + 1:
                out.add((x, y))
    p['out'] = out
    if min(w, h) > 12:
        p['style'] = 'castlestone'  # (too deep for a pitched roof; the castle's flat one has pieces for inner corners)
    for f, (room, d, things) in zip(p['floors'], rooms):
        rows = [[' '] * (W - 2) for _ in range(H - 2)]
        for y, r in enumerate(f['rooms']):
            for x, c in enumerate(r):
                rows[y + dy][x + dx] = c
        k = LETTERS[n]
        f['names'][k] = room
        kept = []
        for t in f['things']:
            a = t.split()
            x, y = int(a[1]), int(a[2])
            if side == 'W' and x == 0 and lo - 1 < y <= hi or side == 'N' and y == 0 and lo <= x <= hi:
                continue
            kept.append(shift(t, dx, dy))
        ways = []
        for q in f['doors']:
            x, y, way = q.split()
            ways.append('%d %d %s' % (int(x) + dx, int(y) + dy, way))
        if side == 'E':
            at = (w - 2, lo - 1)
            ways.append('%d %d E' % (w - 2, d))
        elif side == 'W':
            at = (0, lo - 1)
            ways.append('%d %d W' % (deep + 1, d))
        else:
            at = (lo - 1, 0)
            ways.append('%d %d N' % (d, deep + 1))
        for i in range(deep):
            for j in range(lo, hi + 1):
                x, y = {'E': (w - 1 + i, j), 'W': (1 + i, j), 'N': (j, 1 + i)}[side]
                rows[y - 1][x - 1] = k
        f['rooms'] = [''.join(r) for r in rows]
        f['doors'] = ways
        f['things'] = kept + [shift(t.strip(), *at) for t in things.split(',')]
    return p


def winged(book):
    out = {}
    for t, all_ in WINGS.items():
        p = book[t + '_drawn']
        for n, one in enumerate(all_):
            p = add(p, one, n)
        out[t + '_wing_drawn'] = p
    return out
