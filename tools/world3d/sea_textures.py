"""The two pictures that the sea is made of (water.gdshader, ground.gdshader, foam_ring.gdshader), both without a seam:
  assets/world3d/fx/sea_waves.png  wind waves out of a spectrum, crests drawn sharp: R, G how steep along x and z (0.5 = level), B how high, A where a crest folds over (white caps)
  assets/world3d/fx/sea_foam.png   foam: R the wide lace that a broken wave leaves, G small bubbles, B clouds that thin it out, A long torn strips
  python3 tools/world3d/sea_textures.py"""
import os
import numpy as np
from PIL import Image
N = 512
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'world3d', 'fx')
rng = np.random.default_rng(77)


def fft_noise(shape, seed):
    r = np.random.default_rng(seed)
    kx, ky = np.meshgrid(np.fft.fftfreq(N, 1 / N), np.fft.fftfreq(N, 1 / N))
    return np.real(np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * shape(kx, ky))), kx, ky


def flat(a):  # its values spread evenly over 0..1
    o = np.argsort(a, axis=None)
    out = np.empty(a.size)
    out[o] = np.linspace(0, 1, a.size)
    return out.reshape(a.shape)


def pick(a, x, y):
    x, y = x % N, y % N
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    f, g = x - i, y - j
    i, j = i % N, j % N
    k, l = (i + 1) % N, (j + 1) % N
    return (a[j, i] * (1 - f) + a[j, k] * f) * (1 - g) + (a[l, i] * (1 - f) + a[l, k] * f) * g


def waves():
    way = np.array((.80, .60))
    peak = 5.0  # waves to one picture

    def spectrum(kx, ky):
        k = np.hypot(kx, ky) + 1e-9
        c = (kx * way[0] + ky * way[1]) / k
        s = np.exp(-1.0 * (peak / k) ** 2) / k ** 3.55 * (.10 + .90 * np.abs(c) ** 3) * np.where(k > 150, 0, 1)
        return s
    h, kx, ky = fft_noise(spectrum, 5)
    h = h / h.std()
    H = np.fft.fft2(h)
    k = np.hypot(kx, ky) + 1e-9
    dx, dy = np.real(np.fft.ifft2(-1j * kx / k * H)), np.real(np.fft.ifft2(-1j * ky / k * H))  # crests are drawn together, troughs wide
    X, Y = np.meshgrid(np.arange(N), np.arange(N))
    lam = -4.6
    fold = 1 - lam * 2 * np.pi / N * (np.real(np.fft.ifft2(kx * kx / k * H)) + np.real(np.fft.ifft2(ky * ky / k * H)))
    u, v = X.astype(float), Y.astype(float)
    for _ in range(12):
        u, v = X - lam * pick(dx, u, v), Y - lam * pick(dy, u, v)
    z = pick(h, u, v)
    cap = pick(fold, u, v)
    sx, sy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2
    cap = -cap
    m = 3.4 * np.hypot(sx, sy).std() * 1.6
    cap = np.clip((np.quantile(cap, .30) - cap) / (np.quantile(cap, .30) - np.quantile(cap, .01)), 0, 1)
    return np.stack([.5 + .5 * np.clip(sx / m, -1, 1), .5 + .5 * np.clip(sy / m, -1, 1), np.clip(.5 + z / 6, 0, 1), cap], 2)


def cells(n, seed, warp):
    """How far each place is from the wall between two bubbles, for n x n bubbles."""
    r = np.random.default_rng(seed)
    p = r.random((n, n, 2)) * .92 + .04
    Y, X = np.meshgrid((np.arange(N) + .5) / N * n, (np.arange(N) + .5) / N * n, indexing='ij')
    X, Y = X + warp[0] * n, Y + warp[1] * n
    a, b = np.full((N, N), 9.), np.full((N, N), 9.)
    i, j = np.floor(X).astype(int), np.floor(Y).astype(int)
    for oy in range(-2, 3):
        for ox in range(-2, 3):
            q = p[(j + oy) % n, (i + ox) % n]
            d = np.hypot(i + ox + q[..., 0] - X, j + oy + q[..., 1] - Y)
            b = np.where(d < a, a, np.minimum(b, d))
            a = np.minimum(a, d)
    return a, b - a


def foam():
    soft = lambda c: (lambda kx, ky: np.exp(-(np.hypot(kx, ky) / c) ** 2) * (np.hypot(kx, ky) > 0))
    w = [fft_noise(soft(c), 30 + i)[0] for i, c in enumerate((5, 5, 16, 16))]
    w = [q / q.std() for q in w]
    big = (w[0] * .022 + w[2] * .0075, w[1] * .022 + w[3] * .0075)
    cloud = flat(fft_noise(soft(4.5), 40)[0])
    grit = flat(fft_noise(lambda kx, ky: 1 / (np.hypot(kx, ky) + 3) ** 1.1, 41)[0])
    lace = np.zeros((N, N))
    for n, s, wide, much in ((9, 1, .11, 1.0), (19, 2, .13, .85), (38, 3, .17, .55)):
        _, e = cells(n, s, big)
        lace = np.maximum(lace, np.exp(-(e / (wide * (.55 + .9 * cloud))) ** 1.5) * much)
    lace = np.clip(lace * (.72 + .45 * grit), 0, 1)
    a, e = cells(64, 5, (big[0] * .5, big[1] * .5))
    small = np.clip(np.exp(-(e / .20) ** 2) * .8 + np.exp(-(a / .16) ** 2) * .5, 0, 1) * (.6 + .4 * grit)
    strips = flat(fft_noise(lambda kx, ky: np.exp(-(kx / 5) ** 2 - (ky / 26) ** 2) * (np.hypot(kx, ky) > 0), 42)[0])
    return np.stack([lace, small, cloud, strips], 2)


for name, picture in (('sea_waves', waves()), ('sea_foam', foam())):
    Image.fromarray((np.clip(picture, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, name + '.png'))
    print(name, 'done')
