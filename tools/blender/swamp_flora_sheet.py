"""Pack the swamp flora stills into assets/rendered/swamp_flora.png + .json (art scale 2.0), for TerrainArt.

    A:/Tools/blender/blender.exe -b --python tools/blender/swamp_flora_sheet.py

Each model is cropped to its pixels and padded to whole 128-px cells (one atlas tile of w x h cells).
The JSON gives per frame: cell (atlas coords of the tile), size (cells) and ground (pixel of the ground
point inside the tile, the cell centre in game; TerrainArt sets the tile's texture_origin from it).
Then run:  python tools/blender/kit_imports.py --flora   (lossy WebP import settings)
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(REPO, "build", "mockups", "swamp_flora")
OUT = os.path.join(REPO, "assets", "rendered")
CELL = 128
SHEET_W = 16  # cells
# name -> (frame height, ground distance from the frame bottom) as in swamp_flora.MODELS
FRAMES = {
    "cypress_a": (864, 110), "cypress_b": (960, 110), "twisted_a": (768, 110), "twisted_b": (864, 110),
    "sapling_a": (480, 72), "sapling_b": (528, 72), "stump": (320, 66), "snag": (576, 84), "log": (256, 72),
    "cattails": (288, 40), "reeds": (240, 40), "fern": (192, 40), "moss_mound": (176, 40),
    "glow_mushroom": (216, 40), "glow_reed": (240, 40), "bog_flower": (192, 36),
    "fern_b1": (288, 50), "fern_b2": (336, 50), "fern_b3": (256, 50), "fiddlehead": (256, 40), "lime_moss_a": (192, 40),
    "lime_moss_b": (192, 40), "bog_leaf": (288, 50), "flowers_yellow": (224, 36), "flowers_white": (224, 36), "leaf_shrub": (320, 50),
}


def main():
    items = []
    for name, (fh, base) in FRAMES.items():
        for suffix in ("_se",):  # (glow sprites are not packed: no terrain glow path yet)
            p = os.path.join(SRC, name + suffix + ".png")
            if suffix == "_glow" and not os.path.exists(p):
                continue
            img = C.load_rgba(p)
            if suffix == "_glow":
                img = img.copy()
                img[..., 3] = np.clip(img[..., :3].max(axis=2), 0, 1) if False else img[..., 3]
            a = img[..., 3] > 0.02
            ys, xs = np.where(a)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            if suffix == "_glow":  # keep the glow sprite on the same crop as its day sprite
                d = C.load_rgba(os.path.join(SRC, name + "_se.png"))[..., 3] > 0.02
                dy, dx = np.where(d)
                y0, y1, x0, x1 = dy.min() - 4, dy.max() + 5, dx.min() - 4, dx.max() + 5
            crop = img[y0:y1, x0:x1]
            gx = img.shape[1] // 2 - x0
            gy = (img.shape[0] - base) - y0
            items.append((name + ("_glow" if suffix == "_glow" else ""), crop, gx, gy))
    # shelf packing, tallest first
    items.sort(key=lambda it: -math.ceil(it[1].shape[0] / CELL))
    rows, cur, x = [], [], 0
    for it in items:
        cw = math.ceil(it[1].shape[1] / CELL)
        if x + cw > SHEET_W:
            rows.append(cur)
            cur, x = [], 0
        cur.append(it)
        x += cw
    rows.append(cur)
    heights = [max(math.ceil(it[1].shape[0] / CELL) for it in r) for r in rows]
    sheet = np.zeros((sum(heights) * CELL, SHEET_W * CELL, 4), dtype=np.float32)
    frames = {}
    cy = 0
    for r, rh in zip(rows, heights):
        cx = 0
        for name, crop, gx, gy in r:
            ch, cw = crop.shape[:2]
            tw, th = math.ceil(cw / CELL), math.ceil(ch / CELL)
            sheet[cy * CELL:cy * CELL + ch, cx * CELL:cx * CELL + cw] = crop
            frames[name] = {"cell": [cx, cy], "size": [tw, th], "ground": [int(gx), int(gy)]}
            cx += tw
        cy += rh
    C.save_rgba(sheet, os.path.join(OUT, "swamp_flora.png"))
    with open(os.path.join(OUT, "swamp_flora.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"scale": 2.0, "cell": CELL, "frames": frames}, fh, indent=1)
    print(f"saved sheet {sheet.shape[1]}x{sheet.shape[0]} frames={len(frames)}")


main()
