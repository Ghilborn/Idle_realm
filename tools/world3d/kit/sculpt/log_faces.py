#!/usr/bin/env python3
"""The surfaces of the log houses, sculpted: walls of hewn logs with daub in the joints, split shakes with moss, fitted field stones, trim.

  ~/w3cloud/venv/bin/python tools/world3d/kit/sculpt/log_faces.py [wall_a wall_b roof stone] [--quick] [--look=/tmp/lf]
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clay import Sheet, half, lin, mix, pack, show, step

SCALE = 1 if '--quick' in sys.argv else 2
LONG, STOREY = 4.0, 2.1306  # units of one sheet: along the wall, and one storey
GIRTH = [.40, .32, .37, .29, .39, .34]  # the logs of the walls that look south-west, from below
LOGS = len(GIRTH)
GIRTH = [g * STOREY / sum(GIRTH) for g in GIRTH]
JOINTS = np.concatenate([[0], np.cumsum(GIRTH)])
ROWS_A = [((JOINTS[k] + JOINTS[k + 1]) / 2, GIRTH[k]) for k in range(LOGS)]  # (middle, girth)
ROWS_B = [(JOINTS[k], ROWS_A[k][0] - (ROWS_A[k - 1][0] - (STOREY if k == 0 else 0))) for k in range(LOGS)]  # the other walls: half a log higher, so that they notch
FILL = .118  # how far the daub stands out from the middle of the wall
PALE, WARM, DEEP, SILVER = lin('#86694b'), lin('#694a31'), lin('#33271e'), lin('#7f776c')
CRACK, BARK, CLAY, CLAY2 = lin('#1d140d'), lin('#3f3126'), lin('#978a74'), lin('#756a57')
MOSS, MOSS2, LICHEN, DIRT = lin('#33371f'), lin('#4c4d28'), lin('#a3a68c'), lin('#5a4836')


TONES = [.95, .30, .70, .12, .55, 1.0]


def scoops(s, X, A, dx, da, seed, wide):
    """Adze work: shallow scoops side by side with a fine ridge between them. 0 (ridge) to about -1."""
    out = np.full(X.shape, 9.0, np.float32)
    nx = max(1, round(wide / dx))
    dx = wide / nx
    ix, ia = np.floor(X / dx).astype(np.int32), np.floor(A / da).astype(np.int32)
    r = np.random.default_rng(seed)
    T = r.random((nx, 64, 3)).astype(np.float32)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            t = T[(ix + i) % nx, (ia + j) % 64]
            u = (X - (ix + i + .2 + .6 * t[..., 0]) * dx) / dx
            v = (A - (ia + j + .2 + .6 * t[..., 1]) * da) / da
            out = np.minimum(out, u * u * 1.1 + v * v * 1.3 + .45 * t[..., 2])
    return out - 1


def wall(rows, seed):
    s = Sheet(LONG, STOREY, 2048 * SCALE, 1024 * SCALE, seed)
    r, X, Y = s.rng, s.X, s.Y
    fine, fibre, broad = s.noise(9, 210, 1.2), s.noise(3.0, 60, 1.6), s.noise(1.4, 14, 2.0)
    grit, lump, patchy, slow = s.noise(150, 150, .8), s.noise(24, 24, 1.6), s.noise(5, 9, 2.0), s.noise(1.2, 2.2, 2.0)
    rag = s.noise(1.8, 20, 1.7)
    plate = np.abs(s.noise(7, 26, 1.4))
    H = np.full(X.shape, -1.0, np.float32)
    own = np.zeros(X.shape, np.int32)
    rgb = np.zeros(X.shape + (3,), np.float32)
    rough = np.full(X.shape, .86, np.float32)
    bark_ = np.zeros(X.shape, np.float32)
    for k, (mid, girth) in enumerate(rows):
        R = girth * .5 * 1.13
        cz = .012 * s.line(.5) + .003 * s.line(2.0)
        rr = R * (1 + .045 * s.line(.4) + .012 * s.line(2.5))
        dy = s.dy(mid) - cz[None]
        near = np.abs(dy).max(1) < R * 1.6
        near = np.nonzero(np.abs(s.dy(mid)[:, 0]) < R * 1.25)[0]
        d, x = dy[near], X[near]
        u = np.clip(d / rr[None], -1, 1)
        base = np.sqrt(1 - u * u) * rr[None]
        a = np.arcsin(u) * rr[None]  # round the log
        g = a + 10  # the grain: runs along, and round the knots
        knots = []
        for _ in range(int(r.integers(3, 6))):
            knots.append((r.random() * LONG, (r.random() - .42) * R * 1.5, .012 + .017 * r.random()))
        knot = np.zeros_like(a)
        ring, eye = np.zeros_like(a), np.zeros_like(a)
        for kx, ka, kr in knots:
            ex, ea = (x - kx + LONG / 2) % LONG - LONG / 2, a - ka
            q = np.hypot(ex / 1.25, ea) / kr
            pull = np.exp(-(np.hypot(ex / 3.2, ea) / (kr * 2.0)) ** 2)
            g = g - ea * pull * .82
            knot = np.maximum(knot, step(1.25, .8, q))
            ring = ring + step(1.7, 1.15, q) * step(.75, 1.05, q)
            star = np.clip(np.cos(np.arctan2(ea, ex) + kx * 50 + q) - .96, 0, 1) * 25 * step(1.1, .5, q)
            eye = np.maximum(eye, step(1.1, .8, q) * (.35 + .35 * np.sin(q * 16 + kx * 9)) + star)
        jump = r.random(2) * 9
        G = s.take(fine, x + jump[0], g + jump[1] + k * .31)
        F = s.take(fibre, x + jump[0], g * 1.0 + jump[1] + k * .17)
        B = s.take(broad, x + jump[1], g + k * .23)
        hewn = float(r.random() * .5 + .5)
        S = scoops(s, x, a + 5, .20, .072, int(r.integers(1 << 30)), LONG)
        h = base + S * .0085 * hewn + B * .0022 + F * .0016 + G * .0007
        crack = np.zeros_like(a)
        for _ in range(int(r.integers(4, 7))):  # it split as it dried, along the grain
            cx, ca, cl = r.random() * LONG, (r.random() - .35) * R * 1.7, .16 + .55 * r.random() ** 1.6
            cw = .0030 + .0075 * r.random() ** 2 * min(1, cl / .4)
            ex = (x - cx + LONG / 2) % LONG - LONG / 2
            t = np.clip(1 - np.abs(ex) / cl, 0, 1)
            w = cw * t ** .55 * (1 + .30 * s.line(9)[None])
            path = ca + 10 + .007 * s.line(1.6)[None] + .0022 * s.line(7)[None] + ex * (r.random() - .5) * .03
            v = 1 - np.abs(g - path) / np.maximum(w, 1e-5)
            crack = np.maximum(crack, np.where(t > 0, np.clip(v, 0, 1), 0) * np.clip(w / .0022, 0, 1))
        hair = step(1.75, 2.6, -F + .35 * G)  # and in many hairs
        h = h - crack ** .7 * .026 - hair * .0028 - knot * .001 - eye * .0045 + ring * .0045
        end = np.zeros_like(a)
        tone = np.zeros_like(a)
        for _ in range(int(k % 5 in (1, 3))):  # two logs meet, end to end
            jx = r.random() * LONG
            ex = (x - jx + LONG / 2) % LONG - LONG / 2 + .004 * s.line(5)[None] + .02 * (a / R) * (r.random() - .5)
            end = np.clip(1.25 - np.abs(ex) / .0095, 0, 1)
            h = h - end * .06 - np.exp(-np.abs(ex) / .022) * .014
            tone = tone + np.sign(ex) * np.exp(-np.abs(ex) / .9) * (.5 + .5 * r.random())
        # rags of bark, mostly below, where the axe did not reach
        want = s.take(rag, x + jump[1], a + jump[0]) * .72 + .62 * s.take(slow, x, a + k) - 2.05 - 1.5 * u + .10 * s.take(lump, x, a)
        bark = step(.10, .22, want)
        pl = s.take(plate, x + jump[0], a * 1.0 + jump[1])
        h = h + bark * (.0085 + .006 * np.clip(pl, 0, 1.6) - .008 * step(.22, .05, pl)) + bark * .001 * s.take(grit, x, a)
        # colours of one family
        grey = np.clip(.42 + .38 * u + .20 * s.take(slow, x + 1.3, a + k * .4) + .10 * tone, 0, 1)  # rain and sun bleach the upper side
        c = mix(WARM, PALE, np.clip(.45 + .22 * B + .10 * r.standard_normal(), 0, 1)[..., None])
        c = mix(c, SILVER, np.clip(grey * .42 + .34 * (r.random() - .45), 0, .75)[..., None])
        c = c * (1 + .085 * np.clip(F, -2, 2) + .055 * np.clip(G, -2, 2))[..., None] * (1 + .055 * tone[..., None]) * (.60 + .44 * TONES[(k * 5 + seed) % 6])
        c = mix(c, DEEP * .8, (step(-.05, -.90, u) * .80)[..., None])  # damp below
        c = mix(c, DEEP * .85, (np.clip(knot * .35 + eye * .5 + ring * .30, 0, 1))[..., None])
        c = mix(c, BARK * (.75 + .45 * np.clip(pl, 0, 1.6))[..., None], bark[..., None])
        c = mix(c, DEEP * .8, (hair * .45)[..., None])
        c = mix(c, CRACK, np.clip(crack * 1.6, 0, 1)[..., None])
        c = mix(c, CRACK, end[..., None] ** .5)
        win = h > H[near]
        w3 = win[..., None]
        H[near] = np.where(win, h, H[near])
        rgb[near] = np.where(w3, c, rgb[near])
        bark_[near] = np.where(win, bark, bark_[near])
        own[near] = np.where(win, k + 1, own[near])
    # daub pressed into the joints, by hand
    joint = np.full(X.shape, 9.0, np.float32)
    ends = sorted(m - g / 2 for m, g in rows)
    for j in ends:
        t = s.dy(j)
        joint = np.where(np.abs(t) < np.abs(joint), t, joint)
    thumb = s.noise(9, 12, 1.6)
    D = FILL + .0030 * thumb + .0016 * lump + .0007 * grit - (joint / .075) ** 2 * .012
    lost = step(1.5, 1.9, patchy * .5 + 1.0 * slow - .55)  # here it fell out
    shrink = step(.06, .01, np.abs(s.noise(7, 12, 1.2))) * step(.6, 1.4, s.noise(3, 3, 1.8))
    D = D - lost * (.045 + .004 * lump) - shrink * .005
    straw = step(2.1, 2.6, s.noise(16, 130, .8)) * (1 - lost)
    D = D + straw * .0016
    daub = D > H
    edge = np.clip(1 - np.abs(D - H) / .012, 0, 1)
    c = mix(CLAY, CLAY2, np.clip(.45 + .30 * thumb + .18 * lump, 0, 1)[..., None]) * (1 + .07 * grit)[..., None]
    c = mix(c, DIRT * .55, (np.clip(lost, 0, 1) * .85)[..., None])
    c = mix(c, CRACK * 1.6, (shrink * .7)[..., None])
    c = mix(c, lin('#c0a56c'), (straw * .55)[..., None])
    c = c * mix(1.0, .34, step(-.015, .050, joint))[..., None]  # under the round of the log above it lies in shade
    rgb = np.where(daub[..., None], c, rgb)
    rough = np.where(daub, .95, rough + .03 * bark_)
    H = np.maximum(H, D)
    rgb = rgb * (1 - .60 * edge ** 2)[..., None]
    # moss where water stands: on the shoulder of a log under the joint, thick near the ground
    deep = s.blur(H, .022) - H
    up = (np.roll(H, 1, 0) - np.roll(H, -1, 0)) * (s.ph / s.high / 2)
    wet = 22 * deep + .55 * np.clip(-up, -.3, 1.2) + .55 * s.noise(1.8, 4, 2.2) + .16 * s.noise(12, 12, 1.6) + .75 * np.exp(-Y / .22) - 1.85
    moss = step(.0, .32, wet) * (1 - .5 * lost)
    tuft = s.noise(70, 70, 1.0)
    H = H + s.blur(moss, .008) * (.010 + .0035 * tuft)
    m = mix(MOSS, MOSS2, np.clip(.38 + .30 * s.noise(9, 9, 1.8) + .20 * tuft, 0, 1)[..., None])
    rgb = mix(rgb, m, (moss * .92)[..., None])
    rgb = mix(rgb, DIRT * .9, (.30 * np.exp(-Y / .16) * (1 - moss))[..., None])  # splashes from the ground
    return s, H, rgb, np.where(moss > .5, .97, rough)


def wood(s, x, g, k, F, G, B, r):
    """Colour of weathered wood with its grain."""
    c = mix(WARM, PALE, np.clip(.40 + .20 * B + .12 * r.standard_normal(), 0, 1)[..., None])
    return c * (1 + .14 * np.clip(F, -2, 2) + .08 * np.clip(G, -2, 2))[..., None]


SLOPE, COURSES = 1.36, 3  # of the roof: units down the slope to one cell, and rows of shakes in it
EDGE = .098  # how thick a shake is where it ends


SHAKE_DATA = []


def roof(seed=21):
    """Split shakes, 4 units along the eaves and two cells up the slope: the lower cell mossy, for the eaves. Heights are over the roof's own plane."""
    s = Sheet(LONG, 2 * SLOPE, 2048 * SCALE, 1024 * SCALE, seed)
    r, X, Y = s.rng, s.X, s.Y
    fibre, fine, broad = s.noise(60, 2.2, 1.5), s.noise(190, 7, 1.0), s.noise(10, 1.2, 2.0)
    grit, lump, soft_, slow = s.noise(150, 150, .8), s.noise(20, 20, 1.6), s.noise(6, 6, 2.0), s.noise(1.6, 1.6, 2.2)
    H = np.full(X.shape, -1.0, np.float32)
    rgb, seam = np.zeros(X.shape + (3,), np.float32), np.zeros(X.shape, np.float32)
    low = np.zeros(X.shape, np.float32)  # how near the pixel is to the end of its shake
    n, deep = COURSES * 2, 2 * SLOPE / (COURSES * 2)
    cuts, data = [], []
    for k in range(n):
        while True:
            w = r.uniform(.6, 2.2, 15) ** 1.1
            c = np.cumsum(w) / w.sum() * LONG + r.random() * LONG
            if not cuts or min(abs((a - b + 2) % LONG - 2) for a in c for b in cuts[-1]) > .012:
                break
        cuts.append(c)
        base = k * deep
        for i in range(len(c)):
            a, b = c[i - 1] - (LONG if i == 0 else 0), c[i]
            wide = b - a
            x = s.dx((a + b) / 2)
            cols = np.nonzero(np.abs(x[0]) < wide / 2 + .02)[0]
            up = (Y - base) % (2 * SLOPE)
            rows = np.nonzero(up[:, 0] < deep * 2.15)[0]
            q = np.ix_(rows, cols)
            x_, u_ = x[q], up[q]
            jx, jy = r.random() * 9, r.random() * 9
            worn = s.take(lump, x_ * 1.0 + jx, np.full_like(x_, jy)) * .010 + s.take(fibre, x_ + jx, np.full_like(x_, jy)) * .0018 + np.abs((x_ / wide * 3 + r.random()) % 1 - .5) * .016
            data.append((k, a, b, (a + b) / 2)) 
            slip = .050 * r.random() ** 1.3 + (.045 if r.random() < .12 else 0)
            tilt = (r.random() - .5) * .10
            end = u_ - slip - tilt * x_ - worn - .004
            corner = np.clip((np.abs(x_) - wide / 2 + .035) / .035, 0, 1) ** 2 * .012 * r.random()
            end = end - corner
            side = wide / 2 - .005 - np.abs(x_ + .0025 * s.take(soft_, x_ * 0 + jx, u_ * 2 + jy)) - .004 * u_ * r.random()
            thick = EDGE * (.72 + .56 * r.random())
            data[-1] += (slip + .004, tilt, thick)
            F, G, B = s.take(fibre, x_ + jx, u_ + jy), s.take(fine, x_ + jx, u_ + jy), s.take(broad, x_ + jx, u_ + jy)
            cup = (x_ / wide * 2) ** 2 * .007 * (r.random() * 1.6 - .5) + x_ / wide * .016 * (r.random() - .5)
            h = thick * np.clip(1 - u_ / (deep * 2.15), 0, 1) + cup + .0030 * B + .0022 * F + .0009 * G
            split = np.zeros_like(x_)
            for _ in range(int(r.integers(0, 3))):  # cracks that ran up from the end
                cx, ln = (r.random() - .5) * wide * .8, deep * (.35 + .8 * r.random())
                w_ = (.0022 + .004 * r.random()) * np.clip(1 - end / ln, 0, 1) ** .6
                split = np.maximum(split, np.clip(1 - np.abs(x_ - cx - .0022 * s.take(slow, x_ * 0 + jx + cx * 9, u_ * 1.6 + jy) - .0010 * s.take(lump, x_ * 0 + jx, u_ + jy)) / np.maximum(w_, 1e-5), 0, 1) * (w_ > .0006))
            h = h - split * .022 - np.clip(1 - end / .012, 0, 1) ** 2 * .010 - np.clip(1 - side / .010, 0, 1) ** 2 * .008
            inside = (end > 0) & (side > 0)
            new = r.random() < .025
            c_ = wood(s, x_, u_, k, F, G, B, r)
            grey = np.clip(.62 + .30 * r.standard_normal() * .6 + .12 * s.take(slow, X[q], Y[q]), .35, 1) * (0 if new else 1)
            c_ = mix(c_, lin('#66625d') * (1 + .12 * np.clip(F, -2, 2) + .06 * np.clip(G, -2, 2))[..., None], (grey * .92)[..., None])
            c_ = c_ * (.60 + .55 * r.random()) * (1.25 if new else 1)
            c_ = mix(c_, DEEP * .9, (.45 * np.exp(-np.clip(end, 0, 1) / .030))[..., None])  # wet ends
            c_ = mix(c_, DEEP * .8, (.40 * step(.055, .0, side))[..., None])
            c_ = mix(c_, CRACK, split[..., None])
            win = inside & (h > H[q])
            H[q] = np.where(win, h, H[q])
            rgb[q] = np.where(win[..., None], c_, rgb[q])
            seam[q] = np.where(win, np.maximum(np.exp(-np.clip(side, 0, 1) / .022), .8 * np.exp(-np.clip(u_ - deep, 0, 1) / .03) * (u_ > deep * .8)), seam[q])
            low[q] = np.where(win, np.exp(-np.clip(end, 0, 1) / .05), low[q])
    SHAKE_DATA[:] = data
    np.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'log_shakes.npy'), np.array(data, np.float32))  # course, from, to, middle, how far its end lies up, its slant, how thick: for the models
    H = np.maximum(H, -.03)
    under = np.clip(np.roll(s.blur(H, .014), round(.050 / s.high * s.ph), 0) - H - .010, 0, .05) / .05  # right under an end
    rgb = rgb * (1 - .72 * under)[..., None]
    # what runs off a shake soils the one below it
    deepness = np.clip(s.blur(H, .03) - H, 0, .05) / .03
    wet = np.where(Y < SLOPE, 1, 0)
    wet = s.blur(wet.astype(np.float32), .10)
    want = .70 * seam + .40 * low + .9 * deepness + .85 * slow + .45 * soft_ + .16 * lump + mix(-2.35, -.62 - .35 * step(.2, 1.1, Y), wet)
    moss = step(.05, .55, want)
    tuft = s.noise(60, 60, 1.0)
    pad = s.blur(moss, .016)
    H = H + pad * (.020 + .0050 * tuft + .006 * lump)
    m = mix(MOSS, MOSS2, np.clip(.40 + .28 * soft_ + .20 * tuft, 0, 1)[..., None])
    rgb = mix(rgb, mix(rgb, MOSS * .9, .5), (step(-.75, .1, want) * .8)[..., None])  # a green veil round the pads
    rgb = mix(rgb, m, (moss * .95)[..., None])
    li = step(1.7, 2.3, s.noise(22, 22, 1.7) + .55 * grit * .5 + .5 * slow) * (1 - moss)
    H = H + li * .0012
    rgb = mix(rgb, LICHEN * .85, (li * .22)[..., None])
    return s, H, rgb, np.where(moss > .5, .97, .88).astype(np.float32)


