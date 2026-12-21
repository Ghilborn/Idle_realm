"""Slice a 3x4 chroma-key green 2D sprite sheet (RUN / SWING / DIE) into clean,
foot-anchored, despilled IdleRealm 1:1 in-game GIFs on wet coastal sand! (Pure Pillow.)

Usage:
    python tools/blender/beach_enemies/slice_green_sheet_to_gif.py <input_sheet.jpg>
"""

from __future__ import annotations

import math
import os
import sys
from PIL import Image, ImageDraw

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_THIS_DIR)))
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach")


def chroma_key_green(pil_rgb: Image.Image) -> Image.Image:
    """Clean green-screen removal + despill on fringe pixels + left-margin label removal."""
    w, h = pil_rgb.size
    px = pil_rgb.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()
    label_x_max = int(w * 0.085)

    is_bg = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            mx = r if r > b else b
            greenness = g - mx
            if (greenness > 56 and g > 115) or (x < label_x_max and r < 80 and g < 90 and b < 80):
                is_bg[y][x] = True

    # Despill & soft feather within 2px of background
    for y in range(h):
        for x in range(w):
            if is_bg[y][x]:
                continue
            r, g, b = px[x, y]
            mx = r if r > b else b
            greenness = g - mx
            near_bg = False
            for dy in (-2, -1, 0, 1, 2):
                yy = y + dy
                if 0 <= yy < h:
                    for dx in (-2, -1, 0, 1, 2):
                        xx = x + dx
                        if 0 <= xx < w and is_bg[yy][xx]:
                            near_bg = True
                            break
                if near_bg:
                    break
            a = 255
            if near_bg and greenness > 20:
                g = min(g, mx + 10)
                if greenness > 28:
                    a = max(0, min(255, int(255 * (1.0 - (greenness - 28) / 34.0))))
            opx[x, y] = (r, g, b, a)
    return out


def extract_row_frames(sheet: Image.Image, row_idx: int, n_rows: int = 3, n_cols: int = 4) -> list[Image.Image]:
    """Split each row by actual empty vertical gaps so wide poses (like lying-flat DIE) never clip neighbors."""
    W, H = sheet.size
    rh = H // n_rows
    y0 = row_idx * rh
    y1 = H if row_idx == n_rows - 1 else (row_idx + 1) * rh
    row = sheet.crop((0, y0, W, y1))
    rw, r_h = row.size
    rpx = row.load()

    # Find horizontal spans of non-transparent columns (ignoring tiny <12px noise)
    col_has_fg = [False] * rw
    for x in range(rw):
        for y in range(r_h):
            if rpx[x, y][3] > 50:
                col_has_fg[x] = True
                break

    spans = []
    in_span = False
    s0 = 0
    for x, fg in enumerate(col_has_fg):
        if fg and not in_span:
            s0 = x
            in_span = True
        elif not fg and in_span:
            if x - s0 >= 18:
                spans.append((s0, x))
            in_span = False
    if in_span and rw - s0 >= 18:
        spans.append((s0, rw))

    # Merge any tiny <8px gap inside a single character (e.g. between anchor & coat)
    merged = []
    for a, b in spans:
        if merged and (a - merged[-1][1]) < 14:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))

    # Fallback to equal splits if row didn't split cleanly into n_cols
    if len(merged) != n_cols:
        x_start = int(W * 0.055)
        cw = (W - x_start) / float(n_cols)
        merged = [(int(x_start + c * cw), int(x_start + (c + 1) * cw)) for c in range(n_cols)]

    frames = []
    for cx0, cx1 in merged:
        cell = row.crop((cx0, 0, cx1, r_h))
        bbox = cell.getbbox()
        frames.append(cell.crop(bbox) if bbox else Image.new("RGBA", (64, 64), (0, 0, 0, 0)))
    return frames


