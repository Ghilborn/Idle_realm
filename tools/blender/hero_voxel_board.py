"""Side-by-side board: blender -b --python tools/blender/hero_voxel_board.py -- <out.png> <height> <file[@x0,y0,x1,y1][@row,col,frame]> ...
Each panel is cropped (pixels, y down), scaled to <height> tall (nearest) and put on a dark background.
A panel written file@sheet=row,col,size cuts one frame out of a sheet."""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
out, H = argv[0], int(argv[1])
panels = []
for spec in argv[2:]:
    parts = spec.split("@")
    img = None
    for fn in parts[0].split("+"):  # a+b: b is drawn over a (e.g. body + head layers)
        lay = C.load_rgba(fn)
        if img is None:
            img = lay
        else:
            a = lay[..., 3:4]
            img = np.concatenate([lay[..., 0:3] * a + img[..., 0:3] * (1 - a), np.maximum(a, img[..., 3:4])], axis=2)
    for p in parts[1:]:
        if p.startswith("sheet="):
            r, c, s = [int(x) for x in p[6:].split(",")]
            img = img[r * s:(r + 1) * s, c * s:(c + 1) * s]
        else:
            x0, y0, x1, y1 = [int(x) for x in p.split(",")]
            img = img[y0:y1, x0:x1]
    h, w = img.shape[:2]
    nw = max(1, round(w * H / h))
    ys = np.minimum((np.arange(H) * h / H).astype(int), h - 1)
    xs = np.minimum((np.arange(nw) * w / nw).astype(int), w - 1)
    panels.append(img[ys][:, xs])
W = sum(p.shape[1] for p in panels) + 8 * (len(panels) + 1)
board = np.zeros((H + 16, W, 4), dtype=np.float32)
board[..., 0:3] = (0.16, 0.16, 0.19)
board[..., 3] = 1.0
x = 8
for p in panels:
    a = p[..., 3:4]
    board[8:8 + H, x:x + p.shape[1], 0:3] = p[..., 0:3] * a + board[8:8 + H, x:x + p.shape[1], 0:3] * (1 - a)
    x += p.shape[1] + 8
C.save_rgba(board, out)
print("board ->", out, flush=True)
