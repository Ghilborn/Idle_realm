"""The skins of the fish: each a picture of 1024 x 512 painted by rule (numpy), its body on top, its fins in a strip below.
Body: across = along the fish from the snout (0) to the root of the tail (1), down = round it from the back (0) to the belly. Fins: see FINS."""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
import zlib

W, H = 1024, 512
BODY = 352  # rows
FINS = {'tail': (0, 288), 'dorsal': (288, 608), 'dorsal2': (608, 736), 'anal': (736, 832), 'pec': (832, 928), 'pel': (928, 1024)}  # columns; down = from its root to its edge


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) else t
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def hexa(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Skin:
    def __init__(self, fish):
        self.fish = fish
        self.rng = np.random.default_rng(zlib.crc32(fish['id'].encode()))
        self.s = np.broadcast_to((np.arange(W) + .5) / W, (BODY, W))
        self.v = np.broadcast_to(1 - (np.arange(BODY) + .5)[:, None] / BODY, (BODY, W))  # 1 = the back, 0 = the belly
        self.th = (self.v - .5) * np.pi
        x, y = fish['shape'].at(self.s, self.th)
        self.x, self.y = x, y
        self.h = np.sin(self.th)  # -1 belly to 1 back
        self.col = np.zeros((BODY, W, 3))
        self.high = np.zeros((BODY, W))
        self.shine = np.full((BODY, W), .5)
        self.head = smooth(.012, -.012, self.s - self.gill())  # 1 on the head

    def gill(self):  # where the gill cover ends at each height: a curve that bulges to the back
        g = self.fish['gill']
        return g[0] - g[1] * ((self.h - g[2]) / 1.0) ** 2

    def noise(self, along, across, k=0):
        """soft noise, 0 to 1; sizes in pixels"""
        n = gaussian_filter(self.rng.standard_normal((BODY + 2 * 40, W)), (across, along), mode='wrap')[40:-40]
        return np.clip(.5 + n / (n.std() + 1e-9) * .2, 0, 1)

    def base(self, stops):
        """colours from the belly up: [(h, 'rrggbb'), ...]"""
        hh = self.h + (self.noise(26, 9) - .5) * .16
        ks = [a for a, _ in stops]
        cs = np.array([hexa(c) for _, c in stops])
        for i in range(3):
            self.col[..., i] = np.interp(hh, ks, cs[:, i])

    def dab(self, where, colour, much=1.0):
        self.col = mix(self.col, hexa(colour) if isinstance(colour, str) else colour, np.clip(where * much, 0, 1))

    def scales(self, rows, deep=.30, edge='000000', shimmer=.10, dark=.0):
        """rows: scales from belly to back; each a shield that lies over the next one behind it"""
        size_v = 1.0 / rows
        ly = self.fish['shape'].round_mid()  # how long half way round is, for body length 1
        size_s = size_v * ly * 1.02
        best_r = np.full(self.s.shape, 9.0)
        first = np.full(self.s.shape, 1e12)
        ident = np.zeros(self.s.shape)
        a = self.s / size_s
        b = self.v / size_v + (self.noise(60, 60) - .5) * .25
        # every pixel: the foremost of the shields whose round edge (towards the tail) reaches over it
        for j in (-1, 0, 1):
            row = np.floor(b) + j
            half = .5 * np.mod(row, 2)
            for i in (0, 1, 2):
                cx = np.floor(a - half) - i + half
                dx, dy = (a - cx) / 1.55, (b - row - .5) / .62
                r = np.sqrt(np.maximum(dx, 0) ** 2 + np.abs(dy) ** 2.2)
                take = (r < 1) & (dx >= 0) & (cx < first)
                first = np.where(take, cx, first)
                best_r = np.where(take, r, best_r)
                ident = np.where(take, cx * 127.1 + row * 311.7, ident)
        on = (1 - self.head) * smooth(1.0, .97, self.s)
        rim = smooth(.72, .98, best_r)
        rnd = np.modf(np.sin(ident) * 43758.5453)[0] % 1.0
        self.scale_rim, self.scale_rnd = rim * on, rnd
        self.high += on * (1 - best_r.clip(0, 1) ** 2) * deep
        self.col *= (1 + on * (rnd - .5) * shimmer * 2)[..., None]
        self.col = mix(self.col, self.col * .0 + hexa(edge), on * rim * deep)
        pale = on * smooth(.35, .05, best_r) * shimmer
        self.col = np.clip(self.col + pale[..., None] * .55, 0, 1)
        self.shine = self.shine + on * (.25 - .35 * rim)
        if dark:
            self.col = mix(self.col, self.col * .5, on * smooth(.5, .0, best_r) * dark)

    def spots(self, n, size, colour, where, much=.9, shape=1.0, ring=None, jag=.0):
        """round spots at random where where(s, h) is large; size in body lengths"""
        pts = []
        tries = 0
        while len(pts) < n and tries < n * 60:
            tries += 1
            s, v = self.rng.random(2)
            h = np.sin((v - .5) * np.pi)
            if self.rng.random() > where(s, h):
                continue
            j, i = int((1 - v) * (BODY - 1)), int(s * (W - 1))
            p = (s, self.y[j, i], v)
            if any((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < (size * 2.0) ** 2 for q in pts):
                continue
            pts.append(p)
        ly = self.fish['shape'].round_mid()
        wob = self.noise(5, 5) - .5
        for s, y, v in pts:
            r = size * self.rng.uniform(.65, 1.25)
            turn = self.rng.random() * 6.28
            ds, dv = self.s - s, (self.v - v) * ly
            d = np.sqrt((ds / shape) ** 2 + dv ** 2) / r + wob * .5
            if jag:
                d = d * (1 + jag * np.cos(4 * (np.arctan2(dv, ds) + turn)))
            if ring:
                self.dab(smooth(1.75, 1.2, d), ring, .55)
            self.dab(smooth(1.15, .75, d), colour, much)

    def line(self, curve, wide, colour, much=1.0, s0=0.0, s1=1.0):
        """curve(s) -> y; drawn along the fish"""
        d = np.abs(self.y - curve(self.s)) * np.maximum(np.abs(np.cos(self.th)), .25) ** 0
        self.dab(smooth(wide, wide * .35, d) * smooth(s0, s0 + .02, self.s) * smooth(s1, s1 - .02, self.s), colour, much)

    def lateral(self, colour, much=.5, lift=.0):
        sh = self.fish['shape']
        g = self.fish['gill'][0]
        curve = lambda s: sh.mid(s) + (sh.top(s) - sh.mid(s)) * (.16 + lift + .34 * smooth(.55, 0.0, (s - g) / (1 - g)))
        dash = .55 + .45 * np.sin(self.s * 2 * np.pi * 75)
        d = np.abs(self.y - curve(self.s))
        k = smooth(.0055, .0015, d) * (1 - self.head) * dash
        self.dab(k, colour, much)
        self.high -= k * .25

    def face(self, eye, iris='c9a545', mouth=None, lip=None, cheek=.35, pupil=.52, ring=None):
        """eye: (s, y, radius); mouth: [(s, y), ...] from the snout back"""
        sh = self.fish['shape']
        g = self.s - self.gill()
        # the gill cover: a raised plate with a shadow behind it
        self.col *= (1 - .55 * np.exp(-np.maximum(g, 0) / .010) * (g > -.002) * smooth(-.97, -.5, self.h) * smooth(.95, .55, self.h))[..., None]
        self.high += smooth(.004, -.02, g) * .55
        pre = g + self.fish['gill'][0] * .30
        self.high -= np.exp(-(pre / .006) ** 2) * .16 * smooth(-.8, -.4, self.h) * smooth(.6, .2, self.h)
        self.col *= (1 - .20 * np.exp(-(pre / .005) ** 2) * smooth(-.8, -.4, self.h) * smooth(.5, .2, self.h))[..., None]
        rough = self.noise(7, 6) - .5
        self.col = np.clip(self.col * (1 + rough * cheek * self.head)[..., None], 0, 1)
        self.shine += self.head * .18
        if mouth is not None:
            m = np.array(mouth)
            d = np.full(self.s.shape, 9.0)
            for a, b in zip(m[:-1], m[1:]):
                e = b - a
                t = np.clip(((self.s - a[0]) * e[0] + (self.y - a[1]) * e[1]) / (e @ e), 0, 1)
                d = np.minimum(d, np.hypot(self.s - a[0] - t * e[0], self.y - a[1] - t * e[1]))
            if lip:
                self.dab(smooth(.016, .006, d), lip, .55)
            thin = np.interp(self.s, [0, m[-1][0]], [1.0, .55])
            self.dab(smooth(.0046, .0014, d / thin), '1c120e', .88)
            self.high -= smooth(.009, .001, d) * .9
            self.high += np.exp(-((d - .012) / .005) ** 2) * .35
        es, ey, er = eye
        d = np.hypot(self.s - es, (self.y - ey)) / er
        a = np.arctan2(self.y - ey, self.s - es)
        self.col *= (1 - .45 * np.exp(-((d - 1.12) / .16) ** 2))[..., None]
        ir = hexa(iris)
        streak = 1 + .22 * np.sin(a * 23) * np.sin(a * 9 + 1)
        tone = ir * (.55 + .75 * smooth(.5, .95, d))[..., None] * streak[..., None]
        if ring:
            tone = mix(tone, hexa(ring), np.exp(-((d - .62) / .08) ** 2))
        on = smooth(1.04, .96, d)
        self.col = mix(self.col, np.clip(tone, 0, 1), on)
        self.dab(smooth(pupil + .05, pupil - .05, d), '050505', 1.0)
        glint = np.hypot(self.s - es + er * .25, self.y - ey - er * .38) / er
        self.dab(smooth(.22, .10, glint), 'f4f8fa', .95)
        self.high = np.where(d < 1.1, .9 * np.sqrt(np.clip(1.21 - d * d, 0, 1)) + .2, self.high)
        self.shine = np.where(d < 1, 1.2, self.shine)
        ns, ny = es * .48, None
        # a nostril
        j = self.fish.get('nostril', (es * .55, ey + er * .15))
        dn = np.hypot(self.s - j[0], self.y - j[1])
        self.dab(smooth(.0055, .002, dn), '0c0a08', .8)

    def done(self, fins, cavity=.35):
        lit = self.high - gaussian_filter(self.high, 5)
        self.col = np.clip(self.col * (1 + lit * cavity)[..., None], 0, 1)
        out = np.zeros((H, W, 4))
        out[:BODY, :, :3] = self.col
        hang = np.modf(np.sin(np.floor(self.v * 26) * 12.9) * 43758.5)[0]  # the last scales lie ragged on the tail
        out[:BODY, :, 3] = smooth(1.004, .992, self.s + .020 * np.abs(hang) + .030 * np.abs(self.h) ** 2)
        high = np.zeros((H, W))
        high[:BODY] = self.high
        shine = np.full((H, W), .45)
        shine[:BODY] = np.clip(self.shine, 0, 1.3)
        for k, (a, b) in FINS.items():
            if k not in fins:
                out[BODY:, a:b, :3] = self.col[BODY // 3].mean(0)
                out[BODY:, a:b, 3] = 1
                continue
            flesh = None
            if k == 'tail':  # (from the upper tip, 0, to the lower)
                rows = np.linspace(BODY * .12, BODY * .86, b - a).astype(int)
                flesh = gaussian_filter(self.col[:, int(W * .93):int(W * .97)].mean(1), (6, 0))[rows][None]
            elif k in ('dorsal', 'dorsal2', 'anal'):
                flesh = self.col[(6 if k != 'anal' else BODY - 30), int(W * .6):int(W * .8)].mean(0)
            c, al, hi = self.fin(b - a, flesh=flesh, **fins[k])
            out[BODY:, a:b, :3], out[BODY:, a:b, 3], high[BODY:, a:b] = c, al, hi
        return out, high, shine

    def fin(self, wide, root, edge, rays=18, ray='', spiny=0.0, spots=None, band=None, tip=None, clear=.0, ragged=.03, dark_ray=.30, blotch=None, flesh=None):
        """across = along its root from the front (0) to the back; down = from its root to its edge. spiny: how deep the skin dips between the spines"""
        n = H - BODY
        a = np.broadcast_to((np.arange(wide) + .5) / wide, (n, wide))
        r = np.broadcast_to((np.arange(n) + .5)[:, None] / n, (n, wide))
        rng = self.rng
        col = mix(np.broadcast_to(hexa(root), (n, wide, 3)), hexa(edge), smooth(.05, .9, r))
        if flesh is not None:  # the flesh of its body runs out on the fin
            col = mix(col, flesh, smooth(.22, .03, r + .05 * np.abs(np.sin(a * rays * np.pi))) * .85)
        k = a * rays
        f = np.abs(np.modf(k)[0] - .5) * 2  # 1 on a ray, 0 between two
        fork = np.abs(np.modf(k * 2 + .5)[0] - .5) * 2
        on = smooth(.62, .95, f) * (1 - .4 * r) + smooth(.72, .97, fork) * smooth(.4, .65, r) * .55
        tone = hexa(ray) if ray else None
        col = mix(col, tone if ray else col * (1 - dark_ray * 1.6), np.clip(on, 0, 1) * (.75 if ray else .8))
        col = col * (1 + .10 * np.sin(r * 90 + np.floor(k) * 2.1) * on)[..., None]  # (their joints)
        n1 = gaussian_filter(rng.standard_normal((n, wide)), 5)
        col = col * (1 + n1 / n1.std() * .05)[..., None]
        if band:  # [colour, from, to, how much]
            for b in band:
                col = mix(col, hexa(b[0]), smooth(b[1] - .05, b[1] + .05, r + n1 / n1.std() * .02) * smooth(b[2] + .05, b[2] - .05, r) * b[3])
        if spots:  # [colour, how many, size, how much]
            for _ in range(spots[1]):
                ca, cr = rng.random(), rng.uniform(.08, .92)
                d = np.hypot((a - ca) * wide, (r - cr) * n * .8) / (spots[2] * rng.uniform(.7, 1.3))
                col = mix(col, hexa(spots[0]), smooth(1.2, .7, d) * spots[3])
        if blotch:  # [colour, a, r, ra, rr, how much]
            d = np.hypot((a - blotch[1]) / blotch[3], (r - blotch[2]) / blotch[4])
            col = mix(col, hexa(blotch[0]), smooth(1.1, .6, d + n1 / n1.std() * .08) * blotch[5])
        if tip:
            col = mix(col, hexa(tip), smooth(.80, .97, r))
        dips = spiny * (1 - f ** 1.5) if spiny else ragged * (1 - f) + ragged * .7 * (1 - fork)
        alpha = smooth(-.012, .012, 1 - dips - r - .012)
        high = on * .6
        return np.clip(col, 0, 1), alpha * (1 - clear * (1 - on) * smooth(.1, .7, r)), high
