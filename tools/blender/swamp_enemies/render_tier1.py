"""Render Tier 1 A 2.0 Swamp Enemies (Studio 3/4 Front/Back + In-Game 1:1 SE Stills).

Models (all VOX_SIZE = 0.012u, KIT_ART_SCALE = 2, FRAME = 256, anchor = (128, 196)):
  - giant_serpent : Giant Serpent (heavy coiled spiky viper/cobra)
  - cannibal      : Swamp Cannibal (crouching / knuckle-crawling semi-humanoid)
  - lich          : Swamp Lich (Shade geometry recolored bright necromantic green)
  - moose         : Swamp Moose (massive shaggy bull moose with palmate antlers)

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/swamp_enemies/render_tier1.py -- --only=all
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
from swamp_enemies.swamp_common import VOX_SIZE
from swamp_enemies.build_serpent import build_giant_serpent
from swamp_enemies.build_cannibal import build_cannibal
from swamp_enemies.build_lich import build_lich, LICH_HOVER_Z
from swamp_enemies.build_moose import build_moose

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "swamp_enemies")
LAYERS_DIR = os.path.join(_REPO_ROOT, "assets", "rendered", "layers")
SAMPLES = 16


def _tune_swamp_studio_lights():
    if "KeySun" in bpy.data.lights:
        key = bpy.data.lights["KeySun"]
        key.angle = math.radians(12.0)
        key.energy = 3.30
        key.color = (1.0, 0.95, 0.88)
    if "KeySun" in bpy.data.objects:
        v = mathutils.Vector((0.42, 0.56, -0.71)).normalized()
        bpy.data.objects["KeySun"].rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 1.15
        bpy.data.lights["FillSun"].angle = math.radians(58.0)
        bpy.data.lights["FillSun"].color = (0.80, 0.92, 0.96)
    if "BounceSun" in bpy.data.lights:
        bpy.data.lights["BounceSun"].energy = 0.45
        bpy.data.lights["BounceSun"].color = (0.72, 0.86, 0.68)
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 1.30
        bpy.data.lights["RimSun"].angle = math.radians(18.0)
        bpy.data.lights["RimSun"].color = (0.94, 0.98, 0.90)


def _tune_emissive_strength(strength: float):
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


def _configure_threads(scene):
    # Ensure CPU fallback never locks the workstation
    if scene.cycles.device != "GPU":
        scene.render.threads_mode = "FIXED"
        scene.render.threads = max(1, (os.cpu_count() or 4) - 2)


def render_swamp_studio_views(
    name: str,
    canvas,
    out_front34: str,
    out_back34: str,
    ortho_scale: float = 2.40,
    z_tgt: float = 0.85,
    hover_z: float = 0.0,
    emissive: float = 1.55,
) -> dict:
    scene = setup_dark_studio_scene(samples=SAMPLES)
    _configure_threads(scene)
    _tune_swamp_studio_lights()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * VOX_SIZE
    root, _objs, vox_size, quad_count = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    root.location.z = hover_z
    _tune_emissive_strength(emissive)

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
        "world_width": round(bbox["width_v"] * vox_size, 3),
        "world_depth": round(bbox["depth_v"] * vox_size, 3),
        "world_height": round(bbox["height_v"] * vox_size + hover_z, 3),
    }


def render_swamp_se_sprite(
    name: str,
    canvas,
    out_se: str,
    hover_z: float = 0.0,
    emissive: float = 1.25,
):
    scene = C.reset()
    _configure_threads(scene)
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
    root.location.z = hover_z
    _tune_emissive_strength(emissive)
    root.rotation_euler = (0.0, 0.0, math.pi / 2.0)

    C.render(out_se)


def extract_layer_se_frame(layer_name: str, anchor: tuple[int, int] = (128, 196)) -> np.ndarray | None:
    """Extract SE (row 5) stance frame 0 from an existing packed layer into a 256x256 RGBA tile."""
    jpath = os.path.join(LAYERS_DIR, f"{layer_name}.json")
    if not os.path.exists(jpath):
        return None
    with open(jpath, "r", encoding="utf-8") as f:
        meta = json.load(f)
    stance = meta.get("anims", {}).get("stance")
    if not stance or len(stance) <= 5 or not stance[5]:
        return None
    page_idx, x, y, w, h, ox, oy = stance[5][0]
    page_file = meta["pages"][page_idx]
    ppath = os.path.join(LAYERS_DIR, page_file)
    if not os.path.exists(ppath):
        return None
    atlas = C.load_rgba(ppath)
    crop = atlas[y:y + h, x:x + w]
    tile = np.zeros((256, 256, 4), dtype=np.float32)
    dx0 = anchor[0] + ox
    dy0 = anchor[1] + oy
    # Clamp safely into 256x256
    sx0 = max(0, -dx0)
    sy0 = max(0, -dy0)
    tx0 = max(0, dx0)
    ty0 = max(0, dy0)
    cw = min(w - sx0, 256 - tx0)
    ch = min(h - sy0, 256 - ty0)
    if cw > 0 and ch > 0:
        tile[ty0:ty0 + ch, tx0:tx0 + cw] = crop[sy0:sy0 + ch, sx0:sx0 + cw]
    return tile


def stitch_studio_lineup(entries: list[tuple[str, str, str, str]], title: str, out_path: str):
    cell = 480
    pad = 14
    header_h = 44
    row_lbl_h = 26
    ncols = len(entries)

    W = pad * (ncols + 1) + cell * ncols
    H = header_h + row_lbl_h + cell + pad + row_lbl_h + cell + pad

    board = np.zeros((H, W, 4), dtype=np.float32)
    bg_srgb = np.array([0.095, 0.112, 0.098], dtype=np.float32)
    board[..., :3] = bg_srgb
    board[..., 3] = 1.0

    draw_text_centered(board, title, W // 2, 15, scale=2, color=(0.88, 0.95, 0.84))

    y_top_lbl = header_h
    y_top_img = y_top_lbl + row_lbl_h
    y_bot_lbl = y_top_img + cell + pad
    y_bot_img = y_bot_lbl + row_lbl_h

    for idx, (_key, label, p_front, p_back) in enumerate(entries):
        x0 = pad + idx * (cell + pad)
        cx = x0 + cell // 2
        draw_text_centered(board, f"{label} - FRONT 3/4", cx, y_top_lbl + 5, scale=2, color=(0.90, 0.94, 0.85))
        draw_text_centered(board, f"{label} - BACK 3/4", cx, y_bot_lbl + 5, scale=2, color=(0.74, 0.80, 0.72))

        board[y_top_img:y_top_img + cell, x0:x0 + cell] = C.load_rgba(p_front)
        board[y_bot_img:y_bot_img + cell, x0:x0 + cell] = C.load_rgba(p_back)

    C.save_rgba(board, out_path)


def stitch_se_lineup(entries: list[tuple[str, np.ndarray]], title: str, out_path: str):
    cell = 256
    header_h = 34
    footer_h = 28
    W = cell * len(entries)
    H = header_h + cell + footer_h

    # Swamp marsh moss turf background
    swamp_srgb = np.array([0x3F / 255.0, 0x52 / 255.0, 0x36 / 255.0], dtype=np.float32)
    bar_srgb = np.array([0.11, 0.15, 0.10], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = swamp_srgb
    board[..., 3] = 1.0
    board[:header_h, :, :3] = bar_srgb
    board[header_h + cell:, :, :3] = bar_srgb

    draw_text_centered(board, title, W // 2, 10, scale=2, color=(0.90, 0.95, 0.85))

    for idx, (label, im) in enumerate(entries):
        x0 = idx * cell
        a = im[..., 3:4]
        comp = im[..., :3] * a + swamp_srgb * (1.0 - a)
        board[header_h:header_h + cell, x0:x0 + cell, :3] = np.clip(comp, 0.0, 1.0)
        board[header_h:header_h + cell, x0:x0 + cell, 3] = 1.0

        if idx > 0:
            board[header_h:header_h + cell, x0:x0 + 1, :3] = swamp_srgb * 0.78

        draw_text_centered(board, label, x0 + cell // 2, header_h + cell + 7, scale=2, color=(0.90, 0.94, 0.84))

    C.save_rgba(board, out_path)


SPECS = [
    ("giant_serpent", "GIANT SERPENT", build_giant_serpent, 2.30, 0.84, 0.0, 1.40),
    ("cannibal", "CANNIBAL", build_cannibal, 1.95, 0.56, 0.0, 1.25),
    ("lich", "GREEN LICH", build_lich, 2.25, 0.92, LICH_HOVER_Z, 1.55),
    ("moose", "BULL MOOSE", build_moose, 2.55, 0.94, 0.0, 1.25),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    only = "all"
    if "--" in sys.argv:
        for arg in sys.argv[sys.argv.index("--") + 1:]:
            if arg.startswith("--only="):
                only = arg.split("=", 1)[1].strip().lower()

    selected_keys = {s[0] for s in SPECS} if only == "all" else set(only.split(","))
    studio_entries = []
    se_entries = []

    # Include legacy Bog Ghoul & existing Purple Shade for 1:1 scale & recolor comparison
    bog_tile = extract_layer_se_frame("bog_ghoul")
    if bog_tile is not None:
        se_entries.append(("OLD BOG GHOUL", bog_tile))
    shade_tile = extract_layer_se_frame("shade")
    if shade_tile is not None:
        se_entries.append(("REF SHADE", shade_tile))

    t_all = time.perf_counter()
    for key, label, builder, ortho_sc, z_tgt, hover_z, emissive in SPECS:
        p_front = os.path.join(OUT_DIR, f"{key}_front34.png")
        p_back = os.path.join(OUT_DIR, f"{key}_back34.png")
        p_se = os.path.join(OUT_DIR, f"{key}_se.png")

        if key in selected_keys or not (os.path.exists(p_front) and os.path.exists(p_back) and os.path.exists(p_se)):
            t0 = time.perf_counter()
            canvas = builder()
            t_build = time.perf_counter() - t0

            t1 = time.perf_counter()
            st = render_swamp_studio_views(
                key, canvas, p_front, p_back,
                ortho_scale=ortho_sc, z_tgt=z_tgt, hover_z=hover_z, emissive=emissive,
            )
            t_studio = time.perf_counter() - t1

            t2 = time.perf_counter()
            render_swamp_se_sprite(
                key, canvas, p_se,
                hover_z=hover_z, emissive=1.25,
            )
            t_se = time.perf_counter() - t2

            print(
                f"saved {key}: voxels={st['solid_voxels']} quads={st['quad_count']} "
                f"dim={st['world_width']}x{st['world_depth']}x{st['world_height']}u "
                f"Time build={t_build:.1f}s studio={t_studio:.1f}s se={t_se:.1f}s",
                flush=True,
            )
        studio_entries.append((key, label, p_front, p_back))
        se_entries.append((label, C.load_rgba(p_se)))

    out_studio = os.path.join(OUT_DIR, "swamp_tier1_studio.png")
    out_se = os.path.join(OUT_DIR, "swamp_tier1_se.png")
    stitch_studio_lineup(studio_entries, "SWAMP ENEMIES TIER 1 - A 2.0 4X VOXEL STUDIO", out_studio)
    stitch_se_lineup(se_entries, "SWAMP ENEMIES TIER 1 - 1:1 SE IN-GAME SCALE (SWAMP TURF)", out_se)
    print(f"saved {out_studio}", flush=True)
    print(f"saved {out_se}", flush=True)
    print(f"Time total={time.perf_counter() - t_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
