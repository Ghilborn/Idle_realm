"""Everything upstairs fits under the slope of the roof, as in the approved taverns (the owner, 30 December: "I liked the tavern style where the walls were sloped on the 2nd floor to accomodate the roof").
House.attic() lets the walls come down with the roof; tuck() does the rest when a set is finished: a wardrobe too close to the eaves steps into the room (what stands on it comes along) or gets a little lower,
boards between beds are cut along the slope, a lamp or picture comes down the wall, and goes where there is no wall left for it."""
import bpy
import numpy as np

from . import core

RAW = ('beam', 'box', 'obox', 'flat', 'lathe', 'tube', 'stones', 'stone_block', 'planks', 'face')
FREE = .03                                                     # so much may a corner be over the line


def tuck(S):
    at, U = getattr(S, 'roof_at', None), S.info['storey']
    if not at or len(S.floors) < 2 or getattr(S, 'tucked', False):
        return
    S.tucked = True
    T, W, fl = core.THINGS, core.WHERE, U + .02
    grid = np.array([[at(x / 8, z / 8) for x in range(-8, S.w * 8 + 9)] for z in range(-8, S.d * 8 + 9)])
    roof = lambda x, z: grid[np.clip(np.rint(z * 8).astype(int) + 8, 0, grid.shape[0] - 1), np.clip(np.rint(x * 8).astype(int) + 8, 0, grid.shape[1] - 1)] - .05
    get = lambda i: np.concatenate([core.PARTS[n].v[j] for n, j in W[i]])
    ups = [i for i, t in enumerate(T) if t[0].startswith(('up_in_f', 'up_in_p')) and t[6][1] > fl + .12]
    P = {i: get(i) for i in ups}
    lights = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'POINT' and o.location.z > fl]
    stand = [i for i in ups if T[i][5][1] < fl + .2 and T[i][6][1] > fl + .25 and T[i][1] not in RAW]
    box = lambda i: (P[i][:, 0].min(), P[i][:, 2].min(), P[i][:, 0].max(), P[i][:, 2].max())
    common = lambda a, b: min(min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]))
    B = {i: box(i) for i in ups}
    group, taken = {}, set()
    for i in sorted(stand, key=lambda i: -(B[i][2] - B[i][0]) * (B[i][3] - B[i][1])):       # a four-poster and its bedding go together
        if i not in taken:
            mates = [j for j in stand if j != i and j not in taken and common(B[i], B[j]) > .6 * min(B[j][2] - B[j][0], B[j][3] - B[j][1])]
            group[i] = mates
            taken |= {i, *mates}
    for i in ups:                                              # what stands on something
        if i not in stand and T[i][5][1] > fl + .2:
            x, z = (B[i][0] + B[i][2]) / 2, (B[i][1] + B[i][3]) / 2
            on = [g for g in group if B[g][0] - .05 < x < B[g][2] + .05 and B[g][1] - .05 < z < B[g][3] + .05 and T[i][5][1] < T[g][6][1] + .12]
            if on:
                group[min(on, key=lambda g: abs(T[g][6][1] - T[i][5][1]))].append(i)
                taken.add(i)
    walls = []
    for s in core.SLABS:
        if s[0] == 1:
            _, ax, a, u, v, t = s[:6]
            for p, q in zip([u] + [g[1] for g in s[7]], [g[0] for g in s[7]] + [v]):
                walls.append((p, a - t, q, a) if ax == 'z' else (a - t, p, a, q))
            for g in s[7]:                                     # nothing before a door
                walls.append((g[0], a - .75, g[1], a + .7) if ax == 'z' else (a - .75, g[0], a + .7, g[1]))
    stair = S.floors[0].get('stairs')
    walls += [(c[0], c[1], c[0] + 1, c[1] + 1) for c in (stair['cells'] + [stair['landing']] if stair else [])]
    moved = []

    def shift(i, d, scale=1.0, drop=0.0):
        for n, j in W[i]:
            v = core.PARTS[n].v[j] + (d[0], -drop, d[1])
            if scale != 1:
                v[:, 1] = fl + (v[:, 1] - fl) * scale
            core.PARTS[n].v[j] = v
        P[i] = get(i)
        T[i][5], T[i][6], B[i] = P[i].min(0), P[i].max(0), box(i)

    def light(b, d, drop=0.0, off=False, wide=.3):
        for o in list(lights):
            x, z = o.location.x, -o.location.y
            if b[0] - wide < x < b[2] + wide and b[1] - wide < z < b[3] + wide:
                near = [e for e in core.LAMPS if abs(e['at'][0] - x) < .02 and abs(e['at'][2] - z) < .02 and abs(e['at'][1] - o.location.z) < .02]
                if off:
                    lights.remove(o)
                    bpy.data.objects.remove(o)
                    for e in near:
                        core.LAMPS.remove(e)
                else:
                    o.location.x, o.location.y, o.location.z = x + d[0], -(z + d[1]), o.location.z - drop
                    for e in near:
                        e['at'] = [round(e['at'][0] + d[0], 2), round(e['at'][1] - drop, 2), round(e['at'][2] + d[1], 2)]

    for g, mates in group.items():
        all_ = [g] + mates
        V = np.concatenate([P[i] for i in all_])
        over = lambda d, k: float((fl + (V[:, 1] - fl) * k - roof(V[:, 0] + d[0], V[:, 2] + d[1])).max())
        if over((0, 0), 1) <= FREE:
            continue
        b0 = B[g]
        rest = [B[i] for i in stand if i not in all_ and T[i][6][1] > fl + .2] + walls
        hits = [max(0, common(b0, r)) for r in rest]
        best = None
        for k in (1, .94, .88, .82, .76):
            for s in np.arange(0, 1.16, .05):
                for d in ((0, s), (s, 0), (0, -s), (-s, 0)):
                    if over(d, k) <= FREE:
                        b = (b0[0] + d[0], b0[1] + d[1], b0[2] + d[0], b0[3] + d[1])
                        c = s + 1.6 * (1 - k) + sum(6 * max(0, common(b, r) - max(h, .02)) for r, h in zip(rest, hits))
                        if best is None or c < best[0]:
                            best = (c, d, k)
        if best is None:
            continue                                           # (set_fit.py reports it)
        _, d, k = best
        light(b0, d)
        mid = ((b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2)
        for i in all_:
            shift(i, d, k)
        moved.append('%s %.2f, %.2f%s' % (T[g][2] or T[g][1], *d, ' x %.2f' % k if k != 1 else ''))
        for e in S.floors[1]['furniture']:                     # the plan goes with it
            (x, z), (w, h) = e['cell'], e.get('size', (1, 1))
            if x <= mid[0] < x + w and z <= mid[1] < z + h:
                n = [int(np.trunc((v + .35 * np.sign(v)))) for v in d]
                if any(n):
                    for key in ('cell', 'use', 'staff', 'at'):
                        if key in e:
                            e[key] = [e[key][0] + n[0], e[key][1] + n[1]]
                break
    for i in ups:
        if i in taken:
            continue
        v = P[i]
        high = float((v[:, 1] - roof(v[:, 0], v[:, 2])).max())
        if high <= FREE:
            continue
        if T[i][1] in RAW:                                     # boards: cut along the slope
            for n, j in W[i]:
                q = core.PARTS[n].v[j].copy()
                q[:, 1] = np.minimum(q[:, 1], np.maximum(fl, roof(q[:, 0], q[:, 2])))
                core.PARTS[n].v[j] = q
            P[i] = get(i)
            T[i][5], T[i][6] = P[i].min(0), P[i].max(0)
        elif T[i][5][1] - high > fl + .95:
            light(B[i], (0, 0), high)
            shift(i, (0, 0), 1.0, high)
        else:
            light(B[i], (0, 0), off=True)
            for n in {n for n, _ in W[i]}:
                strike(core.PARTS[n], {j for m, j in W[i] if m == n})
            T[i][5], T[i][6] = np.array((0, -9, 0.)), np.array((0, -9, 0.))
            moved.append('%s left out' % (T[i][2] or T[i][1]))
    S.through = {i: round(float((P[i][:, 1] - roof(P[i][:, 0], P[i][:, 2])).max()) - FREE, 2) for i in ups if T[i][6][1] > fl}
    for o in lights:                                           # the light of a room hangs under its roof
        o.location.z = max(fl + .7, min(o.location.z, float(roof(np.array(o.location.x), np.array(-o.location.y))) - .15))
    print('TUCKED %d: %s' % (len(moved), '; '.join(moved)), flush=True)


def strike(p, chunks):
    """Takes away the faces of these pieces (numbers in p.v); the corners stay, unused."""
    start, gone, n = 0, np.zeros(p.n, bool), 0
    for j, v in enumerate(p.v):
        gone[start:start + len(v)] = j in chunks
        start += len(v)
    f, m, s, uv = [], [], [], []
    for face, mat, smooth in zip(p.f, p.m, p.s):
        if not gone[face[0]]:
            f.append(face), m.append(mat), s.append(smooth), uv.extend(p.uv[n:n + len(face)])
        n += len(face)
    p.f, p.m, p.s, p.uv = f, m, s, uv
