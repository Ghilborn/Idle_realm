#!/usr/bin/env python3
"""The sun inside the opened rooms of a finished set: where it gets in, seen from every pixel of the stored light (S2-32, after S2-33).

The rooms were approved with a live sun: it came over the cut walls from the upper left, the far walls kept nothing out, and everything in the
room threw its shadow. The live sun now stands in the south-west for the streets, so the rooms carry that light with them. This sends rays from
every pixel of the rooms towards the old sun, past the same things that threw shadows then, and writes the result into the third colour of
NAME_b.png and NAME_m.png (the mirrored placement: the sun stands on the diagonal, so it is the same). build_set.py runs it after each bake.

  VENV/bin/python tools/world3d/room_sun.py tavern_hearth [front back]     about half a minute for a plan
"""
import json
import os
import struct
import sys
import zlib

import bpy  # (mathutils comes with it)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SUN = np.array([.4504, -.7707, .4504]) / np.linalg.norm([.4504, -.7707, .4504])  # the way its rays go: setkit/core.py, set_lit.gdshader BAKED_SUN
OFF = .045  # a ray starts this far above its surface: the joints between boards and planks hold no shadow of their own, as with the live sun
SOFT = .022  # half the width of a shadow's soft edge
RAYS = 7
JOBS = 4


def picture(path):
    """A PNG's bytes, the top row first, without any change of colour. (Blender reads it: its Python has no Pillow everywhere.)"""
    im = bpy.data.images.load(path)
    im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'NONE'
    a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
    im.pixels.foreach_get(a)
    a = (a.reshape(im.size[1], im.size[0], im.channels)[::-1, :, :3] * 255 + .5).astype(np.uint8)
    bpy.data.images.remove(im)
    return a


def keep(path, a):
    """Writes bytes, height x width x 3, as a PNG."""
    chunk = lambda kind, d: struct.pack('>I', len(d)) + kind + d + struct.pack('>I', zlib.crc32(kind + d))
    rows = np.concatenate([np.zeros((a.shape[0], 1), np.uint8), a.reshape(a.shape[0], -1)], 1).tobytes()
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', a.shape[1], a.shape[0], 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


def models(path):
    """The parts of a glb: name -> (corners of the triangles, their normals, their places in the stored light), each (n, 3, .)."""
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j, data = json.loads(b[20:20 + n]), b[28 + n:]
    kinds = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def read(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        return np.frombuffer(data, kinds[a['componentType']], a['count'] * wide, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
    out = {}
    for node in j['nodes']:
        if 'mesh' in node:
            p, q, r = [], [], []
            for m in j['meshes'][node['mesh']]['primitives']:
                i, a = read(m['indices']).ravel().astype(int), m['attributes']
                p.append(read(a['POSITION'])[i]), q.append(read(a['NORMAL'])[i]), r.append(read(a['TEXCOORD_1'])[i])
            shift = np.array(node.get('translation', (0, 0, 0)))
            out[node['name']] = (np.concatenate(p).reshape(-1, 3, 3) + shift, np.concatenate(q).reshape(-1, 3, 3), np.concatenate(r).reshape(-1, 3, 2))
    return out


def pixels(tris, size):
    """Every pixel of the stored light that belongs to these triangles, or lies up to 2 pixels beside one -> (its index, place, normal)."""
    near = np.full(size * size, 9.0)
    place, turn = np.zeros((size * size, 3)), np.zeros((size * size, 3))
    for p, n, uv in zip(*tris):
        t = uv * size - .5
        lo, hi = np.floor(t.min(0) - 2).astype(int), np.ceil(t.max(0) + 2).astype(int)
        x, y = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], size - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], size - 1) + 1))
        x, y = x.ravel(), y.ravel()
        a, b, c = t
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9 or not len(x):
            continue
        w1 = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
        w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
        w = np.clip(np.stack([1 - w1 - w2, w1, w2], 1), 0, 1)
        w /= w.sum(1, keepdims=True)
        at = w @ t
        d = np.hypot(at[:, 0] - x, at[:, 1] - y)
        k = y * size + x
        ok = (d < 2.2) & (d < near[k])
        k, w = k[ok], w[ok]
        near[k], place[k], turn[k] = d[ok], w @ p, w @ n
    k = np.flatnonzero(near < 9)
    turn = turn[k] / np.linalg.norm(turn[k], axis=1, keepdims=True).clip(1e-6)
    return k, place[k], turn


