"""Tier-1 v3 Showcase Stills, SE Anim Strip & Tier-3 Production Sprite Atlas Exporter — THE CRIMSON WENDIGO.

Supports:
  --tier=1     : Fast 4-pose Tier-1 v3 approval showcase ONLY (24 spp, ss=2, OIDN, does NOT touch assets/rendered/):
                   1) SE All-Fours Stance (1:1 game scale next to Hero silhouette & height bars)
                   2) NW Back-Quarter All-Fours View (sculpted bony arms/scapulae, pale antlers, tail, Navajo sash)
                   3) Mid One-Arm Swipe from All Fours (left hand braced on sand, huge right-claw cross-body sweep)
                   4) Mid One-Arm Lunge/Bite from All Fours (quadrupedal lunge, left-claw rake + jaws wide open)
                 Writes:
                   - build/mockups/desert_dungeon/wendigo_v3_montage.png
                   - build/mockups/desert_dungeon/wendigo_v3_detail2x.png

  --anim-strip : 18-frame SE quadrupedal animation strip (6 all-fours crawl + 6 one-arm swipe + 6 one-arm lunge @ 12 spp, ss=1, OIDN):
                   - build/mockups/desert_dungeon/wendigo_v3_se_anim_strip.png

  --tier1-all  : Builds & rigs the 2x-resolution model ONCE, then renders BOTH Tier-1 v3 stills (24 spp, ss=2)
                 AND the 18-frame SE anim strip (12 spp, ss=1) in a single Blender launch!

  --tier=3     : Full production atlas export (8 dirs x 32 frames = 256 frames, FRAME=512,
                 ANCHOR=(256, 404), KIT_ART_SCALE=2, shelf-packed <= 4096x4096 pages) ->
                 assets/rendered/layers/crimson_wendigo.{png,json} (run ONLY after owner approves Tier-1 v3!).
"""

from __future__ import annotations

import glob
import json
import math
import os
import shutil
import sys
import time
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")
os.environ["RL_NO_MAIN"] = "1"

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_WORKTREE_ROOT = os.path.abspath(os.path.join(_BLENDER_DIR, "..", ".."))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
import render_layers as RL
from hero_v6.render_engine import _resize_bilinear
from meadow_neon_v2.animals.render_animals import draw_text, draw_text_centered
from desert_boss.build_crimson_wendigo import VOX_SIZE, build_crimson_wendigo
from desert_boss.wendigo_rig import (
    ANIM_SPECS,
    DIR_NAMES,
    build_skinned_wendigo,
    find_emission_input,
    apply_wendigo_pose,
    keyframe_wendigo_state,
    get_wendigo_pose,
)

LAYER_NAME = "crimson_wendigo"
FRAME = 512
BASE_FROM_BOTTOM = 108
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (256, 404)
HERO_WORLD_H = 1.655
SHADOW_RADIUS = 1.9
ALPHA_CUTOFF = 0.02
PAGE = 4096
PAD = 2
SAMPLES_TIER1 = 24
SS_TIER1 = 2
SAMPLES_STRIP = 12
SAMPLES_TIER3 = 20
SS_TIER3 = 1

MOCKUP_DIR = os.path.join(_WORKTREE_ROOT, "build", "mockups", "desert_dungeon")
MONTAGE_OUT = os.path.join(MOCKUP_DIR, "wendigo_v3_montage.png")
DETAIL2X_OUT = os.path.join(MOCKUP_DIR, "wendigo_v3_detail2x.png")
ANIM_STRIP_OUT = os.path.join(MOCKUP_DIR, "wendigo_v3_se_anim_strip.png")
WORK_DIR_T1 = os.path.join(MOCKUP_DIR, "wendigo_work_t1_v3")
WORK_DIR_STRIP = os.path.join(MOCKUP_DIR, "wendigo_work_strip_v3")
LAYERS_DIR = os.path.join(_WORKTREE_ROOT, "assets", "rendered", "layers")
WORK_DIR_T3 = os.path.join(_WORKTREE_ROOT, "build", "desert_boss_tier3_work", LAYER_NAME)


# -----------------------------------------------------------------------------
# Shared Scene Setup & Image Utilities
# -----------------------------------------------------------------------------

def _compact_shadow_catcher(radius: float = SHADOW_RADIUS):
    bpy.ops.mesh.primitive_circle_add(
        vertices=48, radius=radius, fill_type="NGON", location=(0.0, 0.0, 0.0)
    )
    disc = bpy.context.active_object
    disc.name = "LocalContactShadowCatcher"
    disc.is_shadow_catcher = True
    return disc


