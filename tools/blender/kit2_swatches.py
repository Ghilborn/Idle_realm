"""Swatch sheet of docs/art/style_v2_palette.json -> docs/art/style_v2_swatches.png (one row per district, every slot
as lit / mid / shade chips with its name). Re-run after any palette change:

    blender -b --python tools/blender/kit2_swatches.py
"""
import json
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit2_assemble_mockup as AM  # noqa: E402
import kit2_pieces as K  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "docs", "art", "style_v2_swatches.png")


def main():
    pal = json.load(open(K.PALETTE))
    groups = [(k, v) for k, v in pal.items() if isinstance(v, dict)]
    cw, ch, gap, lab, per_row = 30, 34, 10, 16, 9
    cell = 3 * cw + gap
    rows = []
    for name, slots in groups:
        items = list(slots.items())
        nrow = (len(items) + per_row - 1) // per_row
        rows.append((name, items, nrow))
    W = gap + per_row * cell + 110
    H = sum(nrow * (ch + lab + gap) + gap for _n, _i, nrow in rows) + 30
    m = AM.blank(W, H, (0.12, 0.11, 0.10))
    AM.text(m, "STYLE V2 PALETTE  LIT MID SHADE", gap, 8, 2)
    y = 30
    for name, items, nrow in rows:
        AM.text(m, name.upper(), gap, y + lab + 8, 2)
        for k, (slot, tri) in enumerate(items):
            r, c = divmod(k, per_row)
            x0 = 110 + c * cell
            y0 = y + r * (ch + lab + gap)
            AM.text(m, slot[:14].upper().replace("_", " "), x0, y0, 1)
            for t, hx in enumerate(tri[:3]):
                m[y0 + lab:y0 + lab + ch, x0 + t * cw:x0 + (t + 1) * cw, :3] = K.hexrgb(hx)
        y += nrow * (ch + lab + gap) + gap
    C.save_rgba(m, OUT)
    print("saved", OUT, m.shape, sum(len(i) for _n, i, _r in rows), "slots", flush=True)


main()