def place_frame_on_tile(
    crop: Image.Image,
    ref_scale: float,
    cell: int = 256,
    foot_y: int = 212,
    is_lying_flat: bool = False,
) -> Image.Image:
    cw, ch = crop.size
    nw = max(1, int(round(cw * ref_scale)))
    nh = max(1, int(round(ch * ref_scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)

    # Weighted horizontal centroid of bottom 22% (feet!) for rock-solid zero-jitter anchoring
    rpx = resized.load()
    sum_w = 0.0
    sum_x = 0.0
    y_bot0 = max(0, int(nh * 0.78))
    for y in range(y_bot0, nh):
        for x in range(nw):
            a = rpx[x, y][3]
            if a > 40:
                sum_w += a
                sum_x += a * x
    foot_cx = (sum_x / sum_w) if sum_w > 1.0 else (nw * 0.5)

    # Grounded isometric contact shadow
    canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    sh = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    spx = sh.load()
    cx = cell * 0.5
    sh_rx = max(24.0, nw * 0.46) if is_lying_flat else 42.0
    sh_ry = 16.0 if is_lying_flat else 13.0
    for y in range(max(0, int(foot_y - sh_ry - 4)), min(cell, int(foot_y + sh_ry + 4))):
        dy = (y - (foot_y - 2.0)) / sh_ry
        dy2 = dy * dy
        if dy2 >= 1.0:
            continue
        for x in range(max(0, int(cx - sh_rx - 4)), min(cell, int(cx + sh_rx + 4))):
            dx = (x - cx) / sh_rx
            d2 = dx * dx + dy2
            if d2 < 1.0:
                a = int(((1.0 - d2) ** 1.6) * 108)
                spx[x, y] = (0, 0, 0, a)
    canvas.alpha_composite(sh, (0, 0))

    paste_x = max(2, min(cell - nw - 2, int(round(cx - foot_cx))))
    paste_y = max(2, min(cell - nh - 2, int(round(foot_y - nh))))
    canvas.alpha_composite(resized, (paste_x, paste_y))
    return canvas


def main():
    src_path = sys.argv[1]
    os.makedirs(OUT_DIR, exist_ok=True)

    pil_in = Image.open(src_path).convert("RGB")
    sheet_rgba = chroma_key_green(pil_in)

    run_crops = extract_row_frames(sheet_rgba, 0)
    swing_crops = extract_row_frames(sheet_rgba, 1)
    die_crops = extract_row_frames(sheet_rgba, 2)

    standing_h = max(run_crops[0].size[1], die_crops[0].size[1])
    ref_scale = 156.0 / float(max(standing_h, 1))

    run_tiles = [place_frame_on_tile(c, ref_scale) for c in run_crops]
    swing_tiles = [place_frame_on_tile(c, ref_scale) for c in swing_crops]
    die_tiles = [
        place_frame_on_tile(die_crops[0], ref_scale, is_lying_flat=False),
        place_frame_on_tile(die_crops[1], ref_scale, is_lying_flat=False),
        place_frame_on_tile(die_crops[2], ref_scale, is_lying_flat=True),
        place_frame_on_tile(die_crops[3], ref_scale, is_lying_flat=True),
    ]

    cell, hdr = 256, 36
    W, H = cell * 3, hdr + cell
    sand = (0x7E, 0x78, 0x6A, 255)
    bar = (26, 31, 35, 255)
    titles = ["RUN (2D SHEET)", "SWING (2D SHEET)", "DIE (2D SHEET)"]

    run8 = run_tiles + run_tiles
    swing8 = swing_tiles + swing_tiles
    die8 = die_tiles + [die_tiles[-1]] * 4

    gif_frames = []
    for t in range(8):
        board = Image.new("RGBA", (W, H), sand)
        draw = ImageDraw.Draw(board)
        draw.rectangle([0, 0, W, hdr], fill=bar)
        for ci, ttl in enumerate(titles):
            bb = draw.textbbox((0, 0), ttl)
            draw.text((ci * cell + (cell - (bb[2] - bb[0])) // 2, 12), ttl, fill=(224, 242, 240))
        board.alpha_composite(run8[t], (0, hdr))
        board.alpha_composite(swing8[t], (cell, hdr))
        board.alpha_composite(die8[t], (cell * 2, hdr))
        gif_frames.append(board.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))

    out_gif = os.path.join(OUT_DIR, "direct_2d_sheet_anim.gif")
    gif_frames[0].save(
        out_gif,
        save_all=True,
        append_images=gif_frames[1:],
        duration=165,
        loop=0,
        optimize=True,
    )

    for aname, tiles, dur in (
        ("mariner_2d_run.gif", run_tiles, 155),
        ("mariner_2d_swing.gif", swing_tiles, 165),
        ("mariner_2d_die.gif", die_tiles + [die_tiles[-1], die_tiles[-1]], 200),
    ):
        seq = []
        for tile in tiles:
            bg = Image.new("RGBA", (cell, cell), sand)
            bg.alpha_composite(tile, (0, 0))
            seq.append(bg.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT))
        seq[0].save(os.path.join(OUT_DIR, aname), save_all=True, append_images=seq[1:], duration=dur, loop=0, optimize=True)

    chk = Image.new("RGBA", (W, H), sand)
    d = ImageDraw.Draw(chk)
    d.rectangle([0, 0, W, hdr], fill=bar)
    for ci, ttl in enumerate(["RUN F2", "SWING IMPACT", "DIE F2"]):
        bb = d.textbbox((0, 0), ttl)
        d.text((ci * cell + (cell - (bb[2] - bb[0])) // 2, 12), ttl, fill=(224, 242, 240))
    chk.alpha_composite(run_tiles[1], (0, hdr))
    chk.alpha_composite(swing_tiles[2], (cell, hdr))
    chk.alpha_composite(die_tiles[1], (cell * 2, hdr))
    chk.save(os.path.join(OUT_DIR, "direct_2d_sheet_check.png"))
    print(f"[slice_green_sheet] DONE -> {out_gif}")


if __name__ == "__main__":
    main()
