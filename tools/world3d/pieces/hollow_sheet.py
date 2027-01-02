#!/usr/bin/env python3
"""The hollows that mining leaves in a mountain (MinedHollows, S5-07), version 2: broken rock as the game's camera sees it.
  python tools/world3d/pieces/hollow_sheet.py [--look]      writes assets/world3d/pieces/mh_dig_n.png and mh_dig_c.png (about 2 min)
The stone is a solid of blocks along its joints (cells round scattered middles, flat and wide as the beds of the mountain). Mining takes blocks out,
so what is left are the real faces of their neighbours, with a ragged lip that hangs over. What came out lies before it as stones of every size.
The camera never turns and sees everything from the same side, so the finished form is kept as a picture: which way each point looks, how open it
lies, how deep behind the face, its colour. Three states a row (first blows, half, all), the rows: two hollows in a wall, one in the ground.
Lengths in units (= cells); x across the picture, y up, n level towards the camera."""
import os, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates, minimum_filter
from PIL import Image
PX, WIDE, LOW = 384, 3.4, -1.45  # pixels and units of a picture; where its lower edge lies under the foot of the face
C, S = np.cos(np.pi / 6), 0.5  # the camera looks down by 30 degrees
LEAN = 0.16  # so much the face of a mountain falls back for each unit up
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../../../assets/world3d/pieces')
X, UP = np.meshgrid((np.arange(PX) + .5) / PX * WIDE - WIDE / 2, LOW + WIDE - (np.arange(PX) + .5) / PX * WIDE)
NEAR, FAR, STEP = 1.9, -2.6, 0.012  # along the eye


def noise3(p, size, seed, octaves=4, rough=.5):
    """Soft noise in space, about -1 to 1."""
    r = np.random.default_rng(seed)
    out, much = 0, 1
    for o in range(octaves):
        g = r.normal(size=(24, 24, 24)).astype(np.float32)
        q = [(p[..., k] / size * 2 ** o + 3.7 * k + 11.3 * o) % 24 for k in range(3)]
        out = out + much * map_coordinates(g, [a.ravel() for a in q], order=1, mode='grid-wrap').reshape(p.shape[:-1])
        much *= rough
    return out * .6


def world(depth):
    """Places of the picture's points at a depth along the eye."""
    return np.stack([X, C * UP + S * depth, C * depth - S * UP], -1)


def joints(seed):
    """Middles of the blocks: beds of uneven thickness, broken across; about one in three is broken once more."""
    r = np.random.default_rng(seed)
    pts = []
    y = -.5
    while y < 3.2:
        thick = r.uniform(.15, .36)
        wide = thick * r.uniform(1.0, 1.7)
        for x in np.arange(-2.6, 2.6, wide):
            for n in np.arange(-3.2, 1.0, wide * .95):
                p = np.array([x + r.uniform(-.42, .42) * wide, y + r.uniform(-.28, .28) * thick, n + r.uniform(-.42, .42) * wide])
                if r.random() < .34:
                    for _ in range(3):
                        pts.append(p + r.normal(size=3) * thick * .33)
                else:
                    pts.append(p)
        y += thick
    return np.array(pts)


SQUASH = np.array([1.0, 1.35, 1.0])


def face(x, y):
    """Where the skin of the mountain lies."""
    return -LEAN * np.maximum(y, 0) + .05 * np.sin(x * 2.3 + 1) + .04 * np.sin(y * 3.1 + x)


def finer(depth, gone, tree):
    """The faces themselves: fine with the plane between the two blocks (the step of the eye would show)."""
    low, high = depth, depth + STEP
    for c in range(7):
        mid = (low + high) / 2
        p = world(mid)
        q = p + np.stack([noise3(p, .55, 70 + j, 3) for j in range(3)], -1) * .045
        hard = ~gone[tree.query(q * SQUASH)[1]]
        low, high = np.where(hard, mid, low), np.where(hard, high, mid)
    return low


