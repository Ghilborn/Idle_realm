"""The picture all falling water is drawn with (shaders/world3d/fall.gdshader): assets/world3d/fx/wf_fall.png, 512 x 1024, repeats both ways.

  python3 tools/world3d/fall_textures.py [OUT.png]

Across: 4 units of the river's breadth. Down: 1.6 seconds, the later part of the fall below. Falling water tears into clumps like comets: a hard front below,
a tail that thins out above. Red: large ones, ropes of water. Green: threads. Blue: drops and lace. Needs numpy and Pillow."""
import os, sys
import numpy as np
W, H = 512, 1024
q = np.random.default_rng(8080)
f = np.fft.fftfreq(H)[:, None] * H, np.fft.fftfreq(W)[None] * W


def cloud(ax, ay, seed):
    """Noise that repeats, its waves about W/ax wide and H/ay high."""
    a = np.fft.fft2(np.random.default_rng(seed).normal(0, 1, (H, W)))
    a = np.fft.ifft2(a * np.exp(-((f[1] / ax) ** 2 + (f[0] / ay) ** 2))).real
    return a / a.std()


def comets(n, wide, long, front, bend, power=1.0, grow=1.0):
    out = np.zeros((H, W))
    for _ in range(n):
        w = np.exp(q.uniform(*np.log(wide)))
        l = np.exp(q.uniform(*np.log(long)))
        x0, y0, a = q.uniform(0, W), q.uniform(0, H), q.uniform(.35, 1) ** power
        up = np.arange(-int(front * 3), int(l * 2.6))
        k = np.where(up < 0, np.exp(-(up / front) ** 2), np.exp(-up / l) * (1 - np.clip(up / (l * 2.6), 0, 1) ** 2))
        x = x0 + bend * np.sin(up / (l * .9) + q.uniform(0, 6)) * w + up * q.normal(0, .010)
        r = int(w * 3) + 2
        for o in range(-r, r + 1):
            col = np.floor(x).astype(int) + o
            ww = w * (.45 + .55 * np.exp(-np.maximum(up, 0) / (l * grow)))
            v = a * k * np.exp(-((col - x) / ww) ** 2 * .7)
            np.add.at(out, ((y0 - up).astype(int) % H, col % W), v)
    return out


def even(a, lo=.02, hi=.985):
    a = (a - np.quantile(a, lo)) / (np.quantile(a, hi) - np.quantile(a, lo))
    return np.clip(a, 0, 1)


def warped(a, dx, dy):
    y, x = np.mgrid[0:H, 0:W]
    return a[(y + dy).round().astype(int) % H, (x + dx).round().astype(int) % W]


ropes = comets(230, (7, 26), (45, 210), 9, .35)
ropes = warped(ropes, cloud(26, 30, 1) * 1.6 + cloud(90, 60, 2) * 1.0, cloud(70, 50, 3) * 5)
threads = comets(3600, (.8, 2.6), (22, 120), 3, .5)
threads = warped(threads, cloud(40, 40, 4) * 1.2, cloud(120, 60, 5) * 3)
drops = comets(9000, (.7, 1.6), (2.5, 13), 1.6, .2, 1.6)
lace = np.abs(cloud(34, 26, 6)) ** .6
r = even(even(ropes) * (.74 + .13 * cloud(150, 60, 7)) + .16 * even(threads), .03, .985)
g = even(threads * (.55 + .8 * even(ropes)), .05, .985) ** .85
b = even(drops * (.35 + 1.1 * even(ropes)) * (.4 + .6 * even(lace)), .10, .985) ** .9
from PIL import Image
to = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'world3d', 'fx', 'wf_fall.png')
Image.fromarray((np.stack([r, g, b], -1) * 255 + .5).astype('u1')).save(to, optimize=True)
