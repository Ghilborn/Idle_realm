"""Surfaces modelled as heights in units and turned into the pictures a light needs: colour, lean, roughness, openness.
A sheet runs on into itself both ways. Used by the faces of each house style (log_faces.py ...). numpy only."""
import numpy as np


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def lin(hex_):
    c = np.array([int(hex_[k:k + 2], 16) for k in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32)


class Sheet:
    def __init__(self, wide, high, pw, ph, seed):
        """wide x high units on pw x ph points. Row 0 is the top."""
        self.wide, self.high, self.pw, self.ph = wide, high, pw, ph
        self.rng = np.random.default_rng(seed)
        self.x = ((np.arange(pw) + .5) / pw * wide).astype(np.float32)
        self.y = ((ph - .5 - np.arange(ph)) / ph * high).astype(np.float32)
        self.X, self.Y = np.meshgrid(self.x, self.y)
        self.kx = np.fft.rfftfreq(pw, wide / pw)[None]  # waves to a unit
        self.ky = np.fft.fftfreq(ph, high / ph)[:, None]

    def noise(self, fx, fy, fall=2.0, seed=None):
        """Seamless noise, spread 1, whose finest marks are about 1/fx by 1/fy units."""
        r = self.rng if seed is None else np.random.default_rng(seed)
        q = np.sqrt((self.kx / fx) ** 2 + (self.ky / fy) ** 2)
        s = np.fft.rfft2(r.standard_normal((self.ph, self.pw)).astype(np.float32))
        s = s * (np.exp(-q * q * .7) * np.maximum(q, .04) ** (1 - fall / 2) if fall else np.exp(-q * q * .7))
        s[0, 0] = 0
        a = np.fft.irfft2(s, (self.ph, self.pw)).astype(np.float32)
        return a / a.std()

    def line(self, f, seed=None):
        """Seamless 1D noise along x."""
        r = self.rng if seed is None else np.random.default_rng(seed)
        k = np.fft.rfftfreq(self.pw, self.wide / self.pw)
        s = np.fft.rfft(r.standard_normal(self.pw)) * np.exp(-(k / f) ** 2)
        s[0] = 0
        a = np.fft.irfft(s, self.pw)
        return (a / a.std()).astype(np.float32)

    def blur(self, a, by):
        """Gaussian of spread `by` units."""
        g = np.exp(-2 * np.pi ** 2 * by * by * (self.kx ** 2 + self.ky ** 2))
        if a.ndim == 3:
            return np.stack([self.blur(a[..., k], by) for k in range(a.shape[2])], -1)
        return np.fft.irfft2(np.fft.rfft2(a) * g, (self.ph, self.pw)).astype(np.float32)

    def take(self, a, x, y):
        """a at any places, linear between points, running on at the edges."""
        px, py = x / self.wide * self.pw - .5, (self.high - y) / self.high * self.ph - .5
        ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
        fx, fy = (px - ix).astype(np.float32), (py - iy).astype(np.float32)
        x0, x1, y0, y1 = ix % self.pw, (ix + 1) % self.pw, iy % self.ph, (iy + 1) % self.ph
        if a.ndim == 3:
            fx, fy = fx[..., None], fy[..., None]
        return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy

    def dx(self, x0):
        """x - x0, the short way round."""
        return (self.X - x0 + self.wide / 2) % self.wide - self.wide / 2

    def dy(self, y0):
        return (self.Y - y0 + self.high / 2) % self.high - self.high / 2

    def lean(self, h, limit=2.4):
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * (self.pw / self.wide / 2)
        gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * (self.ph / self.high / 2)
        gx, gy = np.clip(gx, -limit, limit), np.clip(gy, -limit, limit)
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def open_(self, h, spreads=((.006, 60), (.018, 26), (.05, 10), (.12, 3.5))):
        """How much of the sky a spot sees: less the deeper it lies under what stands round it."""
        c = 0
        for by, k in spreads:
            c = c + np.clip(self.blur(h, by) - h, 0, None) * k
        return np.exp(-c)


def half(a):
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def pack(n, rough, open_, rgb, times=2):
    """-> albedo (0..1, sRGB) and nrm (x, y, roughness, openness) at the final size."""
    for _ in range(times - 1):
        n, rough, open_, rgb = half(n), half(rough), half(open_), half(rgb)
    n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    rgb = np.clip(rgb, 0, 1)
    srgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - .055)
    return srgb.astype(np.float32), np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, rough, open_], -1).astype(np.float32)


def show(alb, nrm, sun=(-.35, .62, .70), sky=.62, light=1.15):
    """What it looks like in the game's daylight, roughly."""
    a = np.where(alb <= .04045, alb / 12.92, ((alb + .055) / 1.055) ** 2.4)
    n = nrm[..., :2] * 2 - 1
    n = np.dstack([n, np.sqrt(np.clip(1 - (n ** 2).sum(-1), 0, 1))])
    s = np.array(sun) / np.linalg.norm(sun)
    l = np.clip(n @ s, 0, None)[..., None] * np.array((1.0, .93, .80)) * light + sky * nrm[..., 3:4] * np.array((.80, .92, 1.1)) * (.75 + .25 * n[..., 1:2])
    c = np.clip(a * l * 1.7, 0, None)
    c = c / (1 + c * .35)
    return (np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
