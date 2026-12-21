"""The bow's string and the nocked arrow in the bow weapon layer (the bow class's shoot clip).

clip_bake.py keys three empties per frame (`string_top|string_bot|arrow__<clip>__bow`, matrices of the source clip:
strings are a unit segment local +Z, scaled in z; the arrow has its nock at the origin and points along +Z). Here they
become voxel samples of the layer `bow`: the string a 1-voxel line (a thin mesh would break up at 1/168 u), the arrow
shaft, head and fletching. The bow model's own braced string is cut away while the clip has a drawn one."""
import numpy as np
import bpy, bmesh

NAMES = ("string_top", "string_bot", "arrow")
TONGS_RGB = (0.10, 0.10, 0.11)          # the smith's tongs in the left hand (hammer clip, layer smith_hammer)
STRING_RGB = (0.90, 0.88, 0.80)
# the braced string of the sized bow (voxel cells 34..38 x, |y| <= 1, |z| <= 84 at 145.89 vox/m: core.bow_no_string)
BOX_X, BOX_Y, BOX_Z = (0.230, 0.270), 0.016, 0.585
_mesh = {}


def strung(bow, on):
    """on=False: the bow without its braced string; True: as modelled"""
    full, bare = _mesh.get(bow.name) or (bow.data, None)
    if bare is None:
        bare = full.copy()
        bm = bmesh.new(); bm.from_mesh(bare)
        dead = [v for v in bm.verts if BOX_X[0] < v.co.x < BOX_X[1] and abs(v.co.y) < BOX_Y and abs(v.co.z) < BOX_Z]
        bmesh.ops.delete(bm, geom=dead, context="VERTS"); bm.to_mesh(bare); bm.free()
        _mesh[bow.name] = (full, bare)
        print("BOWPARTS string verts removed", len(full.vertices) - len(bare.vertices), flush=True)
    bow.data = full if on else bare


def _line(z0, z1, step):
    return np.arange(z0, z1 + step * 0.5, step)


def _arrow(length, step):
    """local points and colours of the arrow (core.make_arrow's measures)"""
    pts, col = [], []

    def add(p, c):
        pts.append(p); col.append(np.tile(np.array(c, np.float32), (len(p), 1)))
    a = np.arange(8) * np.pi / 4
    z = _line(0.0, length, step)
    for r in (0.0, 0.0035):
        add(np.array([(r * np.cos(t), r * np.sin(t), h) for h in z for t in (a if r else a[:1])]), (0.55, 0.42, 0.25))
    add(np.array([(r * np.cos(t), r * np.sin(t), h) for h in _line(length - 0.005, length + 0.045, step)
                  for r in _line(0.0, 0.011 * max(0.0, 1 - (h - length + 0.005) / 0.05), step) for t in a]), (0.55, 0.55, 0.60))
    for k in range(3):
        t = k * 2 * np.pi / 3
        add(np.array([(r * np.sin(t), r * np.cos(t), h) for h in _line(0.045, 0.095, step) for r in _line(0.006, 0.018, step)]), (0.85, 0.20, 0.15))
    return np.concatenate(pts), np.concatenate(col)


def samples(o, name, off, vpm, length):
    """voxel-unit samples (centred on off) and colours of the empty `o` = string_top / string_bot / arrow; None when
    the clip has it put away (the loosed arrow)"""
    M = np.array(o.matrix_world)
    if np.linalg.norm(M[:3, 0]) < 0.01:
        return None
    step = 0.3 / vpm
    if name == "tongs":          # two bars and the jaw block (anim_rebuild/smith_hammer.py; its boxes are half extents)
        boxes = [((dx, 0.18, 0.0), (0.010, 0.50, 0.012)) for dx in (-0.008, 0.008)] + [((0.0, 0.40, 0.0), (0.028, 0.06, 0.024))]
        p = np.concatenate([np.stack(np.meshgrid(*[_line(c_ - s_ / 2, c_ + s_ / 2, step) for c_, s_ in zip(c0, sz)], indexing="ij"), -1).reshape(-1, 3)
                            for c0, sz in boxes])
        c = np.tile(np.array(TONGS_RGB, np.float32), (len(p), 1))
    elif name == "arrow":
        p, c = _arrow(length, step)
    else:
        n = max(2, int(np.linalg.norm(M[:3, 2]) / step) + 1)
        p = np.zeros((n, 3)); p[:, 2] = np.linspace(0.0, 1.0, n)
        c = np.tile(np.array(STRING_RGB, np.float32), (n, 1))
    w = p @ M[:3, :3].T + M[:3, 3]
    return (w - off) * vpm, c


def make(names=NAMES):
    out = []
    for n in names:
        o = bpy.data.objects.new(n, None)
        bpy.context.scene.collection.objects.link(o); o.rotation_mode = "QUATERNION"; o.animation_data_create()
        out.append(o)
    return out
