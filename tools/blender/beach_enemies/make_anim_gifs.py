"""Generate an animated GIF preview directly from exported IdleRealm sprite-sheet atlases.

Reads `assets/rendered/layers/drowned_mariner.{png,json}` and
`assets/rendered/layers/drowned_quartermaster.{png,json}` (direction 1 = SE)
and builds a 3-column x 2-row looping GIF showing RUN, ATTACK (SWING), and DEATH (DIE)
at 1:1 in-game scale on wet coastal sand.

Run with system Python (Pillow):
    python tools/blender/beach_enemies/make_anim_gifs.py
"""

from __future__ import annotations

import json
import os
from PIL import Image, ImageDraw

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_THIS_DIR)))
LAYERS_DIR = os.path.join(_REPO_ROOT, "assets", "rendered", "layers")
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach")


def load_anim_frames(name: str, anim: str, direction: int = 1, cell: int = 256, anchor: tuple[int, int] = (128, 212)) -> list[Image.Image]:
    """Decode trimmed atlas frames for (name, anim, direction) onto 256x256 RGBA canvases."""
    meta_path = os.path.join(LAYERS_DIR, f"{name}.json")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    pages = [Image.open(os.path.join(LAYERS_DIR, p)).convert("RGBA") for p in meta["pages"]]
    entries = meta["anims"][anim][direction]
    frames: list[Image.Image] = []
    ax, ay = anchor
    for page_idx, x, y, w, h, ox, oy in entries:
        canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        crop = pages[int(page_idx)].crop((int(x), int(y), int(x + w), int(y + h)))
        canvas.alpha_composite(crop, (int(ax + ox), int(ay + oy)))
        frames.append(canvas)
    return frames


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cell = 256
    hdr = 34
    row_hdr = 24
    ncols = 3
    nrows = 2
    W = cell * ncols
    H = hdr + nrows * (row_hdr + cell)

    sand_rgb = (0x7E, 0x78, 0x6A)
    bar_rgb = (26, 31, 35)
    txt_col = (224, 242, 240)
    sub_col = (195, 215, 222)

    enemies = [
        ("DROWNED MARINER", "drowned_mariner"),
        ("DROWNED QUARTERMASTER", "drowned_quartermaster"),
    ]
    anims = [("RUN", "run"), ("ATTACK (SWING)", "swing"), ("DEATH (DIE)", "die")]

    # Load all frame sequences (pad DIE with a 2-frame hold at end so death reads clearly before loop)
    data = {}
    for _, slug in enemies:
        data[slug] = {
            "run": load_anim_frames(slug, "run", direction=1),        # 8 frames
            "swing": load_anim_frames(slug, "swing", direction=1),    # 4 frames
            "die": load_anim_frames(slug, "die", direction=1),        # 6 frames
        }
        # Hold final fallen corpse for 2 ticks -> 8 ticks total, syncing cleanly with 8-frame run & 2x 4-frame swing!
        data[slug]["die"] = data[slug]["die"] + [data[slug]["die"][-1], data[slug]["die"][-1]]

    n_ticks = 8
    gif_frames: list[Image.Image] = []

    for tick in range(n_ticks):
        board = Image.new("RGBA", (W, H), (*sand_rgb, 255))
        draw = ImageDraw.Draw(board)

        # Top header bar + column titles
        draw.rectangle([0, 0, W, hdr], fill=(*bar_rgb, 255))
        for c_i, (col_title, _) in enumerate(anims):
            cx = c_i * cell + cell // 2
            bbox = draw.textbbox((0, 0), col_title)
            tw = bbox[2] - bbox[0]
            draw.text((cx - tw // 2, 11), col_title, fill=txt_col)

        for r_i, (ename, slug) in enumerate(enemies):
            y_bar = hdr + r_i * (row_hdr + cell)
            y_img = y_bar + row_hdr
            draw.rectangle([0, y_bar, W, y_img], fill=(*bar_rgb, 255))
            bbox = draw.textbbox((0, 0), ename)
            tw = bbox[2] - bbox[0]
            draw.text((W // 2 - tw // 2, y_bar + 6), ename, fill=sub_col)

            for c_i, (_, akey) in enumerate(anims):
                seq = data[slug][akey]
                fr = seq[tick % len(seq)]
                board.alpha_composite(fr, (c_i * cell, y_img))

        gif_frames.append(board.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    out_gif = os.path.join(OUT_DIR, "beach_enemies_anim_preview.gif")
    gif_frames[0].save(
        out_gif,
        save_all=True,
        append_images=gif_frames[1:],
        duration=135,
        loop=0,
        optimize=True,
    )
    print(f"[make_anim_gifs] Saved {out_gif} ({W}x{H}, {n_ticks} frames)")


if __name__ == "__main__":
    main()
