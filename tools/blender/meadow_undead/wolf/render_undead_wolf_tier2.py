"""Tier 2 Rig, Animation & White Claw-Swipe FX Verification Renderer for 3x Undead Wolf Boss.

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_undead/wolf/render_undead_wolf_tier2.py -- --art-scale=2
    (Pass `--fx-only` to rapidly render ONLY `wolf_swing_fx.png` for FX polish!)

Outputs in <worktree>/build/mockups/meadow_undead/wolf_tier2/:
    - undead_wolf_tier2.png         (Full-res 1:1 512x512 tiles, 4096px wide on #4e6b38)
    - undead_wolf_tier2_review.png  (Compact 2048px-wide review sheet, crisp 0.5x 256px tiles on #4e6b38)
    - wolf_swing_fx.png             (Dedicated 1:1 512px swing FX board: Top SE F0-F3, Bottom W/E/S/SW peak F1)
    - undead_wolf_tier2_meta.json   (Per-frame body+FX margin / zero-clip audit + render timings)
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
_WORKTREE_ROOT = os.path.abspath(os.path.join(_BLENDER_DIR, "..", ".."))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
from meadow_neon_v2.animals.render_animals import draw_text, draw_text_centered
from meadow_undead.wolf.build_undead_wolf import build_undead_wolf
from meadow_undead.wolf.undead_wolf_rig import (
    DIR_NAMES,
    build_skinned_undead_wolf,
    apply_boss_pose,
    get_boss_pose,
)

OUT_DIR = os.path.join(_WORKTREE_ROOT, "build", "mockups", "meadow_undead", "wolf_tier2")
SAMPLES = 14
FRAME = 512
BASE_FROM_BOTTOM = 110
MEADOW_SRGB = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
BAR_SRGB = np.array([0.13, 0.18, 0.10], dtype=np.float32)
SUB_BAR_SRGB = np.array([0.17, 0.23, 0.13], dtype=np.float32)


def _setup_boss_se_scene():
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True
    cam = C.camera(FRAME, FRAME, base_from_bottom=BASE_FROM_BOTTOM, ss=1)
    C.lights()
    C.shadow_catcher(size=16.0)
    # IdleRealm row_yaws assumes +Y front; Undead Wolf faces -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _render_frame_rgba(scene, tmp_path: str) -> tuple[np.ndarray, dict]:
    scene.render.filepath = tmp_path
    bpy.ops.render.render(write_still=True)
    rgba = C.load_rgba(tmp_path)

    # Audit opaque boss body + bright FX trails (exclude dark translucent ground shadow where rgb~0)
    lum = rgba[..., 0] * 0.299 + rgba[..., 1] * 0.587 + rgba[..., 2] * 0.114
    fg_mask = (rgba[..., 3] > 0.85) | ((rgba[..., 3] > 0.22) & (lum > 0.35))
    ys, xs = np.where(fg_mask)
    if len(xs) > 0:
        h, w = rgba.shape[:2]
        margins = {
            "L": int(xs.min()),
            "R": int(w - 1 - xs.max()),
            "T": int(ys.min()),
            "B": int(h - 1 - ys.max()),
            "clipped": bool(xs.min() == 0 or xs.max() == w - 1 or ys.min() == 0 or ys.max() == h - 1),
        }
    else:
        margins = {"L": 0, "R": 0, "T": 0, "B": 0, "clipped": True}
    return rgba, margins


def _compose_sheet(
    title: str,
    rows: list[tuple[str, list[tuple[str, np.ndarray]]]],
    tile_px: int,
    out_path: str,
):
    """Stitch rows of RGBA frames (at 1:1 `tile_px=512` or 0.5x `tile_px=256`) onto `#4e6b38`."""
    cols = max(len(frames) for _, frames in rows)
    scale_factor = 1 if tile_px == FRAME else FRAME // tile_px
    txt_scale = 3 if tile_px >= 512 else 2
    header_h = 54 if tile_px >= 512 else 38
    row_hdr_h = 36 if tile_px >= 512 else 26
    sub_lbl_h = 32 if tile_px >= 512 else 22
    row_block_h = row_hdr_h + tile_px + sub_lbl_h

    W = cols * tile_px
    H = header_h + len(rows) * row_block_h

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = MEADOW_SRGB
    board[..., 3] = 1.0

    board[:header_h, :, :3] = BAR_SRGB
    draw_text_centered(
        board, title, W // 2, (header_h - 7 * txt_scale) // 2,
        scale=txt_scale, color=(0.94, 0.93, 0.84),
    )

    y_cur = header_h
    for row_title, frames in rows:
        board[y_cur:y_cur + row_hdr_h, :, :3] = SUB_BAR_SRGB
        draw_text(
            board, row_title, 16, y_cur + (row_hdr_h - 7 * txt_scale) // 2,
            scale=txt_scale, color=(0.90, 0.90, 0.80),
        )
        y_img = y_cur + row_hdr_h
        y_sub = y_img + tile_px
        board[y_sub:y_sub + sub_lbl_h, :, :3] = BAR_SRGB

        for ci, (flabel, rgba_full) in enumerate(frames):
            rgba = C.downsample(rgba_full, scale_factor) if scale_factor > 1 else rgba_full
            x0 = ci * tile_px
            a = rgba[..., 3:4]
            comp = rgba[..., :3] * a + MEADOW_SRGB * (1.0 - a)
            board[y_img:y_img + tile_px, x0:x0 + tile_px, :3] = np.clip(comp, 0.0, 1.0)
            board[y_img:y_img + tile_px, x0:x0 + tile_px, 3] = 1.0
            if ci > 0:
                board[y_img:y_img + tile_px, x0:x0 + 1, :3] = MEADOW_SRGB * 0.80
            draw_text_centered(
                board, flabel, x0 + tile_px // 2, y_sub + (sub_lbl_h - 7 * txt_scale) // 2,
                scale=txt_scale, color=(0.88, 0.86, 0.92),
            )

        for ci in range(len(frames), cols):
            x0 = ci * tile_px
            board[y_img:y_img + tile_px, x0:x0 + tile_px, :3] = MEADOW_SRGB * 0.88
            if ci > 0:
                board[y_img:y_img + tile_px, x0:x0 + 1, :3] = MEADOW_SRGB * 0.74

        y_cur += row_block_h

    C.save_rgba(board, out_path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    fx_only = "--fx-only" in sys.argv
    t0 = time.perf_counter()

    canvas = build_undead_wolf()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_boss_se_scene()
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_undead_wolf(canvas)
    t_rig = time.perf_counter() - t1

    tmp_png = os.path.join(OUT_DIR, "_tmp_uw_t2_frame.png")
    se_yaw = yaws[5]  # Row 5 = "se" (+pi/2)
    dir_yaw = {name: yaws[idx] for idx, name in enumerate(DIR_NAMES)}

    t2 = time.perf_counter()
    clip_audit = {}
    clipped_frames = []
    frame_count = 0

    def _cap(key: str, anim: str, fi: int, yaw: float):
        nonlocal frame_count
        pose, gm = get_boss_pose(anim, fi)
        apply_boss_pose(arm_obj, mesh_objs, info, pose, yaw=yaw, ground_mode=gm)
        rgba, m = _render_frame_rgba(scene, tmp_png)
        clip_audit[key] = m
        if m["clipped"] or min(m["L"], m["R"], m["T"], m["B"]) < 20:
            clipped_frames.append((key, m))
        frame_count += 1
        return rgba

    # 1. Always render SE Swing F0..F3 + Multi-Direction Peak F1 (W, E, S, SW) -> wolf_swing_fx.png
    se_swing = [(f"SE SWING F{fi}", _cap(f"swing_{fi}", "swing", fi, se_yaw)) for fi in range(4)]
    multi_f1 = [
        ("W PEAK F1",  _cap("swing_f1_w",  "swing", 1, dir_yaw["w"])),
        ("E PEAK F1",  _cap("swing_f1_e",  "swing", 1, dir_yaw["e"])),
        ("S PEAK F1",  _cap("swing_f1_s",  "swing", 1, dir_yaw["s"])),
        ("SW PEAK F1", _cap("swing_f1_sw", "swing", 1, dir_yaw["sw"])),
    ]

    fx_rows = [
        ("TOP: SE SWING WHITE CLAW-SWIPE PROGRESSION (F0 COIL - F1 PEAK - F2 FOLLOW - F3 FADE)", se_swing),
        ("BOTTOM: MULTI-DIRECTION PEAK F1 CLAW-SWIPE VERIFICATION (W / E / S / SW)", multi_f1),
    ]
    p_fx = os.path.join(OUT_DIR, "wolf_swing_fx.png")
    _compose_sheet(
        f"3X UNDEAD WOLF BOSS - WHITE CLAW-SWIPE FX (1:1 512PX, {SAMPLES} SPP)",
        fx_rows, tile_px=512, out_path=p_fx,
    )

    if not fx_only:
        # 2. Full Tier 2 sheet (reuse already-rendered SE swing F0..F3!)
        row_dirs = [(f"{d.upper()} ({idx})", _cap(f"dir_{d}", "stance", 0, yaws[idx])) for idx, d in enumerate(DIR_NAMES)]
        row_run = [(f"RUN F{fi}", _cap(f"run_{fi}", "run", fi, se_yaw)) for fi in range(8)]
        row_act = [(f"SWING F{fi}", se_swing[fi][1]) for fi in range(4)]
        for fi in range(2):
            row_act.append((f"BLOCK F{fi}", _cap(f"block_{fi}", "block", fi, se_yaw)))
        for fi in (1, 2):
            row_act.append((f"STANCE F{fi}", _cap(f"stance_{fi}", "stance", fi, se_yaw)))
        row_die = [(f"DIE F{fi}", _cap(f"die_{fi}", "die", fi, se_yaw)) for fi in range(6)]

        rows = [
            ("ROW 1: 8-DIRECTION STANCE TURNAROUND (W, NW, N, NE, E, SE, S, SW)", row_dirs),
            ("ROW 2: SE RUN GALLOP LOOP (FRAMES 0-7)", row_run),
            ("ROW 3: SE SWING WHITE CLAW-SWIPE (F0-F3)  +  BLOCK (F0-F1)  +  STANCE (F1-F2)", row_act),
            ("ROW 4: SE DIE COLLAPSE ONTO GROUND (FRAMES 0-5)", row_die),
        ]
        p_full = os.path.join(OUT_DIR, "undead_wolf_tier2.png")
        p_review = os.path.join(OUT_DIR, "undead_wolf_tier2_review.png")
        _compose_sheet(
            f"3X UNDEAD WOLF BOSS - TIER 2 RIG + CLAW FX (1:1 512PX, ART SCALE 2.0, {SAMPLES} SPP)",
            rows, tile_px=512, out_path=p_full,
        )
        _compose_sheet(
            f"3X UNDEAD WOLF BOSS - TIER 2 REVIEW + CLAW FX (0.5X OF 512PX, {SAMPLES} SPP)",
            rows, tile_px=256, out_path=p_review,
        )

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    t_render = time.perf_counter() - t2
    total_s = time.perf_counter() - t0

    min_L = min(m["L"] for m in clip_audit.values())
    min_R = min(m["R"] for m in clip_audit.values())
    min_T = min(m["T"] for m in clip_audit.values())
    min_B = min(m["B"] for m in clip_audit.values())

    meta = {
        "mode": "fx_only" if fx_only else "full_tier2",
        "frames": frame_count,
        "quads": int(info["total_quads"]),
        "se_yaw_deg": round(math.degrees(se_yaw), 2),
        "margin_warnings": len(clipped_frames),
        "min_fg_margins_px": {"L": min_L, "R": min_R, "T": min_T, "B": min_B},
        "clip_audit": clip_audit,
        "times_s": {
            "build": round(t_build, 2),
            "rig": round(t_rig, 2),
            "render": round(t_render, 1),
            "total": round(total_s, 1),
        },
    }
    with open(os.path.join(OUT_DIR, "undead_wolf_tier2_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    print(
        f"[TIER2] mode={meta['mode']} frames={frame_count} quads={info['total_quads']} "
        f"min_fg_margins=(L:{min_L}, R:{min_R}, T:{min_T}, B:{min_B}) margin_warnings={len(clipped_frames)} "
        f"times=(build {t_build:.2f}s, rig {t_rig:.2f}s, render {t_render:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    if clipped_frames:
        print(f"[CLIP-WARN] Tight/clipped frames (<20px): {clipped_frames}", flush=True)


if __name__ == "__main__":
    main()
