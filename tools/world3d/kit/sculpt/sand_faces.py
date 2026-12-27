#!/usr/bin/env python3
"""The surfaces of the sandstone houses, sculpted: walls of dressed blocks, clay tiles, plain dressed stone, terracotta and mortar.

  ~/w3cloud/venv/bin/python tools/world3d/kit/sculpt/sand_faces.py [roof trim wall] [--quick] [--look=/tmp/sf]
The blocks and tiles lie where the models of sand_house.py have theirs: JOINTS, CUTS and COLUMN say where.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clay import Sheet, lin, mix, pack, show, step

SCALE = 1 if '--quick' in sys.argv else 2
LONG, STOREY = 4.0, 2.1306  # units of one sheet: along the wall, and one storey
_h = [.290, .245, .285, .262, .272, .240, .288, .250]  # the courses of a storey, from below
COURSES = [h * STOREY / sum(_h) for h in _h]
JOINTS = np.concatenate([[0], np.cumsum(COURSES)])


def _cuts(seed=8):
    """The upright joints of each course: blocks of uneven length, no joint near one of the course below."""
    r, out = np.random.default_rng(seed), []
    for k in range(len(COURSES)):
        for go in range(4000):
            n = int(r.integers(7, 10))
            w = r.uniform(.33, .74, n)
            c = np.sort((np.cumsum(w) / w.sum() * LONG + r.random() * LONG) % LONG)
            wide = np.diff(np.concatenate([c, [c[0] + LONG]]))
            near = lambda q: min(abs((a - b + 2) % LONG - 2) for a in c for b in q)
            edge = np.abs((c + .5) % 1 - .5)  # (from the border of a cell, where a piece ends)
            if wide.min() > .31 and wide.max() < .78 and np.all((edge < .004) | (edge > .07)) and (not out or near(out[-1]) > .085) and (k < len(COURSES) - 1 or near(out[0]) > .085):
                break
        else:
            raise ValueError('no layout')
        out.append(c)
    return out


CUTS = _cuts()
COLUMN, ROWS, FALL = .2, 5, 2 ** .5  # clay tiles: how wide a column is, courses to a cell, how long a cell's slope is
COVER = .058  # half as wide as the upper tile is in the picture
JOINT = .006  # half as wide as a joint
STONE, STONE2, BED = lin('#b8a180'), lin('#a38a68'), lin('#7f6a4e')
MORTAR = lin('#85765c')
CLAY, CLAY2, BURNT, PALE = lin('#96583f'), lin('#7f452f'), lin('#5c3426'), lin('#ad775a')
TRIM = {'plain': (0, 1.25), 'terra': (1.25, .5), 'mortar': (1.75, .25)}


def grain(s):
    """What sandstone is made of: beds that lie level, grit, small pores. -> (height, colour) both about 0"""
    bed = .6 * s.noise(1.1, 26, 1.7) + .4 * s.noise(3.0, 70, 1.4)
    grit, pore, lump = s.noise(150, 150, .7), s.noise(55, 75, 1.2), s.noise(16, 20, 1.8)
    pits = step(2.35, 3.1, pore + .25 * lump)
    H = .0010 * bed + .0007 * grit + .0011 * lump - .0045 * pits
    return H, bed, grit, lump, pits


def stone_colour(s, bed, grit, lump, pits, slow):
    c = mix(STONE, STONE2, np.clip(.42 + .20 * bed + .12 * lump, 0, 1)[..., None])
    c = c * (1 + .045 * grit + .05 * slow)[..., None]
    return mix(c, BED * .7, (pits * .6)[..., None])


def wall(seed=11):
    s = Sheet(LONG, STOREY, 2048 * SCALE, 1024 * SCALE, seed)
    r, X, Y = s.rng, s.X, s.Y
    Hg, bed, grit, lump, pits = grain(s)
    slow, chip, wob = s.noise(1.3, 1.6, 2.0), s.noise(30, 30, 1.5), s.noise(14, 14, 1.8)
    H = np.full(X.shape, -.014, np.float32) + .0015 * grit
    rgb = np.ones(X.shape + (3,), np.float32) * MORTAR * (1 + .10 * lump + .06 * grit)[..., None]
    base = stone_colour(s, bed, grit, lump, pits, slow)
    for k, c in enumerate(CUTS):
        z0, z1 = JOINTS[k], JOINTS[k + 1]
        rows = np.nonzero((Y[:, 0] > z0) & (Y[:, 0] <= z1))[0]
        for i in range(len(c)):
            a, b = c[i], c[(i + 1) % len(c)] + (LONG if i == len(c) - 1 else 0)
            x = s.dx((a + b) / 2)
            cols = np.nonzero(np.abs(x[0]) < (b - a) / 2)[0]
            q = np.ix_(rows, cols)
            x_, y_ = x[q], Y[q] - (z0 + z1) / 2
            u, v = (b - a) / 2 - JOINT - np.abs(x_), (z1 - z0) / 2 - JOINT - np.abs(y_)
            d = np.minimum(u, v) + .0016 * wob[q]
            corner = np.hypot(np.clip(.020 - u, 0, None), np.clip(.020 - v, 0, None))
            d = np.minimum(d, .020 - corner)
            margin = .026 + .003 * r.random()
            inside = step(margin - .002, margin + .003, d)
            turn, gap = np.radians(r.choice((-1, 1)) * r.uniform(48, 66)), r.uniform(.017, .022)
            t = (x_ * np.cos(turn) + y_ * np.sin(turn)) / gap + .10 * lump[q]
            along = x_ * -np.sin(turn) + y_ * np.cos(turn)
            strokes = np.abs((t % 1) - .5) * 2  # (a ridge between two cuts of the chisel)
            broken = np.clip(.55 + .45 * s.take(wob, np.floor(t) * .37, along * .6 + 3), 0, 1)
            deep = r.choice((.25, .6, 1.0, 1.25), p=(.25, .3, .3, .15))
            fine = np.where(u < v, y_, x_) / .0085 + .3 * wob[q]
            draft = np.abs((fine % 1) - .5) * 2
            h = Hg[q] + inside * (.0042 + .0042 * strokes * broken * deep) + (1 - inside) * .0010 * draft
            h = h - np.clip(1 - d / .010, 0, 1) ** 2 * .009
            broke = step(1.55, 2.2, chip[q] + 1.3 * np.clip(1 - d / .030, 0, 1) - .4 + r.normal() * .22) * (d < .036)
            h = h - broke * .008 * (1 + .3 * lump[q])
            for _ in range(int(r.random() < .10)):  # a corner knocked off
                cx, cy, rr = r.choice((-1, 1)) * (b - a) / 2, r.choice((-1, 1)) * (z1 - z0) / 2, r.uniform(.035, .07)
                bite = np.clip(1 - np.hypot(x_ - cx, y_ - cy) / (rr * (1 + .12 * wob[q])), 0, 1)
                h, broke = h - np.minimum(bite * .05, .012), np.maximum(broke, step(0, .15, bite))
            tone = .89 * np.clip(1.0 + .125 * r.standard_normal(), .72, 1.22)  # (a little darker than the corners and frames, which are of the best stone)
            c_ = base[q] * tone
            c_ = c_ * (1 + .20 * inside * (strokes - .5) * deep * broken + .06 * (1 - inside))[..., None]
            c_ = mix(c_, STONE * 1.18, (.35 * broke)[..., None])  # fresh stone in the breaks
            c_ = c_ * (1 - .20 * np.clip(1 - d / .012, 0, 1))[..., None]
            on = d > 0
            H[q], rgb[q] = np.where(on, h, H[q]), np.where(on[..., None], c_, rgb[q])
    return s, H, rgb, np.full(X.shape, .90, np.float32)


def roof(seed=21):
    """Clay tiles, 4 units along the eaves and two cells up the slope. In each column the pan lies at both borders, the cover in the middle."""
    deep = FALL / ROWS
    s = Sheet(LONG, 2 * FALL, 2048 * SCALE, 1024 * SCALE, seed)
    r, X, Y = s.rng, s.X, s.Y
    drawn, fine, grit = s.noise(70, 2.0, 1.4), s.noise(170, 6, 1.0), s.noise(140, 140, .8)
    lump, soft_, slow, spots = s.noise(22, 22, 1.7), s.noise(6, 6, 2.0), s.noise(.9, .9, 2.2), s.noise(34, 34, 1.5)
    n, m = 2 * ROWS, round(LONG / COLUMN)
    row, up = np.floor(Y / deep).astype(int) % n, Y % deep
    col = np.floor(X / COLUMN).astype(int) % m
    x_ = X % COLUMN - COLUMN / 2
    cover = np.abs(x_) < COVER
    pan = np.floor(X / COLUMN + .5).astype(int) % m
    which = np.where(cover, col, pan + m)
    T = r.random((n, 2 * m, 6))
    t = T[row, which]
    tone = .86 + .44 * t[..., 0]
    c = mix(CLAY, CLAY2, np.clip(t[..., 1] + .18 * soft_, 0, 1)[..., None])
    c = mix(c, BURNT, (np.clip((t[..., 2] - .80) * 5, 0, 1) * .45)[..., None])
    c = mix(c, PALE, (np.clip((t[..., 3] - .78) * 4.5, 0, 1) * .60)[..., None])
    c = c * tone[..., None] * (1 + .025 * drawn + .05 * grit + .09 * slow)[..., None]
    H = .0004 * drawn + .0003 * fine + .0008 * grit + .0016 * lump
    low = np.exp(-up / .016)
    worn = step(.4, 1.3, lump + .8 * low)
    c = mix(c, PALE * 1.05, (.42 * low * (.5 + .5 * worn))[..., None])  # the lower edge, rubbed pale
    H = H - .004 * np.exp(-up / .006)
    c = c * (1 - .42 * step(deep * .72, deep, up))[..., None]  # soot and shade under the next tile
    round_ = np.clip(np.abs(x_) / COVER, 0, 1)
    c = c * np.where(cover, 1.16 - .62 * round_ ** 2.4, .80 - .34 * step(COLUMN / 2 - .010, COVER, np.abs(x_)))[..., None]  # (the round of the covers and the shade beside them, a little stronger than the light alone gives)
    bloom = step(1.5, 2.3, spots + .7 * slow + .3 * grit)
    c = mix(c, lin('#b9a184'), (.34 * bloom)[..., None])  # lime that has come out of the clay
    chips = step(1.75, 2.3, s.noise(48, 48, 1.4) + 1.1 * low)
    c, H = mix(c, PALE * 1.15, (.5 * chips)[..., None]), H - .004 * chips
    return s, H, c.astype(np.float32), np.full(X.shape, .82, np.float32)


def trim(name, seed):
    high = TRIM[name][1]
    s = Sheet(LONG, high, 2048 * SCALE, round(1024 * SCALE * high / 2), seed)
    if name == 'plain':
        H, bed, grit, lump, pits = grain(s)
        X, Y, wob = s.X, s.Y, s.noise(9, 9, 1.8)
        t = (X * 4 + Y * 5) / .12 * 1.0  # strokes of the chisel; whole numbers of them along the sheet
        t = np.round(LONG * 38) / LONG * X + round(high * 26) / high * Y + .16 * wob
        strokes = np.abs((t % 1) - .5) * 2
        much = np.clip(.55 + .5 * s.noise(2.2, 3, 2.0), .1, 1.2)
        H = H + .0017 * strokes * much
        rgb = stone_colour(s, bed, grit, lump, pits, s.noise(1.2, 1.4, 2.0)) * (1.05 + .05 * (strokes - .5) * much)[..., None]
        return s, H, rgb.astype(np.float32), np.full(X.shape, .90, np.float32)
    lump, grit, soft_ = s.noise(24, 24, 1.7), s.noise(140, 140, .8), s.noise(3, 5, 2.0)
    if name == 'terra':
        drawn = s.noise(2.0, 80, 1.4)
        c = mix(CLAY, CLAY2, np.clip(.45 + .22 * soft_, 0, 1)[..., None]) * (1.02 + .02 * drawn + .05 * grit + .05 * soft_)[..., None]
        c = mix(c, lin('#b9a184'), (.30 * step(1.5, 2.3, s.noise(34, 34, 1.5) + .5 * soft_))[..., None])
        return s, .0003 * drawn + .0014 * lump + .0008 * grit, c.astype(np.float32), np.full(s.X.shape, .82, np.float32)
    c = np.ones(s.X.shape + (3,), np.float32) * MORTAR * (1 + .10 * lump + .10 * soft_ + .07 * grit)[..., None]
    return s, .004 * lump + .0015 * grit, c.astype(np.float32), np.full(s.X.shape, .95, np.float32)


def finish(s, H, rgb, rough, name):
    open_ = s.open_(H)
    worn = np.clip((H - s.blur(H, .008)) * 45, 0, .22)
    rgb = rgb * (1 + worn)[..., None] * mix(.55, 1.0, open_)[..., None]
    out = pack(s.lean(H), rough, .30 + .70 * open_, rgb, SCALE)
    look = next((a[7:] for a in sys.argv if a.startswith('--look=')), None)
    if look:
        from PIL import Image
        os.makedirs(look, exist_ok=True)
        Image.fromarray(show(*out)).save(os.path.join(look, name + '.png'))
    return out


def stacked(names):
    """Sheets above each other, the first at the bottom."""
    done = [finish(*trim(n, 51 + k), n) for k, n in enumerate(names)][::-1]
    return np.concatenate([a for a, _ in done]), np.concatenate([b for _, b in done])


LAYERS = {'roof': lambda: finish(*roof(), 'roof'), 'trim': lambda: stacked(['plain', 'terra', 'mortar']), 'wall': lambda: finish(*wall(), 'wall')}

if __name__ == '__main__':
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')
    keep = os.path.join(here, 'build', 'world3d', 'kit', 'faces')
    os.makedirs(keep, exist_ok=True)
    for w in [a for a in sys.argv[1:] if not a.startswith('--')] or list(LAYERS):
        alb, nrm = LAYERS[w]()
        np.savez(os.path.join(keep, 'sand_%s.npz' % w), alb=(alb * 255 + .5).astype(np.uint8), nrm=(np.clip(nrm, 0, 1) * 255 + .5).astype(np.uint8))
    files = [os.path.join(keep, 'sand_%s.npz' % w) for w in LAYERS]
    if all(map(os.path.isfile, files)):
        from PIL import Image
        got = [np.load(f) for f in files]
        lib = os.path.join(here, 'assets', 'world3d', 'library')
        Image.fromarray(np.concatenate([g['alb'] for g in got])).save(os.path.join(lib, 'kit_sand_albedo.png'))
        Image.fromarray(np.concatenate([g['nrm'] for g in got]), 'RGBA').save(os.path.join(lib, 'kit_sand_nrm.png'))
        print('kit_sand: %d layers' % len(got), [g['alb'].shape for g in got])
