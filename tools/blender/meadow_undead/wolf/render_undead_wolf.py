"""Render Tier 1 A 2.0 Mockup Pack for the 3x-Scale Undead Wolf Boss (Meadow Crypt Boss).

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_undead/wolf/render_undead_wolf.py -- --art-scale=2

Outputs in <worktree>/build/mockups/meadow_undead/wolf/:
    1. undead_wolf_studio.png          (1440x520, 3-panel dark studio #28282b: Front 3/4, Side Profile, Front/Back)
    2. undead_wolf_scale_compare.png   (Shared dark studio orthographic board: 1x Timber Wolf vs 3x Undead Wolf Boss)
    3. undead_wolf_se.png              (512x512 RGBA, 1:1 in-game SE, KIT_ART_SCALE=2, base_from_bottom=110)
    4. undead_wolf_ingame_compare.png  (1:1 in-game SE composite on #4e6b38: 1x Wolf 256px vs 3x Boss 512px)
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
import numpy as np

# Ensure KIT_ART_SCALE=2 before importing common
os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
_WORKTREE_ROOT = os.path.abspath(os.path.join(_BLENDER_DIR, "..", ".."))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
import mathutils

import common as C
from hero_v6.render_engine import (
    build_blender_mesh,
    setup_dark_studio_scene,
    render_view,
)
from meadow_neon_v2.animals.voxel_sculpt import VOX_SIZE as NORMAL_VOX_SIZE
from meadow_neon_v2.animals.build_wolf import build_wolf
from meadow_neon_v2.animals.render_animals import (
    draw_text,
    draw_text_centered,
    _tune_tactile_studio_lights,
)
from meadow_undead.wolf.build_undead_wolf import (
    BOSS_VOX_SIZE,
    build_undead_wolf,
)

OUT_DIR = os.path.join(_WORKTREE_ROOT, "build", "mockups", "meadow_undead", "wolf")
SAMPLES = 16


def _add_mesh_from_canvas(canvas, vox_size: float, name_prefix: str):
    """Build culled-quad voxel Blender mesh at exact `vox_size` world units/voxel."""
    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * float(vox_size)
    root, objs, vs, quad_count = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    root.name = f"{name_prefix}_Root"
    return root, objs, vs, quad_count


def _canvas_world_dims(canvas, vox_size: float) -> dict:
    st = canvas.stats()
    bb = st["bbox_voxels"]
    return {
        "solid_voxels": int(st["solid_voxels"]),
        "exposed_voxels": int(st["exposed_voxels"]),
        "width_v": int(bb["width_v"]),
        "depth_v": int(bb["depth_v"]),
        "height_v": int(bb["height_v"]),
        "world_width": round(bb["width_v"] * vox_size, 3),
        "world_length": round(bb["depth_v"] * vox_size, 3),
        "world_height": round(bb["height_v"] * vox_size, 3),
        "vox_size": float(vox_size),
    }


def _setup_boss_studio_scene(samples: int = SAMPLES):
    """Configure #28282b dark charcoal studio with enlarged shadow floor & crisp tactile voxel lights."""
    scene = setup_dark_studio_scene(samples=samples)
    _tune_tactile_studio_lights()
    # Enlarge studio shadow-catcher floor so colossal 3x boss & scale lineup shadows never clip
    if "DarkStudioFloor" in bpy.data.objects:
        bpy.data.objects["DarkStudioFloor"].scale = (2.5, 2.5, 1.0)
    # Slightly richer rim light to carve dark charcoal-purple hackles cleanly off #28282b backdrop
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 1.45
        bpy.data.lights["RimSun"].color = (0.94, 0.90, 1.0)
    return scene


# -----------------------------------------------------------------------------
# 1. Studio 3-Panel Turnaround Board (1440x520)
# -----------------------------------------------------------------------------