def reach(tree, place, turn):
    """How much of the sun gets to each place, 0 to 1."""
    to = Vector(-SUN)
    u = np.cross(SUN, (0, 1, 0))
    u /= np.linalg.norm(u)
    v = np.cross(SUN, u)
    ring = [(0, 0)] + [(np.cos(a), np.sin(a)) for a in np.arange(RAYS - 1) * 2 * np.pi / (RAYS - 1)]
    out = np.zeros(len(place))
    start = place + turn * OFF
    for a, b in ring:
        for i, s in enumerate((start + (u * a + v * b) * SOFT).tolist()):
            if tree.ray_cast(s, to)[0] is None:
                out[i] += 1
    return np.clip((out / RAYS - .22) / .56, 0, 1)  # (the thin streaks through the gaps of a table's planks stay out, as in the live sun's shadow)


def one(folder, name):
    parts = models(os.path.join(folder, name + '.glb'))
    stands = {k: t for k, t in parts.items() if not k.startswith(('front', 'roof', 'up_'))}  # what is there while the room is open: SetNode.goal
    p = np.concatenate([t[0] for t in stands.values()])
    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    p = p[face @ -SUN > 1e-9]  # a shadow map holds only the faces that look at the light: the far walls show it their backs
    tree = BVHTree.FromPolygons(p.reshape(-1, 3).tolist(), np.arange(len(p) * 3).reshape(-1, 3).tolist(), epsilon=0.0)
    rooms = [np.concatenate(x) for x in zip(*(t for k, t in stands.items() if k.startswith(('in_', 'up_in_')) or k == 'stub'))]
    info = json.load(open(os.path.join(folder, name + '.json')))
    path = os.path.join(folder, name + '_b.png')
    light = picture(path)
    size = light.shape[0]
    k, place, turn = pixels(rooms, size)
    got = np.zeros(len(k))
    if not hasattr(os, 'fork'):  # (Windows: one after the other)
        got[:] = reach(tree, place, turn)
    else:
        ends = []
        for part in range(JOBS):
            r, w = os.pipe()
            if os.fork() == 0:
                os.close(r)
                with os.fdopen(w, 'wb') as f:
                    f.write(reach(tree, place[part::JOBS], turn[part::JOBS]).astype(np.float32).tobytes())
                os._exit(0)
            os.close(w)
            ends.append(r)
        for part, r in enumerate(ends):
            with os.fdopen(r, 'rb') as f:
                got[part::JOBS] = np.frombuffer(f.read(), np.float32)
            os.wait()
    # stored like the rest: light that arrives, the root of it over its range. The shader divides by the angle again.
    old = info['range_b'][2] * (light[:, :, 2].ravel() / 255.0) ** 2
    old[k] = got * np.maximum(turn @ -SUN, .12)
    third = (np.sqrt(np.clip(old, 0, 1)) * 255 + .5).astype(np.uint8).reshape(size, size)
    for f, key in (('b', 'range_b'), ('m', 'range_m')):
        path = os.path.join(folder, '%s_%s.png' % (name, f))
        a = picture(path)
        a[:, :, 2] = third
        keep(path, a)
        info[key][2] = 1.0
    json.dump(info, open(os.path.join(folder, name + '.json'), 'w'))
    print('%s: %d pixels of the rooms, %.0f%% of them in the sun' % (name, len(k), 100 * got.mean()), flush=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if args:
        sid = args[0]
        where = os.path.join(ROOT, 'assets', 'world3d', 'sets', sid)
        for plan in args[1:] or ('front', 'back'):
            if os.path.isfile(os.path.join(where, '%s_%s.glb' % (sid, plan))):
                one(where, '%s_%s' % (sid, plan))
