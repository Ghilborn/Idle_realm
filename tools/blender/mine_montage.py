"""Montage helper (Blender's python): blender -b --python tools/blender/mine_montage.py -- <out.png> <scale> <cols> <bg r,g,b> a.png b.png ...
Puts the images side by side on a background, blown up by an integer `scale` (nearest)."""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import bpy  # noqa: E402,F401
import common as C  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
out, scale, cols = a[0], int(a[1]), int(a[2])
bg = [float(x) for x in a[3].split(",")]
imgs = [C.load_rgba(p) for p in a[4:]]
h = max(i.shape[0] for i in imgs)
w = max(i.shape[1] for i in imgs)
rows = (len(imgs) + cols - 1) // cols
can = np.zeros((rows * h, cols * w, 4), np.float32)
can[..., :3] = bg
can[..., 3] = 1
for k, im in enumerate(imgs):
    r, c = divmod(k, cols)
    al = im[..., 3:4]
    reg = can[r * h:r * h + im.shape[0], c * w:c * w + im.shape[1]]
    reg[..., :3] = im[..., :3] * al + reg[..., :3] * (1 - al)
if scale > 1:
    can = np.repeat(np.repeat(can, scale, 0), scale, 1)
C.save_rgba(can, out)
print("saved", out, can.shape)
