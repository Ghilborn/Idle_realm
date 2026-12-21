"""Body + fitted clothes on one grid (cloth voxels win where both occupy a cell), studio front/side/back/iso views.
KIT_ART_SCALE=2 blender -b --python tools/blender/female_hero/render_dressed_f.py -- <body_label e.g. f250> <clothes_label, or "none" for the bare body> [out_name=dressed] [--parts=hair,shirt,...]
Writes build/mockups/hero_test/<out>_<view>.png and <out>.png (a row of the four views)."""
import os, sys, math
os.environ.setdefault("KIT_ART_SCALE", "2")
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL)); sys.path[:0] = [BL]
import numpy as np, common as C
from hero_v6.sdf_core import VoxelCanvas
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
a = sys.argv[sys.argv.index("--") + 1:]; bl, cl = a[0], a[1]; out = a[2] if len(a) > 2 and not a[2].startswith("--") else "dressed"
keep = next((x.split("=")[1].split(",") for x in a if x.startswith("--parts=")), None)
D = os.path.join(REPO, "build", "mockups", "female_hero")
# bl may name a skin-hidden body written by dress.py
b = np.load(os.path.join(D, f"body_{bl}.npz"))
c = None if cl == "none" else np.load(os.path.join(D, f"clothes_{cl}.npz"))
PIDS = {"hair": 1, "shirt": 2, "trousers": 3, "belt": 4, "boots": 5, "cuffs": 6}
cocc = None if c is None else c["occ"].copy()
if keep and c is not None: cocc &= np.isin(c["part"], [PIDS[k] for k in keep])
if c is None:
    lo = b["origin"].astype(int); hi = lo + b["occ"].shape
else:
    lo = np.minimum(b["origin"], c["origin"]).astype(int); hi = np.maximum(b["origin"] + b["occ"].shape, c["origin"] + c["occ"].shape).astype(int)
shape = hi - lo
cv = VoxelCanvas(nx=shape[0], ny=shape[1], nz=shape[2], x0=float(lo[0]), y0=float(lo[1]), z0=float(lo[2]))
def put(src_occ, src_rgb, src_mat, org):
    o = (np.array(org).astype(int) - lo); sl = tuple(slice(o[i], o[i] + src_occ.shape[i]) for i in range(3)); m = src_occ
    cv.occ[sl] |= m; cv.rgb[sl][m] = src_rgb[m]; cv.mat[sl][m] = src_mat[m]; cv.part[sl][m] = 1
if not os.environ.get('NOBODY'): put(b["occ"], b["rgb"], b["mat"], b["origin"])
if c is not None: put(cocc, c["rgb"], c["mat"], c["origin"])
hv, _, _ = cv.height_voxels()
scene = setup_dark_studio_scene(samples=24)
# the DRESSED figure's extent, not the body's: dress.py hides the feet inside the boots, so a body-only height
# suddenly measured a shorter figure and the camera zoomed into the legs
kz = np.nonzero(cv.occ.any((0, 1)))[0]; bh = int(kz.max() - kz.min() + 1)
build_blender_mesh(cv, target_world_height=1.65, canonical_height=bh)
row = []
CZ, OS, RES = 0.85, 2.1, (480, 480)
_hr = int(os.environ.get("HIRES", "0"))                       # HIRES=4 renders 1920x1920, for judging small detail up close
if _hr: RES = (480 * _hr, 480 * _hr)
if os.environ.get('NOBODY'):                                  # a lone piece: frame it tight (it is grounded at its own lowest voxel)
    ex = [np.nonzero(cocc.any(tuple(a_ for a_ in range(3) if a_ != ax)))[0] for ax in range(3)]; w = [(e.max() - e.min() + 1) * 1.65 / bh for e in ex]
    CZ = w[2] / 2; OS = max(w) * 1.25; RES = (640, 640)
VIEW = dict(front=(0, -7, CZ), side=(7, 0, CZ), back=(0, 7, CZ), iso=(-3.9, -5.3, CZ + 3.25))
for v, cam in VIEW.items():
    p = os.path.join(D, f"{out}_{v}.png"); render_view(scene, p, cam, (0, 0, CZ), res=RES, ortho_scale=OS); row.append(C.load_rgba(p))
C.save_rgba(np.concatenate(row, 1), os.path.join(D, f"{out}.png"))
