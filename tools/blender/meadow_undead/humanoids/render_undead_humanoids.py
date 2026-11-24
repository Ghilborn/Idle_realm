"""Render Fresh Tier 1 A 2.0 Meadow Cemetery Undead Humanoids.

Models (True relative world scale vs 1.65u Hero, VOX_SIZE = 0.012u/vox):
    1. Skeleton Warrior (skeleton_warrior, ~1.65u tall) — Sword & Round Shield
    2. Skeleton Archer  (skeleton_archer,  ~1.65u tall) — Recurve Bow & Back Quiver
    3. Shade            (shade,            ~1.70u total, hovering 0.18u above Z=0)
    4. Crypt Zombie     (zombie,           ~1.62u hunched forward)

Run via Blender:
    A:/Tools/blender/blender.exe -b --python <worktree>/tools/blender/meadow_undead/humanoids/render_undead_humanoids.py -- --art-scale=2

Outputs in <worktree>/build/mockups/meadow_undead/humanoids/:
    - skeleton_warrior_studio.png, skeleton_archer_studio.png, shade_studio.png, zombie_studio.png (480x480)
    - skeleton_warrior_se.png, skeleton_archer_se.png, shade_se.png, zombie_se.png (256x256 RGBA SE)
    - undead_humanoids_studio.png (2x4 board: Top Front 3/4, Bottom Back 3/4)
    - undead_humanoids_se.png (4x 256x256 SE sprites side-by-side at 1:1 on #4e6b38 turf)
"""

from __future__ import annotations

import math
import os
import sys
import time
import numpy as np

# Ensure KIT_ART_SCALE=2 before importing common
os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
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
from meadow_undead.humanoids.undead_common import VOX_SIZE
from meadow_undead.humanoids.build_skeletons import (
    build_skeleton_warrior,
    build_skeleton_archer,
)
from meadow_undead.humanoids.build_shade import build_shade
from meadow_undead.humanoids.build_zombie import build_zombie

OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "meadow_undead", "humanoids")
SAMPLES = 16


# -----------------------------------------------------------------------------
# Studio & In-Game SE Rendering Helpers
# -----------------------------------------------------------------------------

def _tune_undead_studio_lights():
    """Sharpen studio lighting so sculpted bones, tattered cloth & iron read with dark-medieval contrast."""
    if "KeySun" in bpy.data.lights:
        key = bpy.data.lights["KeySun"]
        key.angle = math.radians(14.0)
        key.energy = 3.25
        key.color = (1.0, 0.96, 0.91)
    if "KeySun" in bpy.data.objects:
        # Upper-front-left key carving dramatic ribcage, skull, and tattered cloth shadows
        v = mathutils.Vector((0.42, 0.56, -0.71)).normalized()
        bpy.data.objects["KeySun"].rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 1.10
        bpy.data.lights["FillSun"].angle = math.radians(58.0)
        bpy.data.lights["FillSun"].color = (0.86, 0.90, 1.0)
    if "BounceSun" in bpy.data.lights:
        bpy.data.lights["BounceSun"].energy = 0.30
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 1.35
        bpy.data.lights["RimSun"].angle = math.radians(18.0)
        bpy.data.lights["RimSun"].color = (0.94, 0.92, 1.0)


def _tune_emissive_strength(strength: float):
    """Tune MAT_EMISSIVE emission strength so spectral violet wisps stay richly saturated, not clipped white/pink."""
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


