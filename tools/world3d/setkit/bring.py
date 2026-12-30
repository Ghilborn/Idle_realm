"""bring('dr_curtain_drawn', x, h, z): a finished piece that wears the library's surfaces, cut into a set (first made for tavern_garden)."""
import os
import numpy as np
from . import core as core_
from .core import M, R, add
from .build import turned

_glb = {}


def _file(name):
    """In pieces/, else in the houses' kit (sn_shelf_cloth, sn_blades: what wears the library's surfaces)."""
    return next(p for p in (os.path.join(core_.ROOT, 'assets', 'world3d', f, name + '.glb') for f in ('pieces', 'kit')) if os.path.isfile(p))


def _read(name):
    """A finished piece of the game (assets/world3d/pieces): corners, triangles, places in its picture, layer and tint of each triangle."""
    if name not in _glb:
        import json, struct
        b = open(_file(name), 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        d, raw = json.loads(b[20:20 + n]), b[28 + n:]

        def get(i):
            a = d['accessors'][i]
            t, k = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
            v = d['bufferViews'][a['bufferView']]
            at, step = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride', 0) or np.dtype(t).itemsize * k
            q = np.stack([np.frombuffer(raw, t, k, at + step * i_) for i_ in range(a['count'])]).astype(float)
            return q / np.iinfo(t).max if a.get('normalized') else q
        V, F, T, C, m = [], [], [], [], 0
        for q in (q for me in d['meshes'] for q in me['primitives']):
            p, c_, t, i = (get(j) for j in (q['attributes']['POSITION'], q['attributes']['COLOR_0'], q['attributes']['TEXCOORD_0'], q['indices']))
            i = i.astype(int).reshape(-1, 3)
            V.append(p), F.append(i + m), C.append(c_[i[:, 0]]), T.append(t[i] * (1, -1) + (0, 1))
            m += len(p)
        V, F, T, C = np.concatenate(V), np.concatenate(F), np.concatenate(T), np.concatenate(C)
        _, first, back = np.unique(V.round(4), axis=0, return_index=True, return_inverse=True)
        F = back.ravel()[F]
        whose = np.arange(len(first))  # which corners hang together: one board, one hoop
        for _ in range(60):
            low = np.minimum.reduce([whose[F[:, k]] for k in range(3)])
            was = whose.copy()
            for k in range(3):
                np.minimum.at(whose, F[:, k], low)
            if (was == whose).all():
                break
        _glb[name] = V[first], F, T, (C[:, 3] * 64).astype(int), C[:, :3], whose[F[:, 0]]
    return _glb[name]


OF_THE_STREET = {18: ('iron', 1.5), 28: ('oak', 1.0)}  # its house layers -> what a room has


def bring(name, x, h, z, turn=0, scale=1.0, wear=None, tint=(1, 1, 1), tones=(.78, .90, 1.0, 1.08), rx=0, low=None, least=0):
    """A piece the game has already, cut into this set. wear: the surface it gets where its own picture (models_fine) cannot be used in a set:
    then every board keeps its shape, and the grain runs along it. low: nothing that stands higher (a bench without its back); least: nothing
    smaller (the potatoes in a crate, 500 specks in the stored light)."""
    v, F, T, layer, col, whose = _read(name)
    if low or least:
        gone = np.zeros(len(v), bool)
        for k in np.unique(whose):
            i = np.unique(F[whose == k])
            gone[i] = (low and v[i, 1].max() > low) or np.ptp(v[i], axis=0).max() < least
        ok = ~gone[F[:, 0]]
        F, T, layer, col, whose = F[ok], T[ok], layer[ok], col[ok], whose[ok]
    p = v * scale @ turned(turn, rx).T + np.array((x, h, z))
    mats, uv, made, size = [], [], {}, float(np.mean(scale))
    for k in np.unique(whose):
        i = np.unique(F[whose == k])
        q = v[i] - v[i].mean(0)
        made[k] = np.linalg.eigh(q.T @ q)[1][:, ::-1], R.random(), R.random(), R.choice(tones)
    for f_, t, l, c_, k in zip(F, T, layer, col, whose):
        axes, ou, ov, tone = made[k]
        if wear:
            s = wear.tinted(*[a * b * tone for a, b in zip(wear.tint, tint)])
            n = np.cross(v[f_[1]] - v[f_[0]], v[f_[2]] - v[f_[0]])
            side = axes[:, 1] if abs(n @ axes[:, 2]) >= abs(n @ axes[:, 1]) else axes[:, 2]
            uv += [(v[j] @ axes[:, 0] * size / s.span + ou, v[j] @ side * size / s.span + ov) for j in f_]
        else:
            name_, up = OF_THE_STREET.get(l, (None, 1))
            g = [round(min(1.6, a * b * up) * 12) / 12 for a, b in zip(c_, tint)]
            s = M_of(l).tinted(*g) if not name_ else getattr(M, name_).tinted(*g)
            uv += [tuple(q) for q in t]
        mats.append(core_.material('%s%s.w' % (s.name, s.key), s.layer, s.tint, rough=core_.ROUGH.get(s.name, .8)))
    add(p, [list(f_) for f_ in F], uv, mats, True)


def M_of(layer):
    return next(getattr(M, n) for n, v in core_.LAYERS.items() if v['layer'] == layer and 'drawn' not in v)
