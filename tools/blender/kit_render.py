"""Tier-3 kit render (milestone 14.11): renders one sheet of kit_catalog.py at game size (1x), each
piece on its own with the shared camera and light, no ground shadows, trimmed to its pixels and
shelf-packed into <out_dir>/<sheet>.png (pages <sheet>_2.png ... past MAX_H), with
<sheet>.json: {"pieces": {id: {"page", "rect": [x, y, w, h], "anchor": [ax, ay], ...meta}}}.
The anchor is the world origin of the piece (edge midpoint / vertex / cell centre at its base z)
in rect pixels.

    blender -b --python tools/blender/kit_render.py -- <sheet> <out_dir> [--samples=48] [--only=id,id]

Sheets: walls_<district>, roofs_<district> (slum common wealthy civic castle), furniture, props,
terrain, fort, docks_farm. Run all: tools/blender/kit_render_all.sh (background, logs).
"""
import json
import os
import sys
import time

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_catalog as KCAT  # noqa: E402
import kit_pieces as K  # noqa: E402
import voxelize as V  # noqa: E402

VOXEL = 0.022727
MAX_W, MAX_H = 2048, 2048
PAD = 1
# Render canvas per piece (w, h, anchor height from the bottom); pieces touching an edge are
# reported as CLIPPED in the log.
CANVAS = {"walls": (256, 320, 80), "roofs": (512, 448, 150), "furniture": (256, 288, 80), "props": (384, 384, 110),
          "terrain": (256, 256, 90), "fort": (512, 512, 150), "docks_farm": (512, 512, 150)}

argv = sys.argv[sys.argv.index("--") + 1:]
sheet, out_dir = argv[0], argv[1]
CELL_W, CELL_H, BASE = CANVAS[sheet.split("_")[0] if sheet.split("_")[0] in CANVAS else sheet]
opts = dict(a[2:].split("=", 1) for a in argv[2:] if a.startswith("--") and "=" in a)
only = set(opts["only"].split(",")) if "only" in opts else None
os.makedirs(out_dir, exist_ok=True)

C.reset()
scene = bpy.context.scene
scene.cycles.samples = int(opts.get("samples", 48))
scene.cycles.use_denoising = True
cam = C.camera(CELL_W, CELL_H, base_from_bottom=BASE, ss=1)
C.lights()
V.FILL = False

pieces = KCAT.SHEETS[sheet]()
if only:
    pieces = [p for p in pieces if p[0] in only]
t0 = time.time()
tmp = os.path.join(bpy.app.tempdir or out_dir, f"_{sheet}_cell.png")  # outside assets/ (locks, strays)
crops = []  # (id, img, anchor, meta)
ax0, ay0 = CELL_W // 2, CELL_H - BASE
for i, (pid, build, meta) in enumerate(pieces):
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    build()
    if "dry" in opts:
        print(f"built {pid}", flush=True)
        continue
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    V.voxelize([o for o in objs if not o.get("smooth")], VOXEL, world=True)
    for o in objs:
        if o.get("smooth"):
            K.recalc(o)
    C.render(tmp)
    img = C.load_rgba(tmp)
    a = img[..., 3]
    ys, xs = np.nonzero(a > 0.004)
    if len(xs) == 0:
        print(f"EMPTY {pid}", flush=True)
        continue
    x0, x1 = max(0, xs.min() - PAD), min(CELL_W, xs.max() + 1 + PAD)
    y0, y1 = max(0, ys.min() - PAD), min(CELL_H, ys.max() + 1 + PAD)
    if xs.min() == 0 or ys.min() == 0 or xs.max() == CELL_W - 1 or ys.max() == CELL_H - 1:
        print(f"CLIPPED {pid}", flush=True)
    crops.append((pid, img[y0:y1, x0:x1].copy(), (ax0 - x0, ay0 - y0), meta))
    print(f"piece {i + 1}/{len(pieces)} {pid} {x1 - x0}x{y1 - y0} {time.time() - t0:.0f}s", flush=True)
if os.path.exists(tmp):
    os.remove(tmp)
if "dry" in opts:
    print(f"dry run ok: {len(pieces)} pieces", flush=True)
    sys.exit(0)

# Shelf packing, tallest first, onto pages of at most MAX_W x MAX_H.
order = sorted(range(len(crops)), key=lambda k: -crops[k][1].shape[0])
pages = [[]]
x = y = row_h = 0
for k in order:
    h, w = crops[k][1].shape[:2]
    if x + w > MAX_W:
        x, y, row_h = 0, y + row_h, 0
    if y + h > MAX_H:
        pages.append([])
        x = y = row_h = 0
    pages[-1].append((k, x, y))
    x += w
    row_h = max(row_h, h)
index = {"sheet": sheet, "scale": "1x (display px)", "pages": [], "pieces": {}}
for pi, page in enumerate(pages):
    if not page:
        continue
    pw = max(x + crops[k][1].shape[1] for k, x, _y in page)
    ph = max(y + crops[k][1].shape[0] for k, _x, y in page)
    canvas = np.zeros((ph, pw, 4), dtype=np.float32)
    name = f"{sheet}.png" if pi == 0 else f"{sheet}_{pi + 1}.png"
    for k, x, y in page:
        pid, img, anc, meta = crops[k]
        h, w = img.shape[:2]
        canvas[y:y + h, x:x + w] = img
        index["pieces"][pid] = {"page": name, "rect": [x, y, w, h], "anchor": [int(anc[0]), int(anc[1])], **meta}
    C.save_rgba(canvas, os.path.join(out_dir, name))
    index["pages"].append(name)
with open(os.path.join(out_dir, f"{sheet}.json"), "w") as fh:
    json.dump(index, fh, indent=1, sort_keys=True)
print(f"saved {sheet}: {len(crops)} pieces, {len(index['pages'])} page(s) in {time.time() - t0:.0f}s", flush=True)
