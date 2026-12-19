"""Render the voxelisation pilot (voxelise_pilot.py output): studio views and game-size sprites.

KIT_ART_SCALE=2 blender -b --python tools/blender/char_pipeline/render_pilot.py -- <sex> <outfit> <pose,...> [--samples=24]

Writes build/outfit_review/vox_pilot/<sex>_<outfit>_<pose>_studio.png (front, side, back, iso; 1/168 u cubes),
       <...>_game8.png (the 8 game directions at the game's camera and art scale 2, 256 px frames, as in the sheets),
       <...>_game_se.png (one direction, 256 px) and <...>_game_se_x1.png (the size it shows on the phone at zoom 1).
"""
import os, sys, math
os.environ.setdefault("KIT_ART_SCALE", "2")
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path[:0] = [BL, HERE]
import numpy as np, bpy
import common as C
import render_characters as RC
from hero_v6.sdf_core import VoxelCanvas
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
import cpkit as K

a = sys.argv[sys.argv.index("--") + 1:]
sex, outfit, poses = a[0], a[1], a[2].split(",")
opt = {x.split("=")[0][2:]: x.split("=", 1)[1] for x in a if x.startswith("--") and "=" in x}
SAMPLES = int(opt.get("samples", 24))
VOX_PER_U = 168.0
D = os.path.join(K.paths(sex)["working"], "voxel_pilot")
OUT = os.path.join(REPO, "build", "outfit_review", "vox_pilot"); os.makedirs(OUT, exist_ok=True)


def canvas(pose):
    d = np.load(os.path.join(D, f"{outfit}_{pose}.npz"))
    occ = d["occ"]; nx, ny, nz = occ.shape; lo = d["origin"]
    cv = VoxelCanvas(nx=nx, ny=ny, nz=nz, x0=float(lo[0]), y0=float(lo[1]), z0=float(lo[2]))
    cv.occ[:] = occ; cv.rgb[:] = d["rgb"]; cv.mat[:] = d["mat"]; cv.part[:] = d["part"]
    return cv


def body_height(cv):
    return cv.height_voxels()[0]


for pose in poses:
    cv = canvas(pose); hv = body_height(cv)
    world_h = hv / VOX_PER_U                     # 1 voxel = 1/168 u, whatever the pose's height
    # ---- studio views
    scene = setup_dark_studio_scene(samples=SAMPLES)
    if "exposure" in opt: scene.view_settings.exposure = float(opt["exposure"])     # a brighter studio
    root, objs, vs, faces = build_blender_mesh(cv, target_world_height=world_h, canonical_height=hv)
    print("RENDER", pose, "height vox", hv, "world u", round(world_h, 3), "faces", faces, flush=True)
    CZ = 0.85; OS = 2.3
    VIEW = dict(front=(0, -7, CZ), side=(7, 0, CZ), back=(0, 7, CZ), iso=(-3.9, -5.3, CZ + 3.25))
    if "views" in opt: VIEW = {k: VIEW[k] for k in opt["views"].split(",")}     # owner 2026-12-14: front,side,back
    row = []
    for v, cam in VIEW.items():
        p = os.path.join(OUT, f"_tmp_{sex}_{outfit}_{v}.png"); render_view(scene, p, cam, (0, 0, CZ), res=(520, 520), ortho_scale=OS)
        row.append(C.load_rgba(p)); os.remove(p)
    C.save_rgba(np.concatenate(row, 1), os.path.join(OUT, f"{sex}_{outfit}_{pose}_studio.png"))
    if "studio_only" in opt: continue       # quick test image: no close-up, no game sprites
    # close-up of the head and chest (voxel detail at full size)
    p = os.path.join(OUT, f"{sex}_{outfit}_{pose}_closeup.png")
    render_view(scene, p, (-3.9, -5.3, 1.35 + 3.25), (0, 0, 1.35), res=(900, 900), ortho_scale=0.75)
    # ---- game camera, art scale 2 (as the sprite sheets)
    scene = C.reset()
    scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True; scene.render.film_transparent = True
    F = 256
    cam = C.camera(F, F, base_from_bottom=44, ss=1); C.lights()
    root, _, _, _ = build_blender_mesh(cv, target_world_height=world_h, canonical_height=hv)
    yaws = RC.row_yaws(cam)
    frames = []
    for r in range(8):
        root.rotation_euler = (0.0, 0.0, yaws[r] + math.pi)       # the hero faces -Y; row_yaws assumes +Y
        tmp = os.path.join(OUT, f"_tmp_dir{r}.png"); scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        px = C.load_rgba(tmp); os.remove(tmp); frames.append(px)
        if r == 5:
            C.save_rgba(px, os.path.join(OUT, f"{sex}_{outfit}_{pose}_game_se.png"))
            # on the phone the sheet is drawn at 1/scale (art scale 2): half size
            sm = px.reshape(F // 2, 2, F // 2, 2, 4).mean((1, 3))
            C.save_rgba(sm, os.path.join(OUT, f"{sex}_{outfit}_{pose}_game_se_x1.png"))
    bg = np.array([0.14, 0.145, 0.16], np.float32)
    strip = np.zeros((F, 8 * F, 4), np.float32); strip[..., :3] = bg; strip[..., 3] = 1
    for i, fr in enumerate(frames):
        al = fr[..., 3:4]; strip[:, i * F:(i + 1) * F, :3] = fr[..., :3] * al + bg * (1 - al)
    C.save_rgba(strip, os.path.join(OUT, f"{sex}_{outfit}_{pose}_game8.png"))
print("RENDER DONE")
