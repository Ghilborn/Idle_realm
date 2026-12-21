"""Front-view tiles of the per-slot voxel data (voxelise_slots.py), one fixed camera per slot, same for every outfit.

KIT_ART_SCALE=2 blender -b --python tools/blender/char_pipeline/render_slots.py -- <sex> <slot,..> [--outfits=a,b] [--res=440] [--samples=24]
Writes build/outfit_review/vox_slots/tiles/<sex>_<slot>_<outfit>.png  (slot 'none' = the bare body)
Sheets: sheet_slots.py
"""
import os, sys
os.environ.setdefault("KIT_ART_SCALE", "2")
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path[:0] = [BL, HERE]
import numpy as np, bpy
import common as C
from hero_v6.sdf_core import VoxelCanvas
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
import cpkit as K

a = sys.argv[sys.argv.index("--") + 1:]
sex, slots = a[0], a[1].split(",")
opt = {x.split("=")[0][2:]: x.split("=", 1)[1] for x in a if x.startswith("--") and "=" in x}
RES, SAMPLES = int(opt.get("res", 440)), int(opt.get("samples", 24))
D = os.path.join(K.paths(sex)["working"], "voxel_pilot")
OUT = os.path.join(REPO, "build", "outfit_review", "vox_slots", "tiles"); os.makedirs(OUT, exist_ok=True)
# slot -> (camera/target z, ortho scale): fixed per slot so the tiles of a sheet compare
FRAME = {"head": (1.50, 0.62), "chest": (1.20, 1.80), "waist": (0.98, 0.95), "hands": (1.32, 0.40),
         "legs": (0.62, 1.30), "feet": (0.16, 0.60)}
RESS = {"chest": 600}; HAND_X = 0.74          # hands: left and right hand side by side, each 0.5 u wide

jobs = []
for s in slots:
    for f in sorted(os.listdir(D)):
        if f.endswith(f"_REST_{s}.npz"):
            o = f[:-len(f"_REST_{s}.npz")]
            if "outfits" in opt and o not in opt["outfits"].split(","): continue
            jobs.append((s, o, os.path.join(D, f)))
bare = [(s, "_bare", [p for (ss, oo, p) in jobs if ss == "none"][0]) for s in FRAME if s in slots]   # the bare body in each slot's frame
jobs = [j for j in jobs if j[0] != "none"] + (bare if any(j[0] == "none" for j in jobs) else [])
for s, o, path in jobs:
    d = np.load(path); occ = d["occ"]; nx, ny, nz = occ.shape; lo = d["origin"]
    cv = VoxelCanvas(nx=nx, ny=ny, nz=nz, x0=float(lo[0]), y0=float(lo[1]), z0=float(lo[2]))
    cv.occ[:] = occ; cv.rgb[:] = d["rgb"]; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
    hv = cv.height_voxels()[0]
    scene = setup_dark_studio_scene(samples=SAMPLES)
    # 1 voxel = 1/168 u, as render_pilot; the head slot's height is the body's (a hood adds a few voxels): fixed 279
    root, objs, vs, faces = build_blender_mesh(cv, target_world_height=hv / 168.0, canonical_height=hv)
    cz, osc = FRAME[s]; res = RESS.get(s, RES)
    out = os.path.join(OUT, f"{sex}_{s}_{o}.png")
    if s == "hands":
        ims = []
        for hx in (-HAND_X, HAND_X):
            tp = out + ".tmp.png"; render_view(scene, tp, (hx, -7, cz), (hx, 0, cz), res=(res, res), ortho_scale=osc)
            ims.append(C.load_rgba(tp)); os.remove(tp)
        C.save_rgba(np.concatenate(ims, 1), out)
    else:
        render_view(scene, out, (0, -7, cz), (0, 0, cz), res=(res, res), ortho_scale=osc)
    print("TILE", s, o, hv, faces, flush=True)
