"""Tier-2 still of the voxelised crouching wendigo (3 views) from build/mockups/wendigo_crouch_grid/wendigo_crouch_vox.npz.
blender -b --python tools/blender/desert_boss/still_wendigo_crouch.py -- <out dir> [npz]"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path.insert(0, BL); os.environ.setdefault("KIT_ART_SCALE", "2")
import numpy as np
import swamp_enemies.render_tier1 as R
from hero_v6.sdf_core import VoxelCanvas
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; os.makedirs(out, exist_ok=True)
d = np.load(a[1] if len(a) > 1 else os.path.join(REPO, "build/mockups/wendigo_crouch_grid/wendigo_crouch_vox.npz"))
occ = d["occ"]; nx, ny, nz = occ.shape; hv = float(d["hv"])
cv = VoxelCanvas(nx, ny, nz, x0=0.0, y0=0.0, z0=0.5)
cv.occ[:] = occ; cv.rgb[:] = d["rgb"]; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
h, kmin, _ = cv.height_voxels(); vox = 1.0 / 168.0
print("height vox", h, "world", h * vox)
scene = setup_dark_studio_scene(samples=24); R._configure_threads(scene); R._tune_swamp_studio_lights()
root, objs, vs, quads = build_blender_mesh(cv, target_world_height=h * vox, canonical_height=h)
print("quads", quads)
cx = (nx * 0.5) * vox; cy = (ny * 0.5) * vox; tz = h * vox * 0.5
for name, az in (("front", 0), ("p34", 35), ("side", 90)):
    r = 9.0; e = math.radians(14); ang = math.radians(az)
    cam = (cx - r * math.cos(e) * math.sin(ang), cy - r * math.cos(e) * math.cos(ang), tz + r * math.sin(e))
    render_view(scene, os.path.join(out, f"vox_{name}.png"), cam, (cx, cy, tz), res=(1000, 1100), ortho_scale=3.1)
    print(name, "done", flush=True)
