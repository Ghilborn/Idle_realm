"""Composes rendered layers (render_layers.py output) the way the game does, for checking:
blender -b --python tools/blender/layer_check.py -- <dir> <out.png> <anim> <row> <layer> [...]"""
import json
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
d, out, anim, row, layers = a[0], a[1], a[2], int(a[3]), a[4:]
W, AX, AY = 900, 450, 700
metas = {n: json.load(open(os.path.join(d, n + ".json"))) for n in layers}
pages = {n: [C.load_rgba(os.path.join(d, p)) for p in m["pages"]] for n, m in metas.items()}
count = max(len(m["anims"].get(anim, [[]] * 8)[row]) for m in metas.values())
sheet = np.zeros((W, W * count, 4), dtype=np.float32)
sheet[..., 0:3] = (0.25, 0.32, 0.2)
sheet[..., 3] = 1
for i in range(count):
    for n in layers:
        fr = metas[n]["anims"].get(anim, [[]] * 8)[row]
        if i >= len(fr) or fr[i][3] == 0:
            continue
        p, x, y, w, h, ox, oy = fr[i]
        src = pages[n][p][y:y + h, x:x + w]
        X, Y = i * W + AX + ox, AY + oy
        reg = sheet[Y:Y + h, X:X + w]
        al = src[..., 3:4]
        reg[..., 0:3] = src[..., 0:3] * al + reg[..., 0:3] * (1 - al)
C.save_rgba(sheet, out)
