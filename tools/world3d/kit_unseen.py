#!/usr/bin/env python3
"""Which triangles of each kit model nobody can see, because the model itself stands before them (jars before the back of their shelf, a beam
before the wall it lies on). The camera never turns, so for each of the four ways a model stands this can be written down once:
data/world3d/kit/unseen.json, read by KitHouse for opened houses. A model that has changed since (its md5) is drawn whole until this ran again.

  python3 tools/world3d/kit_unseen.py [only these models ...]     (needs numpy; GODOT = the engine; a few minutes)

A triangle counts as seen when one point of it lies in front in any of five views: the camera's, and that one turned a few degrees each
way, since houses squeeze and bend their pieces a little. One too small to hold a point counts as seen."""
import json
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data/world3d/kit/unseen.json')
FINE = 170.0  # points for each unit (the game shows about 45)
MOST = 1100  # points across at most
EPS = 0.012
LEAST = 60  # models with fewer triangles are not worth a line
TILT = 4.0
TO_CAMERA = np.array([0.6123724, 0.5, 0.6123724])


def views():
    right, up = np.array([.7071068, 0, -.7071068]), np.array([-.3535534, .8660254, -.3535534])
    out = []
    for a, b in ((0, 0), (TILT, 0), (-TILT, 0), (0, TILT), (0, -TILT)):
        to = TO_CAMERA + right * np.tan(np.radians(a)) + up * np.tan(np.radians(b))
        to /= np.linalg.norm(to)
        r = np.cross([0, 1, 0], to)
        r /= np.linalg.norm(r)
        out.append((r, np.cross(to, r), to))
    return out


def seen(v, tri):
    ok = np.zeros(len(tri), bool)
    for r, u, to in views():
        x, y, z = v @ r, v @ u, v @ to
        fine = min(FINE, MOST / max(np.ptp(x), np.ptp(y), 1e-3))
        x, y = (x - x.min()) * fine, (y - y.min()) * fine
        deep = np.full((int(y.max()) + 2, int(x.max()) + 2), -1e9, np.float32)
        X, Y, Z = x[tri], y[tri], z[tri]
        det = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
        face = np.nonzero(det < -1e-6)[0]  # (Godot's front goes round clockwise; the others face away)
        held = []
        for t in face:
            x0, x1 = int(X[t].min()), int(X[t].max()) + 1
            y0, y1 = int(Y[t].min()), int(Y[t].max()) + 1
            px = np.arange(x0, x1) + .5 - X[t, 0]
            py = (np.arange(y0, y1) + .5 - Y[t, 0])[:, None]
            a = (px * (Y[t, 2] - Y[t, 0]) - (X[t, 2] - X[t, 0]) * py) / det[t]
            b = ((X[t, 1] - X[t, 0]) * py - px * (Y[t, 1] - Y[t, 0])) / det[t]
            m = (a >= 0) & (b >= 0) & (a + b <= 1)
            if not m.any():
                ok[t] = True
                continue
            d = (Z[t, 0] + a * (Z[t, 1] - Z[t, 0]) + b * (Z[t, 2] - Z[t, 0])).astype(np.float32)
            box = deep[y0:y1, x0:x1]
            np.copyto(box, d, where=m & (d > box))
            held.append((t, y0, y1, x0, x1, m, d))
        for t, y0, y1, x0, x1, m, d in held:
            if not ok[t] and (m & (d >= deep[y0:y1, x0:x1] - EPS)).any():
                ok[t] = True
    return ok


def one(path):
    raw = open(path, 'rb').read()
    nv, ni = np.frombuffer(raw, np.int32, 2)
    v = np.frombuffer(raw, np.float32, nv * 3, 8).reshape(-1, 3).astype(float)
    tri = np.frombuffer(raw, np.int32, ni, 8 + nv * 12).reshape(-1, 3)
    name = os.path.basename(path)[:-4]
    if len(tri) < LEAST:
        return name, None, 0, 0
    out, gone, front = {'md5': raw[-32:].decode()}, 0, 0
    for way in range(4):  # quarter turns as KitHouse._quarter counts them
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][way]
        w = np.stack([v[:, 0] * c + v[:, 2] * s, v[:, 1], -v[:, 0] * s + v[:, 2] * c], 1)
        n = np.cross(w[tri[:, 2]] - w[tri[:, 0]], w[tri[:, 1]] - w[tri[:, 0]])
        facing = n @ TO_CAMERA >= -0.08 * np.linalg.norm(n, axis=1)  # (FrontOnly takes the others)
        gone_ = facing & ~seen(w, tri)
        quad = tri[:, 0] // 4  # (a window pane goes by its four corners in a row, set_lit.gdshader: both halves or none)
        whole = (tri // 4 == quad[:, None]).all(1)
        half = np.zeros(int(quad.max()) + 1, bool)
        half[quad[whole & facing & ~gone_]] = True
        gone_ &= ~(whole & half[quad])
        hid = np.nonzero(gone_)[0]
        out[str(way)] = hid.tolist()
        gone += len(hid)
        front += int(facing.sum())
    return name, out, gone, front


def main():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([os.environ.get('GODOT', 'godot'), '--headless', '--path', ROOT, '--script', 'res://tools/world3d/kit_unseen_dump.gd', '--', tmp],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        names = sorted(f for f in os.listdir(tmp) if not sys.argv[1:] or f[:-4] in sys.argv[1:])
        book = json.load(open(OUT)) if sys.argv[1:] and os.path.exists(OUT) else {}
        gone = front = 0
        with Pool() as pool:
            for name, got, g, f in pool.imap_unordered(one, [os.path.join(tmp, n) for n in names]):
                book.pop(name, None)
                if got and g:
                    book[name] = got
                gone, front = gone + g, front + f
    with open(OUT, 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('%s: %s' % (json.dumps(k), json.dumps(book[k], separators=(',', ':'))) for k in sorted(book)) + '\n}\n')
    print('UNSEEN OK: %d models looked at, %d of %d front triangles never seen, %.0f KB' % (len(names), gone, front, os.path.getsize(OUT) / 1024))


if __name__ == '__main__':
    main()
