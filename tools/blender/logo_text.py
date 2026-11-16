"""Edits the Skunk Season logo: replaces the small line "TRAIL CO." with "TRAIL & AI CO.".

  blender -b -P tools/blender/logo_text.py -- <source.png> <out.png> [out_size]

The old text is blanked out and the new text is rendered with Bahnschrift (a close match
for the original lettering), sized to the old text's capital height and fitted under the
rule above it. Run once; the result lives in assets/ui/skunk_season_logo.png."""

import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
OUT_SIZE = int(argv[2]) if len(argv) > 2 else 0
NEW_TEXT = "TRAIL & AI CO."
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
EMBOLDEN = 9  # pixels of growth at render size (the render is about 8x the final text)


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]  # top row first
    return px


def save(px, path):
    h, w = px.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels = np.ascontiguousarray(px[::-1]).ravel()
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def render_text(text, height_px):
    """Renders `text` black on white and returns a tight greyscale crop (0 = ink)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0, 0, 0)
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    world.color = (1, 1, 1)
    scene.world = world
    scene.display.shading.background_type = "WORLD"
    curve = bpy.data.curves.new("t", "FONT")
    curve.body = text
    curve.font = bpy.data.fonts.load(FONT)
    curve.align_x = "CENTER"
    curve.space_character = 1.28  # open the letter spacing like the original
    curve.space_word = 1.4
    curve.size = 1.0
    obj = bpy.data.objects.new("t", curve)
    scene.collection.objects.link(obj)
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    cam.ortho_scale = 16.0
    camo = bpy.data.objects.new("c", cam)
    camo.location = (0, 0, 10)
    scene.collection.objects.link(camo)
    scene.camera = camo
    scene.render.resolution_x = 3200
    scene.render.resolution_y = 600
    cam.ortho_scale = 16.0
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    tmp = os.path.join(os.path.dirname(OUT), "_text_tmp.png")
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    px = load(tmp)
    ink = px[..., 0] < 0.5
    ys, xs = np.where(ink)
    crop = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1, 0]
    os.remove(tmp)
    # A little heavier, like the original lettering: grow the ink a few pixels.
    ink_mask = crop < 0.5
    for _ in range(EMBOLDEN):
        grown = ink_mask.copy()
        grown[1:] |= ink_mask[:-1]
        grown[:-1] |= ink_mask[1:]
        grown[:, 1:] |= ink_mask[:, :-1]
        grown[:, :-1] |= ink_mask[:, 1:]
        ink_mask = grown
    crop = np.where(ink_mask, 0.0, 1.0).astype(np.float32)
    return crop


def main():
    src = load(SRC)
    h, w = src.shape[:2]
    # The old text: dark pixels in the band under the rule, between the rule's ends.
    band = src[772:838, 335:672, 0] < 0.5
    rows = np.where(band.any(axis=1))[0]
    # The rule is the thin first row-group; the text is the group after the gap.
    groups = np.split(rows, np.where(np.diff(rows) > 3)[0] + 1)
    text_rows = max(groups, key=len)  # the text is the tall group (the rule is a thin one)
    y0, y1 = 772 + text_rows.min(), 772 + text_rows.max()
    cols = np.where((src[y0:y1 + 1, 335:672, 0] < 0.5).any(axis=0))[0]
    x0, x1 = 335 + cols.min(), 335 + cols.max()
    cap_h = y1 - y0 + 1
    cx = (x0 + x1) / 2.0
    print("old text box", x0, y0, x1, y1, "cap height", cap_h)
    # Blank it out (a little margin), keeping the rule above.
    src[y0 - 4:y1 + 5, x0 - 8:x1 + 9, :3] = 1.0
    src[y0 - 4:y1 + 5, x0 - 8:x1 + 9, 3] = 1.0
    # New text: same capital height, but never wider than the rule.
    crop = render_text(NEW_TEXT, cap_h)
    th, tw = crop.shape
    scale = cap_h / float(th)
    max_w = 395.0
    if tw * scale > max_w:
        scale = max_w / tw
    nh, nw = max(1, int(round(th * scale))), max(1, int(round(tw * scale)))
    img = bpy.data.images.new("txt", tw, th, alpha=True)
    rgba = np.ones((th, tw, 4), dtype=np.float32)
    rgba[..., :3] = crop[..., None]
    img.pixels = np.ascontiguousarray(rgba[::-1]).ravel()
    img.scale(nw, nh)
    small = np.array(img.pixels[:], dtype=np.float32).reshape(nh, nw, 4)[::-1]
    ink = 1.0 - small[..., 0]  # 1 where black
    left = int(round(cx - nw / 2.0))
    top = int(round((y0 + y1) / 2.0 - nh / 2.0))
    region = src[top:top + nh, left:left + nw, :3]
    region[...] = region * (1.0 - ink[..., None])  # black ink over white
    src[top:top + nh, left:left + nw, :3] = region
    if OUT_SIZE and OUT_SIZE != w:
        big = bpy.data.images.new("big", w, h, alpha=True)
        big.pixels = np.ascontiguousarray(src[::-1]).ravel()
        big.scale(OUT_SIZE, OUT_SIZE)
        out = np.array(big.pixels[:], dtype=np.float32).reshape(OUT_SIZE, OUT_SIZE, 4)[::-1]
        save(out, OUT)
    else:
        save(src, OUT)
    print("saved", OUT)


main()
