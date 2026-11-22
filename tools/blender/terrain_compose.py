"""Composes the 2x terrain sheet: row 13 (voxel water, dirt paths, flagstones from render_ground.py) and row 14
(farm fields from render_fields.py) go into the render_terrain.py atlas.
    blender -b --python tools/blender/terrain_compose.py -- <stage dir> --art-scale=2.0
<stage dir> holds terrain.png, ground_water.png, ground_path.png, ground_road.png, fields.png."""
import os
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

stage = sys.argv[sys.argv.index("--") + 1]
K = round(64 * C.ART_SCALE)
atlas_path = os.path.join(stage, "terrain.png")
atlas = C.load_rgba(atlas_path)
for i, name in enumerate(("water", "path", "road")):
    strip = C.load_rgba(os.path.join(stage, f"ground_{name}.png"))
    atlas[13 * K:14 * K, i * 6 * K:(i * 6 + 6) * K] = strip[:K, :6 * K]
fields = C.load_rgba(os.path.join(stage, "fields.png"))
atlas[14 * K:15 * K, :fields.shape[1]] = fields[:K]
C.save_rgba(atlas, atlas_path)
print("composed", atlas.shape, flush=True)