def render_studio_turnaround(boss_canvas, out_path: str) -> tuple[int, float]:
    """Render 1440x520 3-panel Studio turnaround (Front 3/4, Side Profile, Front / Back)."""
    t0 = time.perf_counter()
    scene = _setup_boss_studio_scene(samples=SAMPLES)
    _root, _objs, _vs, quad_count = _add_mesh_from_canvas(boss_canvas, BOSS_VOX_SIZE, "UndeadWolfBoss")

    tmp_34 = os.path.join(OUT_DIR, "_tmp_uw_34.png")
    tmp_side = os.path.join(OUT_DIR, "_tmp_uw_side.png")
    tmp_front = os.path.join(OUT_DIR, "_tmp_uw_front.png")
    tmp_back = os.path.join(OUT_DIR, "_tmp_uw_back.png")

    # Uniform orthographic world scale across ALL views so proportions are 100% consistent
    dims = _canvas_world_dims(boss_canvas, BOSS_VOX_SIZE)
    ortho_scale = 5.15
    z_tgt = dims["world_height"] * 0.485
    r = 14.0

    # Panel 1 (480x480): Front 3/4 (head facing front-right, matching reference 3/4)
    az = math.radians(46.0)
    el = math.radians(15.0)
    cam_34 = (
        -r * math.cos(el) * math.sin(az),
        -r * math.cos(el) * math.cos(az),
        z_tgt + r * math.sin(el),
    )
    render_view(scene, tmp_34, cam_34, (0.0, 0.05, z_tgt), res=(480, 480), ortho_scale=ortho_scale)

    # Panel 2 (480x480): Side Profile (head facing screen right)
    render_view(scene, tmp_side, (-r, 0.05, z_tgt), (0.0, 0.05, z_tgt), res=(480, 480), ortho_scale=ortho_scale)

    # Panel 3 Left (240x480): True Front view (same vertical ortho_scale -> exact same px/u!)
    render_view(scene, tmp_front, (0.0, -r, z_tgt), (0.0, 0.0, z_tgt), res=(240, 480), ortho_scale=ortho_scale)

    # Panel 3 Right (240x480): True Back view
    render_view(scene, tmp_back, (0.0, r, z_tgt), (0.0, 0.0, z_tgt), res=(240, 480), ortho_scale=ortho_scale)

    # Assemble exact 1440x520 board (40px labeled header bar + 480px tall panels)
    W, H = 1440, 520
    hdr = 40
    board = np.zeros((H, W, 4), dtype=np.float32)
    bar_col = np.array([0.11, 0.11, 0.125], dtype=np.float32)
    div_col = np.array([0.22, 0.21, 0.25], dtype=np.float32)
    board[..., :3] = bar_col
    board[..., 3] = 1.0

    im_34 = C.load_rgba(tmp_34)
    im_side = C.load_rgba(tmp_side)
    im_front = C.load_rgba(tmp_front)
    im_back = C.load_rgba(tmp_back)

    board[hdr:hdr + 480,   0:480] = im_34
    board[hdr:hdr + 480, 480:960] = im_side
    board[hdr:hdr + 480, 960:1200] = im_front
    board[hdr:hdr + 480, 1200:1440] = im_back

    # Crisp panel divider lines
    board[hdr:, 479:481, :3] = div_col
    board[hdr:, 959:961, :3] = div_col
    board[hdr:, 1199:1201, :3] = div_col * 0.85
    board[hdr - 1:hdr + 1, :, :3] = div_col

    # Clear panel labels
    title_col = (0.92, 0.89, 0.82)
    sub_col = (0.78, 0.72, 0.90)
    draw_text_centered(board, "FRONT 3/4  (3X UNDEAD WOLF BOSS)", 240, 13, scale=2, color=title_col)
    draw_text_centered(
        board,
        f"SIDE PROFILE  ({dims['world_length']:.2f}L X {dims['world_height']:.2f}H U)",
        720, 13, scale=2, color=title_col,
    )
    draw_text_centered(board, "FRONT", 1080, 13, scale=2, color=sub_col)
    draw_text_centered(board, "BACK", 1320, 13, scale=2, color=sub_col)

    C.save_rgba(board, out_path)
    for p in (tmp_34, tmp_side, tmp_front, tmp_back):
        if os.path.exists(p):
            os.remove(p)

    return quad_count, round(time.perf_counter() - t0, 2)