STONE = [lin(h) for h in ('#857f73', '#716b61', '#8e8675', '#67635b', '#81715d', '#777872', '#938a78', '#6b5f50')]


def stones(s, seeds, sink, fill, bulge=.055, relax=True):
    """Fitted field stones round the seeds [(x, y, weight)], bedded in clay."""
    r, X, Y = s.rng, s.X, s.Y
    P = np.array(seeds, np.float32)
    n = len(P)
    nx, ny = s.noise(5, 5, 2.0), s.noise(5, 5, 2.0)
    lump, soft_, grit, chip = s.noise(26, 26, 1.7), s.noise(8, 8, 2.0), s.noise(170, 170, .7), s.noise(60, 60, 1.2)
    px, py = X + nx * .008, Y + ny * .008
    all_ = np.concatenate([P + np.array((dx * s.wide, 0, 0), np.float32) for dx in (-1, 0, 1)])
    who = np.concatenate([np.arange(n)] * 3)
    d1, own_, edge = np.full(X.shape, 9e9, np.float32), np.zeros(X.shape, np.int32), np.full(X.shape, 9.0, np.float32)
    T = 128
    for j in range(0, s.ph, T):
        for i in range(0, s.pw, T):
            q = np.s_[j:j + T, i:i + T]
            a, b = px[q], py[q]
            c = np.array((a.mean(), b.mean()))
            near = np.argsort(((all_[:, :2] - c) ** 2).sum(1))[:22]
            S = all_[near]
            D = (a[..., None] - S[:, 0]) ** 2 + (b[..., None] - S[:, 1]) ** 2 - S[:, 2]
            k = D.argmin(-1)
            A = S[k]
            e = np.full(a.shape, 9.0, np.float32)
            for m in range(len(S)):
                v = S[m, :2] - A[..., :2]
                l = np.hypot(v[..., 0], v[..., 1])
                g = np.where(k == m, 9.0, (D[..., m] - np.take_along_axis(D, k[..., None], -1)[..., 0]) / np.maximum(2 * l, 1e-6))
                e = np.where((g < e + .03), -.012 * np.log(np.exp(-e / .012) + np.exp(-g / .012)), e)  # rounded corners
            edge[q], own_[q] = e, who[near[k]]
    R = r.random((n, 8)).astype(np.float32)
    t = R[own_]
    joint = .012 + .004 * soft_ + .002 * lump
    d = edge - joint
    size = .050 + .035 * t[..., 0]
    p = np.clip(d / size, 0, 1)
    round_ = np.sqrt(1 - (1 - p) ** 2)
    ax, ay = s.dx(0) - ((P[own_, 0] + s.wide / 2) % s.wide - s.wide / 2), Y - P[own_, 1]
    ax = (ax + s.wide / 2) % s.wide - s.wide / 2
    h = round_ * (bulge * (.75 + .5 * t[..., 1])) + (ax * (t[..., 2] - .5) + ay * (t[..., 3] - .5)) * .22 * p
    facet = np.abs(s.noise(9, 9, 1.6)) ** .7
    h = h + p * (.0095 * soft_ + .0075 * lump * t[..., 4] + .010 * facet * (t[..., 5] > .4) + .0014 * chip + .0006 * grit)
    crack = step(.05, .0, np.abs(s.noise(4, 4, 1.7))) * (t[..., 6] > .86) * p
    h = h - crack * .005
    clay = fill + .0055 * soft_ + .0030 * lump + .0011 * grit - sink * step(.4, 1.3, s.noise(4, 4, 2.0))
    base = np.stack(STONE)[(t[..., 7] * len(STONE)).astype(int)]
    c = base * (.66 + .56 * t[..., 0:1]) * ((1 + .13 * soft_ + .12 * lump + .08 * grit) * mix(.55, 1.08, np.clip(p * 1.3, 0, 1)))[..., None]
    c = mix(c, c * np.array((1.12, .98, .80)), (step(.3, 1.6, s.noise(5, 5, 1.8)) * .8)[..., None])  # rust
    li = step(1.6, 2.2, s.noise(26, 26, 1.6) + .3 * grit + .4 * soft_)
    c = mix(c, LICHEN * .9, (li * .5)[..., None])
    c = mix(c, CRACK, (crack * .4)[..., None])
    m = mix(CLAY, CLAY2, np.clip(.62 + .28 * lump, 0, 1)[..., None]) * .50 * (1 + .08 * grit)[..., None]
    win = h > clay
    H = np.where(win, h, clay)
    rgb = np.where(win[..., None], c, m)
    return H, rgb, win, soft_, lump