def _setup_scene(samples: int, ss: int = 1):
    scene = C.reset()
    if scene.cycles.device != "GPU":
        scene.render.threads_mode = "FIXED"
        scene.render.threads = max(1, (os.cpu_count() or 4) - 2)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True

    cam = C.camera(FRAME, FRAME, base_from_bottom=BASE_FROM_BOTTOM, ss=ss)
    C.lights()
    _compact_shadow_catcher(radius=SHADOW_RADIUS)

    # IdleRealm row_yaws assumes +Y front; Crimson Wendigo faces -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _reconfigure_render(scene, samples: int, ss: int):
    """Adjust resolution & sample count on an already-rigged scene without rebuilding geometry."""
    scene.cycles.samples = samples
    scene.render.resolution_x = FRAME * ss
    scene.render.resolution_y = FRAME * ss


def _clean_oidn_border(rgba: np.ndarray, border: int = 4) -> np.ndarray:
    out = rgba.copy()
    out[:border, :, 3] = 0.0
    out[-border:, :, 3] = 0.0
    out[:, :border, 3] = 0.0
    out[:, -border:, 3] = 0.0
    return out


def _audit_frame(rgba: np.ndarray) -> dict:
    rgba = _clean_oidn_border(rgba, border=4)
    h, w = rgba.shape[:2]
    a = rgba[..., 3]
    lum = rgba[..., 0] * 0.299 + rgba[..., 1] * 0.587 + rgba[..., 2] * 0.114
    geom_mask = (a >= 0.85) | ((a >= 0.20) & (lum >= 0.22))
    ys, xs = np.where(geom_mask)
    if len(xs) > 0:
        gx0, gy0, gx1, gy1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        margins = {
            "x0": gx0, "y0": gy0, "x1": gx1, "y1": gy1,
            "L": gx0, "R": w - 1 - gx1, "T": gy0, "B": h - 1 - gy1,
            "geom_w": gx1 - gx0 + 1, "geom_h": gy1 - gy0 + 1,
            "clipped": bool(gx0 <= 1 or gy0 <= 1 or gx1 >= w - 2 or gy1 >= h - 2),
        }
    else:
        margins = {
            "x0": 0, "y0": 0, "x1": 0, "y1": 0,
            "L": 0, "R": 0, "T": 0, "B": 0,
            "geom_w": 0, "geom_h": 0, "clipped": True,
        }
    trim_mask = a >= ALPHA_CUTOFF
    tys, txs = np.where(trim_mask)
    if len(txs) > 0:
        margins["trim_w"] = int(txs.max() - txs.min() + 1)
        margins["trim_h"] = int(tys.max() - tys.min() + 1)
    else:
        margins["trim_w"] = 0
        margins["trim_h"] = 0
    return margins


def _alpha_over(dst_rgb: np.ndarray, src_rgba: np.ndarray) -> np.ndarray:
    a = src_rgba[..., 3:4]
    return np.clip(src_rgba[..., :3] * a + dst_rgb * (1.0 - a), 0.0, 1.0)


def _blit_rgba(canvas_rgb: np.ndarray, sprite: np.ndarray, dst_x0: int, dst_y0: int):
    ch, cw = canvas_rgb.shape[:2]
    sh, sw = sprite.shape[:2]
    sx0 = max(0, -dst_x0)
    sy0 = max(0, -dst_y0)
    tx0 = max(0, dst_x0)
    ty0 = max(0, dst_y0)
    w = min(sw - sx0, cw - tx0)
    h = min(sh - sy0, ch - ty0)
    if w <= 0 or h <= 0:
        return
    sub = sprite[sy0:sy0 + h, sx0:sx0 + w]
    canvas_rgb[ty0:ty0 + h, tx0:tx0 + w] = _alpha_over(canvas_rgb[ty0:ty0 + h, tx0:tx0 + w], sub)


def _extract_layer_se_sprite(layer_name: str) -> tuple[np.ndarray, int, int] | None:
    """Load SE (row 5) stance frame 0 directly from packed layer JSON/PNG."""
    jpath = os.path.join(LAYERS_DIR, f"{layer_name}.json")
    if not os.path.exists(jpath):
        return None
    with open(jpath, "r", encoding="utf-8") as fh:
        meta = json.load(fh)
    stance = meta.get("anims", {}).get("stance")
    if not stance or len(stance) <= 5 or not stance[5]:
        return None
    page_idx, x, y, w, h, ox, oy = stance[5][0]
    ppath = os.path.join(LAYERS_DIR, meta["pages"][page_idx])
    if not os.path.exists(ppath):
        return None
    atlas = C.load_rgba(ppath)
    crop = atlas[y:y + h, x:x + w].copy()
    return crop, int(ox), int(oy)


