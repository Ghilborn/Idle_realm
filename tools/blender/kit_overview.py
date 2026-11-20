"""Contact-sheet overview of the rendered kit, plus an APK size estimate (lossy WebP, as the
character sheets import).

    blender -b --python tools/blender/kit_overview.py -- <buildings_dir> <out.png> [webp_dir]

Stacks every sheet page at half size on a dark background with a coloured bar per sheet group;
with webp_dir, saves each page as WebP (quality 49, alpha) there and prints the total size.
"""
import glob
import json
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
webp_dir = argv[2] if len(argv) > 2 else None
order = ["walls_slum", "walls_common", "walls_wealthy", "walls_civic", "walls_castle", "roofs_slum", "roofs_common",
         "roofs_wealthy", "roofs_civic", "roofs_castle", "furniture", "props", "terrain", "fort", "docks_farm"]
pages = []
for s in order:
    j = os.path.join(src, f"{s}.json")
    if os.path.exists(j):
        pages += [(s, os.path.join(src, p)) for p in json.load(open(j))["pages"]]
W = 1024
blocks = []
total_png = total_webp = 0
for s, p in pages:
    total_png += os.path.getsize(p)
    img = C.load_rgba(p)
    if webp_dir:
        os.makedirs(webp_dir, exist_ok=True)
        im = bpy.data.images.load(p)
        im.file_format = "WEBP"
        scene = bpy.context.scene
        scene.render.image_settings.file_format = "WEBP"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.image_settings.quality = 49
        dst = os.path.join(webp_dir, os.path.splitext(os.path.basename(p))[0] + ".webp")
        im.save_render(dst, scene=scene)
        bpy.data.images.remove(im)
        total_webp += os.path.getsize(dst)
    h, w = img.shape[:2]
    h2, w2 = h // 2, w // 2
    small = C.downsample(img[:h2 * 2, :w2 * 2], 2)
    block = np.zeros((h2 + 8, W, 4), dtype=np.float32)
    block[..., 0:3] = (0.075, 0.066, 0.05)
    block[..., 3] = 1.0
    hue = {"walls": (0.55, 0.35, 0.15), "roofs": (0.3, 0.35, 0.5), "furniture": (0.45, 0.2, 0.2),
           "props": (0.3, 0.45, 0.25), "terrain": (0.4, 0.4, 0.4), "fort": (0.25, 0.25, 0.3),
           "docks": (0.2, 0.35, 0.45)}[s.split("_")[0]]
    block[0:4, :, 0:3] = hue
    ww = min(w2, W)
    a = small[:, :ww, 3:4]
    block[6:6 + h2, :ww, 0:3] = small[:, :ww, 0:3] * a + block[6:6 + h2, :ww, 0:3] * (1 - a)
    blocks.append(block)
sheet = np.concatenate(blocks, axis=0)
C.save_rgba(sheet, out)
print(f"overview -> {out} ({sheet.shape[1]}x{sheet.shape[0]}), {len(pages)} pages", flush=True)
print(f"SIZE png {total_png / 1e6:.2f} MB" + (f", webp q49 {total_webp / 1e6:.2f} MB" if webp_dir else ""), flush=True)