def grown(s, H, rgb, soft_, lump, much):
    """Moss in the joints and on the shoulders of stones."""
    up = (np.roll(H, 1, 0) - np.roll(H, -1, 0)) * (s.ph / s.high / 2)
    want = np.clip(s.blur(H, .03) - H, 0, 1) * 28 + .5 * np.clip(-up, -.3, 1.2) + .5 * s.noise(3, 3, 2.2) + .28 * lump + much
    moss = step(0, .35, want)
    tuft = s.noise(65, 65, 1.0)
    H = H + s.blur(moss, .008) * (.007 + .0035 * tuft)
    m = mix(MOSS, MOSS2, np.clip(.38 + .28 * soft_ + .22 * tuft, 0, 1)[..., None])
    return H, mix(rgb, m, (moss * .94)[..., None])


FOOTING, STACK, RAW = .5, 1.0, .5  # the sheet of stone from below: the strip of the footing, a wall of stones that runs on into itself, bare rock for stones that lie free


def footing(seed=31):
    s = Sheet(LONG, FOOTING, 2048 * SCALE, 256 * SCALE, seed)
    r, seeds, x = s.rng, [], 0
    while x < LONG - .12:  # great stones, and now and then two flat ones on each other
        w = r.uniform(.26, .52)
        w = LONG - x if LONG - x - w < .22 else w
        if r.random() < .30:
            t = .16 + .06 * r.random()
            seeds += [(x + w / 2, t * .5, 0), (x + w * .45, t + .15, 0)]
        else:
            seeds.append((x + w / 2, .17 + .05 * r.random(), w * w * .10))
            if r.random() < .55:
                seeds.append((x + w, .36 + .03 * r.random(), -.004))
        x += w
    seeds += [(a, -b - .02, c) for a, b, c in seeds if b < .25]  # they stand on the ground
    H, rgb, win, a, b = stones(s, seeds, .03, .012, .085)
    H, rgb = grown(s, H, rgb, a, b, -1.25)
    rgb = mix(rgb, DIRT * .8, (.65 * np.exp(-s.Y / .055))[..., None])
    return s, H, rgb, np.full(H.shape, .90, np.float32)