def _make_desert_backdrop(h: int, w: int) -> np.ndarray:
    """Warm sun-baked desert sandstone dungeon backdrop so charcoal/bone/crimson reads like in-game!"""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]

    top_col = np.array([0.38, 0.30, 0.22], dtype=np.float32)
    mid_col = np.array([0.62, 0.51, 0.35], dtype=np.float32)
    bot_col = np.array([0.46, 0.36, 0.24], dtype=np.float32)

    t1 = np.clip(yy / 0.66, 0.0, 1.0)[..., None]
    t2 = np.clip((yy - 0.66) / 0.34, 0.0, 1.0)[..., None]
    bg = np.where(yy[..., None] < 0.66, top_col * (1.0 - t1) + mid_col * t1, mid_col * (1.0 - t2) + bot_col * t2)
    vig = 1.0 - 0.20 * np.clip(xx * xx * 0.65 + ((yy - 0.54) * 1.35) ** 2, 0.0, 1.0)
    return np.clip(bg * vig[..., None], 0.0, 1.0).astype(np.float32)


def _draw_panel_border(board: np.ndarray, x0: int, y0: int, w: int, h: int, col=(0.56, 0.44, 0.32)):
    c = np.array(col, dtype=np.float32)
    board[y0:y0 + 2, x0:x0 + w, :3] = c
    board[y0 + h - 2:y0 + h, x0:x0 + w, :3] = c
    board[y0:y0 + h, x0:x0 + 2, :3] = c
    board[y0:y0 + h, x0 + w - 2:x0 + w, :3] = c


# -----------------------------------------------------------------------------
# Tier-1 v2 Showcase Composition: 4-Pose Montage + Native 2x Detail Close-Up
# -----------------------------------------------------------------------------

