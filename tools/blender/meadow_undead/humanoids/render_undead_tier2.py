"""Tier 2 Rig & Animation Verification Renderer — Meadow Cemetery Undead Humanoids.

Run via Blender:
    A:/Tools/blender/blender.exe -b --python <worktree>/tools/blender/meadow_undead/humanoids/render_undead_tier2.py -- --art-scale=2

Outputs in <worktree>/build/mockups/meadow_undead/humanoids_tier2/:
    - skeleton_warrior_tier2.png
    - skeleton_archer_tier2.png
    - shade_tier2.png
    - zombie_tier2.png

Each sheet is composited at exact 1:1 256x256 pixels on muted meadow green (#4e6b38):
    - Row 1: All 8 directions (W, NW, N, NE, E, SE, S, SW) standing (stance F0)
    - Row 2: 8-frame SE run strip (F0..F7)
    - Row 3: 4-frame SE swing (F0..F3) + 2-frame SE block (F0..F1) + 2-frame SE stance (F1..F2)
    - Row 4: 6-frame SE die strip (F0..F5)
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
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
from meadow_neon_v2.animals.render_animals import draw_text, draw_text_centered
from meadow_undead.humanoids.build_skeletons import (
    build_skeleton_warrior,
    build_skeleton_archer,
)
from meadow_undead.humanoids.build_shade import build_shade
from meadow_undead.humanoids.build_zombie import build_zombie
from meadow_undead.humanoids.humanoid_rig import (
    DIR_NAMES,
    build_skinned_humanoid,
    apply_humanoid_pose,
    get_humanoid_pose,
)
from meadow_undead.humanoids.shade_fx import set_shade_fx_frame

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "meadow_undead", "humanoids_tier2")
SAMPLES = 14
FRAME = 256
MEADOW_SRGB = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
BAR_SRGB = np.array([0.13, 0.18, 0.10], dtype=np.float32)
SUB_BAR_SRGB = np.array([0.17, 0.23, 0.13], dtype=np.float32)


def _tune_emissive_strength(strength: float):
    """Keep Shade's emissive violet wisps richly saturated under Standard SE render."""
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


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
    # IdleRealm row_yaws assumes +Y front; our humanoids face -Y -> add +pi!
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

    board[:header_h, :, :3] = BAR_SRGB
    draw_text_centered(board, title, W // 2, 12, scale=2, color=(0.94, 0.93, 0.84))

    y_cur = header_h
    for row_title, frames in rows:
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

        for ci in range(len(frames), cols):
            x0 = ci * FRAME
            board[y_img:y_img + FRAME, x0:x0 + FRAME, :3] = MEADOW_SRGB * 0.88
            if ci > 0:
                board[y_img:y_img + FRAME, x0:x0 + 1, :3] = MEADOW_SRGB * 0.75

        y_cur += row_block_h

    C.save_rgba(board, out_path)


def render_humanoid_tier2(kind: str, display_name: str, builder) -> dict:
    t0 = time.perf_counter()
    canvas = builder()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_se_scene()
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_humanoid(kind, canvas)
    _tune_emissive_strength(1.25)
    t_rig = time.perf_counter() - t1

    tmp_png = os.path.join(OUT_DIR, f"_tmp_{kind}_frame.png")
    se_yaw = yaws[5]  # Row 5 = "se" (+pi/2)
    fx_map = info.get("fx_map")

    t2 = time.perf_counter()
    frame_count = 0

    # Row 1: All 8 directions (W, NW, N, NE, E, SE, S, SW) standing (stance F0)
    row_dirs = []
    pose_s0, gm_s0 = get_humanoid_pose(kind, "stance", 0)
    set_shade_fx_frame(fx_map, "stance", 0)
    for d_idx, d_name in enumerate(DIR_NAMES):
        apply_humanoid_pose(arm_obj, mesh_objs, info, pose_s0, yaw=yaws[d_idx], ground_mode=gm_s0)
        row_dirs.append((f"{d_name.upper()} ({d_idx})", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1

    # Row 2: 8-frame SE run strip (F0..F7)
    row_run = []
    set_shade_fx_frame(fx_map, "run", 0)
    for fi in range(8):
        pose, gm = get_humanoid_pose(kind, "run", fi)
        apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
        row_run.append((f"RUN F{fi}", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1

    # Row 3: 4-frame SE swing (F0..F3) + 2-frame SE block (F0..F1) + 2-frame SE stance (F1..F2)
    row_act = []
    swing_se_frames = []
    for fi in range(4):
        pose, gm = get_humanoid_pose(kind, "swing", fi)
        set_shade_fx_frame(fx_map, "swing", fi)
        apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
        fr_rgba = _render_frame_rgba(scene, tmp_png)
        row_act.append((f"SWING F{fi}", fr_rgba))
        swing_se_frames.append((f"SE SWING F{fi}", fr_rgba))
        frame_count += 1
    set_shade_fx_frame(fx_map, "block", 0)
    for fi in range(2):
        pose, gm = get_humanoid_pose(kind, "block", fi)
        apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
        row_act.append((f"BLOCK F{fi}", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1
    set_shade_fx_frame(fx_map, "stance", 1)
    for fi in (1, 2):
        pose, gm = get_humanoid_pose(kind, "stance", fi)
        apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
        row_act.append((f"STANCE F{fi}", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1

    # Row 4: 6-frame SE die strip (F0..F5)
    row_die = []
    set_shade_fx_frame(fx_map, "die", 0)
    for fi in range(6):
        pose, gm = get_humanoid_pose(kind, "die", fi)
        apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=se_yaw, ground_mode=gm)
        row_die.append((f"DIE F{fi}", _render_frame_rgba(scene, tmp_png)))
        frame_count += 1

    # Dedicated Shade Swing FX multi-angle showcase (SE F0-F3 + E/S/SW/W Peak F1)
    if kind == "shade":
        pose_f1, gm_f1 = get_humanoid_pose("shade", "swing", 1)
        set_shade_fx_frame(fx_map, "swing", 1)
        row_multi = []
        # DIR_NAMES = ("w", "nw", "n", "ne", "e", "se", "s", "sw") -> E=4, S=6, SW=7, W=0
        for d_idx, d_lbl in ((4, "E PEAK F1"), (6, "S PEAK F1"), (7, "SW PEAK F1"), (0, "W PEAK F1")):
            apply_humanoid_pose(arm_obj, mesh_objs, info, pose_f1, yaw=yaws[d_idx], ground_mode=gm_f1)
            row_multi.append((d_lbl, _render_frame_rgba(scene, tmp_png)))
            frame_count += 1
        set_shade_fx_frame(fx_map, "stance", 0)
        fx_sheet = os.path.join(OUT_DIR, "shade_swing_fx.png")
        _compose_sheet(
            f"SHADE PURPLE MAGIC SWING FX (1:1 256PX, {SAMPLES} SPP)",
            [
                ("ROW 1: SE SWING MAGIC ARC (F0 WINDUP, F1 PEAK, F2 SHATTER, F3 FADE)", swing_se_frames),
                ("ROW 2: MULTI-DIR PEAK STRIKE F1 (E, S, SW, W - ZERO CLIP CHECK)", row_multi),
            ],
            fx_sheet,
        )
        print(f"[TIER2] Saved Shade swing FX board: {fx_sheet}", flush=True)

    if os.path.exists(tmp_png):
        os.remove(tmp_png)

    rows = [
        ("ROW 1: 8-DIRECTION STANCE TURNAROUND (W, NW, N, NE, E, SE, S, SW)", row_dirs),
        ("ROW 2: SE RUN GAIT LOOP (FRAMES 0-7)", row_run),
        ("ROW 3: SE SWING (F0-F3)  +  SE BLOCK (F0-F1)  +  SE STANCE (F1-F2)", row_act),
        ("ROW 4: SE DIE COLLAPSE ONTO Z=0 (ALL 6 FRAMES F0-F5)", row_die),
    ]

    out_sheet = os.path.join(OUT_DIR, f"{kind}_tier2.png")
    _compose_sheet(
        f"{display_name} - TIER 2 RIG VERIFICATION (1:1 256PX, ART SCALE 2.0, {SAMPLES} SPP)",
        rows,
        out_sheet,
    )
    t_render = time.perf_counter() - t2
    total_s = time.perf_counter() - t0
    print(
        f"[TIER2] {kind}: frames={frame_count} quads={info['total_quads']} "
        f"se_yaw={math.degrees(se_yaw):.1f}deg times=(build {t_build:.2f}s, rig {t_rig:.2f}s, render {t_render:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    return {
        "kind": kind,
        "frames": frame_count,
        "quads": info["total_quads"],
        "total_s": round(total_s, 1),
        "out_sheet": out_sheet,
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t0_all = time.perf_counter()

    only_set = None
    for i, a in enumerate(sys.argv):
        if a == "--only" and i + 1 < len(sys.argv):
            only_set = {x.strip().lower() for x in sys.argv[i + 1].split(",") if x.strip()}
        elif a.startswith("--only="):
            only_set = {x.strip().lower() for x in a.split("=", 1)[1].split(",") if x.strip()}

    specs = [
        ("skeleton_warrior", "SKELETON WARRIOR", build_skeleton_warrior),
        ("skeleton_archer",  "SKELETON ARCHER",  build_skeleton_archer),
        ("shade",            "SHADE (WRAITH)",   build_shade),
        ("zombie",           "CRYPT ZOMBIE",     build_zombie),
    ]

    for kind, label, builder in specs:
        if only_set and kind not in only_set:
            continue
        render_humanoid_tier2(kind, label, builder)

    print(f"[TIER2-DONE] All requested Tier 2 sheets complete in {time.perf_counter() - t0_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