def wall(seed, state):
    """Depth of the first stone behind the skin, and which block it is; shown: the eye goes in through a block that is gone."""
    pts = joints(seed)
    r = np.random.default_rng(seed + 5)
    jitter = r.uniform(.80, 1.20, len(pts))
    a, h, d, yc, xc = [(.52, .44, .34, .80, .05), (.84, .84, .78, .62, .0), (1.20, 1.18, 1.25, .52, -.04)][state]
    x, y, n = pts.T
    into = -(n - face(x, y))
    gone = np.sqrt(((x - xc) / a) ** 2 + ((y - yc) / h) ** 2 + (np.maximum(into, 0) / d) ** 2) * jitter < 1
    tree = cKDTree(pts * SQUASH)
    depth = np.full((PX, PX), np.nan)
    block = np.zeros((PX, PX), int)
    shown = np.zeros((PX, PX), bool)
    # where the eye meets the skin
    t = np.full((PX, PX), NEAR)
    for _ in range(14):
        p = world(t)
        t = t - (p[..., 2] - face(p[..., 0], p[..., 1])) / (C + LEAN * S) * .9
    skin = t
    todo = np.ones((PX, PX), bool)
    for k in range(int((.15 - FAR) / STEP)):
        now = skin - .004 - k * STEP
        idx = np.nonzero(todo)
        if not len(idx[0]):
            break
        p = np.stack([X[idx], C * UP[idx] + S * now[idx], C * now[idx] - S * UP[idx]], -1)
        q = p + np.stack([noise3(p, .55, 70 + j, 3) for j in range(3)], -1) * .045  # (no joint is quite straight)
        who = tree.query(q * SQUASH)[1]
        hard = ~gone[who]
        if k == 0:
            shown[idx] = ~hard
        floor = p[:, 1] < 0
        done = hard | floor
        depth[idx[0][done], idx[1][done]] = now[idx][done]
        block[idx[0][done], idx[1][done]] = np.where(floor[done], -1, who[done])
        todo[idx[0][done], idx[1][done]] = False
    depth = np.where(np.isnan(depth), skin - 2.4, depth)
    fine = finer(depth, gone, tree)
    return np.where(block >= 0, fine, depth), block, shown, skin


def stones(r, many, spread):
    """Broken stones: bodies of flat faces. [middle, size, planes]"""
    out = []
    for i in range(many):
        size = r.uniform(.13, .19) if i < many * .022 else r.uniform(.055, .115) if i < many * .16 else r.uniform(.012, .05)
        out.append((spread(r, size), size))
    return out


def lay(depth, looks, tone, kind, places, r):
    """The stones into the picture, each before what lies behind it."""
    for (x, n, y), size in places:
        m = 11 if size > .06 else 7
        v = r.normal(size=(m, 3))
        v /= np.linalg.norm(v, axis=1)[:, None]
        v = np.concatenate([v, np.eye(3), -np.eye(3)])
        far = np.concatenate([r.uniform(.55, .95, m), np.full(6, 1.)]) * size
        far[m:m + 3] *= [r.uniform(.8, 1.35), r.uniform(.5, .8), r.uniform(.8, 1.1)]
        far[m + 3:] = far[m:m + 3]
        a = r.uniform(0, 7)
        turn = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        v = v @ turn
        mid = np.array([x, y + far[m + 1] * .72, n])
        cx, cu = mid[0], C * mid[1] - S * mid[2]
        reach = size * 1.9
        i0, i1 = [int(np.clip(k, 0, PX)) for k in ((LOW + WIDE - cu - reach) / WIDE * PX, (LOW + WIDE - cu + reach) / WIDE * PX + 1)]
        j0, j1 = [int(np.clip(k, 0, PX)) for k in ((cx - reach + WIDE / 2) / WIDE * PX, (cx + reach + WIDE / 2) / WIDE * PX + 1)]
        if i0 >= i1 or j0 >= j1:
            continue
        xx, uu = X[i0:i1, j0:j1], UP[i0:i1, j0:j1]
        at0 = np.stack([xx, C * uu, -S * uu], -1) - mid  # (at depth 0)
        eye = np.array([0, S, C])
        front, back, who = np.full(xx.shape, 1e9), np.full(xx.shape, -1e9), np.zeros(xx.shape, int)
        for k in range(len(v)):
            s, b = at0 @ v[k] - far[k], eye @ v[k]
            if b > 1e-5:
                lim = -s / b
                who = np.where(lim < front, k, who)
                front = np.minimum(front, lim)
            elif b < -1e-5:
                back = np.maximum(back, -s / b)
            else:
                back = np.where(s > 0, 1e9, back)
        on = (front > back) & (front > depth[i0:i1, j0:j1])
        depth[i0:i1, j0:j1][on] = front[on]
        looks[i0:i1, j0:j1][on] = v[who[on]]
        tone[i0:i1, j0:j1][on] = (r.uniform(-1, 1) * .7 + .3 * r.uniform(-1, 1, len(v))[who])[on]
        kind[i0:i1, j0:j1][on] = 2