def render_undead_studio_views(
    name: str,
    canvas,
    out_front34: str,
    out_back34: str,
    hover_z: float = 0.0,
) -> dict:
    """Render 480x480 Studio Front 3/4 + Back 3/4 PNGs at TRUE relative world scale."""
    scene = setup_dark_studio_scene(samples=SAMPLES)
    _tune_undead_studio_lights()

    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * VOX_SIZE
    root, _objs, vox_size, quad_count = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    _tune_emissive_strength(1.55)
    root.location.z = float(hover_z)

    # Shared camera framing across ALL 4 humanoids for TRUE relative world scale!
    ortho_scale = 2.08
    z_tgt = 0.87
    r = 6.5
    az = math.radians(34.0)  # camera in (-X, -Y) octant: sees Front (-Y) + Right (-X)
    el = math.radians(15.0)
    cam_34 = (
        -r * math.cos(el) * math.sin(az),
        -r * math.cos(el) * math.cos(az),
        z_tgt + r * math.sin(el),
    )

    # 1. Front 3/4 Studio render
    root.rotation_euler = (0.0, 0.0, 0.0)
    render_view(scene, out_front34, cam_34, (0.0, 0.0, z_tgt), res=(480, 480), ortho_scale=ortho_scale)

    # 2. Back 3/4 Studio render (rotate character 175 deg so back + left/quiver/shield straps get crisp key light!)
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
        "world_height": round(bbox["height_v"] * vox_size + hover_z, 3),
        "hover_z": round(float(hover_z), 3),
    }


def render_undead_se_sprite(name: str, canvas, out_se: str, hover_z: float = 0.0):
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
    _tune_emissive_strength(1.25)
    root.location.z = float(hover_z)
    # Canonical -Y front rotated +pi/2 around Z -> +X = screen-down-right (SE)!
    root.rotation_euler = (0.0, 0.0, math.pi / 2.0)

    C.render(out_se)


# -----------------------------------------------------------------------------
# Stitched Lineup Board Builders
# -----------------------------------------------------------------------------

def stitch_studio_lineup(entries: list[tuple[str, str, str, str]], out_path: str):
    """Compose 2x4 Studio Lineup Board (Top: Front 3/4, Bottom: Back 3/4) at TRUE relative scale."""
    cell = 480
    pad = 14
    header_h = 44
    row_lbl_h = 26
    ncols = len(entries)

    W = pad * (ncols + 1) + cell * ncols
    H = header_h + row_lbl_h + cell + pad + row_lbl_h + cell + pad

    board = np.zeros((H, W, 4), dtype=np.float32)
    bg_srgb = np.array([0.115, 0.118, 0.128], dtype=np.float32)
    board[..., :3] = bg_srgb
    board[..., 3] = 1.0

    draw_text_centered(
        board,
        "MEADOW CEMETERY UNDEAD TIER 1 - TRUE WORLD SCALE (0.012U/VOX)",
        W // 2, 15, scale=2, color=(0.93, 0.90, 0.82),
    )

    y_top_lbl = header_h
    y_top_img = y_top_lbl + row_lbl_h
    y_bot_lbl = y_top_img + cell + pad
    y_bot_img = y_bot_lbl + row_lbl_h

    for idx, (_key, label, p_front, p_back) in enumerate(entries):
        x0 = pad + idx * (cell + pad)
        cx = x0 + cell // 2
        draw_text_centered(board, f"{label} - FRONT 3/4", cx, y_top_lbl + 5, scale=2, color=(0.88, 0.86, 0.80))
        draw_text_centered(board, f"{label} - BACK 3/4",  cx, y_bot_lbl + 5, scale=2, color=(0.76, 0.76, 0.82))

        im_f = C.load_rgba(p_front)
        im_b = C.load_rgba(p_back)
        board[y_top_img:y_top_img + cell, x0:x0 + cell] = im_f
        board[y_bot_img:y_bot_img + cell, x0:x0 + cell] = im_b

    C.save_rgba(board, out_path)


