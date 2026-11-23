"""blender -b --python render_hair.py -- <outdir>
Boards: bald bases, the hair assets alone, and every hair on both heads."""
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import models as M  # noqa: E402  (sets the density first)
OUT = sys.argv[sys.argv.index("--") + 1]
sys.argv = sys.argv[:sys.argv.index("--") + 1] + [OUT, "none"]     # render.py renders nobody itself
import render as R  # noqa: E402
import numpy as np  # noqa: E402

R.WHO = []
BODY = (58, 126, (480, 960))
HEAD = (101, 46, (560, 560))
body = {w: M.base(w) for w in ("male", "female")}
hairs = {h: M.hair(h) for h in M.HAIRS}


def shots(name, objs, views):
    s = R.studio()
    for o in objs:
        R.mesh(o)
    if not any((o.mat == 1).any() for o in objs):
        s.objects["Plane"].hide_render = True
    return [R.shot(s, f"{name}_{i}", *v) for i, v in enumerate(views)]


def save(name, rows):
    R.C.save_rgba(np.concatenate([np.concatenate(r, 1) for r in rows], 0), os.path.join(OUT, name + ".png"))


FULL = [(-34, 20, *BODY), (0, 5, *BODY), (-90, 5, *BODY), (150, 18, *BODY)]
FACE = [(-34, 14, *HEAD), (0, 5, *HEAD), (-90, 5, *HEAD), (150, 18, *HEAD)]
for w in body:
    save("bald_" + w, [shots("_t", [body[w]], FULL)])
save("bald_heads", [shots("_t", [body[w]], FACE) for w in body])
save("hair_assets", [shots("_t", [hairs[h]], FACE) for h in hairs])
save("hair_on_heads", [sum((shots("_t", [body[w], M.worn(body[w], hairs[h])], FACE[:2]) for h in hairs), []) for w in body])
for f in os.listdir(OUT):
    if f.startswith("_t"):
        os.remove(os.path.join(OUT, f))
for n, m in list(body.items()) + list(hairs.items()):
    print("INFO", n, int((m.mat > 0).sum()), "top", int(np.nonzero(m.mat)[2].max() + 1))
