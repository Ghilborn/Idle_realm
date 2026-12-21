"""Render Tier 1 Dark Gothic Beach Enemies (Studio 3/4 + In-Game 1:1 SE Stills).

Models:
  - drowned_mariner_deckhand   : Drowned Mariner (Deckhand — Hooded Oilskin, Anchor, Lantern)
  - drowned_mariner_fisher     : Drowned Mariner (Net-Fisher — Apron, Net, Gaff-Hook & Cleaver)
  - drowned_mariner_boatswain  : Drowned Mariner (Boatswain — Leather Jerkin, Rope, Ship's Oar)
  - drowned_quartermaster      : Drowned Quartermaster (Ancient Barnacled Tank — Wheel Shield & Club)

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/render_tier1.py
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
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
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
from meadow_neon_v2.animals.render_animals import draw_text_centered
from beach_enemies.beach_common import VOX_SIZE_V6
from beach_enemies.build_drowned_mariners import (
    build_drowned_mariner_deckhand,
    build_drowned_mariner_fisher,
    build_drowned_mariner_boatswain,
)
from beach_enemies.build_drowned_quartermaster import build_drowned_quartermaster

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach")
SAMPLES = 24


def _tune_coastal_studio_lights():
    """High-contrast warm-key / cool-fill dusk lighting matching IdleRealm concept sheets."""
    if "KeySun" in bpy.data.lights:
        key = bpy.data.lights["KeySun"]
        key.angle = math.radians(10.0)
        key.energy = 3.65
        key.color = (1.0, 0.93, 0.84)
    if "KeySun" in bpy.data.objects:
        v = mathutils.Vector((0.46, 0.54, -0.70)).normalized()
        bpy.data.objects["KeySun"].rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 0.85
        bpy.data.lights["FillSun"].angle = math.radians(65.0)
        bpy.data.lights["FillSun"].color = (0.62, 0.78, 0.96)
    if "BounceSun" in bpy.data.lights:
        bpy.data.lights["BounceSun"].energy = 0.30
        bpy.data.lights["BounceSun"].color = (0.72, 0.78, 0.76)
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 1.85
        bpy.data.lights["RimSun"].angle = math.radians(14.0)
        bpy.data.lights["RimSun"].color = (0.76, 0.94, 0.98)


def _tune_emissive_strength(strength: float):
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


def render_studio_views(
    name: str,
    canvas,
    out_front34: str,
    out_back34: str,
    ortho_scale: float = 2.05,
    z_tgt: float = 0.86,
) -> dict:
    scene = setup_dark_studio_scene(samples=SAMPLES)
    _tune_coastal_studio_lights()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * VOX_SIZE_V6
    root, _objs, vox_size, quad_count = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    _tune_emissive_strength(2.4)

    r = 6.5
    az = math.radians(34.0)
    el = math.radians(16.0)
    cam_34 = (
        -r * math.cos(el) * math.sin(az),
        -r * math.cos(el) * math.cos(az),
        z_tgt + r * math.sin(el),
    )

    root.rotation_euler = (0.0, 0.0, 0.0)
    render_view(scene, out_front34, cam_34, (0.0, 0.0, z_tgt), res=(480, 480), ortho_scale=ortho_scale)

    root.rotation_euler = (0.0, 0.0, math.radians(175.0))
    render_view(scene, out_back34, cam_34, (0.0, 0.0, z_tgt), res=(480, 480), ortho_scale=ortho_scale)

    st = canvas.stats()
    bbox = st["bbox_voxels"]
    return {
        "name": name,
        "solid_voxels": st["solid_voxels"],
        "exposed_voxels": st["exposed_voxels"],
        "quad_count": int(quad_count),
        "vox_size": float(vox_size),
        "world_width": round(bbox["width_v"] * vox_size, 3),
        "world_depth": round(bbox["depth_v"] * vox_size, 3),
        "world_height": round(bbox["height_v"] * vox_size, 3),
    }


def render_se_sprite(name: str, canvas, out_se: str):
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9

    C.camera(256, 256, base_from_bottom=60, ss=1)
    C.lights()
    C.shadow_catcher()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * VOX_SIZE_V6
    root, _, _, _ = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    _tune_emissive_strength(2.0)
    root.rotation_euler = (0.0, 0.0, math.pi / 2.0)

    C.render(out_se)


def stitch_studio_lineup(entries: list[tuple[str, str, str, str]], title: str, out_path: str):
    cell = 480
    pad = 14
    header_h = 44
    row_lbl_h = 26
    ncols = len(entries)

    W = pad * (ncols + 1) + cell * ncols
    H = header_h + row_lbl_h + cell + pad + row_lbl_h + cell + pad

    board = np.zeros((H, W, 4), dtype=np.float32)
    bg_srgb = np.array([0.105, 0.118, 0.132], dtype=np.float32)
    board[..., :3] = bg_srgb
    board[..., 3] = 1.0

    draw_text_centered(board, title, W // 2, 15, scale=2, color=(0.86, 0.93, 0.95))

    y_top_lbl = header_h
    y_top_img = y_top_lbl + row_lbl_h
    y_bot_lbl = y_top_img + cell + pad
    y_bot_img = y_bot_lbl + row_lbl_h

    for idx, (_key, label, p_front, p_back) in enumerate(entries):
        x0 = pad + idx * (cell + pad)
        cx = x0 + cell // 2
        draw_text_centered(board, f"{label} - FRONT 3/4", cx, y_top_lbl + 5, scale=2, color=(0.88, 0.93, 0.95))
        draw_text_centered(board, f"{label} - BACK 3/4", cx, y_bot_lbl + 5, scale=2, color=(0.72, 0.78, 0.82))

        board[y_top_img:y_top_img + cell, x0:x0 + cell] = C.load_rgba(p_front)
        board[y_bot_img:y_bot_img + cell, x0:x0 + cell] = C.load_rgba(p_back)

    C.save_rgba(board, out_path)


def stitch_se_lineup(entries: list[tuple[str, str, str]], title: str, out_path: str):
    cell = 256
    header_h = 34
    footer_h = 26
    W = cell * len(entries)
    H = header_h + cell + footer_h

    # Wet coastal dark-sand backdrop
    sand_srgb = np.array([0x7E / 255.0, 0x78 / 255.0, 0x6A / 255.0], dtype=np.float32)
    bar_srgb = np.array([0.10, 0.12, 0.135], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = sand_srgb
    board[..., 3] = 1.0
    board[:header_h, :, :3] = bar_srgb
    board[header_h + cell:, :, :3] = bar_srgb

    draw_text_centered(board, title, W // 2, 11, scale=2, color=(0.86, 0.93, 0.95))

    for idx, (_key, label, p_se) in enumerate(entries):
        x0 = idx * cell
        img = C.load_rgba(p_se)
        a = img[..., 3:4]
        bg = board[header_h:header_h + cell, x0:x0 + cell, :3]
        board[header_h:header_h + cell, x0:x0 + cell, :3] = img[..., :3] * a + bg * (1.0 - a)
        draw_text_centered(board, label, x0 + cell // 2, header_h + cell + 8, scale=2, color=(0.86, 0.91, 0.93))

    C.save_rgba(board, out_path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()

    specs = [
        ("drowned_mariner_deckhand",  "DECKHAND",      build_drowned_mariner_deckhand,  2.02, 0.84),
        ("drowned_mariner_fisher",    "NET-FISHER",    build_drowned_mariner_fisher,    2.02, 0.84),
        ("drowned_mariner_boatswain", "BOATSWAIN",     build_drowned_mariner_boatswain, 2.02, 0.84),
        ("drowned_quartermaster",     "QUARTERMASTER", build_drowned_quartermaster,     2.32, 0.96),
    ]

    studio_entries = []
    se_entries = []
    stats = []

    for key, label, builder, ortho_s, z_t in specs:
        t_build = time.time()
        print(f"[beach_tier1] Building {key} ...")
        canvas = builder()
        print(f"[beach_tier1] Built {key} in {time.time() - t_build:.1f}s")

        p_f = os.path.join(OUT_DIR, f"{key}_front34.png")
        p_b = os.path.join(OUT_DIR, f"{key}_back34.png")
        p_se = os.path.join(OUT_DIR, f"{key}_se.png")

        st = render_studio_views(key, canvas, p_f, p_b, ortho_scale=ortho_s, z_tgt=z_t)
        render_se_sprite(key, canvas, p_se)
        stats.append(st)
        studio_entries.append((key, label, p_f, p_b))
        se_entries.append((key, label, p_se))
        print(f"[beach_tier1] Rendered {key}: {st['world_height']}u tall, {st['quad_count']} quads")

    out_studio = os.path.join(OUT_DIR, "tier1_beach_studio_lineup.png")
    out_se = os.path.join(OUT_DIR, "tier1_beach_se_ingame.png")
    stitch_studio_lineup(studio_entries, "BEACH ENEMIES - DROWNED MARINERS & QUARTERMASTER", out_studio)
    stitch_se_lineup(se_entries, "IN-GAME 1:1 SE SCALE (WET SAND)", out_se)

    with open(os.path.join(OUT_DIR, "tier1_beach_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(f"[beach_tier1] DONE in {time.time() - t0:.1f}s -> {out_studio} & {out_se}")


if __name__ == "__main__":
    main()