def stitch_se_lineup(entries: list[tuple[str, str, str]], out_path: str):
    """Compose all 4 SE 256x256 sprites side-by-side at EXACT 1:1 pixels on muted meadow turf (#4e6b38)."""
    cell = 256
    header_h = 34
    footer_h = 26
    W = cell * len(entries)
    H = header_h + cell + footer_h

    meadow_srgb = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
    bar_srgb = np.array([0.14, 0.19, 0.11], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = meadow_srgb
    board[..., 3] = 1.0
    board[:header_h, :, :3] = bar_srgb
    board[header_h + cell:, :, :3] = bar_srgb

    draw_text_centered(
        board,
        "MEADOW UNDEAD - IN-GAME ISOMETRIC SE (1:1 256PX, ART SCALE 2.0)",
        W // 2, 10, scale=2, color=(0.92, 0.92, 0.85),
    )

    for idx, (_key, label, p_se) in enumerate(entries):
        x0 = idx * cell
        im = C.load_rgba(p_se)
        a = im[..., 3:4]
        comp = im[..., :3] * a + meadow_srgb * (1.0 - a)
        board[header_h:header_h + cell, x0:x0 + cell, :3] = np.clip(comp, 0.0, 1.0)
        board[header_h:header_h + cell, x0:x0 + cell, 3] = 1.0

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

    # Optional --only skeleton_warrior|skeleton_archer|shade|zombie filter for rapid polish iterations
    only = None
    for i, a in enumerate(sys.argv):
        if a == "--only" and i + 1 < len(sys.argv):
            only = sys.argv[i + 1].strip().lower()
        elif a.startswith("--only="):
            only = a.split("=", 1)[1].strip().lower()

    specs = [
        ("skeleton_warrior", "SKEL WARRIOR", build_skeleton_warrior, 0.00),
        ("skeleton_archer",  "SKEL ARCHER",  build_skeleton_archer,  0.00),
        ("shade",            "SHADE",        build_shade,            0.18),
        ("zombie",           "CRYPT ZOMBIE", build_zombie,           0.00),
    ]

    back_paths = {}
    for key, label, builder, hover_z in specs:
        p_front = os.path.join(OUT_DIR, f"{key}_studio.png")
        p_back  = os.path.join(OUT_DIR, f"_tmp_{key}_back34.png")
        p_se    = os.path.join(OUT_DIR, f"{key}_se.png")
        back_paths[key] = p_back

        if only and only != key:
            continue

        t0 = time.perf_counter()
        canvas = builder()
        t_build = time.perf_counter() - t0

        t1 = time.perf_counter()
        st = render_undead_studio_views(key, canvas, p_front, p_back, hover_z=hover_z)
        t_studio = time.perf_counter() - t1

        t2 = time.perf_counter()
        render_undead_se_sprite(key, canvas, p_se, hover_z=hover_z)
        t_se = time.perf_counter() - t2

        st["build_s"] = round(t_build, 2)
        st["studio_s"] = round(t_studio, 2)
        st["se_s"] = round(t_se, 2)
        print(
            f"[UNDEAD] {key}: voxels={st['solid_voxels']} exposed={st['exposed_voxels']} "
            f"quads={st['quad_count']} dim=({st['world_width']}W x {st['world_depth']}D x {st['world_height']}H)u "
            f"hover={st['hover_z']}u times=(build {st['build_s']}s, studio {st['studio_s']}s, se {st['se_s']}s)",
            flush=True,
        )

    studio_entries = []
    se_entries = []
    can_stitch_studio = True
    can_stitch_se = True
    for key, label, _, _ in specs:
        p_front = os.path.join(OUT_DIR, f"{key}_studio.png")
        p_back  = os.path.join(OUT_DIR, f"_tmp_{key}_back34.png")
        p_se    = os.path.join(OUT_DIR, f"{key}_se.png")
        if os.path.exists(p_front) and os.path.exists(p_back):
            studio_entries.append((key, label, p_front, p_back))
        else:
            can_stitch_studio = False
        if os.path.exists(p_se):
            se_entries.append((key, label, p_se))
        else:
            can_stitch_se = False

    if can_stitch_studio:
        stitch_studio_lineup(studio_entries, os.path.join(OUT_DIR, "undead_humanoids_studio.png"))
        print("[BOARD] Saved undead_humanoids_studio.png", flush=True)
    if can_stitch_se:
        stitch_se_lineup(se_entries, os.path.join(OUT_DIR, "undead_humanoids_se.png"))
        print("[BOARD] Saved undead_humanoids_se.png", flush=True)

    if not only:
        for p_back in back_paths.values():
            if os.path.exists(p_back):
                os.remove(p_back)

    total_s = round(time.perf_counter() - t0_all, 2)
    print(f"[DONE] Total render pipeline time: {total_s}s", flush=True)


if __name__ == "__main__":
    main()