def open_sky(depth, n):
    """How much of the sky each point sees: looked for over the picture in 16 ways, near and far."""
    px = WIDE / PX
    yy, xx = np.mgrid[0:PX, 0:PX].astype(float)
    sees = np.zeros((PX, PX))
    for a in np.arange(16) / 16 * 2 * np.pi:
        most = np.full((PX, PX), 0.0)
        for far in (1.5, 3, 5, 9, 15, 24, 38, 60, 90, 130):
            z = map_coordinates(depth, [yy - np.sin(a) * far, xx + np.cos(a) * far], order=1, mode='nearest')
            up = (z - depth) / (far * px)
            most = np.maximum(most, up / np.sqrt(1 + up * up) * np.clip(1.25 - far / 130, 0, 1))
        # from straight at the eye down to the plane of the surface
        lean = -(n[..., 0] * np.cos(a) + n[..., 1] * np.sin(a)) / np.maximum(n[..., 2], .12)
        low = np.maximum(lean / np.sqrt(1 + lean * lean), 0) * .6
        sees += 1 - np.maximum(most, low)
    return sees / 16


def normals(depth, px):
    gx = (np.roll(depth, -1, 1) - np.roll(depth, 1, 1)) / 2 / px
    gy = (np.roll(depth, 1, 0) - np.roll(depth, -1, 0)) / 2 / px
    lim = 2.6
    much = np.sqrt(gx * gx + gy * gy)
    cut = np.minimum(1, lim / np.maximum(much, 1e-6))
    n = np.stack([-gx * cut, -gy * cut, np.ones_like(gx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def made(seed, state, pit=False):
    r = np.random.default_rng(seed * 10 + 3)  # (the same stones lie there in each state, and more of them)
    rough = None
    if not pit:
        depth, block, shown, skin = wall(seed, state)
    else:
        depth, block, shown, skin = ground(seed, state)
    kind = np.where(block < 0, 1, 0)  # 0 stone, 1 soil, 2 loose
    own = np.random.default_rng(seed + 9).uniform(-1, 1, 20000)[np.maximum(block, 0) % 20000]
    tone = np.where(kind == 1, 0, own)
    px = WIDE / PX
    # soil: trodden crumbs, heaped a little in the middle
    plain = UP / S  # depth of the level ground: y = 0 -> C*UP + S*D = 0
    level = -C * UP / S
    heap = heap_of(state, pit)
    soil = level + heap / S * 1.0
    where = (soil > depth) if not pit else np.zeros_like(shown)
    inside = shown | pit
    out = UP < (-S * face(X, 0 * X) + .02)  # before the foot of the face there is only ground
    if not pit:
        depth = np.where(out, soil, np.where(where, soil, depth))
        kind = np.where(out | where, 1, kind)
        tone = np.where(kind == 1, 0, tone)
    p = world(depth)
    # stone breaks into small steps and grit within each face
    chips = noise3(p, .30, seed + 31, 5, .62)
    ridge = 1 - np.abs(noise3(p * [1, 1.8, 1], .22, seed + 33, 4, .55)) * 2
    bed = np.sin((p[..., 1] * 1.15 + .12 * p[..., 0] + .05 * chips) * 2 * np.pi / .085)
    grit = noise3(p, .045, seed + 35, 3, .6)
    relief = np.where(kind == 0, .020 * chips + .013 * np.clip(ridge, -1, 1) + .0022 * bed + .0045 * grit, .022 * chips + .012 * grit)
    solid = depth + relief
    looks = np.zeros((PX, PX, 3))
    if not pit:
        spread = spill_of(state)
        many = [70, 210, 460][state]
    else:
        spread = spill_pit(state)
        many = [60, 170, 330][state]
    lay(solid, looks, tone, kind, stones(r, many, spread), r)
    p = world(solid)
    solid = np.where(kind == 2, solid + .006 * noise3(p, .07, seed + 41, 4, .6), solid)
    n = normals(solid, px)
    n2 = normals(gaussian_filter(solid, 1.1), px)
    n = n * .65 + n2 * .35
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    sky = open_sky(solid, n)
    fall = np.maximum(skin - solid, 0)
    near = gaussian_filter(solid, 2.5) - solid  # > 0 in cracks, < 0 on edges
    # colour
    big = noise3(p, 1.1, seed + 51, 3)
    fresh = np.array([.47, .445, .41])
    dull = np.array([.285, .28, .28])
    k = np.clip(.52 + .30 * tone + .20 * chips + .16 * big, 0, 1)[..., None]
    col = dull * (1 - k) + fresh * k
    rust = np.clip(noise3(p * [1, .5, 1], .5, seed + 53, 4) * 1.5 - .25, 0, 1)[..., None] * .55
    col = col * (1 - rust) + np.array([.40, .27, .16]) * (.55 + .7 * k) * rust
    veins = np.exp(-(noise3(p + .3, .8, seed + 55, 3) / .035) ** 2)[..., None] * .22 * (kind == 0)[..., None]
    col = col * (1 - veins) + np.array([.66, .64, .60]) * veins
    earth = np.array([.165, .125, .088]) * (1 + .55 * grit + .5 * chips)[..., None]
    crumbs = np.clip(grit * 2.2 - .7, 0, 1)[..., None]
    earth = earth * (1 - crumbs) + np.array([.36, .33, .29]) * crumbs
    col = np.where((kind == 1)[..., None], earth, np.where((kind == 2)[..., None], col * .86, col))
    col = col * (1 + np.clip(-near / .018, -1, 1) * .22)[..., None]  # edges are bruised pale, cracks are dark
    # how much of it shows
    if not pit:
        alpha = np.where(out, 0., shown.astype(float))
    else:
        alpha = np.zeros((PX, PX))
    loose = (kind == 2).astype(float)
    dirt = np.clip(dirt_of(state, pit) + .55 * chips + .5 * grit, 0, 1) * (kind == 1)
    alpha = np.maximum(alpha, np.maximum(loose, np.where(out | pit | (UP < .25), dirt, 0)))
    if pit:
        a = [.38, .58, .80][state]
        bare = (X / a) ** 2 + ((-UP / S - .5) / (a * .8)) ** 2 + .25 * chips < 1  # (stone that stayed lies bare all the same)
        alpha = np.maximum(alpha, shown | bare)
    return n, sky, fall, np.clip(col, 0, 1), np.clip(gaussian_filter(alpha, .9), 0, 1), solid, kind


def heap_of(state, pit):
    w, y = [(.7, .02), (1.0, .07), (1.35, .12)][state]
    at = -C * UP / S  # level ground
    n = C * at - S * UP
    return y * np.exp(-(X / w) ** 2 - ((n - .25) / .55) ** 2)


def dirt_of(state, pit):
    n = -UP / S if False else (C * (-C * UP / S) - S * UP)
    a, b, m = [(.55, .32, .18), (.85, .55, .24), (1.20, .85, .30)][state]
    return 1.35 - 1.25 * np.sqrt((X / a) ** 2 + ((n - m) / b) ** 2)


def spill_of(state):
    a, b = [(.42, .30), (.66, .50), (.92, .78)][state]

    def at(r, size):
        x = r.normal() * a * (.8 if size > .1 else 1)
        n = abs(r.normal()) * b * (.75 if size > .1 else 1) + .02 - (r.uniform(.1, .8) if state > 0 and r.random() < .22 else 0)
        if size > .09:
            x = np.sign(x + 1e-3) * max(abs(x), a * .62)  # (the large ones lie to the sides: the way in stays open)
        y = .16 * np.exp(-(x / a) ** 2 - (n / .35) ** 2) * state / 2
        return x, n, y
    return at


def spill_pit(state):
    a = [.45, .65, .85][state]

    def at(r, size):
        w = r.uniform(0, 2 * np.pi)
        d = a * (r.uniform(.75, 1.5) if r.random() < .8 else r.uniform(0, .6))
        return np.cos(w) * d, .5 + np.sin(w) * d * .8, 0. if d > a * .7 else -.25
    return at


def ground(seed, state):
    """The same blocks, laid bare in the ground: what is mined where no wall stands near."""
    r = np.random.default_rng(seed + 5)
    pts = joints(seed)
    pts = pts[:, [0, 1, 2]] * [1, 1, 1] + [0, -1.9, 1.6]
    more = pts + [0.03, 0, -2.2]
    pts = np.concatenate([pts, more])
    a, d = [(.45, .20), (.68, .42), (.92, .68)][state]
    x, y, n = pts.T
    gone = np.sqrt((x / a) ** 2 + ((n - .5) / (a * .82)) ** 2 + (np.minimum(y, 0) / d) ** 2) * r.uniform(.8, 1.2, len(pts)) < 1
    tree = cKDTree(pts * SQUASH)
    skin = -C * UP / S
    depth, block, shown, todo = np.full((PX, PX), np.nan), np.zeros((PX, PX), int), np.zeros((PX, PX), bool), np.ones((PX, PX), bool)
    for k in range(260):
        now = skin - .004 - k * STEP
        idx = np.nonzero(todo)
        if not len(idx[0]):
            break
        p = np.stack([X[idx], C * UP[idx] + S * now[idx], C * now[idx] - S * UP[idx]], -1)
        q = p + np.stack([noise3(p, .55, 70 + j, 3) for j in range(3)], -1) * .045
        who = tree.query(q * SQUASH)[1]
        hard = ~gone[who]
        if k == 0:
            shown[idx] = ~hard
        depth[idx[0][hard], idx[1][hard]] = now[idx][hard]
        block[idx[0][hard], idx[1][hard]] = who[hard]
        todo[idx[0][hard], idx[1][hard]] = False
    return np.where(shown, finer(np.where(np.isnan(depth), skin - 1.5, depth), gone, tree), depth), block, shown, skin


def look(parts, sun=(-.55, .62, .56)):
    """As the game would light it, on grass, beside nothing: to judge the form."""
    n, sky, fall, col, alpha, solid, kind = parts
    sun = np.array(sun) / np.linalg.norm(sun)
    lit = sky[..., None] ** 1.3 * np.array([.62, .68, .78]) * (1 + .5 * n[..., 1:2])
    shade = np.ones((PX, PX))
    yy, xx = np.mgrid[0:PX, 0:PX].astype(float)
    for k in range(1, 40):
        t = k * .03
        z = map_coordinates(solid, [yy - sun[1] * t / WIDE * PX, xx + sun[0] * t / WIDE * PX], order=1, mode='nearest')
        shade = np.minimum(shade, np.clip(1 - (z - solid - sun[2] * t - .01) / .03, 0, 1))
    lit = lit + (np.clip(n @ sun, 0, 1) * shade)[..., None] * np.array([1.5, 1.38, 1.15])
    im = col * lit
    face_ = np.where((UP > -S * face(X, 0 * X))[..., None], np.array([.30, .31, .33]), np.array([.10, .17, .05]))
    im = im * alpha[..., None] + face_ * (1 - alpha[..., None])
    return (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def job(a):
    return made(*a)


if __name__ == '__main__':
    from multiprocessing import Pool
    only = [(4, 2)] if '--one' in sys.argv else [(s, k) for s in (4, 9) for k in range(3)] + [(6, k, True) for k in range(3)]
    with Pool(4) as pool:
        parts = pool.map(job, only, chunksize=1)
    rows = (len(parts) + 2) // 3
    show = Image.new('RGB', (PX * min(3, len(parts)), PX * rows))
    a, b = np.zeros((PX * rows, PX * 3, 4)), np.zeros((PX * rows, PX * 3, 4))
    for i, t in enumerate(parts):
        show.paste(Image.fromarray(look(t)), (i % 3 * PX, i // 3 * PX))
        n, sky, fall, col, alpha = t[:5]
        at = (slice(i // 3 * PX, i // 3 * PX + PX), slice(i % 3 * PX, i % 3 * PX + PX))
        a[at] = np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, sky, np.clip(fall / 2.2, 0, 1)], -1)
        b[at] = np.concatenate([np.sqrt(col), alpha[..., None]], -1)
    show.save('/tmp/r/hollow_look.png')
    if '--look' not in sys.argv and '--one' not in sys.argv:
        Image.fromarray((a * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, 'mh_dig_n.png'))
        Image.fromarray((b * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, 'mh_dig_c.png'))
