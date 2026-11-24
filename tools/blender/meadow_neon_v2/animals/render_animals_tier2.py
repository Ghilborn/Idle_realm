"""Tier 2 Quadruped Rig & Animation Verification Renderer (Meadow Neon V2).

Run via Blender:
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/meadow_neon_v2/animals/render_animals_tier2.py -- --art-scale=2

Outputs in A:/IdleRealm/build/mockups/meadow_neon_v2/animals_tier2/:
    - wolf_tier2_sheet.png
    - boar_tier2_sheet.png
    - deer_tier2_sheet.png

Each sheet is composited at exact 1:1 256x256 pixels on muted meadow green (#4e6b38):
    - Row 1: All 8 directions (w, nw, n, ne, e, se, s, sw) standing (stance f0)
    - Row 2: 8-frame SE run strip (f0..f7)
    - Row 3 (Wolf & Boar): 4-frame SE swing (f0..f3) + 4-frame SE stance loop (f0..f3)
    - Row 4 (Wolf & Boar) / Row 3 (Deer): All 6 SE die frames (f0..f5)
"""

from __future__ import annotations

import math
import os
import sys
import time
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
from meadow_neon_v2.animals.build_wolf import build_wolf
from meadow_neon_v2.animals.build_boar import build_boar
from meadow_neon_v2.animals.build_deer import build_deer
from meadow_neon_v2.animals.quadruped_rig import (
    DIR_NAMES,
    build_skinned_animal,
    apply_quadruped_pose,
    get_animal_pose,
)
from meadow_neon_v2.animals.render_animals import draw_text, draw_text_centered

OUT_DIR = "A:/IdleRealm/build/mockups/meadow_neon_v2/animals_tier2"
SAMPLES = 14
FRAME = 256
MEADOW_SRGB = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
BAR_SRGB = np.array([0.13, 0.18, 0.10], dtype=np.float32)
SUB_BAR_SRGB = np.array([0.17, 0.23, 0.13], dtype=np.float32)


def _setup_se_scene():
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True
    cam = C.camera(FRAME, FRAME, base_from_bottom=60, ss=1)
    C.lights()
    C.shadow_catcher()
    # IdleRealm row_yaws assumes +Y front; our animals face -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _render_frame_rgba(scene, tmp_path: str) -> np.ndarray:
    scene.render.filepath = tmp_path
    bpy.ops.render.render(write_still=True)
    return C.load_rgba(tmp_path)