def stack(seed=33):
    s = Sheet(LONG, STACK, 2048 * SCALE, 512 * SCALE, seed)
    r, seeds, y, k = s.rng, [], 0, 0
    rows = r.uniform(.15, .24, 5)
    rows = rows / rows.sum() * s.high
    for h in rows:
        x = r.random() * .3
        x0 = x
        while x < x0 + LONG - .1:
            w = h * r.uniform(1.1, 2.3)
            w = x0 + LONG - x if x0 + LONG - x - w < h else w
            seeds.append((x + w / 2, y + h / 2 + (r.random() - .5) * h * .5, (w * w + h * h) * .05))
            x += w
        y += h
    seeds = seeds + [(a, b - s.high, c) for a, b, c in seeds if b > s.high - .3] + [(a, b + s.high, c) for a, b, c in seeds if b < .3]
    H, rgb, win, a, b = stones(s, seeds, .012, .016, .050)
    H, rgb = grown(s, H, rgb, a, b, -1.75)
    return s, H, rgb, np.full(H.shape, .90, np.float32)


def rock(seed=35):
    """Bare weathered stone, broken in flat faces, with moss in its hollows."""
    s = Sheet(LONG, RAW, 2048 * SCALE, 256 * SCALE, seed)
    soft_, lump, chip, grit = s.noise(3, 4, 2.0), s.noise(12, 14, 1.8), s.noise(50, 50, 1.3), s.noise(170, 170, .7)
    facet = np.abs(s.noise(4, 6, 1.5)) ** .7 - .6 * np.abs(s.noise(7, 9, 1.4)) ** .8
    H = .016 * soft_ + .012 * facet + .0040 * lump + .0016 * chip + .0006 * grit
    c = mix(lin('#7d776c'), lin('#938b7c'), np.clip(.5 + .3 * soft_ + .15 * lump, 0, 1)[..., None]) * (1 + .07 * grit + .06 * chip)[..., None]
    c = mix(c, c * np.array((1.12, .98, .80)), (step(.3, 1.6, s.noise(4, 4, 1.8)) * .8)[..., None])
    li = step(1.4, 2.1, s.noise(24, 24, 1.6) + .3 * grit + .4 * soft_)
    c = mix(c, LICHEN * .95, (li * .5)[..., None])
    H, c = grown(s, H, c, soft_, lump, -1.15)
    return s, H, c, np.full(H.shape, .90, np.float32)


