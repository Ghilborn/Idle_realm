#!/usr/bin/env python3
"""Do the drawn things fit? set_reach.py reads the plan; this reads the shapes that build_set.py --data wrote to build/world3d/<id>/fit_<plan>.json.

  python tools/world3d/build_set.py <id> --data --plan=front;  python tools/world3d/set_fit.py <id> [front|back]

OPEN: two rooms that the plan keeps apart run into each other between the drawn walls. DOOR: something stands in a doorway or right before it.
STAIR: something stands on the stair or where one steps on or off. WALL: something sticks in a wall. CLASH: two things on the floor stand in each other.
ROOF: a wall or a thing upstairs reaches through the roof. AIR: a broom, a ladder, a tool that leans, and no wall there. HANG: something high up with no wall behind it and nothing under it, or above the walls' top. PET: cats and dogs are not wanted (the owner, 30 December). Exit code 1 for any of them."""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FLAT = ('rug', 'picture', 'wall_lamp', 'lantern', 'lamp', 'candle', 'painted_smoke', 'painted_fire', 'hearth_fire')
RAW = ('beam', 'box', 'obox', 'flat', 'lathe', 'tube', 'stones', 'stone_block', 'planks', 'flags', 'rock', 'face', 'wall', 'doorway', 'ridge', 'slope', 'foliage', 'ring', 'floor', 'inside', 'attic', 'front', 'end', 'stair', 'slab')
LEANS = ('broom', 'ladder', 'hay_fork', 'scythe', 'spade', 'rake', 'shovel', 'oar', 'staff', 'pitchfork')
SEATS = ('stool', 'chair', 'bench', 'armchair')


