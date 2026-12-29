#!/usr/bin/env python3
"""Reads every model file of the game: size, triangles, picture array, who uses it, and how alike the shapes are.

  <blender's python> tools/world3d/asset_scan.py OUT.json [another checkout with assets/hero3d/items]
  <blender's python> tools/world3d/asset_scan.py --near NEW.glb     the ten indoor models shaped most like it (20 s): is there one already?

Needs numpy. The list made from it: tools/world3d/asset_list.py."""
import hashlib, json, os, re, struct, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace('\\', '/')
FOLDERS = ['assets/world3d/kit', 'assets/world3d/pieces', 'assets/world3d/sets', 'assets/hero3d/items', 'assets/models']
TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def matrix(n):
    if 'matrix' in n:
        return np.array(n['matrix'], float).reshape(4, 4).T
    x, y, z, w = n.get('rotation', (0, 0, 0, 1))
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * np.array(n.get('scale', (1, 1, 1)))
    m[:3, 3] = n.get('translation', (0, 0, 0))
    return m


def read(path):
    """[corners of every triangle] (n, 3, 3) of a .glb, in its own units, or None (packed in a way this does not read)."""
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    data = b[28 + n:]

    def get(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        t, w = TYPES[a['componentType']], WIDE[a['type']]
        o, step = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride', 0)
        size = np.dtype(t).itemsize * w
        if step and step != size:
            return np.stack([np.frombuffer(data, t, w, o + k * step) for k in range(a['count'])])
        return np.frombuffer(data, t, a['count'] * w, o).reshape(-1, w)
    out = []

    def walk(i, m):
        q = j['nodes'][i]
        m = m @ matrix(q)
        if 'mesh' in q:
            for p in j['meshes'][q['mesh']]['primitives']:
                v = get(p['attributes']['POSITION']).astype(float)
                v = v @ m[:3, :3].T + m[:3, 3]
                k = get(p['indices']).reshape(-1) if 'indices' in p else np.arange(len(v))
                out.append(v[k.astype(int)].reshape(-1, 3, 3))
        for c in q.get('children', ()):
            walk(c, m)
    for i in j['scenes'][j.get('scene', 0)]['nodes']:
        walk(i, np.eye(4))
    return np.concatenate(out) if out else None


def look(t, rng):
    """What the shape is like, whatever its size and turn about the upright: how far apart its points are, and how much of it is where."""
    a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    if a.sum() < 1e-9:
        return None
    k = rng.choice(len(t), 3000, p=a / a.sum())
    r = np.sqrt(rng.random(3000)), rng.random(3000)
    p = t[k, 0] * (1 - r[0])[:, None] + t[k, 1] * (r[0] * (1 - r[1]))[:, None] + t[k, 2] * (r[0] * r[1])[:, None]
    p -= (p.min(0) + p.max(0)) / 2
    big = max(np.ptp(p, axis=0).max(), 1e-6)
    p /= big
    d = np.linalg.norm(p[:1500] - p[1500:], axis=1)
    h1 = np.histogram(d, 24, (0, 1.75))[0] / 1500
    h2 = np.histogram(p[:, 1], 16, (-.5, .5))[0] / 3000
    h3 = np.histogram(np.hypot(p[:, 0], p[:, 2]), 16, (0, .71))[0] / 3000
    return [round(float(x), 4) for x in np.concatenate([h1, h2, h3])]


def main():
    out, rng = {}, np.random.default_rng(5)
    roots = [(ROOT, FOLDERS)] + ([(sys.argv[2].replace('\\', '/'), ['assets/hero3d/items'])] if len(sys.argv) > 2 else [])
    for root, folders in roots:
        for f in folders:
            for d, _, names in os.walk(os.path.join(root, f)):
                for n in sorted(names):
                    path = os.path.relpath(os.path.join(d, n), root).replace('\\', '/')
                    if not n.endswith('.glb') or path in out:
                        continue
                    try:
                        t = read(os.path.join(root, path))
                    except Exception as e:  # (a packed file)
                        out[path] = {'id': n[:-4], 'error': str(e)[:80]}
                        continue
                    if t is None:
                        continue
                    v = t.reshape(-1, 3)
                    size = np.ptp(v, axis=0)
                    s = np.round(v - v.min(0), 3)
                    s = s[np.lexsort(s.T)]
                    out[path] = {'id': n[:-4], 'size': [round(float(x), 2) for x in size], 'low': round(float(v[:, 1].min()), 2), 'tris': len(t), 'same': hashlib.md5(s.tobytes()).hexdigest()[:12],
                                 'shape': look(t, rng), 'here': root == ROOT, 'mb': round(os.path.getsize(os.path.join(root, path)) / 1e6, 2)}
    # who uses it
    text = {}
    for f in ('data', 'scripts', 'tools/world3d/sets', 'tools/world3d/plans'):
        for d, _, names in os.walk(os.path.join(ROOT, f)):
            for n in names:
                if n.endswith(('.json', '.gd', '.py')) and not (d.endswith('pieces') and 'data' in d) and n not in ('unseen.json', 'asset_uses.json'):
                    text[os.path.relpath(os.path.join(d, n), ROOT).replace('\\', '/')] = set(re.findall(r'[A-Za-z_][A-Za-z0-9_]+', open(os.path.join(d, n), encoding='utf-8', errors='ignore').read()))
    for one in out.values():
        i = one['id']
        one['used'] = sorted(p for p, words in text.items() if i in words or (i.startswith('st_') and i[3:] in words and 'things.json' in p))
    json.dump(out, open(sys.argv[1], 'w'))
    print(len(out), 'models,', sum('error' in o for o in out.values()), 'could not be read')


def near(path):
    """Shapes only: a chest beside a box looks alike too, so look at the picture sheets as well."""
    import csv
    rng, new = np.random.default_rng(5), read(path)
    if new is None:
        sys.exit('no shape in ' + path)
    new, found = np.array(look(new, rng)), []
    known = {r['id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'docs/plans/world_rebuild/assets/interior.csv'), encoding='utf-8'))}
    for r in csv.DictReader(open(os.path.join(ROOT, 'docs/plans/world_rebuild/assets/all.csv'), encoding='utf-8')):
        p = os.path.join(ROOT, r['path'])
        if r['id'] in known and os.path.exists(p) and not os.path.samefile(p, path):
            t = read(p)
            h = look(t, rng) if t is not None else None
            if h:
                found.append((float(np.abs(np.array(h) - new).sum()), r['id']))
    for d, i in sorted(found)[:10]:
        k = known[i]
        print('%.2f  %-20s %s%s' % (d, i, k['name'], '  -> use ' + k['instead'] if k['instead'] else ''))
    print('under about 0.35 it is most likely the same thing')


near(sys.argv[2]) if sys.argv[1:2] == ['--near'] and len(sys.argv) > 2 else main()