# the sheet of trim: (name, from, high) counted from below, in units
TRIM = {'bark': (0, .30), 'iron': (.30, .07), 'board': (.37, .48), 'beam_a': (.85, .20), 'beam_b': (1.05, .20), 'beam_c': (1.25, .20), 'loose': (1.45, .55)}
ENDS, SHAKES = [(.02 + .335 * k + .16, .275) for k in range(6)], [(2.10 + .236 * k, .216) for k in range(4)]  # in the last strip: (middle, how wide 2r .31) of the logs' ends, (left, wide) of loose shakes


def strip(high, seed):
    return Sheet(LONG, high, 2048 * SCALE, round(high * 512) * SCALE, seed)


def beam(high, seed, iron=False):
    """A squared timber: adze marks, worn edges, checks, pegs."""
    s = strip(high, seed)
    r, X, Y = s.rng, s.X, s.Y
    F, G, B, slow, lump = s.noise(1.8, 75, 1.6), s.noise(6, 210, 1.2), s.noise(1.4, 16, 2.0), s.noise(1.4, 3, 2.0), s.noise(20, 20, 1.6)
    S = scoops(s, X, Y + 5, .16, .062, seed + 5, LONG)
    e = np.minimum(Y, high - Y) - .006 - .003 * s.line(6)[None] - .004 * np.clip(lump, 0, 2) * .8
    H = np.clip(e / .022, 0, 1)
    H = .022 * (1 - (1 - H) ** 2) + S * .0075 + B * .002 + F * .0017 + G * .0007
    crack = np.zeros(X.shape, np.float32)
    for _ in range(16):
        cx, cy, cl = r.random() * LONG, (r.random() * .7 + .15) * high, .12 + .45 * r.random() ** 1.5
        t = np.clip(1 - np.abs(s.dx(cx)) / cl, 0, 1)
        w = (.0016 + .0050 * r.random() ** 2) * t ** .6 * (1 + .3 * s.line(9)[None])
        crack = np.maximum(crack, np.clip(1 - np.abs(Y - cy - .005 * s.line(1.8)[None]) / np.maximum(w, 1e-5), 0, 1) * np.clip(w / .0016, 0, 1))
    H = H - crack ** .7 * .020
    c = wood(s, X, Y, 0, F, G, B, r) * .80
    c = mix(c, SILVER * .9, np.clip(.22 + .2 * slow, 0, .7)[..., None])
    worn = np.clip(1 - np.abs(e - .014) / .014, 0, 1)
    c = c * (1 + .28 * worn)[..., None]
    c = mix(c, DEEP * .7, (step(.004, -.004, e) * .8)[..., None])
    c = mix(c, CRACK, np.clip(crack * 1.5, 0, 1)[..., None])
    return s, H, c, np.full(X.shape, .84, np.float32)


