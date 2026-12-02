"""Composes the 2x terrain sheet: row 13 (voxel water, dirt paths, flagstones from render_ground.py) and row 14
(farm fields from render_fields.py) go into the render_terrain.py atlas.
    blender -b --python tools/blender/terrain_compose.py -- <stage dir> --art-scale=2.0
Row 15, columns 6-17: the shores (ground_shore_sand.png, ground_shore_pebble.png); row 12, columns 4-5: the
fallen logs (ground_fallen_log.png). <stage dir> holds terrain.png and whichever of ground_*.png, fields.png
are new (what is missing is left as it is in terrain.png)."""
import os
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

stage = sys.argv[sys.argv.index("--") + 1]
K = round(64 * C.ART_SCALE)
atlas_path = os.path.join(stage, "terrain.png")
atlas = C.load_terrain(atlas_path)
for i, name in enumerate(("water", "path", "road")):
    if not os.path.exists(os.path.join(stage, f"ground_{name}.png")):
        continue
    strip = C.load_rgba(os.path.join(stage, f"ground_{name}.png"))
    atlas[13 * K:14 * K, i * 6 * K:(i * 6 + 6) * K] = strip[:K, :6 * K]
for name, row, col, n in (("shore_sand", 15, 6, 6), ("shore_pebble", 15, 12, 6), ("fallen_log", 12, 4, 2)):
    if os.path.exists(os.path.join(stage, f"ground_{name}.png")):
        strip = C.load_rgba(os.path.join(stage, f"ground_{name}.png"))
        atlas[row * K:(row + 1) * K, col * K:(col + n) * K] = strip[:K, :n * K]
if os.path.exists(os.path.join(stage, "fields.png")):
    fields = C.load_rgba(os.path.join(stage, "fields.png"))
    atlas[14 * K:15 * K, :fields.shape[1]] = fields[:K]
C.save_terrain(atlas, atlas_path)
print("composed", atlas.shape, flush=True)
