"""Tier 3 export of the Draugr (the Drowned Mariner) as layers, into assets/rendered/layers/ (owner decision
2026-12-08, option B: one shared body layer, one layer per weapon; see mariner_layers.py and rig_mariner.py):
  draugr          body + lantern: stance 4, run 6, swing 6 (anchor slam), throw 6 (harpoon throw), die 6
  draugr_anchor   the anchor:  stance, run, swing, die  (monster "draugr", weapon "draugr_anchor")
  draugr_harpoon  the harpoon: stance, run, throw, die  (monster "draugr_harpooner"; blank frames while it flies)
The game stacks body + weapon (HeroSprites._build_voxel); a weapon layer is rendered with the body as a holdout,
so it is already cut where the body is in front. Same scene as the swamp tier-3 export (common.camera/lights/
shadow_catcher, Cycles 20 + denoise, art scale 2), in a 512 px frame with the feet 200 px up
(the shadow falls ~180 px below the feet; a 384 px frame clipped it), speckle cleaned by clean_frames.

  A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/export_draugr.py -- --weapon=anchor
      (renders the body layer and the anchor layer)
  A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/export_draugr.py -- --weapon=harpoon --passes=weapon
Options: --passes=body,weapon  --dirs=0,...,7  --samples=20  --out=<dir> (default assets/rendered/layers)."""
import math, os, shutil, sys, time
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
import mariner_layers as ML
import rig_mariner as RG
from hero_v6.render_engine import build_blender_mesh

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a.split("=")[0][2:]: a.split("=", 1)[1] for a in args if a.startswith("--") and "=" in a}
WEAPON = opt.get("weapon", "anchor")
PASSES = opt.get("passes", "body,weapon").split(",")
DIRS = [int(x) for x in opt.get("dirs", "0,1,2,3,4,5,6,7").split(",")]
SAMPLES = int(opt.get("samples", "20"))
OUT_DIR = opt.get("out", os.path.join(REPO, "assets", "rendered", "layers"))
WORK = os.path.join(REPO, "build", "draugr_tier3_work")
FRAME, BASE = int(opt.get("frame", "512")), int(opt.get("base", "200"))
ANCHOR = (FRAME // 2, FRAME - BASE)
CUTOFF = 0.004       # (the haze is removed by clean_frames, which keeps the shadow's soft edge)
NAMES = {"body": "draugr", "anchor": "draugr_anchor", "harpoon": "draugr_harpoon"}

t0 = time.time()
scene = C.reset()
if scene.cycles.device != "GPU":
    scene.render.threads_mode = "FIXED"; scene.render.threads = max(1, (os.cpu_count() or 4) - 2)
scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.render.film_transparent = True; scene.render.filter_size = 0.9; scene.render.use_persistent_data = True
cam = C.camera(FRAME, FRAME, base_from_bottom=BASE, ss=1)
C.lights()
catcher = C.shadow_catcher()
yaws = [y + math.pi for y in RC.row_yaws(cam)]          # row_yaws assumes +y front; the draugr faces -y

cb, cw, cc = ML.canvases(WEAPON)
d = np.load(ML.NPZ); zmin, HV = float(d["zmin"]), float(d["hv"])
hb, kb, _ = cb.height_voxels(); _, kw, _ = cw.height_voxels(); _, kc, _ = cc.height_voxels()
assert kc == kb, "the weapon reaches below the feet: the layers would be grounded differently"
_, bobjs, vs, _ = build_blender_mesh(cb, target_world_height=hb * ML.VOX, canonical_height=hb)
_, wobjs, _, _ = build_blender_mesh(cw, target_world_height=hb * ML.VOX, canonical_height=hb)
for o in wobjs:      # build_blender_mesh grounds each canvas at its own lowest voxel: back onto the body's grid
    o.data.transform(mathutils.Matrix.Translation((0.0, 0.0, (kw - kb) * vs)))
for m in bpy.data.materials:
    if m.name.startswith("HeroV6_Emissive") and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and "Emission Strength" in n.inputs:
                n.inputs["Emission Strength"].default_value = 1.25
if WEAPON == "anchor":   # rusted iron, not polished steel (shiny steel turned the raised anchor pink)
    for o in wobjs:
        for m in o.data.materials:
            if m and "Steel" in m.name and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Metallic"].default_value = 0.15; n.inputs["Roughness"].default_value = 0.82
                        if "Specular IOR Level" in n.inputs: n.inputs["Specular IOR Level"].default_value = 0.25
arm = RG.rig(bobjs + wobjs, cc, vs, zmin, HV)
ground = [o for o in bobjs if any(m and "Cloth" in m.name for m in o.data.materials)] or bobjs
print(f"draugr {WEAPON}: height {hb * vs:.2f} world units, rigged in {time.time() - t0:.0f}s", flush=True)


def clean_alpha(a, floor=0.02, keep=0.04, blur=9, pad=4):
    """The shadow catcher leaves faint denoiser speckle all over the canvas, which made every frame trim to the
    whole canvas. Box-blur the alpha, keep the box where it is >= `keep` (figure + its real soft shadow) plus
    `pad`, zero the rest, and lift the remaining floor so the shadow still fades out softly."""
    a = np.clip((a - floor) / (1.0 - floor), 0.0, 1.0)
    c = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    r = blur // 2; h, w = a.shape
    y0 = np.clip(np.arange(h) - r, 0, h); y1 = np.clip(np.arange(h) + r + 1, 0, h)
    x0 = np.clip(np.arange(w) - r, 0, w); x1 = np.clip(np.arange(w) + r + 1, 0, w)
    s = c[y1][:, x1] - c[y0][:, x1] - c[y1][:, x0] + c[y0][:, x0]
    m = s / ((y1 - y0)[:, None] * (x1 - x0)[None, :]) >= keep
    out = np.zeros_like(a)
    if m.any():
        ys, xs = np.nonzero(m)
        ya, yb = max(0, ys.min() - pad), min(h, ys.max() + pad + 1); xa, xb = max(0, xs.min() - pad), min(w, xs.max() + pad + 1)
        out[ya:yb, xa:xb] = a[ya:yb, xa:xb]
    return out


def clean_frames(work):
    for f in sorted(os.listdir(work)):
        if not f.startswith("f_"):
            continue
        p = os.path.join(work, f); img = bpy.data.images.load(p)
        w, h = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
        px[..., 3] = clean_alpha(px[..., 3])
        img.pixels[:] = px.ravel(); img.filepath_raw = p; img.file_format = "PNG"; img.save()
        bpy.data.images.remove(img)


if "--clean-test" in args:   # measure the cleaned trim boxes of frames already in the work dir, then quit
    work = os.path.join(WORK, NAMES["body"])
    for f in sorted(os.listdir(work))[:: max(1, len(os.listdir(work)) // 10)]:
        img = bpy.data.images.load(os.path.join(work, f)); w, h = img.size
        a = clean_alpha(np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[..., 3])[::-1]
        ys, xs = np.nonzero(a > 0)
        print(f"CLEAN {f} {w}x{h}: x {xs.min() - w // 2}..{xs.max() - w // 2}, y {ys.min() - (h - BASE)}..{ys.max() - (h - BASE)}, "
              f"raw>0.03 px {(np.array(img.pixels[3::4]) > 0.03).sum()}", flush=True)
    sys.exit(0)


def run_pass(kind):
    """kind 'body': weapon hidden (the body layer is shared, so no weapon shadow); 'weapon': body as holdout."""
    name = NAMES["body" if kind == "body" else WEAPON]
    anims = RG.LAYER_ANIMS if kind == "body" else [(a, dict(RG.LAYER_ANIMS)[a]) for a in RG.WEAPON_ANIMS[WEAPON]]
    work = os.path.join(WORK, name); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    for o in wobjs: o.hide_render = kind == "body"
    for o in bobjs: o.is_holdout = kind != "body"
    catcher.hide_render = kind != "body"
    order = []; n = 1; t1 = time.time()
    for row in range(8):
        for an, nf in anims:
            for fi in range(nf):
                order.append((row, an, fi, n))
                path = os.path.join(work, f"f_{n:04d}.png"); n += 1
                if row not in DIRS:
                    continue
                RG.apply_pose(arm, ground, an, fi, nf, RG.get_pose_layers, yaw=yaws[row], weapon=WEAPON)
                if kind != "body":
                    hidden = bool(RG.get_pose_layers(an, fi, nf).get("weapon_hidden"))
                    for o in wobjs: o.hide_render = hidden
                scene.render.filepath = path
                bpy.ops.render.render(write_still=True)
        print(f"  {name} row {row} done, {time.time() - t1:.0f}s", flush=True)
    if DIRS != list(range(8)):
        print(f"  {name}: only rows {DIRS} rendered (preview), not packed", flush=True)
        return
    clean_frames(work)
    RL.pack(name, order, work, OUT_DIR, anchor=ANCHOR, mask=False, cutoff=CUTOFF)
    for k in range(1, 8):  # stale extra pages from a bigger earlier pack
        p = os.path.join(OUT_DIR, f"{name}_{k}.png")
        if os.path.exists(p) and f"{name}_{k}.png" not in open(os.path.join(OUT_DIR, f"{name}.json")).read():
            os.remove(p)
    shutil.rmtree(work, ignore_errors=True)
    print(f"[TIER3] {name}: {len(order)} frames, {time.time() - t1:.0f}s", flush=True)


for p in PASSES:
    if p == "body" or p == "weapon":
        run_pass(p)
print(f"done {time.time() - t0:.0f}s", flush=True)