# -----------------------------------------------------------------------------
# 2. Shared-Scene TRUE RELATIVE SCALE BOARD (1x Timber Wolf vs 3x Boss)
# -----------------------------------------------------------------------------

def render_scale_compare(normal_canvas, boss_canvas, out_path: str) -> float:
    """Render BOTH 1x Timber Wolf and 3x Undead Wolf Boss in ONE shared ortho studio scene."""
    t0 = time.perf_counter()
    scene = _setup_boss_studio_scene(samples=SAMPLES)

    boss_root, _, _, _ = _add_mesh_from_canvas(boss_canvas, BOSS_VOX_SIZE, "UndeadWolfBoss")
    wolf_root, _, _, _ = _add_mesh_from_canvas(normal_canvas, NORMAL_VOX_SIZE, "NormalTimberWolf")

    d_norm = _canvas_world_dims(normal_canvas, NORMAL_VOX_SIZE)
    d_boss = _canvas_world_dims(boss_canvas, BOSS_VOX_SIZE)

    # Orthographic Front-3/4 camera at az=42 deg, el=12 deg:
    # Camera looks along (+sin(az), +cos(az), -sin(el)); screen-right in XY is (+cos(az), -sin(az), 0).
    # Placing both wolves strictly along screen-right guarantees IDENTICAL depth & ZERO perspective bias!
    az = math.radians(42.0)
    el = math.radians(12.0)
    rx, ry = math.cos(az), -math.sin(az)

    # Screen-left: 1x Normal Timber Wolf; Screen-right: 3x Undead Wolf Boss (same Z=0 floor!)
    off_norm = -2.20
    off_boss = 0.85
    wolf_root.location = (off_norm * rx, off_norm * ry, 0.0)
    boss_root.location = (off_boss * rx, off_boss * ry, 0.0)

    r = 16.0
    z_tgt = 1.48
    tgt = (0.0, 0.0, z_tgt)
    cam_loc = (
        tgt[0] - r * math.cos(el) * math.sin(az),
        tgt[1] - r * math.cos(el) * math.cos(az),
        tgt[2] + r * math.sin(el),
    )

    tmp_cmp = os.path.join(OUT_DIR, "_tmp_scale_cmp.png")
    img_w, img_h = 1280, 560
    ortho_scale = 7.45  # horizontal world extent = 7.45u -> vertical = 7.45 * (560/1280) = 3.26u
    render_view(scene, tmp_cmp, cam_loc, tgt, res=(img_w, img_h), ortho_scale=ortho_scale)

    # Compose labeled scale board (44px header + 560px studio + 36px footer = 1280x640)
    hdr, ftr = 44, 36
    board = np.zeros((hdr + img_h + ftr, img_w, 4), dtype=np.float32)
    bar_col = np.array([0.11, 0.11, 0.125], dtype=np.float32)
    board[..., :3] = bar_col
    board[..., 3] = 1.0

    im = C.load_rgba(tmp_cmp)
    board[hdr:hdr + img_h, :img_w] = im

    # Overlay crisp ortho world-unit height ruler (0u, 1u, 2u, 3u) on left margin!
    # Vertical ortho projection factor: 1 world Z-unit projects to cos(el) * (img_w / ortho_scale) px
    px_per_u = img_w / ortho_scale
    z_px_per_u = math.cos(el) * px_per_u
    # Ground plane Z=0 at center projects to y_zero = hdr + img_h/2 + z_tgt * z_px_per_u
    y_zero = int(round(hdr + img_h * 0.5 + z_tgt * z_px_per_u))
    ruler_col = np.array([0.55, 0.52, 0.65], dtype=np.float32)
    tick_col = (0.76, 0.72, 0.86)
    x_ruler = 44
    y_top_tick = max(hdr + 6, int(round(y_zero - 3.0 * z_px_per_u)))
    board[y_top_tick:min(hdr + img_h - 4, y_zero + 1), x_ruler:x_ruler + 2, :3] = ruler_col
    for u in (0, 1, 2, 3):
        yu = int(round(y_zero - u * z_px_per_u))
        if hdr + 4 <= yu < hdr + img_h - 4:
            board[yu:yu + 2, x_ruler:x_ruler + 14, :3] = ruler_col
            # Subtle faint horizontal dashed guide across frame for unmistakable 1u vs 3u height check
            for xg in range(x_ruler + 20, img_w - 20, 16):
                board[yu:yu + 1, xg:xg + 6, :3] = board[yu:yu + 1, xg:xg + 6, :3] * 0.78 + ruler_col * 0.22
            draw_text(board, f"{u}U", 10, yu - 6, scale=2, color=tick_col)

    ratio_h = d_boss["world_height"] / max(d_norm["world_height"], 1e-4)
    ratio_l = d_boss["world_length"] / max(d_norm["world_length"], 1e-4)
    draw_text_centered(
        board,
        f"TRUE RELATIVE WORLD SCALE - SHARED ORTHO STUDIO  ({ratio_h:.2f}X HEIGHT, {ratio_l:.2f}X LENGTH)",
        img_w // 2, 14, scale=2, color=(0.93, 0.90, 0.82),
    )
    draw_text_centered(
        board,
        f"1X TIMBER WOLF ({d_norm['world_width']:.2f}W X {d_norm['world_length']:.2f}L X {d_norm['world_height']:.2f}H U)",
        290, hdr + img_h + 11, scale=2, color=(0.82, 0.84, 0.80),
    )
    draw_text_centered(
        board,
        f"3X UNDEAD WOLF BOSS ({d_boss['world_width']:.2f}W X {d_boss['world_length']:.2f}L X {d_boss['world_height']:.2f}H U)",
        920, hdr + img_h + 11, scale=2, color=(0.88, 0.78, 0.98),
    )

    C.save_rgba(board, out_path)
    if os.path.exists(tmp_cmp):
        os.remove(tmp_cmp)
    return round(time.perf_counter() - t0, 2)


