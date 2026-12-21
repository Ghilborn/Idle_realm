"""Add looping WALK (first_frame == last_frame) + SWING recovery return (end -> start)
onto our existing PixelLab keyframe-guided Drowned Mariner animations!

Reuses already-generated `swing_00..05.png` and `die_00..05.png` in
`build/mockups/beach/pixellab_keyframe/` (only uses 2 new PixelLab jobs).
"""

from __future__ import annotations

import base64
import io
import os
import sys
from PIL import Image, ImageDraw

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
sys.path.insert(0, _THIS_DIR)
sys.path.insert(0, os.path.join(_REPO_ROOT, "tools", "blender", "beach_enemies"))

from pixellab_keyframe_test import _run_keyframe_job, _to_canvas_b64, _place_tile, OUT_DIR  # noqa: E402
from slice_green_sheet_to_gif import chroma_key_green, extract_row_frames  # noqa: E402


def _img_to_b64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    token = os.environ.get("PIXELLAB_API_KEY", "").strip()
    if not token:
        sys.exit("Missing PIXELLAB_API_KEY")
    sheet_path = sys.argv[1]
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. Load existing SWING start/end keyframes & generated frames
    sw_start = Image.open(os.path.join(OUT_DIR, "kf_swing_start.png")).convert("RGBA")
    sw_end = Image.open(os.path.join(OUT_DIR, "kf_swing_end.png")).convert("RGBA")
    swing_down = [Image.open(os.path.join(OUT_DIR, f"swing_{i:02d}.png")).convert("RGBA") for i in range(6)]
    die_frs = [Image.open(os.path.join(OUT_DIR, f"die_{i:02d}.png")).convert("RGBA") for i in range(6)]

    # 2. Generate 4-frame SWING recovery (ground slam -> back up to starting overhead pose!)
    swing_ret = _run_keyframe_job(
        "swing_return",
        _img_to_b64(sw_end),
        _img_to_b64(sw_start),
        "heavy undead sailor pulling rusted iron anchor back up from the ground and raising it overhead to starting pose",
        4,
        token,
    )
    for i, fr in enumerate(swing_ret):
        fr.save(os.path.join(OUT_DIR, f"swing_ret_{i:02d}.png"))

    # Full seamless 8-frame SWING loop: 6f slam down + 2 middle recovery frames (skipping duplicate endpoints!)
    swing_full = swing_down + swing_ret[1:3]

    # 3. Generate seamless 8-frame WALK loop using RUN F1 as BOTH first_frame and last_frame!
    sheet = chroma_key_green(Image.open(sheet_path).convert("RGB"))
    run_crops = extract_row_frames(sheet, 0)
    die_crops = extract_row_frames(sheet, 2)
    ref_scale = 92.0 / float(max(die_crops[0].size[1], 1))
    walk_kf_img, walk_kf_b64 = _to_canvas_b64(run_crops[1], ref_scale)
    walk_kf_img.save(os.path.join(OUT_DIR, "kf_walk_loop.png"))

    walk_frs = _run_keyframe_job(
        "walk",
        walk_kf_b64,
        walk_kf_b64,
        "smooth looping heavy shambling walk cycle moving right, alternating left and right footsteps, rusted iron anchor held in right hand, teal lantern swaying on left hip",
        8,
        token,
    )
    for i, fr in enumerate(walk_frs):
        fr.save(os.path.join(OUT_DIR, f"walk_{i:02d}.png"))

    # 4. Build clean 3-column 8-tick looping GIF (WALK 8f | SWING FULL LOOP 8f | DIE 6f + 2f hold)
    walk_tiles = [_place_tile(f) for f in walk_frs]
    swing_tiles = [_place_tile(f) for f in swing_full]
    die_tiles = [_place_tile(f) for f in die_frs]
    die_loop = die_tiles + [die_tiles[-1], die_tiles[-1]]

    cell, hdr = 256, 36
    W, H = cell * 3, hdr + cell
    sand = (0x7E, 0x78, 0x6A, 255)
    bar = (26, 31, 35, 255)
    titles = ["KEYFRAME WALK (8F LOOP)", "KEYFRAME SWING (8F RETURN)", "KEYFRAME DIE (6F)"]

    gif_frames = []
    for t in range(8):
        b = Image.new("RGBA", (W, H), sand)
        dr = ImageDraw.Draw(b)
        dr.rectangle([0, 0, W, hdr], fill=bar)
        for ci, ttl in enumerate(titles):
            bb = dr.textbbox((0, 0), ttl)
            dr.text((ci * cell + (cell - (bb[2] - bb[0])) // 2, 12), ttl, fill=(224, 242, 240))
        b.alpha_composite(walk_tiles[t % len(walk_tiles)], (0, hdr))
        b.alpha_composite(swing_tiles[t % len(swing_tiles)], (cell, hdr))
        b.alpha_composite(die_loop[t], (cell * 2, hdr))
        gif_frames.append(b.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    out_gif = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "pixellab_keyframe_anim.gif")
    gif_frames[0].save(out_gif, save_all=True, append_images=gif_frames[1:], duration=135, loop=0, optimize=True)
    print(f"[pixellab_kf_full] SAVED 3-COLUMN GIF -> {out_gif}")


if __name__ == "__main__":
    main()
