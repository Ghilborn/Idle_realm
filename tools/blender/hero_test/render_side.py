"""Front, side and back studio views of voxel bodies -> build/mockups/hero_test/compare_<name>.png (columns = labels, rows = views)
KIT_ART_SCALE=2 blender -b --python tools/blender/hero_test/render_side.py -- <name> <label> [label ...]   e.g. -- fix v250 v250_fix"""
import os, sys
os.environ.setdefault("KIT_ART_SCALE", "2")
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path[:0] = [BL]
import numpy as np, bpy, math
import common as C
from hero_v6.sdf_core import VoxelCanvas
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
D = os.path.join(REPO, "build", "mockups", "hero_test")
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["side", "v64", "v168", "v250"]
NAME, LABELS = A[0], A[1:]
rows = []
for view, cam in (("front", (0, -7, 0.85)), ("side", (7, 0, 0.85)), ("back", (0, 7, 0.85))):
    row = np.zeros((480, 480 * len(LABELS), 4), np.float32)
    for i, l in enumerate(LABELS):
        d = np.load(os.path.join(D, f"body_{l}.npz")); occ = d["occ"]; org = d["origin"]
        scene = setup_dark_studio_scene(samples=24)
        cv = VoxelCanvas(nx=occ.shape[0], ny=occ.shape[1], nz=occ.shape[2], x0=org[0], y0=org[1], z0=org[2])
        cv.occ[:] = occ; cv.rgb[:] = d["rgb"]; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
        hv, _, _ = cv.height_voxels()
        build_blender_mesh(cv, target_world_height=1.65, canonical_height=hv)
        out = os.path.join(D, f"{view}_{l}.png"); render_view(scene, out, cam, (0, 0, 0.85), res=(480, 480), ortho_scale=2.1)
        row[:, 480 * i:480 * (i + 1)] = C.load_rgba(out)
    rows.append(row)
C.save_rgba(np.concatenate(rows, 0), os.path.join(D, f"compare_{NAME}.png"))