def boards(seed=53):
    """Three sawn boards side by side."""
    s = strip(.48, seed)
    r, X, Y = s.rng, s.X, s.Y
    F, G, B, slow, lump = s.noise(1.8, 70, 1.6), s.noise(6, 210, 1.2), s.noise(1.4, 12, 2.0), s.noise(1.4, 3, 2.0), s.noise(20, 20, 1.6)
    k = np.clip((Y / .16).astype(int), 0, 2)
    v = Y - k * .16
    t = r.random((3, 4)).astype(np.float32)
    F = s.take(F, X + t[k, 0] * 4, Y * 1.0 + k * .1)
    e = np.minimum(v, .16 - v) - .0045 - .0016 * s.noise(3, 20, 1.4)
    H = .010 * step(0, .009, e) + (v - .08) * .06 * (t[k, 1] - .5) + F * .0016 + G * .0007 + B * .0014
    crack = np.zeros(X.shape, np.float32)
    for _ in range(14):
        cx, j, cl = r.random() * LONG, int(r.integers(3)), .10 + .40 * r.random()
        w = (.0014 + .0030 * r.random()) * np.clip(1 - np.abs(s.dx(cx)) / cl, 0, 1) ** .6
        crack = np.maximum(crack, np.clip(1 - np.abs(Y - (j + .2 + .6 * r.random()) * .16 - .003 * s.line(2)[None]) / np.maximum(w, 1e-5), 0, 1) * (w > .0006))
    H = H - crack * .012
    c = wood(s, X, Y, 0, F, G, B, r) * (.78 + .30 * t[k, 2])[..., None]
    c = mix(c, SILVER * .9, np.clip(.52 + .08 * slow, 0, .7)[..., None])
    c = mix(c, CRACK, np.clip(crack + step(.002, -.004, e), 0, 1)[..., None])
    c = mix(c, DEEP * .8, (.4 * step(.022, 0, e))[..., None])
    return s, H, c, np.full(X.shape, .86, np.float32)


def bark(seed=54):
    s = strip(.30, seed)
    p, q = np.abs(s.noise(5, 22, 1.3)), s.noise(4, 9, 2.0)
    fine, lump = s.noise(30, 120, 1.0), s.noise(18, 30, 1.6)
    H = .012 * np.clip(p, 0, 1.8) - .014 * step(.25, .02, p) + .0014 * fine + .004 * q
    c = BARK * 1.15 * (.66 + .42 * np.clip(p, 0, 1.8))[..., None] * (1 + .10 * fine)[..., None]
    bare = step(.95, 1.15, q + .2 * lump)  # rubbed off
    c = mix(c, PALE * (.85 + .10 * s.noise(3, 100, 1.2))[..., None], (bare * .85)[..., None])
    H = np.where(bare > .5, .0 + .001 * fine, H)
    moss = step(.85, 1.25, s.noise(4, 7, 2.0) + .3 * lump)
    H = H + moss * .006 * (1 + .4 * lump)
    c = mix(c, mix(MOSS, MOSS2, np.clip(.4 + .3 * lump, 0, 1)[..., None]), (moss * .9)[..., None])
    return s, H, c, np.full(p.shape, .93, np.float32)


def iron(seed=55):
    """A forged strap with nails."""
    s = strip(.07, seed)
    a, b = s.noise(30, 30, 1.6), s.noise(9, 9, 1.8)
    e = np.minimum(s.Y, .07 - s.Y)
    x = (s.X + .1) % .2 - .1
    nail = np.clip(1 - np.hypot(x, s.Y - .035) / .013, 0, 1)
    H = .008 * step(.0, .008, e) + .0012 * a + .0016 * b + .009 * np.sqrt(nail)
    c = mix(lin('#2c2a29'), lin('#5b3b27'), np.clip(.25 + .3 * b, 0, .8)[..., None]) * (1 + .15 * a + .9 * nail)[..., None]
    return s, H, c, np.full(a.shape, .55, np.float32)


