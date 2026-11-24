"""The 146-voxel hero models as separate assets: bald bases and hair styles that sit on them.

    import models; body = models.base("male"); hair = models.hair("tousled")
    blender -b --python models.py -- save      writes models/<name>.npz

All assets share one grid (same origin, same head position), so a hair is worn by drawing it
over a base: where both have a voxel the base wins (`worn`). npz: cells (n,3 grid index),
rgb (n,3 linear), mat, part, origin (grid index of the point between the feet), per_unit."""
import os
import sys

os.environ["HERO_S"] = "1.3"
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import numpy as np  # noqa: E402
import build as B  # noqa: E402
import hairs as HS  # noqa: E402

HAIRS = {k: v[0] for k, v in HS.STYLES.items()}                    # style -> the head it was cut for (female?)
_cache = {}


def _built(female, hair):
    k = (female, hair)
    if k not in _cache:
        _cache[k] = B.build(female, False, (lambda m, f: HS.STYLES[hair][1](m)) if hair else None)
    return _cache[k]


def base(who):
    return _built(who == "female", False)


def hair(style):
    """Only the hair (and its tie): nothing of the head it was cut on."""
    src = _built(HAIRS[style], style)
    m = B.Model(HAIRS[style])
    k = np.isin(src.mat, (B.HAIR, B.TIE))
    m.mat[k], m.part[k] = src.mat[k], src.part[k]
    m.rgb = np.where(k[..., None], src.rgb, 0)
    return m


def worn(body, h):
    """The hair's voxels that show on this base."""
    m = B.Model(h.f)
    k = (h.mat > 0) & (body.mat == 0)
    m.mat[k], m.part[k] = h.mat[k], h.part[k]
    m.rgb = np.where(k[..., None], h.rgb, 0)
    return m


def save(name, m):
    c = np.argwhere(m.mat > 0)
    i = tuple(c.T)
    os.makedirs(os.path.join(D, "models"), exist_ok=True)
    np.savez_compressed(os.path.join(D, "models", name + ".npz"), cells=c.astype(np.int16), rgb=m.rgb[i].astype(np.float32),
                        mat=m.mat[i], part=m.part[i], parts=np.array(B.PARTS), origin=np.array((B.NX, B.NY, 0)), per_unit=B.S)
    print("SAVED", name, len(c))


if __name__ == "__main__" and "save" in sys.argv:
    for w in ("male", "female"):
        save("base_" + w, base(w))
    for s in HAIRS:
        save("hair_" + s, hair(s))
