"""The skunk of the owner's own logo (assets/ui/skunk_season_logo.png, the splash screen) as outlines for the bandits' flag, without its words, ring and hooks.
  python3 tools/world3d/pieces/skunk_outline.py      -> tools/world3d/pieces/skunk.json {"black": [[outer, hole, ...], ...], "body": [...]}, x to the right, y up, 1 wide
Needs numpy, scipy and pillow."""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))


def rings(mask):
    """Closed lines round a mask, along its pixels' rims: outer ones one way, holes the other."""
    m = np.pad(mask, 1).astype(int)
    to = {}
    for y, x in zip(*np.nonzero(m)):
        for ok, a, b in ((m[y - 1, x], (x, y), (x + 1, y)), (m[y, x + 1], (x + 1, y), (x + 1, y + 1)), (m[y + 1, x], (x + 1, y + 1), (x, y + 1)), (m[y, x - 1], (x, y + 1), (x, y))):
            if not ok:
                to.setdefault(a, []).append(b)
    out = []
    while to:
        a = next(iter(to)); line = [a]
        while True:
            n = to[a].pop()
            if not to[a]:
                del to[a]
            if n == line[0]:
                break
            line.append(n); a = n
        out.append(np.array(line, float) - 1)
    return out


def thin(p, off):
    """Douglas and Peucker on a closed line."""
    def go(q):
        if len(q) < 3:
            return q
        d = q[-1] - q[0]; l = np.hypot(*d)
        far = np.abs(d[0] * (q[:, 1] - q[0, 1]) - d[1] * (q[:, 0] - q[0, 0])) / l if l else np.hypot(*(q - q[0]).T)
        k = int(far.argmax())
        return np.vstack([go(q[:k + 1])[:-1], go(q[k:])]) if far[k] > off else q[[0, -1]]
    k = len(p) // 2
    return np.vstack([go(p[:k + 1])[:-1], go(np.vstack([p[k:], p[:1]]))[:-1]])


def area(p):
    return .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])


def inside(p, c):
    a, b = p, np.roll(p, -1, 0)
    cut = (a[:, 1] > c[1]) != (b[:, 1] > c[1])
    return bool((cut & (c[0] < (b[:, 0] - a[:, 0]) * (c[1] - a[:, 1]) / np.where(cut, b[:, 1] - a[:, 1], 1) + a[:, 0])).sum() % 2)


def shapes(mask, off, least):
    lines = [q for q in (thin(p, off) for p in rings(mask) if abs(area(p)) > least) if len(q) > 3]
    outer = [q for q in lines if area(q) > 0]
    hole = [q for q in lines if area(q) < 0]
    return [[o] + [h for h in hole if inside(o, h[0] + (0, .01))] for o in outer]


if __name__ == '__main__':
    a = np.array(Image.open(os.path.join(HERE, '../../../assets/ui/skunk_season_logo.png')).convert('RGB')).astype(int).sum(2) < 380
    l, n = nd.label(a)
    skunk = l == 1 + int(np.argmax([(l == i + 1).sum() for i in range(n)]))
    r = 11
    ball = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r
    body = nd.binary_fill_holes(nd.binary_closing(np.pad(skunk, 30), ball, iterations=2))[30:-30, 30:-30]
    body = nd.binary_dilation(body, ball[::1, ::1][4:-4, 4:-4])
    x0, x1 = np.nonzero(body.any(0))[0][[0, -1]]; y0, y1 = np.nonzero(body.any(1))[0][[0, -1]]
    w = float(x1 - x0 + 1)
    out = {}
    for name, m, off, least in (('black', skunk, 1.1, 40), ('body', body, 1.8, 400)):
        out[name] = [[[[round((x - x0) / w - .5, 4), round(((y0 + y1) / 2 - y) / w, 4)] for x, y in q] for q in s] for s in shapes(m, off, least)]
        print(name, [[len(q) for q in s] for s in out[name]])
    json.dump(out, open(os.path.join(HERE, 'skunk.json'), 'w'), separators=(',', ':'))
