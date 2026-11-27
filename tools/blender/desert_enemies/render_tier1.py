"""Render Tier 1 A 2.0 Desert Enemies (Studio 3/4 + In-Game 1:1 SE Stills).

Groups:
  - dune_walkers: 3 modular Hero V6 desert outfits (Nomad, Stalker, Raider) at 0.0055u/vox
  - ophidians:    3 2-armed reptilian Ophidians (Warrior, Slinger, Shaman) at 0.012u/vox
  - scorpion:     Approved Giant Scorpion at 0.012u/vox

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/desert_enemies/render_tier1.py -- --art-scale=2 --group=all
"""

from __future__ import annotations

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
from desert_enemies.desert_common import VOX_SIZE
from desert_enemies.build_scorpion import build_giant_scorpion
from desert_enemies.build_dune_walker import (
    build_dune_walker_nomad,
    build_dune_walker_stalker,
    build_dune_walker_raider,
)
from desert_enemies.build_ophidians import (
    build_ophidian_warrior,
    build_ophidian_slinger,
    build_ophidian_shaman,
)

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "desert")
SAMPLES = 16


def _tune_desert_studio_lights():
    if "KeySun" in bpy.data.lights:
        key = bpy.data.lights["KeySun"]
        key.angle = math.radians(12.0)
        key.energy = 3.35
        key.color = (1.0, 0.94, 0.85)
    if "KeySun" in bpy.data.objects:
        v = mathutils.Vector((0.42, 0.56, -0.71)).normalized()
        bpy.data.objects["KeySun"].rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 1.05
        bpy.data.lights["FillSun"].angle = math.radians(58.0)
        bpy.data.lights["FillSun"].color = (0.82, 0.90, 1.0)
    if "BounceSun" in bpy.data.lights:
        bpy.data.lights["BounceSun"].energy = 0.42
        bpy.data.lights["BounceSun"].color = (1.0, 0.86, 0.65)
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 1.25
        bpy.data.lights["RimSun"].angle = math.radians(18.0)
        bpy.data.lights["RimSun"].color = (1.0, 0.94, 0.84)


def _tune_emissive_strength(strength: float):
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


def render_desert_studio_views(
    name: str,
    canvas,
    out_front34: str,
    out_back34: str,
    vox_size_override: float = VOX_SIZE,
    ortho_scale: float = 2.35,
    z_tgt: float = 0.85,
) -> dict:
    scene = setup_dark_studio_scene(samples=SAMPLES)
    _tune_desert_studio_lights()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * vox_size_override
    root, _objs, vox_size, quad_count = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    _tune_emissive_strength(1.65)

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