def main():
    sid, plan = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'front'
    d = json.load(open(os.path.join(ROOT, 'data', 'world3d', 'sets', sid + '.json'), encoding='utf-8'))
    p, fit = d[plan], json.load(open(os.path.join(ROOT, 'build', 'world3d', sid, 'fit_%s.json' % plan)))
    up, bad = d.get('storey', 2.6), []
    between = lambda r, i: r[int(max(0, min(len(r) - 1, i)))] * (1 - max(0, min(len(r) - 1, i)) % 1) + r[min(len(r) - 1, int(max(0, i)) + 1)] * (max(0, min(len(r) - 1, i)) % 1)
    tops = lambda s, u: s[6] if len(s) < 9 else between(s[8], (u - s[3]) / (s[4] - s[3]) * (len(s[8]) - 1))      # a wall that slopes with the roof
    stair = p['floors'][0].get('stairs')
    for n, fl in enumerate(p['floors']):
        rows = fl.get('solid') or p.get('solid', d.get('solid'))
        W, D, h0 = len(rows[0]), len(rows), n * up
        slabs = [s for s in fit['slabs'] if s[0] == n and s[6] > .9]
        rect = [((a, at - t, b, at) if ax == 'z' else (at - t, a, at, b)) for _, ax, at, a, b, t, *_ in slabs]
        doors = [tuple(q['cell']) for q in fl['doors']]
        # OPEN: a flood on a grid of tenths; doorways count as shut
        S = 10
        there = lambda x, z: 0 <= z < D and 0 <= x < W and rows[z][x] != ' '
        inner = lambda x, z: all(there((x + i) // S, (z + j) // S) for i in (-3, 0, 3) for j in (-3, 0, 3))      # the outermost three tenths are the outer wall
        shut = [[not inner(x, z) for x in range(W * S)] for z in range(D * S)]
        for x0, z0, x1, z1 in rect:
            for z in range(max(0, int(z0 * S)), min(D * S, max(int(z0 * S) + 1, math.ceil(z1 * S)))):
                for x in range(max(0, int(x0 * S)), min(W * S, max(int(x0 * S) + 1, math.ceil(x1 * S)))):
                    shut[z][x] = True
        free = {(x, z) for z, r in enumerate(rows) for x, c in enumerate(r) if c == '.'} - set(doors)
        rooms, k = {}, 0
        for c in sorted(free):
            if c not in rooms:
                k += 1
                todo = [c]
                while todo:
                    q = todo.pop()
                    if q in free and q not in rooms:
                        rooms[q] = k
                        todo += [(q[0] + a, q[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        seen, hits = {}, set()
        for c, r in rooms.items():
            s = (c[0] * S + 5, c[1] * S + 5)
            if s in seen or shut[s[1]][s[0]]:
                if s in seen and seen[s] != r:
                    hits.add(tuple(sorted((r, seen[s]))))
                continue
            todo = [s]
            while todo:
                q = todo.pop()
                if q in seen or not (0 <= q[0] < W * S and 0 <= q[1] < D * S) or shut[q[1]][q[0]]:
                    continue
                seen[q] = r
                todo += [(q[0] + a, q[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        name = lambda r: next((q['type'] for q in fl['rooms'] if q['cells'] != 'auto' and any(rooms.get(tuple(c)) == r for c in q['cells'])), 'room %d' % r)
        if slabs:
            same = lambda a, b: any(len({a, b} & {rooms.get(tuple(c)) for c in q['cells']}) == 2 for q in fl['rooms'] if q['cells'] != 'auto')     # one named room with a fenced ring in it
            bad += ['OPEN floor %d: %s and %s' % (n, name(a), name(b)) for a, b in hits if not same(a, b)]
        # ROOF: every quarter of a unit the underside of the roof, against the tops of the walls upstairs
        roof, worst = fit.get('roof') if n else None, (0, '')
        if roof:
            under = lambda x, z: between([between(r, x * 4) for r in roof[max(0, int(z * 4)):][:2]], max(0, z * 4) % 1)
            for q in slabs:
                ax, at, a, b, t = q[1:6]
                for g in q[7]:
                    if min(tops(q, u) for u in g[:2]) < 1.93:
                        bad.append('ROOF: the door upstairs at %s %.1f, %.1f is only %.2f high under the slope' % (ax, at, g[0], min(tops(q, u) for u in g[:2])))
                for i in range(int((b - a) * 4) + 1):
                    u, top = a + i / 4, tops(q, a + i / 4)
                    x, z = (u, at - t / 2) if ax == 'z' else (at - t / 2, u)
                    worst = max(worst, (h0 + top + .12 - under(x, z), '%s wall at %.1f, %.1f' % (ax, x, z)))
            if worst[0] > .03:
                bad.append('ROOF: the walls upstairs stand up to %.2f through the roof (%s)' % worst)
        # the things of this floor
        T = []
        for part, fn, what, src, line, lo, hi, through in fit['things']:
            if not part.startswith(('up_in_f', 'up_in_p') if n else ('in_f', 'in_p')) or part in ('in_floor', 'in_preview') or fn in FLAT or 'rug' in what or 'mat' == what[-3:]:
                continue
            if hi[1] < h0 + .10 or lo[1] > h0 + 1.9:
                continue
            if n and fit.get('roof') and through > .06 and part.startswith('up_in'):
                bad.append('ROOF: %s (%s:%d) stands through the roof' % (what or fn, src, line))
            T.append(((what or fn), src + ':%d' % line, lo, hi, fn in RAW and not what))
        over = lambda lo, hi, b: min(min(hi[0], b[2]) - max(lo[0], b[0]), min(hi[2], b[3]) - max(lo[2], b[1]))
        # DOOR
        spots = []
        for x, z in doors:
            s = next((s for s in slabs for g in s[7] if g[2] > 1.5 and (s[1] == 'z' and int(s[2] - .1) == z and int((g[0] + g[1]) / 2) == x or s[1] == 'x' and int(s[2] - .1) == x and int((g[0] + g[1]) / 2) == z)), None)
            if s:
                spots.append(('DOOR', (x, z), (x + .14, s[2] - s[5] - .75, x + .86, s[2] + .75) if s[1] == 'z' else (s[2] - s[5] - .75, z + .14, s[2] + .75, z + .86)))
        if n == 0:
            q = p.get('door') or d.get('door')
            x, z = p['inside']
            spots.append(('DOOR', 'street', (x + .1, z, x + .9, z + 1.6) if plan == 'front' else (x + .1, z - .6, x + .9, z + 1)))
        if stair:
            cs = [stair['foot_in'], stair['foot']] if n == 0 else [stair.get('landing_in', stair['landing']), stair['landing']]
            spots += [('STAIR', tuple(c), (c[0] + .1, c[1] + .1, c[0] + .9, c[1] + .9)) for c in cs]
            if n == 0:
                spots += [('STAIR', tuple(c), (c[0] + .3, c[1] + .3, c[0] + .8, c[1] + .8)) for c in stair['cells']]
        if n == 0 and d.get('head', 9) < 1.85:             # (House.stair() measures it; a hero is 1.75 high)
            bad.append('HEAD: only %.2f between the stair and the roof' % d['head'])
        for kind, c, b in spots:
            for what, at, lo, hi, _ in T:
                if over(lo, hi, b) > .05 and not (what == 'home_cell_gate' and kind == 'DOOR'):
                    bad.append('%s floor %d %s: %s (%s)' % (kind, n, c, what, at))
        # WALL
        for what, at, lo, hi, raw in T:
            if raw:
                continue
            for x0, z0, x1, z1 in rect:
                m = over(lo, hi, (x0, z0, x1, z1))
                if m > .12 and not (what == 'home_cell_gate' and m < .2):
                    bad.append('WALL floor %d: %s (%s) %.2f deep' % (n, what, at, m))
                    break
            else:
                if what in ('stall_side', 'hay_rack'):                 # swung round after they were made
                    continue
                cs = [(lo[0] + .12, lo[2] + .12), (hi[0] - .12, lo[2] + .12), (lo[0] + .12, hi[2] - .12), (hi[0] - .12, hi[2] - .12)]
                if any(not there(int(x // 1), int(z // 1)) for x, z in cs):
                    bad.append('WALL floor %d: %s (%s) stands out of the house' % (n, what, at))
        # CLASH
        G = [t for t in T if not t[4] and t[0] != 'stall_side' and t[2][1] < h0 + .12]
        for i, (a, at, lo, hi, _) in enumerate(G):
            for b, bt, l2, h2, _ in G[i + 1:]:
                if any(s in a for s in SEATS) != any(s in b for s in SEATS) or min(hi[1], h2[1]) - max(lo[1], l2[1]) < .1:
                    continue
                if {a, b} in ({'home_four_poster', 'bed'}, {'home_ring_rail', 'home_ring_gate'}):
                    continue
                m = over(lo, hi, (l2[0], l2[2], h2[0], h2[2]))
                small = min(hi[0] - lo[0], hi[2] - lo[2], h2[0] - l2[0], h2[2] - l2[2])
                if m > max(.10, .22 * small):
                    bad.append('CLASH floor %d: %s (%s) and %s (%s) %.2f' % (n, a, at, b, bt, m))
        # AIR, PET
        for what, at, lo, hi, _ in T:
            if any(w in what for w in LEANS) and 'board' not in what and hi[1] - lo[1] > .8 and lo[1] < h0 + .3:
                m = min((max(lo[0] - x1, x0 - hi[0], 0) + max(lo[2] - z1, z0 - hi[2], 0) for x0, z0, x1, z1 in rect), default=9)
                if rect and m > .12 and all(there(int((x + 9) // 1) - 9, int((z + 9) // 1) - 9) for x, z in ((lo[0] - .45, lo[2]), (lo[0] - .45, hi[2]), (lo[0], lo[2] - .45), (hi[0], lo[2] - .45))):      # (the outer walls south and east are cut away: nothing leans there)
                    bad.append('AIR floor %d: %s (%s) %.2f from a wall' % (n, what, at, m))
            if what in ('cat', 'dog') or what.startswith(('cat_', 'dog_')):
                bad.append('PET floor %d: %s (%s)' % (n, what, at))
        # HANG
        A = [(what or fn, src + ':%d' % line, lo, hi, fn) for part, fn, what, src, line, lo, hi, _ in fit['things'] if part.startswith(('up_in_f', 'up_in_p') if n else ('in_f', 'in_p')) and part not in ('in_floor', 'in_preview')]
        top = max([s[6] for s in slabs], default=2.4)
        edge = lambda x, z: not there(math.floor(x), math.floor(z)) or not all(there(math.floor(x + i), math.floor(z + j)) for i, j in ((-.62, 0), (0, -.62)))
        for what, at, lo, hi, fn in A:
            if fn in FLAT or what in ('chandelier', 'herbs', 'floor_light') or (fn in RAW and what == fn) or hi[1] < h0 + .1 or lo[1] > h0 + up + 1.5:
                continue
            if hi[1] > h0 + max(top, 2.3) + .12 and lo[1] > h0 + 1.2:
                bad.append('HANG floor %d: %s (%s) above the walls, %.2f' % (n, what, at, hi[1] - h0))
            elif lo[1] > h0 + .25:
                near = min((max(lo[0] - x1, x0 - hi[0], 0) + max(lo[2] - z1, z0 - hi[2], 0) for x0, z0, x1, z1 in rect), default=9) < .15 or any(edge(x, z) for x in (lo[0], hi[0]) for z in (lo[2], hi[2]))
                on = any(l is not lo and l[1] < lo[1] - .005 and h[1] > lo[1] - .14 and over(lo, hi, (l[0], l[2], h[0], h[2])) > -.04 for _, _, l, h, _ in A)
                if not near and not on:
                    bad.append('HANG floor %d: %s (%s) %.2f up in the air' % (n, what, at, lo[1] - h0))
    print('\n'.join(sorted(set(bad))))
    print('FIT', 'FAIL %s: %d' % (sid, len(set(bad))) if bad else 'PASS ' + sid)
    sys.exit(bool(bad))


main()
