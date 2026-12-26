"""The owner's models: place("chair", x, h, z, turn=90) puts a light copy into the part's twin (in_furniture -> in_furniture_m)."""
import bpy, os
import numpy as np
from .core import BUILD, R, add, material
from .build import turned

FACING = {'S': 0, 'E': 90, 'N': 180, 'W': 270}
TWIN = {'models_in': '_m', 'models_out': '_o', 'models_big': '_b', 'models_fine': '_f'}
_have = {}


def _load(i):
    if i not in _have or _have[i][0] != id(bpy.data):
        path = os.path.join(BUILD, 'models', 'all.blend')
        if not os.path.exists(path):  # (nothing converted on this machine: the copy in git)
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models_light', 'all.blend')
        with bpy.data.libraries.load(path) as (there, here):
            if i not in there.objects:
                raise KeyError('no model "%s" in %s: run convert_models.py --all' % (i, path))
            here.objects = [i]
        ob = here.objects[0]
        me = ob.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', v)
        v = v.reshape(-1, 3)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get('uv', uv)
        _have[i] = (id(bpy.data), np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1).astype(float), [list(p.vertices) for p in me.polygons],
                    [tuple(q) for q in uv.reshape(-1, 2).tolist()], int(me.materials[0]['layer']), ob['array'])
    return _have[i]


def size(i):
    """Width, height, depth of a model with its front to the south."""
    return np.ptp(_load(i)[1], axis=0)


def place(i, x, h, z, turn=0, tint=None, scale=1.0, rx=0, rz=0):
    """turn: degrees from above, anticlockwise; 0 = the front to the street (south), or 'S', 'E', 'N', 'W'."""
    _, v, f, uv, layer, array = _load(i)
    k = R.randrange(5)
    t = tint or (1.0,) * 3
    t = tuple(round(a * (1 - k * .03), 3) for a in t)
    m = material('%s_%d_%s' % (array, layer, '%02x%02x%02x' % tuple(int(min(a, 2) * 127) for a in t)), layer, t, array, 4 if array in ('models_big', 'models_fine') else 8, .75)
    v = v * scale @ turned(FACING.get(turn, turn), rx, rz).T + np.array((x, h, z))
    add(v, f, uv, m, True, TWIN[array])