def loose(seed=56):
    """The ends of six logs, and eight shakes that lie or hang by themselves."""
    s = strip(.55, seed)
    r, X, Y = s.rng, s.X, s.Y
    lump, soft_, fine = s.noise(24, 24, 1.6), s.noise(9, 9, 2.0), s.noise(120, 120, .8)
    H, c, rough = np.full(X.shape, -.03, np.float32), np.tile(DEEP * .5, X.shape + (1,)).astype(np.float32), np.full(X.shape, .9, np.float32)
    for k, (cx, cy) in enumerate(ENDS):
        ex, ey = X - cx + .012 * (r.random() - .5), Y - cy + .012 * (r.random() - .5)
        q, w = np.hypot(X - cx, Y - cy), np.arctan2(ey, ex)
        d = np.hypot(ex, ey) * (1 + .045 * np.cos(w * 2 + r.random() * 6) + .03 * np.cos(w * 3 + r.random() * 6)) + .0022 * soft_
        rings = (np.sin(d * 300 + 1.6 * np.sin(d * 60)) * .5 + .5) ** 1.6
        h = .0030 * rings + .0006 * fine + .0022 * lump - .012 * (q / .16) ** 4 + .010 * (ex * (r.random() - .5) + ey * (r.random() - .5)) * 5
        star = np.zeros_like(d)
        for _ in range(int(r.integers(4, 8))):  # it split from the heart outwards
            a0, wide, far, near = r.random() * math_tau, .0035 + .008 * r.random() ** 2, .07 + .09 * r.random(), .06 * r.random() ** 2
            t = ex * np.cos(a0) + ey * np.sin(a0)
            o = np.abs(-ex * np.sin(a0) + ey * np.cos(a0) + .003 * np.sin(t * 60 + a0 * 9))
            star = np.maximum(star, np.clip(1 - o / np.maximum(wide * np.clip((t - near) / .05, 0, 1) * np.clip((far - t) / .05 + .35, 0, 1), 1e-5), 0, 1) * (t > near) * (t < far + .02))
        h = h - star * .022
        cc = mix(lin('#a98459'), lin('#6b4d31'), np.clip(rings * .95 + .14 * lump, 0, 1)[..., None]) * (1 + .05 * fine)[..., None]
        cc = mix(cc, SILVER * (.95 - .45 * rings)[..., None], (np.clip(.30 + .22 * soft_, 0, .7))[..., None])
        cc = mix(cc, BARK * .8, (step(.137, .148, d))[..., None])
        cc = mix(cc, DEEP * .8, (.55 * step(.03, 0, d))[..., None])
        cc = mix(cc, CRACK, np.clip(star * 1.4, 0, 1)[..., None])
        win = q < .162
        H, c = np.where(win, h, H), np.where(win[..., None], cc, c)
    F, G = s.noise(70, 2.2, 1.5), s.noise(190, 7, 1.0)
    for k, (x0, w) in enumerate(SHAKES):
        u = X - x0
        win = (u > -.008) & (u < w + .008)
        side = np.minimum(u, w - u) - .003
        end = Y - .012 - .010 * s.line(9)[None] - .008 * r.random() * np.sin(u * 40)
        h = .0032 * F + .0012 * G + (u / w - .5) ** 2 * .03 * (r.random() - .4) - np.clip(1 - end / .02, 0, 1) ** 2 * .012 - np.clip(1 - side / .012, 0, 1) ** 2 * .008
        cc = mix(PALE, WARM, .5 + .4 * (r.random() - .5)) * (.62 + .42 * r.random()) * (1 + .15 * np.clip(F, -2, 2) + .08 * np.clip(G, -2, 2))[..., None]
        cc = mix(cc, lin('#66625d') * .85, .60 + .3 * r.random())
        cc = mix(cc, DEEP * .8, (.5 * np.exp(-np.clip(end, 0, 1) / .03))[..., None])
        for _ in range(3):
            cx, ln = r.random() * w, .12 + .3 * r.random()
            cr = np.clip(1 - np.abs(u - cx - .003 * s.take(soft_, X * 0 + k, Y * 2)) / np.maximum((.002 + .003 * r.random()) * np.clip(1 - Y / ln, 0, 1) ** .6, 1e-5), 0, 1) * (Y < ln)
            h, cc = h - cr * .015, mix(cc, CRACK, (cr * .9)[..., None])
        moss = step(.2, .7, soft_ * .6 + .3 * lump + np.exp(-Y / .12) * .9 - .9 + .5 * (k % 2))
        h = h + moss * (.006 + .003 * lump)
        cc = mix(cc, mix(MOSS, MOSS2, np.clip(.4 + .3 * lump, 0, 1)[..., None]), (moss * .92)[..., None])
        H, c = np.where(win, h, H), np.where(win[..., None], cc, c)
    # linen in soft folds, and geraniums over the edge of their box
    (x0, w), (x1, w1) = CLOTH, BLOOM
    u, win = (X - x0) / w, (X > x0 - .01) & (X < x0 + w + .01)
    f = u * 4.6 + .16 * np.sin(Y * 7) + .10 * s.take(soft_, X * .4, Y * .3)
    fold = .5 + .5 * np.cos(f * math_tau)
    small = .5 + .5 * np.cos(f * 2.3 * math_tau + 1)
    h = .030 * fold ** 1.3 + .006 * small + .0005 * fine
    cc = lin('#cfc6b2') * ((.30 + .62 * fold + .10 * small) * (1 + .04 * fine) * mix(.75, 1.0, step(0, .3, Y)))[..., None]
    hem = np.clip(1 - np.abs(Y - .035) / .003, 0, 1)
    h, cc = h - hem * .003, cc * (1 - .35 * hem)[..., None]
    H, c = np.where(win, h, H), np.where(win[..., None], cc, c)
    win = (X > x1 - .01) & (X < x1 + w1 + .01)
    h, cc = np.full(X.shape, -.04, np.float32), np.tile(lin('#141c0c'), X.shape + (1,)).astype(np.float32)
    for i in range(560):  # leaves, then blooms
        px, py, bloom = x1 + w1 * r.random(), .55 * r.random(), i > 490
        z0, a = (.030 if bloom else .020 * i / 470) + .008 * r.random(), r.random() * math_tau
        R = (.019 + .009 * r.random()) if bloom else (.013 + .011 * r.random())
        dx, dy = X - px, Y - py
        q, g = np.hypot(dx, dy) / R, np.arctan2(dy, dx) + a
        if bloom:  # a ball of small flowers
            o = q + .10 * np.cos(g * 7)
            petal = .5 + .5 * np.sin(dx * 760 + a * 9) * np.sin(dy * 760 + a * 5)
            hh = z0 + .022 * np.sqrt(np.clip(1 - o * o, 0, 1)) + .004 * petal
            k = mix(lin('#6d1512'), lin('#c23a30') if i % 4 else lin('#d8948c'), np.clip(.25 + .5 * petal + .4 * dy / R, 0, 1)[..., None])
        else:
            o = q * (1.12 + .12 * np.cos(g * 5))
            vein = np.abs(np.sin(g * 2.5))
            hh = z0 + .006 * (1 - o * o) - .003 * step(.25, .0, vein) + dy * .12
            k = mix(lin('#22380f'), lin('#587a30'), np.clip(.20 + .60 * r.random() + 12 * dy, 0, 1)[..., None]) * (1 - .25 * step(.2, 0, vein))[..., None]
        on = (o < 1) & (hh > h) & win
        h, cc = np.where(on, hh, h), np.where(on[..., None], k, cc)
    H, c = np.where(win, h, H), np.where(win[..., None], cc, c)
    return s, H, c, rough


