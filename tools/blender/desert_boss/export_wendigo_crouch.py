"""Tier 3 export of the Crimson Wendigo (the crouching TRELLIS model, owner-approved 2026-12-10) into
assets/rendered/layers/crimson_wendigo.{png,json} (+ _1, _2 pages). 8 directions; animations (game names):
  stance 6 (rig 'stance'), run 8 (the approved crawl: wendigo_crouch_run1/), wide_slash 6 (one-claw lunge with red claw
  streaks), lunge_bite 8 (two-hand forward slam with red swing streaks and ground burst), die 6.
The model is voxelised by voxelise_wendigo_crouch.py (build/mockups/wendigo_crouch_grid/wendigo_crouch_vox.npz, git-ignored),
rigged and posed by rig_wendigo_crouch.py (weights, poses, red effects); same scene as the draugr export.

  A:/Tools/blender/blender.exe -b --python tools/blender/desert_boss/export_wendigo_crouch.py -- [--dirs=0,..,7] [--samples=20]
      [--frame=512 --base=200] [--only=stance,die] [--out=<dir>] [--probe]   (--probe: one slam frame, prints the alpha box)
Run with absolute A:/ paths. About 224 frames."""
import importlib.util, math, os, shutil, sys, time
os.environ.setdefault("KIT_ART_SCALE", "2")
os.environ["RL_NO_MAIN"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path.insert(0, BL); sys.path.insert(0, HERE)
import bpy  # noqa
import mathutils
import numpy as np
import common as C
import render_characters as RC
import render_layers as RL
import rig_wendigo_crouch as W
from hero_v6.render_engine import build_blender_mesh

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a.split("=")[0][2:]: a.split("=", 1)[1] for a in args if a.startswith("--") and "=" in a}
DIRS = [int(x) for x in opt.get("dirs", "0,1,2,3,4,5,6,7").split(",")]
SAMPLES = int(opt.get("samples", "20"))
OUT_DIR = opt.get("out", os.path.join(REPO, "assets", "rendered", "layers"))
WORK = os.path.join(REPO, "build", "wendigo_tier3_work")
FRAME, BASE = int(opt.get("frame", "512")), int(opt.get("base", "200"))
ANCHOR = (FRAME // 2, FRAME - BASE)
CUTOFF = 0.004
NAME = "crimson_wendigo"
# game animation name -> (rig animation, frames)
LAYOUT = [("stance", "stance", 6), ("run", "run", 8), ("wide_slash", "lunge", 6), ("lunge_bite", "slam", 8), ("die", "die", 6)]
if "only" in opt:
    LAYOUT = [l for l in LAYOUT if l[0] in opt["only"].split(",")]

# the approved crawl (run1) keeps its own poses; everything else comes from the live rig
_spec = importlib.util.spec_from_file_location("rig_run1", os.path.join(HERE, "wendigo_crouch_run1", "rig_wendigo_crouch_run1.py"))
RUN1 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(RUN1)
_live_pose = W.get_pose
W.get_pose = lambda anim, fi, nf: RUN1.get_pose(anim, fi, nf) if anim == "run" else _live_pose(anim, fi, nf)

t0 = time.time()
scene = C.reset()
if scene.cycles.device != "GPU":
    scene.render.threads_mode = "FIXED"; scene.render.threads = max(1, (os.cpu_count() or 4) - 2)
scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.render.film_transparent = True; scene.render.filter_size = 0.9; scene.render.use_persistent_data = True
cam = C.camera(FRAME, FRAME, base_from_bottom=BASE, ss=1)
C.lights()
catcher = C.shadow_catcher()
yaws = [y + math.pi for y in RC.row_yaws(cam)]          # row_yaws assumes +y front; the wendigo faces -y

cv, _rep = W.load_canvas(True)
h, k_min, _ = cv.height_voxels()
_, objs, vs, _ = build_blender_mesh(cv, target_world_height=h * W.VOX, canonical_height=h)
arm = W.rig(objs, cv, k_min)
# turn about the body's middle: parent the rig to an empty at the origin, shifted so the creature's centre sits there
ii = np.argwhere(cv.occ)
pivot = mathutils.Vector((float(ii[:, 0].min() + ii[:, 0].max()) * 0.5 * W.VOX, float(ii[:, 1].min() + ii[:, 1].max()) * 0.5 * W.VOX, 0.0))
turn = bpy.data.objects.new("turn", None); bpy.context.scene.collection.objects.link(turn)
arm.parent = turn; arm.matrix_parent_inverse = mathutils.Matrix.Translation(-pivot)
print(f"wendigo: height {h * vs:.2f} units, rigged in {time.time() - t0:.0f}s, pivot {tuple(round(v, 2) for v in pivot)}", flush=True)


def pose_frame(anim, fi, nf, yaw):
    turn.rotation_euler = (0.0, 0.0, yaw)
    W.apply_pose(arm, objs, anim, fi, nf)
    bpy.context.view_layer.update()


def tips_for(anim, nf, yaw):
    hist = {}
    for fi in range(nf):
        pose_frame(anim, fi, nf, yaw); hist[fi] = W.hand_tips(arm)
    return hist


def clean_alpha(a, floor=0.02, keep=0.04, blur=9, pad=4):
    a = np.clip((a - floor) / (1.0 - floor), 0.0, 1.0)
    c = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    r = blur // 2; hh, ww = a.shape
    y0 = np.clip(np.arange(hh) - r, 0, hh); y1 = np.clip(np.arange(hh) + r + 1, 0, hh)
    x0 = np.clip(np.arange(ww) - r, 0, ww); x1 = np.clip(np.arange(ww) + r + 1, 0, ww)
    s = c[y1][:, x1] - c[y0][:, x1] - c[y1][:, x0] + c[y0][:, x0]
    m = s / ((y1 - y0)[:, None] * (x1 - x0)[None, :]) >= keep
    out = np.zeros_like(a)
    if m.any():
        ys, xs = np.nonzero(m)
        ya, yb = max(0, ys.min() - pad), min(hh, ys.max() + pad + 1); xa, xb = max(0, xs.min() - pad), min(ww, xs.max() + pad + 1)
        out[ya:yb, xa:xb] = a[ya:yb, xa:xb]
    return out


def clean_frames(work):
    for f in sorted(os.listdir(work)):
        if not f.startswith("f_"):
            continue
        p = os.path.join(work, f); img = bpy.data.images.load(p)
        w, hh = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(hh, w, 4)
        px[..., 3] = clean_alpha(px[..., 3])
        img.pixels[:] = px.ravel(); img.filepath_raw = p; img.file_format = "PNG"; img.save()
        bpy.data.images.remove(img)


def render_frame(path, anim, fi, nf, yaw, hist):
    pose_frame(anim, fi, nf, yaw)
    W.fx_build(anim, fi, hist, yaw)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if "probe" in opt or "--probe" in args:
    os.makedirs(WORK, exist_ok=True)
    for anim, fi, nf in (("slam", 5, 8), ("slam", 3, 8), ("lunge", 3, 6)):
        hist = tips_for(anim, nf, yaws[6])
        render_frame(os.path.join(WORK, f"probe_{anim}_{fi}.png"), anim, fi, nf, yaws[6], hist)
        img = bpy.data.images.load(os.path.join(WORK, f"probe_{anim}_{fi}.png")); w, hh = img.size
        a = np.array(img.pixels[:], dtype=np.float32).reshape(hh, w, 4)[::-1, :, 3]
        a = clean_alpha(a); ys, xs = np.nonzero(a > 0)
        print(f"PROBE {anim}{fi}: x {xs.min() - w // 2}..{xs.max() - w // 2}, y {ys.min() - (hh - BASE)}..{ys.max() - (hh - BASE)}", flush=True)
    sys.exit(0)

work = os.path.join(WORK, NAME); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
order = []; n = 1; t1 = time.time()
for row in range(8):
    for game, rig_anim, nf in LAYOUT:
        hist = tips_for(rig_anim, nf, yaws[row]) if row in DIRS else None
        for fi in range(nf):
            order.append((row, game, fi, n))
            path = os.path.join(work, f"f_{n:04d}.png"); n += 1
            if row in DIRS:
                render_frame(path, rig_anim, fi, nf, yaws[row], hist)
    print(f"  {NAME} row {row} done, {time.time() - t1:.0f}s", flush=True)
W.fx_clear()
if DIRS != list(range(8)) or "only" in opt:
    print(f"  only rows {DIRS} / anims {[l[0] for l in LAYOUT]} rendered (preview), not packed", flush=True)
    sys.exit(0)
clean_frames(work)
RL.pack(NAME, order, work, OUT_DIR, anchor=ANCHOR, mask=False, cutoff=CUTOFF)
import json
keep = json.load(open(os.path.join(OUT_DIR, f"{NAME}.json")))["pages"]
for k in range(1, 12):  # stale extra pages from an earlier pack
    pg = f"{NAME}_{k}.png"; p = os.path.join(OUT_DIR, pg)
    if os.path.exists(p) and pg not in keep:
        os.remove(p)
        if os.path.exists(p + ".import"): os.remove(p + ".import")
shutil.rmtree(work, ignore_errors=True)
print(f"[TIER3] {NAME}: {len(order)} frames, {time.time() - t1:.0f}s, pages {keep}", flush=True)