def render_desert_se_sprite(name: str, canvas, out_se: str, vox_size_override: float = VOX_SIZE):
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9

    C.camera(256, 256, base_from_bottom=60, ss=1)
    C.lights()
    C.shadow_catcher()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * vox_size_override
    root, _, _, _ = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    _tune_emissive_strength(1.35)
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
    bg_srgb = np.array([0.115, 0.112, 0.105], dtype=np.float32)
    board[..., :3] = bg_srgb
    board[..., 3] = 1.0

    draw_text_centered(board, title, W // 2, 15, scale=2, color=(0.95, 0.89, 0.76))

    y_top_lbl = header_h
    y_top_img = y_top_lbl + row_lbl_h
    y_bot_lbl = y_top_img + cell + pad
    y_bot_img = y_bot_lbl + row_lbl_h

    for idx, (_key, label, p_front, p_back) in enumerate(entries):
        x0 = pad + idx * (cell + pad)
        cx = x0 + cell // 2
        draw_text_centered(board, f"{label} - FRONT 3/4", cx, y_top_lbl + 5, scale=2, color=(0.92, 0.87, 0.76))
        draw_text_centered(board, f"{label} - BACK 3/4",  cx, y_bot_lbl + 5, scale=2, color=(0.78, 0.76, 0.72))

        board[y_top_img:y_top_img + cell, x0:x0 + cell] = C.load_rgba(p_front)
        board[y_bot_img:y_bot_img + cell, x0:x0 + cell] = C.load_rgba(p_back)

    C.save_rgba(board, out_path)


def stitch_se_lineup(entries: list[tuple[str, str, str]], title: str, out_path: str):
    cell = 256
    header_h = 34
    footer_h = 26
    W = cell * len(entries)
    H = header_h + cell + footer_h

    sand_srgb = np.array([0xC8 / 255.0, 0xA8 / 255.0, 0x6B / 255.0], dtype=np.float32)
    bar_srgb = np.array([0.19, 0.15, 0.10], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = sand_srgb
    board[..., 3] = 1.0
    board[:header_h, :, :3] = bar_srgb
    board[header_h + cell:, :, :3] = bar_srgb

    draw_text_centered(board, title, W // 2, 10, scale=2, color=(0.95, 0.91, 0.80))

    for idx, (_key, label, p_se) in enumerate(entries):
        x0 = idx * cell
        im = C.load_rgba(p_se)
        a = im[..., 3:4]
        comp = im[..., :3] * a + sand_srgb * (1.0 - a)
        board[header_h:header_h + cell, x0:x0 + cell, :3] = np.clip(comp, 0.0, 1.0)
        board[header_h:header_h + cell, x0:x0 + cell, 3] = 1.0

        if idx > 0:
            board[header_h:header_h + cell, x0:x0 + 1, :3] = sand_srgb * 0.84

        draw_text_centered(board, label, x0 + cell // 2, header_h + cell + 6, scale=2, color=(0.92, 0.88, 0.78))

    C.save_rgba(board, out_path)


def _run_group(specs, title_studio, out_studio, title_se, out_se, ortho_scale=2.35, z_tgt=0.85):
    studio_entries = []
    se_entries = []
    back_paths = []
    for key, label, builder, vox_sz in specs:
        p_front = os.path.join(OUT_DIR, f"{key}_studio.png")
        p_back  = os.path.join(OUT_DIR, f"_tmp_{key}_back34.png")
        p_se    = os.path.join(OUT_DIR, f"{key}_se.png")
        back_paths.append(p_back)

        t0 = time.perf_counter()
        canvas = builder()
        t_build = time.perf_counter() - t0

        t1 = time.perf_counter()
        st = render_desert_studio_views(
            key, canvas, p_front, p_back,
            vox_size_override=vox_sz, ortho_scale=ortho_scale, z_tgt=z_tgt,
        )
        t_studio = time.perf_counter() - t1

        t2 = time.perf_counter()
        render_desert_se_sprite(key, canvas, p_se, vox_size_override=vox_sz)
        t_se = time.perf_counter() - t2

        print(
            f"[DESERT] {key}: voxels={st['solid_voxels']} exposed={st['exposed_voxels']} "
            f"quads={st['quad_count']} dim=({st['world_width']}W x {st['world_depth']}D x {st['world_height']}H)u "
            f"times=(build {t_build:.2f}s, studio {t_studio:.2f}s, se {t_se:.2f}s)",
            flush=True,
        )
        studio_entries.append((key, label, p_front, p_back))
        se_entries.append((key, label, p_se))

    stitch_studio_lineup(studio_entries, title_studio, os.path.join(OUT_DIR, out_studio))
    print(f"[BOARD] Saved {out_studio}", flush=True)
    stitch_se_lineup(se_entries, title_se, os.path.join(OUT_DIR, out_se))
    print(f"[BOARD] Saved {out_se}", flush=True)

    for p in back_paths:
        if os.path.exists(p):
            os.remove(p)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t0_all = time.perf_counter()

    group = "review"
    for i, a in enumerate(sys.argv):
        if a == "--group" and i + 1 < len(sys.argv):
            group = sys.argv[i + 1].strip().lower()
        elif a.startswith("--group="):
            group = a.split("=", 1)[1].strip().lower()

    dune_specs = [
        ("dune_walker_nomad",   "SAND NOMAD",     build_dune_walker_nomad,   0.0055),
        ("dune_walker_stalker", "SHADOW STALKER", build_dune_walker_stalker, 0.0055),
        ("dune_walker_raider",  "SUN RAIDER",     build_dune_walker_raider,  0.0055),
    ]
    ophid_specs = [
        ("ophidian_warrior", "OPHID WARRIOR", build_ophidian_warrior, VOX_SIZE),
        ("ophidian_slinger", "OPHID SLINGER", build_ophidian_slinger, VOX_SIZE),
        ("ophidian_shaman",  "OPHID SHAMAN",  build_ophidian_shaman,  VOX_SIZE),
    ]

    if group in ("review", "all", "dune_walkers"):
        _run_group(
            dune_specs,
            "DUNE WALKER - 3 MODULAR HERO V6 DESERT OUTFITS (0.0055U/VOX)",
            "dune_walker_outfits_studio.png",
            "DUNE WALKER OUTFITS - IN-GAME SE (1:1 256PX)",
            "dune_walker_outfits_se.png",
            ortho_scale=2.05,
            z_tgt=0.85,
        )

    if group in ("review", "all", "ophidians"):
        _run_group(
            ophid_specs,
            "OPHIDIANS V3 - ANATOMY & PROPORTION OVERHAUL (0.012U/VOX)",
            "ophidians_v3_studio.png",
            "OPHIDIANS V3 - IN-GAME SE (1:1 256PX)",
            "ophidians_v3_se.png",
            ortho_scale=2.55,
            z_tgt=0.88,
        )

    total_s = round(time.perf_counter() - t0_all, 2)
    print(f"[DONE] Total render pipeline time: {total_s}s", flush=True)


if __name__ == "__main__":
    main()