CLOTH, BLOOM = (3.08, .42), (3.55, .42)  # (left, wide)
math_tau = 2 * np.pi


def profile(rows):
    """The outline that the model of a wall has (log_house.py lays its corners there): [(height, how far out)] through one storey, from 0 to its top."""
    out = []
    for mid, girth in rows:
        for t, d in PROFILE:
            out.append((mid + t * girth, d * girth))
    out.sort()
    return [p for p in out if -1e-6 <= p[0] < STOREY] if out[0][0] >= 0 else sorted(((y % STOREY), d) for y, d in out)


PROFILE = [(-.46, .36), (-.19, .545), (.19, .545), (.46, .36)]  # (height, depth) of the corners of a log, in girths


def turned(n, s, rows):
    """The lean of a wall's sheet, seen from the model's own soft corners, which carry the round of the logs."""
    P = profile(rows)
    y, d = np.array([p[0] for p in P]), np.array([p[1] for p in P])
    y3, d3 = np.concatenate([y - STOREY, y, y + STOREY]), np.concatenate([d, d, d])
    f = np.stack([-(d3[1:] - d3[:-1]), y3[1:] - y3[:-1]], 1)  # (up, out) of each strip
    f /= np.linalg.norm(f, axis=1, keepdims=True)
    v = f[1:] + f[:-1]
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    up, out = np.interp(s.y, y3[1:-1], v[:, 0]), np.interp(s.y, y3[1:-1], v[:, 1])
    l = np.hypot(up, out)
    up, out = (up / l)[:, None], (out / l)[:, None]
    m = np.stack([n[..., 0], n[..., 1] * out - n[..., 2] * up, n[..., 1] * up + n[..., 2] * out], -1)
    m[..., 2] = np.maximum(m[..., 2], .22)
    return m / np.linalg.norm(m, axis=-1, keepdims=True)


def finish(s, H, rgb, rough, name, rows=None):
    open_ = s.open_(H)
    worn = np.clip((H - s.blur(H, .010)) * 55, 0, .30)
    rgb = rgb * (1 + worn)[..., None] * mix(.42, 1.0, open_)[..., None]
    n = s.lean(H)
    if name == 'wall_b':
        rgb = rgb * np.clip(1.10 + .85 * s.blur(n[..., 1], .004), .28, 1.75)[..., None]  # no sun falls on this side: the round of the logs is painted in
    out = pack(n if rows is None else turned(n, s, rows), rough, .25 + .75 * open_, rgb, SCALE)
    look = next((a[7:] for a in sys.argv if a.startswith('--look=')), None)
    if look:
        from PIL import Image
        os.makedirs(look, exist_ok=True)
        flat = pack(n, rough, .25 + .75 * open_, rgb, SCALE)
        Image.fromarray(show(*flat)).save(os.path.join(look, name + '.png'))
    return out


def stacked(parts):
    """Sheets above each other, the first at the bottom."""
    done = [finish(*p) for p in parts][::-1]
    return np.concatenate([a for a, _ in done]), np.concatenate([b for _, b in done])


def measured(parts):
    """Keeps how far the stones stand out, 32 numbers to a unit, for the models of the footing and the chimney."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'log_stones.npz')
    small = {}
    for s, H, _, _, name in parts:
        k = s.pw // 128
        small[name] = H.reshape(s.ph // k, k, 128, k).mean((1, 3))[::-1].astype(np.float16)  # (from below)
    np.savez_compressed(here, **small)
    return parts


LAYERS = {
    'wall_a': lambda: finish(*wall(ROWS_A, 11), 'wall_a', ROWS_A),
    'wall_b': lambda: finish(*wall(ROWS_B, 12), 'wall_b', ROWS_B),
    'roof': lambda: finish(*roof(), 'roof'),
    'stone': lambda: stacked(measured([(*footing(), 'footing'), (*stack(), 'stack'), (*rock(), 'rock')])),
    'trim': lambda: stacked([(*bark(), 'bark'), (*iron(), 'iron'), (*boards(), 'boards'), (*beam(.20, 57), 'beam_a'), (*beam(.20, 58), 'beam_b'), (*beam(.20, 59), 'beam_c'), (*loose(), 'loose')]),
}

if __name__ == '__main__':
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')
    keep = os.path.join(here, 'build', 'world3d', 'kit', 'faces')
    os.makedirs(keep, exist_ok=True)
    want = [a for a in sys.argv[1:] if not a.startswith('--')] or list(LAYERS)
    kids = []
    for w in want:  # each on a core of its own
        pid = os.fork()
        if not pid:
            alb, nrm = LAYERS[w]()
            np.savez(os.path.join(keep, 'log_%s.npz' % w), alb=(alb * 255 + .5).astype(np.uint8), nrm=(np.clip(nrm, 0, 1) * 255 + .5).astype(np.uint8))
            os._exit(0)
        kids.append(pid)
        if len(kids) >= 3:
            os.waitpid(kids.pop(0), 0)
    for k in kids:
        os.waitpid(k, 0)
    files = [os.path.join(keep, 'log_%s.npz' % w) for w in LAYERS]
    if all(map(os.path.isfile, files)):
        from PIL import Image
        got = [np.load(f) for f in files]
        lib = os.path.join(here, 'assets', 'world3d', 'library')
        Image.fromarray(np.concatenate([g['alb'] for g in got])).save(os.path.join(lib, 'kit_log_albedo.png'))
        Image.fromarray(np.concatenate([g['nrm'] for g in got]), 'RGBA').save(os.path.join(lib, 'kit_log_nrm.png'))
        print('kit_log: %d layers' % len(got))