def _compose_tier1_montage(
    panels: list[tuple[str, np.ndarray, dict]],
    world_h: float,
    world_w: float,
    world_d: float,
    height_v: int,
    solid_vox: int,
    render_s: float,
    out_path: str,
):
    """Compose crisp 2x2 Tier-1 v2 approval showcase montage (512x512 native 1:1 panels)."""
    panel_w = 560
    panel_h = FRAME  # 512
    header_h = 46
    lbl_h = 28
    footer_h = 34
    pad = 14

    W = pad * 3 + panel_w * 2
    H = header_h + 2 * (lbl_h + panel_h) + pad * 2 + footer_h

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = np.array([0.11, 0.09, 0.08], dtype=np.float32)
    board[..., 3] = 1.0

    board[:header_h, :, :3] = np.array([0.18, 0.12, 0.11], dtype=np.float32)
    hero_ratio = world_h / HERO_WORLD_H
    draw_text_centered(
        board,
        f"DESERT BOSS TIER 1 V3 - CRIMSON WENDIGO ALL-FOURS ({height_v}V AT 1/168U, {world_h:.2f}U, {hero_ratio:.2f}X HERO)",
        W // 2, 15, scale=2, color=(0.98, 0.93, 0.86),
    )

    px_per_z = C.PX_PER_UNIT * math.cos(C.ELEVATION)
    y_hero_top = int(round(ANCHOR[1] - HERO_WORLD_H * px_per_z))
    y_boss_top = int(round(ANCHOR[1] - world_h * px_per_z))

    coords = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for idx, (title, rgba, m) in enumerate(panels):
        col_i, row_i = coords[idx]
        x0 = pad + col_i * (panel_w + pad)
        y_lbl = header_h + pad // 2 + row_i * (lbl_h + panel_h + pad)
        y_img = y_lbl + lbl_h

        bg = _make_desert_backdrop(panel_h, panel_w)
        bg[ANCHOR[1]:ANCHOR[1] + 1, 16:panel_w - 16] = np.array([0.28, 0.20, 0.14], dtype=np.float32)

        if idx == 0:
            for y_mark, col_m in [(y_hero_top, (0.20, 0.48, 0.25)), (y_boss_top, (0.85, 0.20, 0.25))]:
                if 4 <= y_mark < panel_h - 4:
                    for xd in range(16, panel_w - 16, 12):
                        bg[y_mark:y_mark + 1, xd:min(xd + 6, panel_w - 16)] = col_m

            hero_anchor_x = 88
            hero_loaded = False
            for h_layer in ("hero_m_base", "hero_m_clothes", "hero_m_hair_short"):
                hd = _extract_layer_se_sprite(h_layer)
                if hd is not None:
                    hcrop, hox, hoy = hd
                    _blit_rgba(bg, hcrop, hero_anchor_x + hox, ANCHOR[1] + hoy)
                    hero_loaded = True
            if not hero_loaded:
                bg[y_hero_top:ANCHOR[1], 76:100] = np.array([0.16, 0.14, 0.14], dtype=np.float32)

            boss_anchor_x = 328
            _blit_rgba(bg, rgba, boss_anchor_x - ANCHOR[0], 0)

            tmp = np.concatenate([bg, np.ones((panel_h, panel_w, 1), dtype=np.float32)], axis=2)
            draw_text_centered(tmp, "HERO 1.65U (1X)", hero_anchor_x, ANCHOR[1] + 22, scale=2, color=(0.95, 0.96, 0.90))
            draw_text_centered(tmp, f"WENDIGO V3 {world_h:.2f}U ({hero_ratio:.2f}X)", boss_anchor_x, ANCHOR[1] + 68, scale=2, color=(1.00, 0.88, 0.84))
            bg = tmp[..., :3]
        else:
            off_x = (panel_w - FRAME) // 2
            _blit_rgba(bg, rgba, off_x, 0)

        board[y_img:y_img + panel_h, x0:x0 + panel_w, :3] = bg
        _draw_panel_border(board, x0, y_img, panel_w, panel_h)
        lbl_col = (1.0, 0.35, 0.35) if m["clipped"] else (0.94, 0.90, 0.82)
        min_m = min(m["L"], m["R"], m["T"], m["B"])
        draw_text_centered(board, f"{title} (M:{min_m}PX)", x0 + panel_w // 2, y_lbl + 6, scale=2, color=lbl_col)

    footer_y = H - footer_h
    board[footer_y:, :, :3] = np.array([0.16, 0.11, 0.10], dtype=np.float32)
    clipped_n = sum(1 for _, _, m in panels if m["clipped"])
    footer_txt = (
        f"VOX {solid_vox:,} (1/168U) | DIM {world_w:.2f}W X {world_d:.2f}D X {world_h:.2f}H U | "
        f"{SAMPLES_TIER1}SPP SS{SS_TIER1} OIDN ({render_s:.1f}S) | CLIP:{clipped_n}/4"
    )
    draw_text_centered(board, footer_txt, W // 2, footer_y + 10, scale=2, color=(0.86, 0.80, 0.72))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    C.save_rgba(board, out_path)


def _compose_tier1_detail2x(
    se_rgba_ss2: np.ndarray,
    out_path: str,
):
    """Compose crisp native-2x close-up plate (1024x1024 ss=2 pixels -> ZERO upscaling blur!)."""
    m2 = _audit_frame(se_rgba_ss2)
    x0, y0, x1, y1 = m2["x0"], m2["y0"], m2["x1"], m2["y1"]
    gw = max(1, x1 - x0 + 1)
    gh = max(1, y1 - y0 + 1)

    header_h = 44
    pad = 14
    left_w, left_h = 780, 880
    right_w = 420
    box_h = (left_h - 2 * pad) // 3

    W = pad * 3 + left_w + right_w
    H = header_h + pad * 2 + left_h

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = np.array([0.10, 0.08, 0.075], dtype=np.float32)
    board[..., 3] = 1.0
    board[:header_h, :, :3] = np.array([0.18, 0.11, 0.10], dtype=np.float32)
    draw_text_centered(
        board,
        "CRIMSON WENDIGO V3 (1/168U 2X) - SCULPTED BONY ARMS - ELBOW SPUR - ALL-FOURS - SKULL",
        W // 2, 14, scale=2, color=(0.98, 0.92, 0.86),
    )

    lx0, ly0 = pad, header_h + pad
    left_bg = _make_desert_backdrop(left_h, left_w)
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    sx0 = max(0, min(se_rgba_ss2.shape[1] - left_w, cx - left_w // 2))
    sy0 = max(0, min(se_rgba_ss2.shape[0] - left_h, cy - left_h // 2))
    sub_full = se_rgba_ss2[sy0:sy0 + left_h, sx0:sx0 + left_w]
    _blit_rgba(left_bg, sub_full, 0, 0)
    board[ly0:ly0 + left_h, lx0:lx0 + left_w, :3] = left_bg
    _draw_panel_border(board, lx0, ly0, left_w, left_h)

    rx0 = lx0 + left_w + pad
    macro_specs = [
        (0.55, 0.72, 340, 236, "SCULPTED BONY ARM - ELBOW SPUR - FOREARM"),
        (0.60, 0.44, 330, 228, "SKULL MASK - 22 FANGS - PALE ANTLERS"),
        (0.72, 0.86, 330, 228, "GROUNDED PALE BONE CLAWS - WRIST CUFFS"),
    ]
    H2, W2 = se_rgba_ss2.shape[:2]
    for bi, (fx, fy, cw, ch, label) in enumerate(macro_specs):
        by0 = ly0 + bi * (box_h + pad)
        mcx = int(round(x0 + gw * fx))
        mcy = int(round(y0 + gh * fy))
        cx0 = max(0, min(W2 - cw, mcx - cw // 2))
        cy0 = max(0, min(H2 - ch, mcy - ch // 2))
        crop = se_rgba_ss2[cy0:cy0 + ch, cx0:cx0 + cw]
        zoomed = _resize_bilinear(crop, box_h - 24, right_w)

        box_bg = _make_desert_backdrop(box_h - 24, right_w)
        box_bg = _alpha_over(box_bg, zoomed)

        board[by0:by0 + 24, rx0:rx0 + right_w, :3] = np.array([0.20, 0.13, 0.12], dtype=np.float32)
        draw_text_centered(board, label, rx0 + right_w // 2, by0 + 7, scale=1, color=(0.96, 0.90, 0.82))
        board[by0 + 24:by0 + box_h, rx0:rx0 + right_w, :3] = box_bg
        _draw_panel_border(board, rx0, by0, right_w, box_h)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    C.save_rgba(board, out_path)


# -----------------------------------------------------------------------------
# Single-Direction (SE) Dancer Animation Preview Strip Composition
# -----------------------------------------------------------------------------

def _compose_anim_strip(
    rows: list[tuple[str, list[tuple[str, np.ndarray, dict]]]],
    render_s: float,
    out_path: str,
):
    """Compose crisp 3x6 labeled SE dancer animation strip (320x320 tiles from 512x512 frames)."""
    tile_px = 320
    cols = max(len(items) for _, items in rows)
    header_h = 46
    row_hdr_h = 28
    sub_lbl_h = 24
    footer_h = 32
    row_h = row_hdr_h + tile_px + sub_lbl_h

    W = cols * tile_px
    H = header_h + len(rows) * row_h + footer_h

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = np.array([0.11, 0.09, 0.08], dtype=np.float32)
    board[..., 3] = 1.0

    bar_col = np.array([0.18, 0.12, 0.11], dtype=np.float32)
    sub_bar = np.array([0.23, 0.15, 0.13], dtype=np.float32)
    tile_bg = _make_desert_backdrop(tile_px, tile_px)
    ay = int(round(ANCHOR[1] * (tile_px / float(FRAME))))
    if 1 <= ay < tile_px - 1:
        tile_bg[ay:ay + 1, 10:tile_px - 10] = np.array([0.28, 0.20, 0.14], dtype=np.float32)

    board[:header_h, :, :3] = bar_col
    draw_text_centered(
        board,
        "CRIMSON WENDIGO V3 (1/168U 2X) - SE ALL-FOURS CRAWL / ONE-ARM SWIPE / ONE-ARM LUNGE BITE",
        W // 2, 15, scale=2, color=(0.98, 0.93, 0.86),
    )

    all_m = []
    y_cur = header_h
    for row_title, items in rows:
        board[y_cur:y_cur + row_hdr_h, :, :3] = sub_bar
        draw_text(board, row_title, 12, y_cur + 7, scale=2, color=(0.96, 0.89, 0.80))
        y_img = y_cur + row_hdr_h
        y_sub = y_img + tile_px
        board[y_sub:y_sub + sub_lbl_h, :, :3] = bar_col

        for ci, (flabel, rgba_full, m) in enumerate(items):
            all_m.append(m)
            rgba = _resize_bilinear(rgba_full, tile_px, tile_px)
            x0 = ci * tile_px
            comp = _alpha_over(tile_bg, rgba)
            board[y_img:y_img + tile_px, x0:x0 + tile_px, :3] = comp
            board[y_img:y_img + tile_px, x0:x0 + tile_px, 3] = 1.0
            if ci > 0:
                board[y_img:y_img + tile_px, x0:x0 + 1, :3] = np.array([0.46, 0.34, 0.24], dtype=np.float32)
            min_m = min(m["L"], m["R"], m["T"], m["B"])
            lbl_col = (1.0, 0.35, 0.35) if m["clipped"] else (0.94, 0.90, 0.84)
            draw_text_centered(board, f"{flabel} (M:{min_m})", x0 + tile_px // 2, y_sub + 5, scale=2, color=lbl_col)

        y_cur += row_h

    clipped_n = sum(1 for m in all_m if m["clipped"])
    min_L = min(m["L"] for m in all_m)
    min_R = min(m["R"] for m in all_m)
    min_T = min(m["T"] for m in all_m)
    min_B = min(m["B"] for m in all_m)
    board[y_cur:y_cur + footer_h, :, :3] = bar_col
    footer_txt = (
        f"18 SE FRAMES @ {SAMPLES_STRIP}SPP SS1 OIDN ({render_s:.1f}S) | "
        f"MIN MARGINS L:{min_L} R:{min_R} T:{min_T} B:{min_B} | CLIP:{clipped_n}/18 | 512PX ANCHOR (256,404)"
    )
    draw_text_centered(board, footer_txt, W // 2, y_cur + 9, scale=2, color=(0.88, 0.82, 0.74))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    C.save_rgba(board, out_path)


# -----------------------------------------------------------------------------
# Shared Build + Rig Loader & Tier-1 / Anim-Strip / Tier-3 Runners
# -----------------------------------------------------------------------------

def _build_and_rig_once(samples: int, ss: int):
    t0 = time.perf_counter()
    asm = build_crimson_wendigo()
    t_build = time.perf_counter() - t0
    st = asm.stats()
    bb = st["bbox_voxels"]
    height_v, _, _ = asm.height_voxels()
    world_w = bb["width_v"] * VOX_SIZE
    world_d = bb["depth_v"] * VOX_SIZE
    world_h = bb["height_v"] * VOX_SIZE
    print(
        f"VOX Crimson Wendigo v3 (1/168u): solid={st['solid_voxels']:,} exposed={st['exposed_voxels']:,} "
        f"dim={world_w:.3f}W x {world_d:.3f}D x {world_h:.3f}H u "
        f"({bb['width_v']}x{bb['depth_v']}x{bb['height_v']}v) HeroRatio={world_h / HERO_WORLD_H:.2f}x Time_build={t_build:.2f}s",
        flush=True,
    )

    scene, yaws = _setup_scene(samples, ss=ss)
    t1 = time.perf_counter()
    arm_obj, _mesh_objs, info = build_skinned_wendigo(asm)
    t_rig = time.perf_counter() - t1
    print(f"RIG Crimson Wendigo v3: bones=29 quads={info['total_quads']:,} Time_rig={t_rig:.2f}s", flush=True)
    return scene, yaws, arm_obj, info, st, height_v, world_w, world_d, world_h, t_build, t_rig


def _render_tier1_from_rig(scene, yaws, arm_obj, info, st, height_v, world_w, world_d, world_h):
    os.makedirs(MOCKUP_DIR, exist_ok=True)
    os.makedirs(WORK_DIR_T1, exist_ok=True)
    _reconfigure_render(scene, SAMPLES_TIER1, SS_TIER1)

    yaw_se = yaws[5]
    yaw_nw = yaws[1]

    jobs_t1 = [
        ("se_stance",  "1. SE ALL-FOURS VS HERO",     "stance",     0, yaw_se),
        ("nw_back",    "2. NW BACK-QUARTER ALL-FOURS","stance",     0, yaw_nw),
        ("wide_slash", "3. ONE-ARM SWIPE (ALL-FOURS)","wide_slash", 2, yaw_se),
        ("lunge_bite", "4. ONE-ARM LUNGE/BITE (SE)",  "lunge_bite", 2, yaw_se),
    ]

    t2 = time.perf_counter()
    panels = []
    se_rgba_ss2 = None

    for key, label, anim, fi, yaw in jobs_t1:
        pose = get_wendigo_pose(anim, fi)
        apply_wendigo_pose(arm_obj, info, pose, yaw=yaw)
        out_f = os.path.join(WORK_DIR_T1, f"t1_{key}.png")
        scene.render.filepath = out_f
        bpy.ops.render.render(write_still=True)
        rgba_hi = C.load_rgba(out_f)
        if RL.is_black(rgba_hi):
            RL.on_cpu()
            bpy.ops.render.render(write_still=True)
            rgba_hi = C.load_rgba(out_f)
        rgba_hi = _clean_oidn_border(rgba_hi, border=6)
        if key == "se_stance":
            se_rgba_ss2 = rgba_hi.copy()
        rgba_1x = C.downsample(rgba_hi, SS_TIER1) if SS_TIER1 > 1 else rgba_hi
        rgba_1x = _clean_oidn_border(rgba_1x, border=4)
        m = _audit_frame(rgba_1x)
        panels.append((label, rgba_1x, m))
        print(
            f"BBOX {key}: geom={m['geom_w']}x{m['geom_h']} trim={m['trim_w']}x{m['trim_h']} "
            f"margins=(L:{m['L']},R:{m['R']},T:{m['T']},B:{m['B']}) clipped={m['clipped']}",
            flush=True,
        )

    t_render = time.perf_counter() - t2
    _compose_tier1_montage(
        panels, world_h, world_w, world_d, height_v, st["solid_voxels"], t_render, MONTAGE_OUT
    )
    print(f"saved {MONTAGE_OUT}", flush=True)

    if se_rgba_ss2 is not None:
        _compose_tier1_detail2x(se_rgba_ss2, DETAIL2X_OUT)
        print(f"saved {DETAIL2X_OUT}", flush=True)

    shutil.rmtree(WORK_DIR_T1, ignore_errors=True)
    clipped_n = sum(1 for _, _, m in panels if m["clipped"])
    print(f"TIER-1 V3 STILLS COMPLETE: clipped={clipped_n}/4 render={t_render:.1f}s", flush=True)
    return t_render, clipped_n


def _render_anim_strip_from_rig(scene, yaws, arm_obj, info, out_path: str = ANIM_STRIP_OUT):
    os.makedirs(MOCKUP_DIR, exist_ok=True)
    os.makedirs(WORK_DIR_STRIP, exist_ok=True)
    _reconfigure_render(scene, SAMPLES_STRIP, 1)

    yaw_se = yaws[5]
    run_indices = [0, 2, 4, 5, 7, 9]
    jobs = (
        [(f"run_{fi}",     f"RUN F{fi} (C{4 + fi})",    "run",        fi) for fi in run_indices]
        + [(f"slash_{fi}", f"SLASH F{fi} (C{14 + fi})", "wide_slash", fi) for fi in range(6)]
        + [(f"lunge_{fi}", f"LUNGE F{fi} (C{20 + fi})", "lunge_bite", fi) for fi in range(6)]
    )

    t2 = time.perf_counter()
    rendered: dict[str, tuple[str, np.ndarray, dict]] = {}
    clipped_list = []
    for key, label, anim, fi in jobs:
        pose = get_wendigo_pose(anim, fi)
        apply_wendigo_pose(arm_obj, info, pose, yaw=yaw_se)
        out_f = os.path.join(WORK_DIR_STRIP, f"st_{key}.png")
        scene.render.filepath = out_f
        bpy.ops.render.render(write_still=True)
        rgba = C.load_rgba(out_f)
        if RL.is_black(rgba):
            RL.on_cpu()
            bpy.ops.render.render(write_still=True)
            rgba = C.load_rgba(out_f)
        rgba = _clean_oidn_border(rgba, border=4)
        m = _audit_frame(rgba)
        rendered[key] = (label, rgba, m)
        if m["clipped"]:
            clipped_list.append((key, m))
        print(
            f"BBOX {key}: geom={m['geom_w']}x{m['geom_h']} margins=(L:{m['L']},R:{m['R']},T:{m['T']},B:{m['B']}) clipped={m['clipped']}",
            flush=True,
        )
    t_render = time.perf_counter() - t2

    rows = [
        ("ROW 1: ALL-FOURS PREDATOR CRAWL / RUN - 6 KEYFRAMES (COLS 4..13)",    [rendered[f"run_{fi}"] for fi in run_indices]),
        ("ROW 2: ONE-ARM RIGHT-CLAW SWIPE FROM ALL FOURS - ALL 6 (COLS 14..19)",[rendered[f"slash_{fi}"] for fi in range(6)]),
        ("ROW 3: ONE-ARM LEFT-CLAW LUNGE / BITE - ALL 6 FRAMES (COLS 20..25)",  [rendered[f"lunge_{fi}"] for fi in range(6)]),
    ]
    _compose_anim_strip(rows, t_render, out_path)
    shutil.rmtree(WORK_DIR_STRIP, ignore_errors=True)
    print(f"saved {out_path}", flush=True)
    print(
        f"ANIM-STRIP V3 COMPLETE: clipped={len(clipped_list)}/18 render={t_render:.1f}s ({t_render / 18.0:.2f}s/fr)",
        flush=True,
    )
    return t_render, len(clipped_list)


def run_tier1():
    t_all = time.perf_counter()
    scene, yaws, arm_obj, info, st, height_v, world_w, world_d, world_h, t_build, t_rig = _build_and_rig_once(SAMPLES_TIER1, SS_TIER1)
    t_render, _ = _render_tier1_from_rig(scene, yaws, arm_obj, info, st, height_v, world_w, world_d, world_h)
    print(f"TIER-1 V3 TOTAL: build={t_build:.1f}s rig={t_rig:.1f}s render={t_render:.1f}s total={time.perf_counter() - t_all:.1f}s", flush=True)


def run_anim_strip(out_path: str = ANIM_STRIP_OUT):
    t_all = time.perf_counter()
    scene, yaws, arm_obj, info, _st, _hv, _ww, _wd, _wh, t_build, t_rig = _build_and_rig_once(SAMPLES_STRIP, 1)
    t_render, _ = _render_anim_strip_from_rig(scene, yaws, arm_obj, info, out_path=out_path)
    print(f"ANIM-STRIP V3 TOTAL: build={t_build:.1f}s rig={t_rig:.1f}s render={t_render:.1f}s total={time.perf_counter() - t_all:.1f}s", flush=True)


def run_tier1_all():
    """Build & rig 2x-resolution Wendigo ONCE, then render Tier-1 v3 stills + 18-frame SE anim strip."""
    t_all = time.perf_counter()
    scene, yaws, arm_obj, info, st, height_v, world_w, world_d, world_h, t_build, t_rig = _build_and_rig_once(SAMPLES_TIER1, SS_TIER1)
    t_t1, clip_t1 = _render_tier1_from_rig(scene, yaws, arm_obj, info, st, height_v, world_w, world_d, world_h)
    t_st, clip_st = _render_anim_strip_from_rig(scene, yaws, arm_obj, info, out_path=ANIM_STRIP_OUT)
    print(
        f"TIER-1-ALL V3 COMPLETE: build={t_build:.1f}s rig={t_rig:.1f}s stills={t_t1:.1f}s (clip {clip_t1}/4) "
        f"strip={t_st:.1f}s (clip {clip_st}/18) total={time.perf_counter() - t_all:.1f}s",
        flush=True,
    )


# -----------------------------------------------------------------------------
# Tier-3 Production Atlas Exporter (8 dirs x 32 frames = 256 frames, <= 4096x4096)
# -----------------------------------------------------------------------------

def run_tier3(fresh: bool = False):
    """Render all 8 dirs x 32 frames = 256 frames into assets/rendered/layers/crimson_wendigo.{png,json}."""
    os.makedirs(LAYERS_DIR, exist_ok=True)
    if fresh:
        shutil.rmtree(WORK_DIR_T3, ignore_errors=True)
    os.makedirs(WORK_DIR_T3, exist_ok=True)

    scene, yaws, arm_obj, info, _st, _hv, _ww, _wd, _wh, t_build, t_rig = _build_and_rig_once(SAMPLES_TIER3, SS_TIER3)
    em_input = find_emission_input(info.get("emissive_mat"))

    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in ANIM_SPECS:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                pose = get_wendigo_pose(anim_name, fi)
                apply_wendigo_pose(arm_obj, info, pose, yaw=yaw)
                keyframe_wendigo_state(arm_obj, f_num, em_input)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    t3 = time.perf_counter()
    rendered_now = 0
    skipped = 0
    for _row, _anim, _fi, fn in order:
        out_png = os.path.join(WORK_DIR_T3, f"f_{fn:04d}.png")
        if os.path.exists(out_png) and os.path.getsize(out_png) > 1024:
            try:
                if not RL.is_black(C.load_rgba(out_png)):
                    skipped += 1
                    continue
            except Exception:
                pass
        scene.frame_set(fn)
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        rendered_now += 1

    RL.redo_black(WORK_DIR_T3, [o[3] for o in order])
    for _row, _anim, _fi, fn in order:
        p = os.path.join(WORK_DIR_T3, f"f_{fn:04d}.png")
        C.save_rgba(_clean_oidn_border(C.load_rgba(p), border=4), p)
    t_render = time.perf_counter() - t3

    for old_p in glob.glob(os.path.join(LAYERS_DIR, f"{LAYER_NAME}*.png")) + [
        os.path.join(LAYERS_DIR, f"{LAYER_NAME}.json")
    ]:
        if os.path.exists(old_p):
            os.remove(old_p)

    t4 = time.perf_counter()
    RL.pack(
        LAYER_NAME,
        order,
        WORK_DIR_T3,
        LAYERS_DIR,
        anchor=ANCHOR,
        mask=False,
        cutoff=ALPHA_CUTOFF,
    )
    t_pack = time.perf_counter() - t4

    json_path = os.path.join(LAYERS_DIR, f"{LAYER_NAME}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)

    assert list(meta.keys()) == ["scale", "pages", "anims"], f"Bad keys: {list(meta.keys())}"
    assert meta["scale"] == 2 and "art_scale" not in meta, f"Bad scale: {meta.get('scale')}"
    assert len(meta["pages"]) >= 1

    page_dims = []
    pages_info = []
    for pg in meta["pages"]:
        pg_path = os.path.join(LAYERS_DIR, pg)
        im = C.load_rgba(pg_path)
        ph, pw = im.shape[0], im.shape[1]
        assert pw <= PAGE and ph <= PAGE, f"Page {pg} exceeds {PAGE}x{PAGE}: {pw}x{ph}"
        sz_mb = os.path.getsize(pg_path) / (1024.0 * 1024.0)
        pages_info.append(f"{pg}({pw}x{ph}, {sz_mb:.2f}MB)")
        page_dims.append((pw, ph))

    total_frames = 0
    for anim_name, n_frames in ANIM_SPECS:
        rows_data = meta["anims"][anim_name]
        assert len(rows_data) == 8
        for r_frames in rows_data:
            assert len(r_frames) == n_frames
            for pg_i, x, y, w, h, _ox, _oy in r_frames:
                pw, ph = page_dims[pg_i]
                assert w > 0 and h > 0 and x >= 0 and y >= 0 and x + w <= pw and y + h <= ph
                total_frames += 1

    assert total_frames == 256, f"Expected 256 frames, got {total_frames}"
    shutil.rmtree(WORK_DIR_T3, ignore_errors=True)
    print(
        f"saved {json_path}: frames={total_frames} (rendered={rendered_now}, skipped={skipped}) "
        f"pages=[{', '.join(pages_info)}] Time=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, "
        f"render {t_render:.1f}s, pack {t_pack:.1f}s)",
        flush=True,
    )


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--tier1-all" in args:
        run_tier1_all()
        return
    if "--anim-strip" in args:
        run_anim_strip()
        return
    tier = 1
    fresh = "--fresh" in args
    for i, a in enumerate(args):
        if a.startswith("--tier="):
            tier = int(a.split("=", 1)[1].strip())
        elif a == "--tier" and i + 1 < len(args):
            tier = int(args[i + 1].strip())

    if tier == 1:
        run_tier1()
    elif tier == 3:
        run_tier3(fresh=fresh)
    else:
        raise ValueError(f"Unsupported --tier={tier} (expected 1 or 3)")


if __name__ == "__main__":
    main()
