"""Minimal glTF 2.0 (.glb / .gltf) animation sampler in numpy: node world matrices of any clip at any time, in the file's
own space (Y up, the character facing +Z) or converted to Blender's (Z up, facing -Y). No Blender import, so no guessed bone
axes: every node keeps the exact frame its author gave it (a KayKit handslot's +Y is the weapon's handle).
"""
import json, struct, os
import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
# glTF (x, y, z) -> Blender (x, -z, y)
G2B = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.float64)


def _load(path):
    if path.endswith('.glb'):
        with open(path, 'rb') as f:
            f.read(12)
            n, _ = struct.unpack('<I4s', f.read(8)); j = json.loads(f.read(n))
            n2, _ = struct.unpack('<I4s', f.read(8)); bin_ = f.read(n2)
        return j, [bin_]
    j = json.load(open(path))
    d = os.path.dirname(path)
    return j, [open(os.path.join(d, b['uri']), 'rb').read() for b in j['buffers']]


def quat_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = float(np.dot(a, b))
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        r = a + t * (b - a)
        return r / np.linalg.norm(r)
    th = np.arccos(d)
    return (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.sin(th)


class Gltf:
    def __init__(self, path):
        self.j, self.bufs = _load(path)
        j = self.j
        self.names = [n.get('name', 'node%d' % i) for i, n in enumerate(j['nodes'])]
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.parent = {}
        for i, n in enumerate(j['nodes']):
            for c in n.get('children', []):
                self.parent[c] = i
        self.anims = {a.get('name', 'anim%d' % k): a for k, a in enumerate(j.get('animations', []))}

    def acc(self, i):
        a = self.j['accessors'][i]
        bv = self.j['bufferViews'][a['bufferView']]
        buf = self.bufs[bv.get('buffer', 0)]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = np.dtype(CT[a['componentType']]); nc = NC[a['type']]
        stride = bv.get('byteStride', 0) or dt.itemsize * nc
        raw = np.frombuffer(buf, dtype=np.uint8, count=stride * (a['count'] - 1) + dt.itemsize * nc, offset=off)
        out = np.lib.stride_tricks.as_strided(raw.view(dt) if stride % dt.itemsize == 0 and False else np.frombuffer(raw.tobytes(), dtype=np.uint8),
                                              shape=(a['count'], dt.itemsize * nc), strides=(stride, 1))
        v = np.frombuffer(np.ascontiguousarray(out).tobytes(), dtype=dt).reshape(a['count'], nc).astype(np.float64)
        if a.get('normalized'):
            v = v / float(np.iinfo(dt).max)
        return v

    def duration(self, clip):
        a = self.anims[clip]
        return max(self.j['accessors'][s['input']]['max'][0] for s in a['samplers'])

    def rest_trs(self):
        trs = []
        for n in self.j['nodes']:
            trs.append([np.array(n.get('translation', [0, 0, 0]), float), np.array(n.get('rotation', [0, 0, 0, 1]), float),
                        np.array(n.get('scale', [1, 1, 1]), float)])
        return trs

    def sample(self, clip, t):
        """TRS of every node at time t (s) of clip (None: rest)"""
        trs = self.rest_trs()
        if clip is None:
            return trs
        a = self.anims[clip]
        cache = self.__dict__.setdefault('_cache', {})
        for ch in a['channels']:
            s = a['samplers'][ch['sampler']]
            key = (clip, ch['sampler'])
            if key not in cache:
                cache[key] = (self.acc(s['input'])[:, 0], self.acc(s['output']))
            ti, vo = cache[key]
            path = ch['target']['path']
            if path == 'weights':
                continue
            node = ch['target']['node']
            interp = s.get('interpolation', 'LINEAR')
            if interp == 'CUBICSPLINE':
                vo = vo[1::3]
            if t <= ti[0]:
                v = vo[0]
            elif t >= ti[-1]:
                v = vo[-1]
            else:
                k = int(np.searchsorted(ti, t) - 1)
                u = (t - ti[k]) / max(ti[k + 1] - ti[k], 1e-9)
                if interp == 'STEP':
                    v = vo[k]
                elif path == 'rotation':
                    v = slerp(vo[k], vo[k + 1], u)
                else:
                    v = vo[k] * (1 - u) + vo[k + 1] * u
            trs[node][{'translation': 0, 'rotation': 1, 'scale': 2}[path]] = np.array(v, float)
        return trs

    def world(self, clip, t, blender=True):
        """{node name: 4x4 world matrix} at time t (Blender space unless blender=False)"""
        trs = self.sample(clip, t)
        loc = []
        for T, R, S in trs:
            M = np.eye(4); M[:3, :3] = quat_mat(R) * S[None, :]; M[:3, 3] = T
            loc.append(M)
        W = [None] * len(loc)

        def w(i):
            if W[i] is None:
                p = self.parent.get(i)
                W[i] = loc[i] if p is None else w(p) @ loc[i]
            return W[i]
        out = {}
        for i, n in enumerate(self.names):
            M = w(i)
            out[n] = G2B @ M if blender else M
        return out