def _compose_sheet(title: str, rows: list[tuple[str, list[tuple[str, np.ndarray]]]], out_path: str):
    """Stitch rows of 256x256 RGBA frames onto #4e6b38 at exact 1:1 pixels with crisp labels."""
    cols = max(len(frames) for _, frames in rows)
    header_h = 38
    row_hdr_h = 26
    sub_lbl_h = 22
    row_block_h = row_hdr_h + FRAME + sub_lbl_h

    W = cols * FRAME
    H = header_h + len(rows) * row_block_h

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = MEADOW_SRGB
    board[..., 3] = 1.0

    # Top title bar
    board[:header_h, :, :3] = BAR_SRGB
    draw_text_centered(board, title, W // 2, 12, scale=2, color=(0.94, 0.93, 0.84))

    y_cur = header_h
    for row_title, frames in rows:
        # Row section banner
        board[y_cur:y_cur + row_hdr_h, :, :3] = SUB_BAR_SRGB
        draw_text(board, row_title, 12, y_cur + 6, scale=2, color=(0.90, 0.90, 0.80))
        y_img = y_cur + row_hdr_h
        y_sub = y_img + FRAME
        board[y_sub:y_sub + sub_lbl_h, :, :3] = BAR_SRGB

        for ci, (flabel, rgba) in enumerate(frames):
            x0 = ci * FRAME
            a = rgba[..., 3:4]
            comp = rgba[..., :3] * a + MEADOW_SRGB * (1.0 - a)
            board[y_img:y_img + FRAME, x0:x0 + FRAME, :3] = np.clip(comp, 0.0, 1.0)
            board[y_img:y_img + FRAME, x0:x0 + FRAME, 3] = 1.0
            if ci > 0:
                board[y_img:y_img + FRAME, x0:x0 + 1, :3] = MEADOW_SRGB * 0.82
            draw_text_centered(board, flabel, x0 + FRAME // 2, y_sub + 4, scale=2, color=(0.86, 0.87, 0.78))

        # Subtle shaded empty slots on right if row has < cols frames
        for ci in range(len(frames), cols):
            x0 = ci * FRAME
            board[y_img:y_img + FRAME, x0:x0 + FRAME, :3] = MEADOW_SRGB * 0.88
            if ci > 0:
                board[y_img:y_img + FRAME, x0:x0 + 1, :3] = MEADOW_SRGB * 0.75

        y_cur += row_block_h

    C.save_rgba(board, out_path)


def render_species_tier2(species: str, display_name: str, builder, has_swing: bool) -> dict:
    t0 = time.perf_counter()
    canvas = builder()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_se_scene()
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_animal(species, canvas)
    t_rig = time.perf_counter() - t1

    tmp_png = os.path.join(OUT_DIR, f"_tmp_{species}_frame.png")
    se_yaw = yaws[5]  # Row 5 = "se" (+pi/2)

    t2 = time.perf_counter()
    frame_count = 0

    # Row 1: 8-direction stance frame 0 (w, nw, n, ne, e, se, s, sw)
    row_dirs = []
    pose_s0, gm_s0 = get_animal_pose(species, "stance", 0)
    for d_idx, d_name in enumerate(DIR_NAMES):
        apply_quadruped_pose(arm_obj, mesh_objs, info, pose_s0, yaw=yaws[d_idx], ground_mode=gm_s0)
        row_dirs.append((f"{d_name.upper()} ({d_idx})", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1

    # Row 2: 8-frame SE run strip (f0..f7)
    row_run = []
    for fi in range(8):
        pose, gm = get_animal_pose(species, "run", fi)
        apply_quadruped_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
        row_run.append((f"RUN F{fi}", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1

    rows = [
        ("ROW 1: 8-DIRECTION STANCE TURNAROUND (W, NW, N, NE, E, SE, S, SW)", row_dirs),
        ("ROW 2: SE RUN GAIT LOOP (FRAMES 0-7)", row_run),
    ]

    if has_swing:
        # Row 3: 4-frame SE swing + 4-frame SE stance loop (8 frames total)
        row_act = []
        for fi in range(4):
            pose, gm = get_animal_pose(species, "swing", fi)
            apply_quadruped_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
            row_act.append((f"SWING F{fi}", _render_frame_rgba(scene, tmp_png)))
            frame_count += 1
        for fi in range(4):
            pose, gm = get_animal_pose(species, "stance", fi)
            apply_quadruped_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
            row_act.append((f"STANCE F{fi}", _render_frame_rgba(scene, tmp_png)))
            frame_count += 1
        rows.append(("ROW 3: SE SWING ATTACK (F0-F3)  +  SE STANCE BREATHING LOOP (F0-F3)", row_act))

    # Die row: All 6 SE die frames (f0..f5)
    row_die = []
    for fi in range(6):
        pose, gm = get_animal_pose(species, "die", fi)
        apply_quadruped_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
        row_die.append((f"DIE F{fi}", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1
    if not has_swing:
        # Add stance F1 & F2 on right 2 slots for Deer so idle breathing is also visible
        for fi in (1, 2):
            pose, gm = get_animal_pose(species, "stance", fi)
            apply_quadruped_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
            row_die.append((f"STANCE F{fi}", _render_frame_rgba(scene, tmp_png)))
            frame_count += 1
        rows.append(("ROW 3: SE DIE COLLAPSE (F0-F5)  +  SE STANCE BREATHING (F1-F2)", row_die))
    else:
        rows.append(("ROW 4: SE DIE COLLAPSE ONTO GROUND (ALL 6 FRAMES F0-F5)", row_die))

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    out_sheet = os.path.join(OUT_DIR, f"{species}_tier2_sheet.png")
    _compose_sheet(
        f"{display_name} - TIER 2 QUADRUPED RIG VERIFICATION (1:1 256PX, ART SCALE 2.0, {SAMPLES} SPP)",
        rows,
        out_sheet,
    )
    t_render = time.perf_counter() - t2
    total_s = time.perf_counter() - t0
    print(
        f"[TIER2] {species}: frames={frame_count} quads={info['total_quads']} "
        f"se_yaw={math.degrees(se_yaw):.1f}deg times=(build {t_build:.2f}s, rig {t_rig:.2f}s, render {t_render:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    return {
        "species": species,
        "frames": frame_count,
        "quads": info["total_quads"],
        "total_s": round(total_s, 1),
        "out_sheet": out_sheet,
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t0_all = time.perf_counter()

    only = None
    for i, a in enumerate(sys.argv):
        if a == "--only" and i + 1 < len(sys.argv):
            only = sys.argv[i + 1].strip().lower()
        elif a.startswith("--only="):
            only = a.split("=", 1)[1].strip().lower()

    specs = [
        ("wolf", "TIMBER WOLF", build_wolf, True),
        ("boar", "WILD BOAR", build_boar, True),
        ("deer", "MEADOW DEER", build_deer, False),
    ]

    for sp, label, builder, has_swing in specs:
        if only and only != sp:
            continue
        render_species_tier2(sp, label, builder, has_swing)

    print(f"[TIER2-DONE] All requested Tier 2 sheets complete in {time.perf_counter() - t0_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
