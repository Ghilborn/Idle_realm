"""Closes gaps in the colour zone markers along outlines (the sharp id pass of render_layers.py misses a
pixel here and there): blender -b --python tools/blender/seal_markers.py -- <layers dir> <layer ...>
An opaque unmarked pixel on the outline takes the zone of most of its neighbours. Safe to run again."""
import json
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

ZONES = (247, 248, 249, 252, 253, 254)


def around(b):
    """How many of the 8 neighbours are set."""
    p = np.pad(b.astype(np.int8), 1)
    return sum(p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)


argv = sys.argv[sys.argv.index("--") + 1:]
for name in argv[1:]:
    meta = json.load(open(os.path.join(argv[0], name + ".json")))
    n = 0
    for p, mp in zip(meta["pages"], meta.get("masks", [])):
        img = C.load_rgba(os.path.join(argv[0], p))
        mask = C.load_rgba(os.path.join(argv[0], mp))
        a = np.round(img[..., 3] * 255).astype(int)
        for _ in range(2):
            plain = a == 255
            edge = plain & (around(a < 245) > 0) & (around(plain) <= 3)
            counts = np.stack([around(a == z) for z in ZONES])
            hit = edge & (counts.max(0) >= 2)
            a[hit] = np.array(ZONES)[counts.argmax(0)][hit]
            n += int(hit.sum())
        ch = np.isin(a, ZONES)
        img[..., 3] = np.where(ch, a / 255.0, img[..., 3])
        mask[..., 3] = np.where(ch, 1.0, mask[..., 3])
        C.save_rgba(img, os.path.join(argv[0], p))
        C.save_rgba(mask, os.path.join(argv[0], mp))
    print(f"seal {name}: {n} pixels", flush=True)
