"""Closes the small hole in the canvas of the owner's tent (assets/world3d/pieces/st_tent.glb): a patch of nine triangles on top of it, its picture that of the
cloth round it. Nothing else of the model changes. Once:  python3 tools/world3d/fine/tent_patch.py"""
import json, os, struct
import numpy as np

F = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'assets', 'world3d', 'pieces', 'st_tent.glb')
# the cloth round the hole: place, place on the picture, normal
RING = np.array([
    [-.779, .776, .487, .398, .696, .234, .508, .821], [-.843, .775, .498, .398, .687, .30, .480, .800], [-.916, .808, .506, .402, .675, .0, .467, .857],
    [-.944, .841, .480, .408, .671, -.1, .456, .840], [-.945, .884, .461, .416, .671, -.1, .441, .850], [-.912, .917, .448, .421, .677, .0, .426, .884],
    [-.839, .911, .428, .421, .688, .259, .471, .842], [-.762, .874, .417, .417, .700, .161, .481, .855], [-.726, .835, .434, .410, .705, .105, .494, .858]])

b = open(F, 'rb').read()
jl = struct.unpack('<I', b[12:16])[0]
g = json.loads(b[20:20 + jl])
o = 20 + jl
data = bytearray(b[o + 8:o + 8 + struct.unpack('<I', b[o:o + 4])[0]])
p = g['meshes'][0]['primitives'][0]
N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
T = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def read(i):
    a, v = g['accessors'][i], g['bufferViews'][g['accessors'][i]['bufferView']]
    t, n = np.dtype(T[a['componentType']]), N[a['type']]
    return np.ndarray((a['count'], n), t, bytes(data), v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', n * t.itemsize), t.itemsize)).copy()


def put(i, x):
    a = dict(g['accessors'][i], bufferView=len(g['bufferViews']), count=len(x))
    a.pop('byteOffset', None)
    if 'min' in a:
        a['min'], a['max'] = x.min(0).tolist(), x.max(0).tolist()
    while len(data) % 4:
        data.append(0)
    g['bufferViews'].append({'buffer': 0, 'byteOffset': len(data), 'byteLength': x.nbytes})
    data.extend(x.tobytes())
    g['accessors'].append(a)
    return len(g['accessors']) - 1


at = {k: read(i) for k, i in p['attributes'].items()}
have = len(at['POSITION'])
assert have == 2649, 'this tent is patched already, or is another one'
ring = np.vstack([RING, RING.mean(0)])
ring[:, 5:8] /= np.linalg.norm(ring[:, 5:8], axis=1)[:, None]
ring[:, 0:3] += ring[:, 5:8] * .008
near = np.argmin(np.linalg.norm(at['POSITION'] - ring[-1, :3], axis=1))
top = np.iinfo(at['COLOR_0'].dtype).max
colour = np.tile(at['COLOR_0'][near], (len(ring), 1))
colour[:, :3] = int(.93 * top)
new = {'POSITION': ring[:, 0:3], 'NORMAL': ring[:, 5:8], 'TEXCOORD_0': ring[:, 3:5], 'COLOR_0': colour}
idx = read(p['indices'])
more = []
n = len(RING)
for i in range(n):
    t = [n, i, (i + 1) % n]
    q = ring[t, :3]
    if np.cross(q[1] - q[0], q[2] - q[0]) @ ring[n, 5:8] < 0:
        t = [t[0], t[2], t[1]]
    more += [have + k for k in t]
p['attributes'] = {k: put(p['attributes'][k], np.vstack([at[k], new[k].astype(at[k].dtype)])) for k in at}
p['indices'] = put(p['indices'], np.concatenate([idx.ravel(), np.array(more, idx.dtype)]))
while len(data) % 4:
    data.append(0)
g['buffers'][0]['byteLength'] = len(data)
j = json.dumps(g, separators=(',', ':')).encode()
j += b' ' * (-len(j) % 4)
open(F, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(data)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(data), b'BIN\0') + bytes(data))
print('patched:', len(more) // 3, 'triangles')