# -----------------------------------------------------------------------------
# 3. 1:1 In-Game Isometric SE A 2.0 Renders & Grounded Comparison Board
# -----------------------------------------------------------------------------

def render_ingame_se(canvas, vox_size: float, out_path: str, size_px: int, base_from_bottom: int, shadow_size: float) -> tuple[dict, float]:
    """Render exact 1:1 In-Game Isometric SE A 2.0 still (KIT_ART_SCALE=2, rotation Z=+pi/2)."""
    t0 = time.perf_counter()
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9

    C.camera(size_px, size_px, base_from_bottom=base_from_bottom, ss=1)
    C.lights()
    C.shadow_catcher(size=shadow_size)

    root, _, _, _ = _add_mesh_from_canvas(canvas, vox_size, "SE_Subject")
    # Canonical -Y front rotated +pi/2 around Z -> +X = screen-down-right (SE)!
    root.rotation_euler = (0.0, 0.0, math.pi / 2.0)

    C.render(out_path)

    # Check pixel occupancy & margins (separate opaque body alpha>0.55 vs full incl. ground shadow)
    im = C.load_rgba(out_path)
    def _bbox_margins(mask):
        ys, xs = np.where(mask)
        if len(xs) == 0:
            return {"left_px": 0, "right_px": 0, "top_px": 0, "bottom_px": 0, "clipped": True}
        return {
            "left_px": int(xs.min()),
            "right_px": int(size_px - 1 - xs.max()),
            "top_px": int(ys.min()),
            "bottom_px": int(size_px - 1 - ys.max()),
            "clipped": bool(xs.min() == 0 or xs.max() == size_px - 1 or ys.min() == 0 or ys.max() == size_px - 1),
        }
    margins = {
        "body": _bbox_margins(im[..., 3] > 0.55),
        "with_shadow": _bbox_margins(im[..., 3] > 0.05),
    }

    return margins, round(time.perf_counter() - t0, 2)


