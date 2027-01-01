"""Takes the rooms' light off the edges of the outside in a set's stored light: no slivers of fire on roofs at night.

  blender -b --python tools/world3d/clean_bake.py -- <id> front [back]      after build_set.py --bake; then import again
"""
import os, sys
import numpy as np
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
sys.argv = sys.argv[:1]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import room_sun  # noqa: E402


def clean(sid, plan='front', reach_=5.2, which='abm'):
    """bake_set.py bakes the outside first and the room after it, and the room's 4 pixel margin runs over the edges of the outside's islands, which
    lie 3 pixels away: small things (roof tiles, leaves) get slivers of firelight. This gives those pixels the light of their own island again."""
    base = os.path.join(ROOT, 'assets', 'world3d', 'sets', sid, '%s_%s' % (sid, plan))
    parts = room_sun.models(base + '.glb')
    size = room_sun.picture(base + '_a.png').shape[0]
    near = np.full((2, size, size), 99.0)  # how far each pixel is from an island of the outside (0) and of the room (1)
    whose = np.full((size, size), -1)
    for i, (name, (_, _, uv)) in enumerate(sorted(parts.items())):
        room = int(name.startswith(('in_', 'stub', 'up_in')))
        for t in uv * size - .5:
            lo, hi = np.floor(t.min(0) - reach_).astype(int).clip(0), np.ceil(t.max(0) + reach_).astype(int).clip(0, size - 1)
            x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
            q = np.stack([x, y], -1).astype(float)
            d, turn = np.full(x.shape, 99.0), []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                e = t[b] - t[a]
                k = np.clip(((q - t[a]) @ e) / max(e @ e, 1e-9), 0, 1)
                d = np.minimum(d, np.linalg.norm(q - t[a] - k[..., None] * e, axis=-1))
                turn.append(e[0] * (q[..., 1] - t[a][1]) - e[1] * (q[..., 0] - t[a][0]))
            turn = np.array(turn)
            d[(turn >= 0).all(0) | (turn <= 0).all(0)] = 0
            at = (room, slice(lo[1], hi[1] + 1), slice(lo[0], hi[0] + 1))
            better = d < near[at]
            near[at][better] = d[better]
            if not room:
                whose[at[1:]][better] = i
    own = (near[0] <= near[1]) & (near[0] < 2.5)
    bad = own & (near[1] < reach_)
    print(sid, plan, 'CLEAN %d of %d pixels of the outside lie in the margin of the room' % (bad.sum(), own.sum()), flush=True)
    for f_ in which:
        pic = room_sun.picture('%s_%s.png' % (base, f_))[..., :3].astype(float)
        good, todo = own & ~bad, bad.copy()
        if f_ == 'a':
            pic[own, 0] = 0  # no fire of the hearth gets out of the closed house
        for _ in range(4):
            sum_, n = np.zeros_like(pic), np.zeros((size, size))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    g = np.roll(good, (dy, dx), (0, 1)) & (np.roll(whose, (dy, dx), (0, 1)) == whose)
                    sum_ += np.roll(pic, (dy, dx), (0, 1)) * g[..., None]
                    n += g
            hit = todo & (n > 0)
            pic[hit] = sum_[hit] / n[hit][:, None]
            good |= hit
            todo &= ~hit
        for i in range(len(parts)):  # islands that lie wholly in it: the part's usual light
            rest, clear = todo & (whose == i), own & ~bad & (whose == i)
            if rest.any() and clear.any():
                pic[rest] = np.minimum(pic[rest], np.median(pic[clear], axis=0))
        room_sun.keep('%s_%s.png' % (base, f_), (pic + .5).clip(0, 255).astype(np.uint8))


def specks(sid, plan='front'):
    """The end of an outside beam or slate that reaches into a room is lit by the room's lamps and glows on the dark house. Where
    everything within one unit is dark, such a triangle takes the usual light round it; near a real lamp outside nothing changes."""
    base = os.path.join(ROOT, 'assets', 'world3d', 'sets', sid, '%s_%s' % (sid, plan))
    path, size, done = base + '_a.png', 0, 0
    pic = room_sun.picture(path)[..., :3].copy()
    size = pic.shape[0]
    for name, (at, turn, uv) in room_sun.models(base + '.glb').items():
        if name.startswith(('in_', 'stub', 'up_in')):
            continue
        spots = (uv * .5 + uv.mean(1)[:, None] * .5) * size
        spots = np.floor(spots).astype(int).clip(0, size - 1)
        light = pic[spots[..., 1], spots[..., 0]].astype(float).mean(1)  # (triangles, 3)
        middle, facing = at.mean(1), turn.mean(1)
        seen = facing @ np.array([.61, .5, .61]) > .05
        for i in np.where(seen)[0]:
            t = uv[i] * size - .5
            lo, hi = np.floor(t.min(0) - 1).astype(int).clip(0), np.ceil(t.max(0) + 1).astype(int).clip(0, size - 1)
            bright = pic[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1].max(-1) > 18
            if not bright.any():
                continue
            near = seen & (np.linalg.norm(middle - middle[i], axis=1) < 1.0)
            near[i] = False
            if near.sum() < 5:  # a long edge of a roof: its neighbours' middles lie further off
                near = seen & (np.linalg.norm(middle - middle[i], axis=1) < 2.5)
                near[i] = False
            if near.sum() < 5:
                continue
            usual = np.median(light[near], axis=0)
            whole = light[i].max() > 45 and usual.max() <= 13
            if not whole and usual.max() > 5:
                continue
            x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
            e = np.roll(t, -1, 0) - t
            s = np.stack([e[k][0] * (y - t[k][1]) - e[k][1] * (x - t[k][0]) for k in range(3)]) / np.maximum(np.linalg.norm(e, axis=1), 1e-6)[:, None, None]
            inside = (s > -1.2).all(0) | (s < 1.2).all(0)
            if not whole:  # a quite dark wall: only the pixels that glow (the long edges of boards lie one pixel from a room's margin)
                inside &= bright
            if inside.any():
                pic[y[inside], x[inside]] = usual
                done += 1
    print(sid, plan, 'SPECKS %d' % done, flush=True)
    room_sun.keep(path, pic)


if __name__ == '__main__':
    for plan_ in [a for a in ARGS[1:] if not a.startswith('--')] or ['front']:
        if '--specks' not in ARGS:
            clean(ARGS[0], plan_, which='a' if '--lamps' in ARGS else 'abm')  # (--lamps: sky and sun are the old ones, clean already)
        specks(ARGS[0], plan_)
