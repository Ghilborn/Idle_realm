"""Removes baked ground shadows from character sheets (the game draws a soft oval
shadow under each character instead, which keeps the sheets small).

    blender -b --python tools/blender/strip_shadows.py -- <sheet.png> [...]

Shadow pixels are the near-black, see-through ones the shadow catcher leaves; the
character's own dark details (eyes, mouths) are opaque and stay.
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402


def strip(px):
    shadow = (px[..., :3].max(axis=2) < 0.06) & (px[..., 3] < 0.7)
    px[..., 3] = np.where(shadow, 0.0, px[..., 3])
    return px


if __name__ == "__main__":
    for path in sys.argv[sys.argv.index("--") + 1:]:
        C.save_rgba(strip(C.load_rgba(path)), path)
        print("stripped", path, flush=True)