def stitch_ingame_compare(norm_se_path: str, boss_se_path: str, out_path: str):
    """Compose 1:1 in-game SE comparison on muted meadow/cemetery green (#4e6b38), aligned to exact baseline."""
    im_norm = C.load_rgba(norm_se_path)  # 256x256, base_from_bottom=60 -> origin y=196
    im_boss = C.load_rgba(boss_se_path)  # 512x512, base_from_bottom=110 -> origin y=402

    hdr, ftr = 38, 32
    pad_x = 24
    W = pad_x + 256 + pad_x + 512 + pad_x
    H = hdr + 512 + ftr

    meadow_srgb = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
    bar_srgb = np.array([0.13, 0.17, 0.11], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = meadow_srgb
    board[..., 3] = 1.0
    board[:hdr, :, :3] = bar_srgb
    board[hdr + 512:, :, :3] = bar_srgb

    # Subtle ground baseline guide across meadow green at exact world-origin Z=0 row (y = hdr + 402)
    y_base = hdr + (512 - 110)
    for xg in range(12, W - 12, 12):
        board[y_base:y_base + 1, xg:xg + 6, :3] = meadow_srgb * 0.78

    # Composite 1x Normal Timber Wolf (256x256) grounded at EXACT same baseline (y_base - 196 = hdr + 206)
    x_norm = pad_x
    y_norm = y_base - (256 - 60)
    a_n = im_norm[..., 3:4]
    board[y_norm:y_norm + 256, x_norm:x_norm + 256, :3] = np.clip(
        im_norm[..., :3] * a_n + board[y_norm:y_norm + 256, x_norm:x_norm + 256, :3] * (1.0 - a_n),
        0.0, 1.0,
    )

    # Subtle tile divider between 1x and 3x panels
    x_div = pad_x + 256 + pad_x // 2
    board[hdr:hdr + 512, x_div:x_div + 1, :3] = meadow_srgb * 0.80

    # Composite 3x Undead Wolf Boss (512x512) grounded at exact same baseline (y = hdr)
    x_boss = pad_x + 256 + pad_x
    y_boss = hdr
    a_b = im_boss[..., 3:4]
    board[y_boss:y_boss + 512, x_boss:x_boss + 512, :3] = np.clip(
        im_boss[..., :3] * a_b + board[y_boss:y_boss + 512, x_boss:x_boss + 512, :3] * (1.0 - a_b),
        0.0, 1.0,
    )

    draw_text_centered(
        board,
        "1:1 IN-GAME SE (ART SCALE 2.0, 90.51 PX/U) - SAME BASELINE",
        W // 2, 12, scale=2, color=(0.93, 0.93, 0.86),
    )
    draw_text_centered(board, "1X TIMBER WOLF (256PX)", x_norm + 128, hdr + 512 + 9, scale=2, color=(0.86, 0.88, 0.82))
    draw_text_centered(board, "3X UNDEAD WOLF BOSS (512PX)", x_boss + 256, hdr + 512 + 9, scale=2, color=(0.90, 0.82, 0.98))

    C.save_rgba(board, out_path)


# -----------------------------------------------------------------------------
# Main Entrypoint
# -----------------------------------------------------------------------------

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t_all = time.perf_counter()

    # 1. Build both voxel models
    t0 = time.perf_counter()
    boss_canvas = build_undead_wolf()
    t_build_boss = round(time.perf_counter() - t0, 2)

    t1 = time.perf_counter()
    norm_canvas = build_wolf()
    t_build_norm = round(time.perf_counter() - t1, 2)

    boss_dims = _canvas_world_dims(boss_canvas, BOSS_VOX_SIZE)
    norm_dims = _canvas_world_dims(norm_canvas, NORMAL_VOX_SIZE)

    print(
        f"[BUILD] Undead Wolf Boss: {boss_dims['solid_voxels']} solid / {boss_dims['exposed_voxels']} exposed "
        f"({boss_dims['width_v']}x{boss_dims['depth_v']}x{boss_dims['height_v']}v @ {BOSS_VOX_SIZE}u -> "
        f"{boss_dims['world_width']}W x {boss_dims['world_length']}L x {boss_dims['world_height']}H u) in {t_build_boss}s",
        flush=True,
    )
    print(
        f"[BUILD] Normal Timber Wolf: {norm_dims['world_width']}W x {norm_dims['world_length']}L x {norm_dims['world_height']}H u in {t_build_norm}s",
        flush=True,
    )

    # 2. Output 1: Studio turnaround (1440x520)
    p_studio = os.path.join(OUT_DIR, "undead_wolf_studio.png")
    quad_count, t_studio = render_studio_turnaround(boss_canvas, p_studio)
    print(f"[RENDER] undead_wolf_studio.png (quads={quad_count}) in {t_studio}s", flush=True)

    # 3. Output 2: Shared-scene TRUE relative scale board
    p_scale = os.path.join(OUT_DIR, "undead_wolf_scale_compare.png")
    t_scale = render_scale_compare(norm_canvas, boss_canvas, p_scale)
    print(f"[RENDER] undead_wolf_scale_compare.png in {t_scale}s", flush=True)

    # 4. Output 3: 1:1 In-game Isometric SE A 2.0 (512x512, base_from_bottom=110)
    p_se = os.path.join(OUT_DIR, "undead_wolf_se.png")
    boss_margins, t_se = render_ingame_se(boss_canvas, BOSS_VOX_SIZE, p_se, size_px=512, base_from_bottom=110, shadow_size=16.0)
    print(f"[RENDER] undead_wolf_se.png in {t_se}s | margins={boss_margins}", flush=True)

    # 5. Output 4: 1:1 In-game SE comparison on #4e6b38
    p_norm_se_tmp = os.path.join(OUT_DIR, "_tmp_norm_wolf_se.png")
    _, t_norm_se = render_ingame_se(norm_canvas, NORMAL_VOX_SIZE, p_norm_se_tmp, size_px=256, base_from_bottom=60, shadow_size=6.0)
    p_ingame_cmp = os.path.join(OUT_DIR, "undead_wolf_ingame_compare.png")
    stitch_ingame_compare(p_norm_se_tmp, p_se, p_ingame_cmp)
    if os.path.exists(p_norm_se_tmp):
        os.remove(p_norm_se_tmp)
    print(f"[RENDER] undead_wolf_ingame_compare.png (1x wolf SE {t_norm_se}s)", flush=True)

    total_s = round(time.perf_counter() - t_all, 2)
    meta = {
        "boss": {**boss_dims, "quad_count": int(quad_count), "build_s": t_build_boss},
        "normal_wolf": {**norm_dims, "build_s": t_build_norm},
        "scale_ratios": {
            "width": round(boss_dims["world_width"] / max(norm_dims["world_width"], 1e-4), 2),
            "length": round(boss_dims["world_length"] / max(norm_dims["world_length"], 1e-4), 2),
            "height": round(boss_dims["world_height"] / max(norm_dims["world_height"], 1e-4), 2),
        },
        "se_margins_512": boss_margins,
        "times_s": {
            "studio": t_studio,
            "scale_compare": t_scale,
            "se_512": t_se,
            "norm_se_256": t_norm_se,
            "total": total_s,
        },
    }
    with open(os.path.join(OUT_DIR, "undead_wolf_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    print(f"[DONE] Total render pipeline time: {total_s}s", flush=True)


if __name__ == "__main__":
    main()
