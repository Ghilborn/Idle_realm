"""Comparison still: the current male hero (game sheet frame, SE stance) next to the test body voxelised at 1/64, 1/168, 1/250.
Rows: game camera (scale 2, same as the sheets) and a studio front view. Output build/mockups/hero_test/compare.png
KIT_ART_SCALE=2 blender -b --python tools/blender/hero_test/render_still.py"""
import os, sys, json, math
os.environ.setdefault("KIT_ART_SCALE", "2")
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path[:0] = [BL]
import numpy as np, bpy
import common as C
from hero_v6.sdf_core import VoxelCanvas
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
D = os.path.join(REPO, "build", "mockups", "hero_test")
HEIGHT_U = 1.65
LABELS = [("v64", "1/64 u"), ("v168", "1/168 u"), ("v250", "1/250 u")]

def canvas(label):
    d = np.load(os.path.join(D, f"body_{label}.npz")); occ = d["occ"]; org = d["origin"]
    cv = VoxelCanvas(nx=occ.shape[0], ny=occ.shape[1], nz=occ.shape[2], x0=org[0], y0=org[1], z0=org[2])
    cv.occ[:] = occ; cv.rgb[:] = d["rgb"]; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
    return cv

def game_view(label, out):
    scene = C.reset(); scene.cycles.samples = 24; scene.cycles.use_denoising = True; scene.render.film_transparent = True
    C.camera(256, 256, base_from_bottom=60, ss=1); C.lights(); C.shadow_catcher()
    cv = canvas(label); hv, _, _ = cv.height_voxels()
    root, *_ = build_blender_mesh(cv, target_world_height=HEIGHT_U * hv / (hv), canonical_height=hv)
    root.rotation_euler = (0, 0, math.pi / 2); C.render(out)

def studio_view(label, out):
    scene = setup_dark_studio_scene(samples=24)
    cv = canvas(label); hv, _, _ = cv.height_voxels()
    root, *_ = build_blender_mesh(cv, target_world_height=HEIGHT_U, canonical_height=hv)
    render_view(scene, out, (0, -7, 0.85), (0, 0, 0.85), res=(480, 480), ortho_scale=2.1)

for l, _ in LABELS:
    game_view(l, os.path.join(D, f"game_{l}.png")); studio_view(l, os.path.join(D, f"studio_{l}.png"))

# the current hero: SE stance frame of the game sheet, on the same 256 canvas (feet at the camera's base)
j = json.load(open(os.path.join(REPO, "assets/rendered/layers/hero_m_base.json")))
pg, x, y, w, h, ox, oy = j["anims"]["stance"][5][0]
page = C.load_rgba(os.path.join(REPO, "assets/rendered/layers", j["pages"][pg]))
fr = page[y:y + h, x:x + w]
cell = np.zeros((256, 256, 4), np.float32); cell[..., 3] = 0
print("hero frame", w, h, "offset", ox, oy)
cx = 128 + ox; cy = 256 - 60 + oy                                  # frame origin in the cell (offset is from the anchor)
cell[cy:cy + h, cx:cx + w] = fr
sheet = np.zeros((256, 256 * 4, 4), np.float32); sheet[..., :3] = (0.49, 0.47, 0.42); sheet[..., 3] = 1
def over(dst, src, x0):
    a = src[..., 3:4]; dst[:, x0:x0 + 256, :3] = src[..., :3] * a + dst[:, x0:x0 + 256, :3] * (1 - a)
over(sheet, cell, 0)
for i, (l, _) in enumerate(LABELS): over(sheet, C.load_rgba(os.path.join(D, f"game_{l}.png")), 256 * (i + 1))
studio = np.zeros((480, 480 * 3, 4), np.float32)
for i, (l, _) in enumerate(LABELS): studio[:, 480 * i:480 * (i + 1)] = C.load_rgba(os.path.join(D, f"studio_{l}.png"))
C.save_rgba(sheet, os.path.join(D, "compare_game.png")); C.save_rgba(studio, os.path.join(D, "compare_studio.png"))
