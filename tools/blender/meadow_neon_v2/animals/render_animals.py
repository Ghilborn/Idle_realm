"""Render Fresh Tier 1 A 2.0 Meadow Animals (Wolf, Boar, Deer) — Meadow Neon V2.

Run via Blender:
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/meadow_neon_v2/animals/render_animals.py -- --art-scale=2

Outputs in A:/IdleRealm/build/mockups/meadow_neon_v2/animals/:
    - wolf_studio.png, boar_studio.png, deer_studio.png (480x480, #28282b studio, 16 spp + OIDN)
    - wolf_se.png, boar_se.png, deer_se.png (256x256 RGBA, KIT_ART_SCALE=2, Cycles 16 spp + OIDN)
    - animals_lineup_studio.png (2x3 board: Top 3/4 Studio, Bottom Side Profile at TRUE relative scale)
    - animals_lineup_se.png (3x 256x256 SE sprites side-by-side at 1:1 pixels on #4e6b38 meadow green)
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
from meadow_neon_v2.animals.voxel_sculpt import VOX_SIZE, hex_to_lin
from meadow_neon_v2.animals.build_wolf import build_wolf
from meadow_neon_v2.animals.build_boar import build_boar
from meadow_neon_v2.animals.build_deer import build_deer

OUT_DIR = "A:/IdleRealm/build/mockups/meadow_neon_v2/animals"
SAMPLES = 16


# -----------------------------------------------------------------------------
# Crisp Pure-NumPy 5x7 Pixel Font Renderer (Zero External Dependencies)
# -----------------------------------------------------------------------------

_FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00100", "01000"],
}


def draw_text(img: np.ndarray, text: str, x: int, y: int, scale: int = 2, color=(0.90, 0.87, 0.78)):
    """Stamp crisp bitmap label text onto an (H, W, 4) float32 sRGB image."""
    h, w = img.shape[:2]
    col = np.array(color, dtype=np.float32)
    cur_x = x
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    y0 = y + ry * scale
                    x0 = cur_x + rx * scale
                    y1 = min(h, y0 + scale)
                    x1 = min(w, x0 + scale)
                    if y0 >= 0 and x0 >= 0 and y0 < h and x0 < w:
                        img[y0:y1, x0:x1, :3] = col
                        img[y0:y1, x0:x1, 3] = 1.0
        cur_x += 6 * scale


def draw_text_centered(img: np.ndarray, text: str, cx: int, y: int, scale: int = 2, color=(0.90, 0.87, 0.78)):
    tw = len(text) * 6 * scale - scale
    draw_text(img, text, cx - tw // 2, y, scale=scale, color=color)


# -----------------------------------------------------------------------------
# Studio & In-Game Rendering Helpers
# -----------------------------------------------------------------------------

def _tune_tactile_studio_lights():
    """Sharpen studio KeySun slightly so individual cubic voxel blocks & fur tufts cast crisp Cycles shadows."""
    if "KeySun" in bpy.data.lights:
        key = bpy.data.lights["KeySun"]
        key.angle = math.radians(15.0)
        key.energy = 3.40
        key.color = (1.0, 0.96, 0.90)
    if "KeySun" in bpy.data.objects:
        # Upper-front-left light catching visible 3/4 flank, dorsal spikes, and face
        v = mathutils.Vector((0.38, 0.58, -0.72)).normalized()
        bpy.data.objects["KeySun"].rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 1.25
        bpy.data.lights["FillSun"].angle = math.radians(55.0)
    if "BounceSun" in bpy.data.lights:
        bpy.data.lights["BounceSun"].energy = 0.36
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 1.25
        bpy.data.lights["RimSun"].angle = math.radians(20.0)


def render_animal_studio_views(name: str, canvas, out_34: str, out_side: str) -> dict:
    """Render 480x480 Studio 3/4 + Side-profile PNGs at TRUE relative world scale."""
    scene = setup_dark_studio_scene(samples=SAMPLES)
    _tune_tactile_studio_lights()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * VOX_SIZE
    _root, _objs, vox_size, quad_count = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )

    # Shared camera framing across ALL 3 animals for TRUE relative world scale!
    ortho_scale = 2.02
    z_tgt = 0.86

    # 1. Studio 3/4 view (head facing front-right, matching meadow_animals_reference.jpg)
    r = 6.5
    az = math.radians(50.0)   # camera in (-X, -Y) octant -> -Y head points toward screen right!
    el = math.radians(20.0)
    cam_34 = (
        -r * math.cos(el) * math.sin(az),
        -r * math.cos(el) * math.cos(az),
        z_tgt + r * math.sin(el),
    )
    render_view(scene, out_34, cam_34, (0.0, 0.0, z_tgt), res=(480, 480), ortho_scale=ortho_scale)

    # 2. True Side-profile view (head facing right, matching reference side silhouettes)
    render_view(scene, out_side, (-6.5, 0.0, z_tgt), (0.0, 0.0, z_tgt), res=(480, 480), ortho_scale=ortho_scale)

    st = canvas.stats()
    bbox = st["bbox_voxels"]
    return {
        "name": name,
        "solid_voxels": st["solid_voxels"],
        "exposed_voxels": st["exposed_voxels"],
        "quad_count": int(quad_count),
        "vox_size": float(vox_size),
        "world_width": round(bbox["width_v"] * vox_size, 3),
        "world_length": round(bbox["depth_v"] * vox_size, 3),
        "world_height": round(bbox["height_v"] * vox_size, 3),
    }


def render_animal_se_sprite(name: str, canvas, out_se: str):
    """Render 256x256 RGBA In-Game Isometric SE A 2.0 sprite (KIT_ART_SCALE=2, rotation Z=+pi/2)."""
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9

    C.camera(256, 256, base_from_bottom=60, ss=1)
    C.lights()
    C.shadow_catcher()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * VOX_SIZE
    root, _, _, _ = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    # Canonical -Y front rotated +pi/2 around Z -> +X = screen-down-right (SE)!
    root.rotation_euler = (0.0, 0.0, math.pi / 2.0)

    C.render(out_se)


# -----------------------------------------------------------------------------
# Stitched Lineup Board Builders
# -----------------------------------------------------------------------------

def stitch_studio_lineup(entries: list[tuple[str, str, str, str]], out_path: str):
    """Compose 2x3 Studio Lineup Board (Top: 3/4 Studio, Bottom: Side Profile) at TRUE relative scale."""
    cell = 480
    pad = 14
    header_h = 44
    row_lbl_h = 26

    W = pad * 4 + cell * 3
    H = header_h + row_lbl_h + cell + pad + row_lbl_h + cell + pad

    board = np.zeros((H, W, 4), dtype=np.float32)
    bg_srgb = np.array([0.115, 0.118, 0.128], dtype=np.float32)
    board[..., :3] = bg_srgb
    board[..., 3] = 1.0

    # Header title
    draw_text_centered(
        board,
        "MEADOW NEON V2 ANIMALS - TRUE RELATIVE WORLD SCALE (0.0125U/VOX)",
        W // 2, 15, scale=2, color=(0.93, 0.90, 0.82),
    )

    y_top_lbl = header_h
    y_top_img = y_top_lbl + row_lbl_h
    y_bot_lbl = y_top_img + cell + pad
    y_bot_img = y_bot_lbl + row_lbl_h

    for idx, (_key, label, p_34, p_side) in enumerate(entries):
        x0 = pad + idx * (cell + pad)
        cx = x0 + cell // 2
        draw_text_centered(board, f"{label} - 3/4 STUDIO", cx, y_top_lbl + 5, scale=2, color=(0.86, 0.84, 0.78))
        draw_text_centered(board, f"{label} - SIDE PROFILE", cx, y_bot_lbl + 5, scale=2, color=(0.76, 0.76, 0.80))

        im34 = C.load_rgba(p_34)
        imside = C.load_rgba(p_side)
        board[y_top_img:y_top_img + cell, x0:x0 + cell] = im34
        board[y_bot_img:y_bot_img + cell, x0:x0 + cell] = imside

    C.save_rgba(board, out_path)


def stitch_se_lineup(entries: list[tuple[str, str, str]], out_path: str):
    """Compose all 3 SE 256x256 sprites side-by-side at EXACT 1:1 pixels on muted meadow green (#4e6b38)."""
    cell = 256
    header_h = 34
    footer_h = 26
    W = cell * len(entries)
    H = header_h + cell + footer_h

    # #4e6b38 muted meadow green in sRGB [0..1]
    meadow_srgb = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
    bar_srgb = np.array([0.14, 0.19, 0.11], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = meadow_srgb
    board[..., 3] = 1.0
    board[:header_h, :, :3] = bar_srgb
    board[header_h + cell:, :, :3] = bar_srgb

    draw_text_centered(
        board,
        "MEADOW ANIMALS - IN-GAME ISOMETRIC SE (1:1 256PX, ART SCALE 2.0)",
        W // 2, 10, scale=2, color=(0.92, 0.92, 0.85),
    )

    for idx, (_key, label, p_se) in enumerate(entries):
        x0 = idx * cell
        im = C.load_rgba(p_se)
        a = im[..., 3:4]
        # Alpha-composite over exact #4e6b38 meadow green
        comp = im[..., :3] * a + meadow_srgb * (1.0 - a)
        board[header_h:header_h + cell, x0:x0 + cell, :3] = np.clip(comp, 0.0, 1.0)
        board[header_h:header_h + cell, x0:x0 + cell, 3] = 1.0

        # Subtle vertical divider line between 256x256 tiles
        if idx > 0:
            board[header_h:header_h + cell, x0:x0 + 1, :3] = meadow_srgb * 0.82

        draw_text_centered(board, label, x0 + cell // 2, header_h + cell + 6, scale=2, color=(0.88, 0.88, 0.80))

    C.save_rgba(board, out_path)


# -----------------------------------------------------------------------------
# Main Entrypoint
# -----------------------------------------------------------------------------

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t0_all = time.perf_counter()

    # Optional --only wolf|boar|deer filter for rapid polish iterations
    only = None
    for i, a in enumerate(sys.argv):
        if a == "--only" and i + 1 < len(sys.argv):
            only = sys.argv[i + 1].strip().lower()
        elif a.startswith("--only="):
            only = a.split("=", 1)[1].strip().lower()

    specs = [
        ("wolf", "TIMBER WOLF", build_wolf),
        ("boar", "WILD BOAR", build_boar),
        ("deer", "MEADOW DEER", build_deer),
    ]

    all_stats = {}
    side_paths = {}

    for key, label, builder in specs:
        p_34 = os.path.join(OUT_DIR, f"{key}_studio.png")
        p_side = os.path.join(OUT_DIR, f"_tmp_{key}_side.png")
        p_se = os.path.join(OUT_DIR, f"{key}_se.png")
        side_paths[key] = p_side

        if only and only != key:
            continue

        t0 = time.perf_counter()
        canvas = builder()
        t_build = time.perf_counter() - t0

        t1 = time.perf_counter()
        st = render_animal_studio_views(key, canvas, p_34, p_side)
        t_studio = time.perf_counter() - t1

        t2 = time.perf_counter()
        render_animal_se_sprite(key, canvas, p_se)
        t_se = time.perf_counter() - t2

        st["build_s"] = round(t_build, 2)
        st["studio_s"] = round(t_studio, 2)
        st["se_s"] = round(t_se, 2)
        all_stats[key] = st
        print(
            f"[ANIMAL] {key}: voxels={st['solid_voxels']} exposed={st['exposed_voxels']} "
            f"quads={st['quad_count']} dim=({st['world_width']}W x {st['world_length']}L x {st['world_height']}H)u "
            f"times=(build {st['build_s']}s, studio {st['studio_s']}s, se {st['se_s']}s)",
            flush=True,
        )

    # Stitch boards if all 3 exist
    studio_entries = []
    se_entries = []
    can_stitch_studio = True
    can_stitch_se = True
    for key, label, _ in specs:
        p_34 = os.path.join(OUT_DIR, f"{key}_studio.png")
        p_side = os.path.join(OUT_DIR, f"_tmp_{key}_side.png")
        p_se = os.path.join(OUT_DIR, f"{key}_se.png")
        if os.path.exists(p_34) and os.path.exists(p_side):
            studio_entries.append((key, label, p_34, p_side))
        else:
            can_stitch_studio = False
        if os.path.exists(p_se):
            se_entries.append((key, label, p_se))
        else:
            can_stitch_se = False

    if can_stitch_studio:
        stitch_studio_lineup(studio_entries, os.path.join(OUT_DIR, "animals_lineup_studio.png"))
        print("[BOARD] Saved animals_lineup_studio.png", flush=True)
    if can_stitch_se:
        stitch_se_lineup(se_entries, os.path.join(OUT_DIR, "animals_lineup_se.png"))
        print("[BOARD] Saved animals_lineup_se.png", flush=True)

    # Clean up temporary side-profile files only when doing a full run (keep if --only)
    if not only:
        for p_side in side_paths.values():
            if os.path.exists(p_side):
                os.remove(p_side)

    total_s = round(time.perf_counter() - t0_all, 2)
    print(f"[DONE] Total render pipeline time: {total_s}s", flush=True)


if __name__ == "__main__":
    main()
