"""Tier 2 Approval Montage & Tier 3 Production Sprite Atlas Exporter — THE BOG WITCH v2 Boss.

Exports the rigged 3x-scale Bog Witch Boss (`build_bog_witch.py` + `bog_witch_rig.py`):
  - Exact Settings:
      KIT_ART_SCALE=2, FRAME=640, BASE_FROM_BOTTOM=136, ANCHOR=(320, 504)
      Compact 2.0u circular shadow catcher (NOT 18u!), ALPHA_CUTOFF=0.02, PAGE=4096, pad=2
      Cycles 20 samples + OIDN for Tier 3; 12 samples + OIDN for --tier2
      8-direction row order: ["w", "nw", "n", "ne", "e", "se", "s", "sw"] (SE = +90 deg via row_yaws + pi)
      24-column clip layout: stance(4), run(8), swing(4), block(2), die(6) -> 192 frames total

Usage:
  Tier 2 Approval Montage (20 frames @ 12 spp + OIDN, does NOT touch assets/rendered/):
      A:/Tools/blender/blender.exe -b --python tools/blender/swamp_boss/export_bog_witch_tier3.py -- \\
          --tier2 build/mockups/swamp_dungeon/bog_witch_tier2_montage.png

  Full Tier 3 Export (192 frames @ 20 spp + OIDN -> assets/rendered/layers/bog_witch.{png,json}):
      A:/Tools/blender/blender.exe -b --python tools/blender/swamp_boss/export_bog_witch_tier3.py -- --art-scale=2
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
from meadow_neon_v2.animals.render_animals import draw_text, draw_text_centered
from swamp_boss.build_bog_witch import build_bog_witch
from swamp_boss.bog_witch_rig import (
    ANIM_SPECS,
    DIR_NAMES,
    build_skinned_bog_witch,
    find_emission_input,
    apply_witch_pose,
    keyframe_witch_state,
    get_witch_pose,
)

LAYER_NAME = "bog_witch"
FRAME = 640
BASE_FROM_BOTTOM = 136
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (320, 504)
SHADOW_RADIUS = 2.0
ALPHA_CUTOFF = 0.02
PAGE = 4096
PAD = 2
SAMPLES_TIER3 = 20
SAMPLES_TIER2 = 12

OUT_DIR_T3 = os.path.join(_WORKTREE_ROOT, "assets", "rendered", "layers")
WORK_DIR_T3 = os.path.join(_WORKTREE_ROOT, "build", "swamp_boss_tier3_work", LAYER_NAME)
DEFAULT_T2_OUT = os.path.join(_WORKTREE_ROOT, "build", "mockups", "swamp_dungeon", "bog_witch_tier2_montage.png")
WORK_DIR_T2 = os.path.join(_WORKTREE_ROOT, "build", "mockups", "swamp_dungeon", "work_witch_tier2")


# -----------------------------------------------------------------------------
# Shared Scene Setup (Compact 2.0u Contact-Shadow Catcher + IdleRealm Lights)
# -----------------------------------------------------------------------------

def _compact_shadow_catcher(radius: float = SHADOW_RADIUS):
    bpy.ops.mesh.primitive_circle_add(
        vertices=48, radius=radius, fill_type="NGON", location=(0.0, 0.0, 0.0)
    )
    disc = bpy.context.active_object
    disc.name = "LocalContactShadowCatcher"
    disc.is_shadow_catcher = True
    return disc


def _setup_scene(samples: int):
    scene = C.reset()
    if scene.cycles.device != "GPU":
        scene.render.threads_mode = "FIXED"
        scene.render.threads = max(1, (os.cpu_count() or 4) - 2)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True

    cam = C.camera(FRAME, FRAME, base_from_bottom=BASE_FROM_BOTTOM, ss=1)
    C.lights()
    _compact_shadow_catcher(radius=SHADOW_RADIUS)

    # IdleRealm row_yaws assumes +Y front; Bog Witch faces -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


# -----------------------------------------------------------------------------
# Frame Clipping Audit & Tier 3 Atlas Page Estimator
# -----------------------------------------------------------------------------

def _clean_oidn_border(rgba: np.ndarray, border: int = 4) -> np.ndarray:
    """Zero faint OIDN corner/edge alpha haze (0.02..0.05) on the outer 4px frame border."""
    out = rgba.copy()
    out[:border, :, 3] = 0.0
    out[-border:, :, 3] = 0.0
    out[:, :border, 3] = 0.0
    out[:, -border:, 3] = 0.0
    return out


def _audit_frame(rgba: np.ndarray) -> dict:
    """Measure opaque geometry bbox & trimmed alpha bbox inside 640x640."""
    rgba = _clean_oidn_border(rgba, border=4)
    h, w = rgba.shape[:2]
    a = rgba[..., 3]
    lum = rgba[..., 0] * 0.299 + rgba[..., 1] * 0.587 + rgba[..., 2] * 0.114
    # Geometry + bright white magic pixels (excludes faint translucent shadow catcher)
    geom_mask = (a >= 0.85) | ((a >= 0.18) & (lum >= 0.35))
    ys, xs = np.where(geom_mask)
    if len(xs) > 0:
        gx0, gy0, gx1, gy1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        margins = {
            "L": gx0,
            "R": w - 1 - gx1,
            "T": gy0,
            "B": h - 1 - gy1,
            "geom_w": gx1 - gx0 + 1,
            "geom_h": gy1 - gy0 + 1,
            "clipped": bool(gx0 <= 1 or gy0 <= 1 or gx1 >= w - 2 or gy1 >= h - 2),
        }
    else:
        margins = {"L": 0, "R": 0, "T": 0, "B": 0, "geom_w": 0, "geom_h": 0, "clipped": True}

    trim_mask = a >= ALPHA_CUTOFF
    tys, txs = np.where(trim_mask)
    if len(txs) > 0:
        margins["trim_w"] = int(txs.max() - txs.min() + 1)
        margins["trim_h"] = int(tys.max() - tys.min() + 1)
    else:
        margins["trim_w"] = 0
        margins["trim_h"] = 0
    return margins


def _estimate_tier3_pages(trim_dims: list[tuple[int, int]], total_frames: int = 192) -> tuple[int, int, int]:
    """Simulate RL.pack shelf packing (PAGE=4096, pad=2) using observed trimmed frame sizes."""
    if not trim_dims:
        return 1, 0, 0
    avg_w = int(round(sum(w for w, _ in trim_dims) / len(trim_dims)))
    avg_h = int(round(sum(h for _, h in trim_dims) / len(trim_dims)))
    # Cycle through observed trimmed dims to simulate 192 frames realistically
    x, y, shelf, pages = 0, 0, 0, 1
    for idx in range(total_frames):
        w, h = trim_dims[idx % len(trim_dims)]
        if x + w + PAD > PAGE:
            x, y, shelf = 0, y + shelf + PAD, 0
        if y + h > PAGE:
            pages += 1
            x, y, shelf = 0, 0, 0
        x += w + PAD
        shelf = max(shelf, h)
    return pages, avg_w, avg_h


# -----------------------------------------------------------------------------
# Tier 2 Approval Montage Renderer (20 frames @ 12 spp + OIDN)
# -----------------------------------------------------------------------------

def _make_swamp_tile_bg(sz: int) -> np.ndarray:
    yy = np.linspace(0.0, 1.0, sz, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, sz, dtype=np.float32)[None, :]
    top_c = np.array([0.112, 0.130, 0.110], dtype=np.float32)
    mid_c = np.array([0.165, 0.192, 0.146], dtype=np.float32)
    bot_c = np.array([0.118, 0.138, 0.104], dtype=np.float32)
    t1 = np.clip(yy / 0.68, 0.0, 1.0)[..., None]
    t2 = np.clip((yy - 0.68) / 0.32, 0.0, 1.0)[..., None]
    bg = np.where(yy[..., None] < 0.68, top_c * (1.0 - t1) + mid_c * t1, mid_c * (1.0 - t2) + bot_c * t2)
    vig = 1.0 - 0.15 * np.clip(xx * xx * 0.65 + ((yy - 0.55) * 1.3) ** 2, 0.0, 1.0)
    bg = np.clip(bg * vig[..., None], 0.0, 1.0).astype(np.float32)
    # Subtle anchor ground-line guide at scaled ANCHOR[1]
    ay = int(round(ANCHOR[1] * (sz / float(FRAME))))
    if 1 <= ay < sz - 1:
        bg[ay:ay + 1, 10:sz - 10] = np.clip(bg[ay:ay + 1, 10:sz - 10] + np.array([0.09, 0.11, 0.07], dtype=np.float32), 0.0, 1.0)
    return bg


def _compose_tier2_montage(
    rows: list[tuple[str, list[tuple[str, np.ndarray, dict]]]],
    out_path: str,
    footer_line: str,
):
    """Compose crisp 5x4 labeled Tier 2 approval sheet (320x320 tiles = 0.5x of 640x640)."""
    tile_px = 320
    scale_div = FRAME // tile_px  # 2
    cols = max(len(items) for _, items in rows)

    header_h = 44
    row_hdr_h = 26
    sub_lbl_h = 22
    footer_h = 30
    row_h = row_hdr_h + tile_px + sub_lbl_h

    W = cols * tile_px
    H = header_h + len(rows) * row_h + footer_h

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = np.array([0.075, 0.088, 0.078], dtype=np.float32)
    board[..., 3] = 1.0

    bar_col = np.array([0.105, 0.125, 0.108], dtype=np.float32)
    sub_bar = np.array([0.135, 0.160, 0.134], dtype=np.float32)
    tile_bg = _make_swamp_tile_bg(tile_px)

    board[:header_h, :, :3] = bar_col
    draw_text_centered(
        board,
        "THE BOG WITCH V2 - TIER 2 RIG AND ANIMATION APPROVAL (8 DIRS, SE CAST / RUN / DIE)",
        W // 2, 14, scale=2, color=(0.94, 0.96, 0.92),
    )

    y_cur = header_h
    for row_title, items in rows:
        board[y_cur:y_cur + row_hdr_h, :, :3] = sub_bar
        draw_text(board, row_title, 12, y_cur + 6, scale=2, color=(0.88, 0.93, 0.84))
        y_img = y_cur + row_hdr_h
        y_sub = y_img + tile_px
        board[y_sub:y_sub + sub_lbl_h, :, :3] = bar_col

        for ci, (flabel, rgba_full, m) in enumerate(items):
            rgba = C.downsample(rgba_full, scale_div) if scale_div > 1 else rgba_full
            x0 = ci * tile_px
            a = rgba[..., 3:4]
            comp = np.clip(rgba[..., :3] * a + tile_bg * (1.0 - a), 0.0, 1.0)
            board[y_img:y_img + tile_px, x0:x0 + tile_px, :3] = comp
            board[y_img:y_img + tile_px, x0:x0 + tile_px, 3] = 1.0
            if ci > 0:
                board[y_img:y_img + tile_px, x0:x0 + 1, :3] = np.array([0.24, 0.28, 0.23], dtype=np.float32)

            lbl_col = (1.0, 0.35, 0.35) if m["clipped"] else (0.90, 0.92, 0.96)
            tag = f"{flabel} (M:{min(m['L'], m['R'], m['T'], m['B'])})"
            draw_text_centered(board, tag, x0 + tile_px // 2, y_sub + 5, scale=2, color=lbl_col)

        y_cur += row_h

    board[y_cur:y_cur + footer_h, :, :3] = bar_col
    draw_text_centered(board, footer_line, W // 2, y_cur + 9, scale=2, color=(0.78, 0.85, 0.80))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    C.save_rgba(board, out_path)


def run_tier2(out_montage_path: str, reuse_dirs: bool = False, resume_tier2: bool = False):
    """Render 20 Tier 2 approval frames @ 12 samples + OIDN and compose bog_witch_tier2_montage.png."""
    t_all = time.perf_counter()
    os.makedirs(WORK_DIR_T2, exist_ok=True)

    # 1. Build voxel canvas & 21-bone armature
    t0 = time.perf_counter()
    canvas = build_bog_witch()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_scene(SAMPLES_TIER2)
    t1 = time.perf_counter()
    arm_obj, _mesh_objs, info = build_skinned_bog_witch(canvas)
    t_rig = time.perf_counter() - t1

    se_yaw = yaws[5]  # Row 5 = SE (+90 deg)

    # Exact 20 Tier 2 frames: 8 dirs standing stance[0] + SE swing(4) + SE run[0,2,4,6] + SE die[0,2,4,5]
    jobs_t2 = (
        [(f"dir_{d}",     f"{d.upper()} STANCE", "stance", 0, yaws[idx]) for idx, d in enumerate(DIR_NAMES)]
        + [(f"swing_{fi}", f"SE SWING F{fi}",    "swing", fi, se_yaw)    for fi in (0, 1, 2, 3)]
        + [(f"run_{fi}",   f"SE RUN F{fi}",      "run",   fi, se_yaw)    for fi in (0, 2, 4, 6)]
        + [(f"die_{fi}",   f"SE DIE F{fi}",      "die",   fi, se_yaw)    for fi in (0, 2, 4, 5)]
    )
    assert len(jobs_t2) == 20

    t2 = time.perf_counter()
    rendered: dict[str, tuple[str, np.ndarray, dict]] = {}
    clip_list = []
    trim_dims = []
    n_rendered = 0

    for key, label, anim, fi, yaw in jobs_t2:
        out_f = os.path.join(WORK_DIR_T2, f"t2_{key}.png")
        if ((reuse_dirs and key.startswith("dir_")) or resume_tier2) and os.path.exists(out_f):
            rgba = C.load_rgba(out_f)
        else:
            pose = get_witch_pose(anim, fi)
            apply_witch_pose(arm_obj, info, pose, yaw=yaw)
            scene.render.filepath = out_f
            bpy.ops.render.render(write_still=True)
            rgba = C.load_rgba(out_f)
            if RL.is_black(rgba):
                RL.on_cpu()
                bpy.ops.render.render(write_still=True)
                rgba = C.load_rgba(out_f)
            rgba = _clean_oidn_border(rgba, border=4)
            C.save_rgba(rgba, out_f)
            n_rendered += 1
        m = _audit_frame(rgba)
        rendered[key] = (label, rgba, m)
        trim_dims.append((m["trim_w"], m["trim_h"]))
        if m["clipped"]:
            clip_list.append((key, m))
        print(
            f"BBOX {key}: geom={m['geom_w']}x{m['geom_h']} trim={m['trim_w']}x{m['trim_h']} "
            f"margins=(L:{m['L']},R:{m['R']},T:{m['T']},B:{m['B']}) clipped={m['clipped']}",
            flush=True,
        )

    t_render = time.perf_counter() - t2
    per_frame_s = t_render / float(max(1, n_rendered))
    # Estimate Tier 3 (192 frames @ 20 spp vs 12 spp ~ 1.45x per-frame render cost + overhead)
    est_t3_per_frame = per_frame_s * (SAMPLES_TIER3 / float(SAMPLES_TIER2)) * 0.90
    est_t3_min = (est_t3_per_frame * 192.0 + t_build + t_rig + 20.0) / 60.0
    est_pages, avg_tw, avg_th = _estimate_tier3_pages(trim_dims, total_frames=192)

    min_L = min(v[2]["L"] for v in rendered.values())
    min_R = min(v[2]["R"] for v in rendered.values())
    min_T = min(v[2]["T"] for v in rendered.values())
    min_B = min(v[2]["B"] for v in rendered.values())

    rows = [
        ("ROW 1: STANDING TURNAROUND - W / NW / N / NE (STANCE F0)", [rendered[f"dir_{d}"] for d in ("w", "nw", "n", "ne")]),
        ("ROW 2: STANDING TURNAROUND - E / SE / S / SW (STANCE F0)", [rendered[f"dir_{d}"] for d in ("e", "se", "s", "sw")]),
        ("ROW 3: SE SWING - BOSS HEX CAST (F0 WINDUP / F1 HIGH SCREAM / F2 PEAK 2.0 / F3 SETTLE)", [rendered[f"swing_{fi}"] for fi in (0, 1, 2, 3)]),
        ("ROW 4: SE RUN - HAUNTING STALKING STRIDE (F0 / F2 / F4 / F6)", [rendered[f"run_{fi}"] for fi in (0, 2, 4, 6)]),
        ("ROW 5: SE DIE - COLLAPSE INTO SWAMP MIRE (F0 / F2 / F4 / F5 EM 0.15)", [rendered[f"die_{fi}"] for fi in (0, 2, 4, 5)]),
    ]
    footer_txt = (
        f"{per_frame_s:.1f}S/FR ({SAMPLES_TIER2}SPP) | MARGINS L:{min_L} R:{min_R} T:{min_T} B:{min_B} "
        f"CLIP:{len(clip_list)}/20 | T3 EST: {est_t3_min:.0f}M, {est_pages} PGS ({avg_tw}X{avg_th})"
    )
    _compose_tier2_montage(rows, out_montage_path, footer_txt)

    total_s = time.perf_counter() - t_all
    print(f"saved {out_montage_path}", flush=True)
    print(
        f"CLIP summary: clipped={len(clip_list)}/20 min_margins=(L:{min_L},R:{min_R},T:{min_T},B:{min_B}) "
        f"avg_trim={avg_tw}x{avg_th} est_t3_pages={est_pages} est_t3_min={est_t3_min:.1f}m",
        flush=True,
    )
    if clip_list:
        print(f"CLIP ALERT: {clip_list}", flush=True)
    print(
        f"Time tier2=(build {t_build:.1f}s, rig {t_rig:.1f}s, render {t_render:.1f}s [{per_frame_s:.2f}s/frame x {n_rendered}], total {total_s:.1f}s)",
        flush=True,
    )


# -----------------------------------------------------------------------------
# Full Tier 3 Exporter (192 frames @ 20 spp + OIDN, Resume Support, Multi-Page)
# -----------------------------------------------------------------------------

def run_tier3(fresh: bool = False):
    """Render all 8 dirs x 24 frames = 192 frames into assets/rendered/layers/bog_witch.{png,json}."""
    os.makedirs(OUT_DIR_T3, exist_ok=True)
    if fresh:
        shutil.rmtree(WORK_DIR_T3, ignore_errors=True)
    os.makedirs(WORK_DIR_T3, exist_ok=True)

    t0 = time.perf_counter()
    canvas = build_bog_witch()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_scene(SAMPLES_TIER3)
    t1 = time.perf_counter()
    arm_obj, _mesh_objs, info = build_skinned_bog_witch(canvas)
    em_input = find_emission_input(info.get("emissive_mat"))
    t_rig = time.perf_counter() - t1

    # Keyframe all 8 directions x 24 frames = 192 frames
    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in ANIM_SPECS:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                pose = get_witch_pose(anim_name, fi)
                apply_witch_pose(arm_obj, info, pose, yaw=yaw)
                keyframe_witch_state(arm_obj, f_num, em_input)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    # Resume-capable rendering: skip existing valid non-black frames in WORK_DIR_T3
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

    # Safety check: redo any black GPU denoiser frames on CPU, then strip 4px OIDN corner alpha haze
    RL.redo_black(WORK_DIR_T3, [o[3] for o in order])
    for _row, _anim, _fi, fn in order:
        p = os.path.join(WORK_DIR_T3, f"f_{fn:04d}.png")
        C.save_rgba(_clean_oidn_border(C.load_rgba(p), border=4), p)
    t_render = time.perf_counter() - t3

    # Clean stale bog_witch*.png / .json in OUT_DIR_T3 before packing
    for old_p in glob.glob(os.path.join(OUT_DIR_T3, f"{LAYER_NAME}*.png")) + [
        os.path.join(OUT_DIR_T3, f"{LAYER_NAME}.json")
    ]:
        if os.path.exists(old_p):
            os.remove(old_p)

    # Pack trimmed RGBA frames (pad=2, PAGE=4096, cutoff=ALPHA_CUTOFF)
    t4 = time.perf_counter()
    RL.pack(
        LAYER_NAME,
        order,
        WORK_DIR_T3,
        OUT_DIR_T3,
        anchor=ANCHOR,
        mask=False,
        cutoff=ALPHA_CUTOFF,
    )
    t_pack = time.perf_counter() - t4

    # Verify JSON schema & atlas bounds
    json_path = os.path.join(OUT_DIR_T3, f"{LAYER_NAME}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)

    assert list(meta.keys()) == ["scale", "pages", "anims"], f"Bad keys: {list(meta.keys())}"
    assert meta["scale"] == 2 and "art_scale" not in meta, f"Bad scale schema: {meta.get('scale')}"
    assert len(meta["pages"]) >= 1, "No atlas pages written"

    pages_info = []
    page_dims = []
    for pg in meta["pages"]:
        pg_path = os.path.join(OUT_DIR_T3, pg)
        assert os.path.exists(pg_path), f"Missing atlas page: {pg_path}"
        im = C.load_rgba(pg_path)
        ph, pw = im.shape[0], im.shape[1]
        assert pw <= PAGE and ph <= PAGE, f"Page {pg} exceeds {PAGE}x{PAGE}: {pw}x{ph}"
        sz_mb = os.path.getsize(pg_path) / (1024.0 * 1024.0)
        pages_info.append(f"{pg}({pw}x{ph}, {sz_mb:.2f}MB)")
        page_dims.append((pw, ph))

    total_frames = 0
    for anim_name, n_frames in ANIM_SPECS:
        rows_data = meta["anims"][anim_name]
        assert len(rows_data) == 8, f"{anim_name} rows={len(rows_data)}"
        for r_idx, r_frames in enumerate(rows_data):
            assert len(r_frames) == n_frames, f"{anim_name}[{r_idx}] len={len(r_frames)}"
            for f_idx, fr in enumerate(r_frames):
                pg_i, x, y, w, h, ox, oy = fr
                assert 0 <= pg_i < len(page_dims)
                pw, ph = page_dims[pg_i]
                assert w > 0 and h > 0, f"Empty frame {anim_name}[{r_idx}][{f_idx}]"
                assert x >= 0 and y >= 0 and x + w <= pw and y + h <= ph, f"Atlas OOB {fr}"
                total_frames += 1

    assert total_frames == 192, f"Expected 192 frames, got {total_frames}"

    shutil.rmtree(WORK_DIR_T3, ignore_errors=True)
    parent_work = os.path.dirname(WORK_DIR_T3)
    if os.path.isdir(parent_work) and not os.listdir(parent_work):
        os.rmdir(parent_work)

    total_s = time.perf_counter() - t0
    print(
        f"saved {json_path}: frames={total_frames} (rendered={rendered_now}, skipped={skipped}) "
        f"quads={info['total_quads']} pages=[{', '.join(pages_info)}] "
        f"Time=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, render {t_render:.1f}s, pack {t_pack:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    tier2_out = None
    fresh = "--fresh" in args
    reuse_dirs = "--reuse-dirs" in args
    resume_tier2 = "--resume-tier2" in args
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--tier2":
            if i + 1 < len(args) and not args[i + 1].startswith("-"):
                tier2_out = args[i + 1]
                i += 2
                continue
            tier2_out = DEFAULT_T2_OUT
        elif a.startswith("--tier2="):
            tier2_out = a.split("=", 1)[1].strip() or DEFAULT_T2_OUT
        i += 1

    if tier2_out is not None:
        if not os.path.isabs(tier2_out):
            tier2_out = os.path.join(_WORKTREE_ROOT, tier2_out)
        run_tier2(tier2_out, reuse_dirs=reuse_dirs, resume_tier2=resume_tier2)
    else:
        run_tier3(fresh=fresh)


if __name__ == "__main__":
    main()
