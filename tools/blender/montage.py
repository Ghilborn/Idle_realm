"""Grid of PNGs on a dark background, for approval: blender -b --python tools/blender/montage.py -- <out.png> <cols> <in.png> ..."""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
out, cols, files = argv[0], int(argv[1]), argv[2:]
imgs = [C.load_rgba(p) for p in files]
h, w = imgs[0].shape[:2]
rows = (len(imgs) + cols - 1) // cols
sheet = np.zeros((h * rows, w * cols, 4), dtype=np.float32)
sheet[..., 0:3] = (0.12, 0.11, 0.09)
sheet[..., 3] = 1.0
for i, img in enumerate(imgs):
    y, x = (i // cols) * h, (i % cols) * w
    a = img[..., 3:4]
    sheet[y:y + h, x:x + w, 0:3] = img[..., 0:3] * a + sheet[y:y + h, x:x + w, 0:3] * (1.0 - a)
C.save_rgba(sheet, out)
print("montage ->", out, flush=True)
