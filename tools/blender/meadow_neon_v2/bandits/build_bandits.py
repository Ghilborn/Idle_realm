"""IdleRealm Meadow Neon V2 — Build & Render 3 Fresh Hero V6 Bandits (Archer, Rogue, Captain).

Produces all 8 required PNGs in A:/IdleRealm/build/mockups/meadow_neon_v2/bandits/:
  1. Studio 3/4 Front High-Res (480x480, dark charcoal #28282b studio, Cycles 16 spp + OIDN):
     - bandit_archer_studio.png
     - bandit_rogue_studio.png
     - bandit_captain_studio.png
  2. In-Game Isometric SE A 2.0 (256x256 RGBA, KIT_ART_SCALE=2, base_from_bottom=60, ss=1,
     Cycles 16 spp + OIDN, rotation_euler=(0, 0, pi/2) facing SE screen-down-right):
     - bandit_archer_se.png
     - bandit_rogue_se.png
     - bandit_captain_se.png
  3. Two stitched lineup boards with crisp labels:
     - bandits_lineup_studio.png (2x3: Front 3/4 top row, Back 3/4 bottom row)
     - bandits_lineup_se.png (3 SE 256x256 sprites side-by-side on #4e6b38 at exact 1:1 pixels)

Usage (Blender 5.3 headless):
    $env:KIT_ART_SCALE="2"; A:/Tools/blender/blender.exe -b --python \
        A:/IdleRealm/tools/blender/meadow_neon_v2/bandits/build_bandits.py -- --samples=16
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
import numpy as np

# Ensure KIT_ART_SCALE=2 BEFORE importing common.py!
os.environ["KIT_ART_SCALE"] = "2"

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
for p in (_THIS_DIR, _BLENDER_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy
import common as C
from hero_v6.render_engine import (
    build_blender_mesh,
    render_view,
    setup_dark_studio_scene,
)
from bandit_common import draw_label
from bandit_archer import build_bandit_archer
from bandit_rogue import build_bandit_rogue
from bandit_captain import build_bandit_captain

DEFAULT_OUT_DIR = "A:/IdleRealm/build/mockups/meadow_neon_v2/bandits"
DEFAULT_CACHE_DIR = "C:/Users/Rioht/.gemini/antigravity/brain/7b3566e7-e928-4139-aadb-1c78a21a8053/scratch/bandits_cache"

BANDIT_SPECS = [
    ("archer", "BANDIT ARCHER", "bandit_archer", build_bandit_archer),
    ("rogue", "BANDIT ROGUE", "bandit_rogue", build_bandit_rogue),
    ("captain", "BANDIT CAPTAIN", "bandit_captain", build_bandit_captain),
]


def _render_studio_front_and_back(
    canvas,
    out_front: str,
    out_back: str,
    samples: int = 16,
    res: tuple[int, int] = (480, 480),
) -> tuple[int, float]:
    """Render 480x480 Studio Front 3/4 and Back 3/4 views using dark charcoal studio rig."""
    t0 = time.perf_counter()
    scene = setup_dark_studio_scene(samples=samples)
    root, _objs, _vox_size, total_faces = build_blender_mesh(
        canvas, target_world_height=1.65, canonical_height=300
    )

    # Front 3/4 camera: az=32 deg, el=15 deg, looking at vertical center Z=0.88 (tight full-body hero framing!)
    az = math.radians(32.0)
    el = math.radians(15.0)
    dist = 5.4
    target = (0.0, 0.0, 0.88)
    cam_loc = (
        target[0] - dist * math.cos(el) * math.sin(az),
        target[1] - dist * math.cos(el) * math.cos(az),
        target[2] + dist * math.sin(el),
    )
    ortho_scale = 1.88

    # 1. Front 3/4 (native -Y front)
    root.rotation_euler = (0.0, 0.0, 0.0)
    render_view(scene, out_front, cam_loc, target, res=res, ortho_scale=ortho_scale)

    # 2. Back 3/4 (rotate character 180 deg so back receives the exact same warm studio Key+Rim rig!)
    root.rotation_euler = (0.0, 0.0, math.pi)
    render_view(scene, out_back, cam_loc, target, res=res, ortho_scale=ortho_scale)

    return total_faces, time.perf_counter() - t0


def _render_ingame_se(
    canvas,
    out_se: str,
    samples: int = 16,
) -> float:
    """Render exact 256x256 RGBA Isometric SE A 2.0 in-game sprite (facing SE screen-down-right)."""
    t0 = time.perf_counter()
    scene = C.reset()
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True

    C.camera(256, 256, base_from_bottom=60, ss=1)
    C.lights()
    C.shadow_catcher()

    root, _objs, _vox_size, _faces = build_blender_mesh(
        canvas, target_world_height=1.65, canonical_height=300
    )
    # Hero V6 faces -Y; rotation_euler=(0, 0, pi/2) aims character toward +X = SE (screen-down-right)
    root.rotation_euler = (0.0, 0.0, math.pi / 2.0)

    scene.render.filepath = out_se
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0


def _stitch_studio_lineup(out_dir: str, cache_dir: str) -> str:
    """Compose 2x3 bandits_lineup_studio.png: Top = Front 3/4, Bottom = Back 3/4 with crisp labels."""
    fronts = []
    backs = []
    for _key, _title, stem, _fn in BANDIT_SPECS:
        fronts.append(C.load_rgba(os.path.join(out_dir, f"{stem}_studio.png")))
        backs.append(C.load_rgba(os.path.join(cache_dir, f"{stem}_studio_back.png")))

    h, w = fronts[0].shape[:2]
    pad = 12
    header_h = 36
    row_lbl_h = 26

    total_w = 3 * w + 4 * pad
    total_h = header_h + 2 * (row_lbl_h + h) + 3 * pad
    board = np.zeros((total_h, total_w, 4), dtype=np.float32)
    board[..., :3] = np.array([0.11, 0.112, 0.122], dtype=np.float32)
    board[..., 3] = 1.0

    # Top title banner
    draw_label(board, "MEADOW NEON V2 BANDITS - HERO V6 STUDIO TURNAROUND", total_w // 2, header_h // 2 + 2, scale=2, color=(0.94, 0.90, 0.78))

    # Row 1: Front 3/4
    y_row1_lbl = header_h + pad
    y_row1_img = y_row1_lbl + row_lbl_h
    for i, (_key, title, _stem, _fn) in enumerate(BANDIT_SPECS):
        x0 = pad + i * (w + pad)
        draw_label(board, f"{title} - FRONT 3/4", x0 + w // 2, y_row1_lbl + row_lbl_h // 2, scale=2, color=(0.88, 0.86, 0.82))
        board[y_row1_img:y_row1_img + h, x0:x0 + w] = fronts[i]

    # Row 2: Back 3/4
    y_row2_lbl = y_row1_img + h + pad
    y_row2_img = y_row2_lbl + row_lbl_h
    for i, (_key, title, _stem, _fn) in enumerate(BANDIT_SPECS):
        x0 = pad + i * (w + pad)
        draw_label(board, f"{title} - BACK 3/4", x0 + w // 2, y_row2_lbl + row_lbl_h // 2, scale=2, color=(0.82, 0.84, 0.88))
        board[y_row2_img:y_row2_img + h, x0:x0 + w] = backs[i]

    out_path = os.path.join(out_dir, "bandits_lineup_studio.png")
    C.save_rgba(board, out_path)
    return out_path


def _stitch_se_lineup(out_dir: str) -> str:
    """Compose bandits_lineup_se.png: all 3 SE 256x256 sprites side-by-side on #4e6b38 at exact 1:1 pixels."""
    sprites = [
        C.load_rgba(os.path.join(out_dir, f"{stem}_se.png"))
        for _key, _title, stem, _fn in BANDIT_SPECS
    ]
    h, w = sprites[0].shape[:2]  # exact 256 x 256
    header_h = 28

    total_w = 3 * w  # exact 768 px (3 x 256 at 1:1 pixels)
    total_h = header_h + h  # 284 px

    # Exact #4e6b38 muted meadow green in display sRGB [0..1]
    meadow_bg = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
    header_bg = np.array([0.16, 0.22, 0.12], dtype=np.float32)

    board = np.zeros((total_h, total_w, 4), dtype=np.float32)
    board[:header_h, :, :3] = header_bg
    board[header_h:, :, :3] = meadow_bg
    board[..., 3] = 1.0

    for i, (_key, title, _stem, _fn) in enumerate(BANDIT_SPECS):
        x0 = i * w
        draw_label(board, title, x0 + w // 2, header_h // 2, scale=2, color=(0.94, 0.92, 0.84))
        sp = sprites[i]
        a = sp[..., 3:4]
        board[header_h:header_h + h, x0:x0 + w, :3] = sp[..., :3] * a + meadow_bg * (1.0 - a)

    out_path = os.path.join(out_dir, "bandits_lineup_se.png")
    C.save_rgba(board, out_path)
    return out_path


def _stitch_pair_studio_lineup(out_dir: str, cache_dir: str) -> str:
    """Compose 2x2 captain_v2_pair_studio.png: Archer + Captain V2 (Top = Front 3/4, Bottom = Back 3/4)."""
    pair_specs = [
        ("BANDIT ARCHER (APPROVED)", "bandit_archer"),
        ("BANDIT CAPTAIN V2 (WARLORD)", "bandit_captain"),
    ]
    fronts = [C.load_rgba(os.path.join(out_dir, f"{stem}_studio.png")) for _t, stem in pair_specs]
    backs = [C.load_rgba(os.path.join(cache_dir, f"{stem}_studio_back.png")) for _t, stem in pair_specs]

    h, w = fronts[0].shape[:2]
    pad = 12
    header_h = 36
    row_lbl_h = 26

    total_w = 2 * w + 3 * pad
    total_h = header_h + 2 * (row_lbl_h + h) + 3 * pad
    board = np.zeros((total_h, total_w, 4), dtype=np.float32)
    board[..., :3] = np.array([0.11, 0.112, 0.122], dtype=np.float32)
    board[..., 3] = 1.0

    draw_label(board, "BANDIT ARCHER + CAPTAIN V2 (DARK-MEDIEVAL WARLORD)", total_w // 2, header_h // 2 + 2, scale=2, color=(0.94, 0.90, 0.78))

    y_row1_lbl = header_h + pad
    y_row1_img = y_row1_lbl + row_lbl_h
    for i, (title, _stem) in enumerate(pair_specs):
        x0 = pad + i * (w + pad)
        draw_label(board, f"{title} - FRONT", x0 + w // 2, y_row1_lbl + row_lbl_h // 2, scale=2, color=(0.88, 0.86, 0.82))
        board[y_row1_img:y_row1_img + h, x0:x0 + w] = fronts[i]

    y_row2_lbl = y_row1_img + h + pad
    y_row2_img = y_row2_lbl + row_lbl_h
    for i, (title, _stem) in enumerate(pair_specs):
        x0 = pad + i * (w + pad)
        draw_label(board, f"{title} - BACK", x0 + w // 2, y_row2_lbl + row_lbl_h // 2, scale=2, color=(0.82, 0.84, 0.88))
        board[y_row2_img:y_row2_img + h, x0:x0 + w] = backs[i]

    out_path = os.path.join(out_dir, "captain_v2_pair_studio.png")
    C.save_rgba(board, out_path)
    return out_path


def _stitch_pair_se_lineup(out_dir: str) -> str:
    """Compose captain_v2_pair_se.png: Archer + Captain V2 side-by-side on #4e6b38 at exact 1:1 256px."""
    pair_specs = [
        ("BANDIT ARCHER", "bandit_archer"),
        ("BANDIT CAPTAIN V2", "bandit_captain"),
    ]
    sprites = [C.load_rgba(os.path.join(out_dir, f"{stem}_se.png")) for _t, stem in pair_specs]
    h, w = sprites[0].shape[:2]
    header_h = 28

    total_w = 2 * w
    total_h = header_h + h
    meadow_bg = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
    header_bg = np.array([0.16, 0.22, 0.12], dtype=np.float32)

    board = np.zeros((total_h, total_w, 4), dtype=np.float32)
    board[:header_h, :, :3] = header_bg
    board[header_h:, :, :3] = meadow_bg
    board[..., 3] = 1.0

    for i, (title, _stem) in enumerate(pair_specs):
        x0 = i * w
        draw_label(board, title, x0 + w // 2, header_h // 2, scale=2, color=(0.94, 0.92, 0.84))
        sp = sprites[i]
        a = sp[..., 3:4]
        board[header_h:header_h + h, x0:x0 + w, :3] = sp[..., :3] * a + meadow_bg * (1.0 - a)

    out_path = os.path.join(out_dir, "captain_v2_pair_se.png")
    C.save_rgba(board, out_path)
    return out_path


def _parse_args(argv: list[str]):
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    out_dir = DEFAULT_OUT_DIR
    cache_dir = DEFAULT_CACHE_DIR
    samples = 16
    only: set[str] | None = None

    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])
        elif a.startswith("--only="):
            only = {s.strip().lower() for s in a.split("=", 1)[1].split(",") if s.strip()}
        elif a.startswith("--out="):
            out_dir = a.split("=", 1)[1]
        elif a.startswith("--cache="):
            cache_dir = a.split("=", 1)[1]

    return out_dir, cache_dir, samples, only


def main():
    t_total0 = time.perf_counter()
    out_dir, cache_dir, samples, only = _parse_args(sys.argv)
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(cache_dir, exist_ok=True)

    stats_path = os.path.join(cache_dir, "bandits_stats.json")
    all_stats = {}
    if os.path.exists(stats_path):
        try:
            with open(stats_path, "r", encoding="utf-8") as fh:
                all_stats = json.load(fh)
        except Exception:
            all_stats = {}

    for key, title, stem, builder_fn in BANDIT_SPECS:
        if only is not None and key not in only:
            continue

        tb0 = time.perf_counter()
        canvas = builder_fn()
        dt_build = time.perf_counter() - tb0
        st = canvas.stats()

        out_studio = os.path.join(out_dir, f"{stem}_studio.png")
        out_back = os.path.join(cache_dir, f"{stem}_studio_back.png")
        out_se = os.path.join(out_dir, f"{stem}_se.png")

        quads, dt_studio = _render_studio_front_and_back(canvas, out_studio, out_back, samples=samples)
        dt_se = _render_ingame_se(canvas, out_se, samples=samples)

        all_stats[stem] = {
            "height_v": st["height_v"],
            "solid_voxels": st["solid_voxels"],
            "exposed_voxels": st["exposed_voxels"],
            "quad_count": int(quads),
            "build_s": round(dt_build, 2),
            "studio_s": round(dt_studio, 2),
            "se_s": round(dt_se, 2),
        }
        print(
            f"[Bandits] {title}: height={st['height_v']}v | solid={st['solid_voxels']:,} | "
            f"exposed={st['exposed_voxels']:,} | quads={quads:,} | "
            f"build={dt_build:.2f}s | studio(F+B)={dt_studio:.2f}s | se={dt_se:.2f}s",
            flush=True,
        )

    with open(stats_path, "w", encoding="utf-8") as fh:
        json.dump(all_stats, fh, indent=2)

    # Stitch both lineup boards whenever all 3 source PNGs exist
    have_all = all(
        os.path.exists(os.path.join(out_dir, f"{stem}_studio.png"))
        and os.path.exists(os.path.join(cache_dir, f"{stem}_studio_back.png"))
        and os.path.exists(os.path.join(out_dir, f"{stem}_se.png"))
        for _k, _t, stem, _f in BANDIT_SPECS
    )
    if have_all:
        p_st = _stitch_studio_lineup(out_dir, cache_dir)
        p_se = _stitch_se_lineup(out_dir)
        print(f"[Bandits] Stitched studio lineup: {p_st}", flush=True)
        print(f"[Bandits] Stitched SE lineup:     {p_se}", flush=True)

    have_pair = all(
        os.path.exists(os.path.join(out_dir, f"{stem}_studio.png"))
        and os.path.exists(os.path.join(cache_dir, f"{stem}_studio_back.png"))
        and os.path.exists(os.path.join(out_dir, f"{stem}_se.png"))
        for stem in ("bandit_archer", "bandit_captain")
    )
    if have_pair:
        p_pst = _stitch_pair_studio_lineup(out_dir, cache_dir)
        p_pse = _stitch_pair_se_lineup(out_dir)
        print(f"[Bandits] Stitched pair studio:   {p_pst}", flush=True)
        print(f"[Bandits] Stitched pair SE:       {p_pse}", flush=True)

    print(f"[Bandits] TOTAL WALL TIME: {time.perf_counter() - t_total0:.2f}s", flush=True)


if __name__ == "__main__":
    main()
