"""Tier 1 A 2.0 Still Render & 3x Scale Approval Montage for THE BOG WITCH v2 Boss.

Renders:
  - SE standing pose (`row_yaws[5] + pi`, 640x640, KIT_ART_SCALE=2, BASE_FROM_BOTTOM=136,
    ANCHOR=(320, 504), 16 samples + OIDN denoise, common.lights() + compact 2.4u contact-shadow catcher)
  - NE / back-3/4 standing thumbnail (`row_yaws[3] + pi`, 12 samples + OIDN denoise)
  - Composes ONE clean 3-panel approval montage at:
      build/mockups/swamp_dungeon/bog_witch_tier1_v2_montage.png
    * Left panel   : cropped "The Swamp Sorceress" & "The Fang of the Bog" reference art
    * Center panel : 1:1 game-scale comparison (Swamp Lich 1.70u vs Bog Witch v2 ~5.0u, 3x scale)
                     on a dark damp swamp ground aligned on the exact same anchor baseline
    * Right panel  : 1.8x zoomed detail crop (face, thorny skull-crown, dreamcatcher B&W staff,
                     gaunt torso/skull-belt, upturned B&W casting hand) + NE back-3/4 inset

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/swamp_boss/render_tier1_bog_witch.py -- --art-scale=2
"""

from __future__ import annotations

import json
import math
import os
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
from hero_v6.render_engine import build_blender_mesh, _resize_bilinear
from meadow_neon_v2.animals.render_animals import draw_text_centered
from swamp_boss.build_bog_witch import VOX_SIZE, build_bog_witch

FRAME = 640
BASE_FROM_BOTTOM = 136
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (320, 504)
SAMPLES_SE = 16
SAMPLES_NE = 12
EMISSIVE_STRENGTH = 1.42
SHADOW_RADIUS = 2.0

OUT_DIR = os.path.join(_WORKTREE_ROOT, "build", "mockups", "swamp_dungeon")
WORK_DIR = os.path.join(OUT_DIR, "work_witch_v2")
MONTAGE_PATH = os.path.join(OUT_DIR, "bog_witch_tier1_v2_montage.png")
REF_SORCERESS_PATH = os.path.join(_WORKTREE_ROOT, "reference_art", "enemies", "swamp", "swamp_sorceress_concepts.jpg")
LAYERS_DIR = os.path.join(_WORKTREE_ROOT, "assets", "rendered", "layers")


def _configure_threads(scene):
    if scene.cycles.device != "GPU":
        scene.render.threads_mode = "FIXED"
        scene.render.threads = max(1, (os.cpu_count() or 4) - 2)


def _compact_shadow_catcher(radius: float = SHADOW_RADIUS):
    """Add a compact circular local contact-shadow catcher so shadows ground the boss without frame bloat."""
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=radius, fill_type="NGON", location=(0.0, 0.0, 0.0))
    disc = bpy.context.active_object
    disc.name = "LocalContactShadowCatcher"
    disc.is_shadow_catcher = True
    return disc


def _tune_emissive_strength(strength: float):
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


def _alpha_bbox(rgba: np.ndarray, cutoff: float = 0.02) -> tuple[int, int, int, int]:
    """Return (x0, y0, x1, y1) inclusive pixel bbox where alpha > cutoff."""
    a = rgba[..., 3]
    ys, xs = np.where(a > cutoff)
    if len(xs) == 0:
        return (0, 0, 0, 0)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _geom_bbox(rgba: np.ndarray) -> tuple[int, int, int, int]:
    """Return tight pixel bbox of actual rendered model geometry (excluding translucent shadow-catcher)."""
    a = rgba[..., 3]
    ys, xs = np.where(a >= 0.90)
    if len(xs) == 0:
        return _alpha_bbox(rgba, cutoff=0.10)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _alpha_over(dst_rgb: np.ndarray, src_rgba: np.ndarray) -> np.ndarray:
    a = src_rgba[..., 3:4]
    return np.clip(src_rgba[..., :3] * a + dst_rgb * (1.0 - a), 0.0, 1.0)


def _blit_rgba(canvas_rgb: np.ndarray, sprite: np.ndarray, dst_x0: int, dst_y0: int):
    """Alpha-composite `sprite` onto `canvas_rgb` at top-left `(dst_x0, dst_y0)` with safe clamping."""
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


def _make_swamp_backdrop(h: int, w: int) -> np.ndarray:
    """Create a rich dark damp swamp gradient backdrop with subtle ground horizon & vignette."""
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]

    top_col = np.array([0.115, 0.132, 0.112], dtype=np.float32)
    mid_col = np.array([0.165, 0.190, 0.146], dtype=np.float32)
    bot_col = np.array([0.122, 0.140, 0.106], dtype=np.float32)

    t1 = np.clip(yy / 0.65, 0.0, 1.0)[..., None]
    t2 = np.clip((yy - 0.65) / 0.35, 0.0, 1.0)[..., None]
    bg = np.where(yy[..., None] < 0.65, top_col * (1.0 - t1) + mid_col * t1, mid_col * (1.0 - t2) + bot_col * t2)

    vig = 1.0 - 0.18 * np.clip((xx * xx) * 0.7 + ((yy - 0.52) * 1.4) ** 2, 0.0, 1.0)
    bg = np.clip(bg * vig[..., None], 0.0, 1.0).astype(np.float32)
    return bg


def _draw_panel_border(board: np.ndarray, x0: int, y0: int, w: int, h: int, col=(0.30, 0.34, 0.29)):
    c = np.array(col, dtype=np.float32)
    board[y0:y0 + 2, x0:x0 + w, :3] = c
    board[y0 + h - 2:y0 + h, x0:x0 + w, :3] = c
    board[y0:y0 + h, x0:x0 + 2, :3] = c
    board[y0:y0 + h, x0 + w - 2:x0 + w, :3] = c


def _compose_montage(
    se_rgba: np.ndarray,
    ne_rgba: np.ndarray,
    world_h: float,
    world_w: float,
    world_d: float,
    bbox_se: tuple[int, int, int, int],
    out_path: str,
):
    panel_h = FRAME  # 640px tall panels -> exact 1:1 game scale in center!
    header_h = 44
    label_h = 30
    footer_h = 30
    pad = 14

    # --- Panel 1 (Left): Cropped Reference Art (*The Swamp Sorceress* + *Fang of the Bog*) ---
    left_w = 420
    ref_panel = np.zeros((panel_h, left_w, 3), dtype=np.float32)
    ref_panel[:] = np.array([0.095, 0.100, 0.095], dtype=np.float32)
    if os.path.exists(REF_SORCERESS_PATH):
        ref_full = C.load_rgba(REF_SORCERESS_PATH)
        rh, rw = ref_full.shape[:2]
        # Strip phone status bar (top 9.5%) & navigation bar (bottom 9.5%)
        crop_ref = ref_full[int(rh * 0.095):int(rh * 0.905), :]
        ch_r, cw_r = crop_ref.shape[:2]
        sc = min((left_w - 14) / float(cw_r), (panel_h - 14) / float(ch_r))
        nw = max(1, int(round(cw_r * sc)))
        nh = max(1, int(round(ch_r * sc)))
        ref_rs = _resize_bilinear(crop_ref, nh, nw)
        ox = (left_w - nw) // 2
        oy = (panel_h - nh) // 2
        ref_panel[oy:oy + nh, ox:ox + nw] = ref_rs[..., :3]

    # --- Panel 2 (Center): EXACT 1:1 Game-Scale Comparison (Lich 1.70u vs Bog Witch v2 ~5.00u) ---
    center_w = 720
    center_panel = _make_swamp_backdrop(panel_h, center_w)
    baseline_y = ANCHOR[1]  # 504 -> exact anchor line!

    # Ground baseline & 1x/3x height guide dashes
    center_panel[baseline_y:baseline_y + 1, 20:center_w - 20] = np.array([0.34, 0.40, 0.31], dtype=np.float32)
    px_per_z = C.PX_PER_UNIT * math.cos(C.ELEVATION)  # 78.384 px / world unit
    y_lich_top = int(round(baseline_y - 1.70 * px_per_z))
    y_witch_top = int(round(baseline_y - world_h * px_per_z))
    for y_mark, col_m in [(y_lich_top, (0.36, 0.52, 0.38)), (y_witch_top, (0.68, 0.72, 0.76))]:
        if 4 <= y_mark < panel_h - 4:
            for x_dash in range(18, center_w - 18, 12):
                center_panel[y_mark:y_mark + 1, x_dash:min(x_dash + 6, center_w - 18)] = col_m

    # Place Swamp Lich (1.70u, 1x normal enemy) at exact 1:1 scale on the left
    lich_data = _extract_layer_se_sprite("lich")
    if lich_data is not None:
        lich_crop, lox, loy = lich_data
        lich_anchor_x = 122
        _blit_rgba(center_panel, lich_crop, lich_anchor_x + lox, baseline_y + loy)

    # Place Bog Witch v2 (~5.00u, 3x boss) at exact 1:1 scale on the right
    witch_anchor_x = 442
    _blit_rgba(center_panel, se_rgba, witch_anchor_x - ANCHOR[0], baseline_y - ANCHOR[1])

    center_rgba_tmp = np.concatenate([center_panel, np.ones((panel_h, center_w, 1), dtype=np.float32)], axis=2)
    draw_text_centered(center_rgba_tmp, "LICH 1.70U (1X)", 122, baseline_y + 24, scale=2, color=(0.74, 0.90, 0.74))
    draw_text_centered(center_rgba_tmp, f"BOG WITCH V2 {world_h:.2f}U (3X)", witch_anchor_x, baseline_y + 78, scale=2, color=(0.94, 0.96, 1.00))
    center_panel = center_rgba_tmp[..., :3]

    # --- Panel 3 (Right): 1.8x Zoomed Detail Crop + Back-3/4 (NE) Inset ---
    right_w = 600
    right_panel = _make_swamp_backdrop(panel_h, right_w)

    x0_b, y0_b, x1_b, y1_b = bbox_se
    cx_crop = (x0_b + x1_b) // 2
    zoom = 1.8
    src_w = int(round(right_w / zoom))   # ~333px -> 1.8x = 600px
    src_h = int(round(panel_h / zoom))   # ~356px -> 1.8x = 640px
    sx0 = max(0, min(FRAME - src_w, cx_crop - src_w // 2))
    sy0 = max(0, min(FRAME - src_h, max(0, y0_b - 8)))
    detail_src = se_rgba[sy0:sy0 + src_h, sx0:sx0 + src_w]
    detail_zoom = _resize_bilinear(detail_src, panel_h, right_w)
    right_panel = _alpha_over(right_panel, detail_zoom)

    # Framed NE / Back-3/4 inset in lower-right corner (204x204)
    inset_sz = 204
    ix0 = right_w - inset_sz - 10
    iy0 = panel_h - inset_sz - 10
    inset_bg = _make_swamp_backdrop(inset_sz, inset_sz) * 0.88
    nx0, ny0, nx1, ny1 = _geom_bbox(ne_rgba)
    if nx1 > nx0 and ny1 > ny0:
        pad_in = 14
        c_x0 = max(0, nx0 - pad_in)
        c_y0 = max(0, ny0 - pad_in)
        c_x1 = min(FRAME, nx1 + pad_in)
        c_y1 = min(FRAME, ny1 + pad_in)
        ne_crop = ne_rgba[c_y0:c_y1, c_x0:c_x1]
        nh_c, nw_c = ne_crop.shape[:2]
        sc_in = min((inset_sz - 12) / float(nw_c), (inset_sz - 24) / float(nh_c))
        in_w = max(1, int(round(nw_c * sc_in)))
        in_h = max(1, int(round(nh_c * sc_in)))
        ne_rs = _resize_bilinear(ne_crop, in_h, in_w)
        ox_in = (inset_sz - in_w) // 2
        oy_in = (inset_sz - 18 - in_h) // 2 + 18
        inset_bg[oy_in:oy_in + in_h, ox_in:ox_in + in_w] = _alpha_over(
            inset_bg[oy_in:oy_in + in_h, ox_in:ox_in + in_w], ne_rs
        )
    right_panel[iy0:iy0 + inset_sz, ix0:ix0 + inset_sz] = inset_bg
    right_rgba_tmp = np.concatenate([right_panel, np.ones((panel_h, right_w, 1), dtype=np.float32)], axis=2)
    _draw_panel_border(right_rgba_tmp, ix0, iy0, inset_sz, inset_sz, col=(0.55, 0.60, 0.56))
    draw_text_centered(right_rgba_tmp, "BACK 3/4 (NE)", ix0 + inset_sz // 2, iy0 + 6, scale=1, color=(0.86, 0.90, 0.85))
    right_panel = right_rgba_tmp[..., :3]

    # --- Assemble Full Montage Board ---
    W = pad * 4 + left_w + center_w + right_w
    H = header_h + label_h + panel_h + footer_h + pad

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = np.array([0.075, 0.085, 0.078], dtype=np.float32)
    board[..., 3] = 1.0

    board[:header_h, :, :3] = np.array([0.105, 0.120, 0.108], dtype=np.float32)
    draw_text_centered(
        board,
        "SWAMP BOSS TIER 1 V2 - THE BOG WITCH (A 2.0, VOX 0.013U, 3X SCALE, B&W MAGIC)",
        W // 2, 14, scale=2, color=(0.94, 0.96, 0.92),
    )

    y_lbl = header_h + 7
    y_img = header_h + label_h

    x_left = pad
    x_center = x_left + left_w + pad
    x_right = x_center + center_w + pad

    draw_text_centered(board, "REFERENCE: SWAMP SORCERESS", x_left + left_w // 2, y_lbl, scale=2, color=(0.84, 0.88, 0.82))
    draw_text_centered(board, "1:1 IN-GAME SCALE (SE, 640PX FRAME)", x_center + center_w // 2, y_lbl, scale=2, color=(0.90, 0.96, 0.88))
    draw_text_centered(board, "1.8X DETAIL ZOOM / BACK 3/4", x_right + right_w // 2, y_lbl, scale=2, color=(0.90, 0.94, 0.98))

    board[y_img:y_img + panel_h, x_left:x_left + left_w, :3] = ref_panel
    board[y_img:y_img + panel_h, x_center:x_center + center_w, :3] = center_panel
    board[y_img:y_img + panel_h, x_right:x_right + right_w, :3] = right_panel

    _draw_panel_border(board, x_left, y_img, left_w, panel_h)
    _draw_panel_border(board, x_center, y_img, center_w, panel_h)
    _draw_panel_border(board, x_right, y_img, right_w, panel_h)

    footer_y = y_img + panel_h + 9
    bw_px = x1_b - x0_b + 1
    bh_px = y1_b - y0_b + 1
    footer_txt = (
        f"DIM {world_w:.2f}W X {world_d:.2f}D X {world_h:.2f}H U - VOX {VOX_SIZE}U - "
        f"SE GEOM BBOX ({x0_b},{y0_b})..({x1_b},{y1_b}) ({bw_px}X{bh_px}PX IN 640X640) - ANCHOR (320,504)"
    )
    draw_text_centered(board, footer_txt, W // 2, footer_y, scale=2, color=(0.76, 0.82, 0.78))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    C.save_rgba(board, out_path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(WORK_DIR, exist_ok=True)

    t_all = time.perf_counter()

    # 1. Build Bog Witch v2 voxel canvas
    t0 = time.perf_counter()
    canvas = build_bog_witch()
    t_build = time.perf_counter() - t0
    st = canvas.stats()
    bb = st["bbox_voxels"]
    height_v, _, _ = canvas.height_voxels()
    target_h = height_v * VOX_SIZE
    world_w = bb["width_v"] * VOX_SIZE
    world_d = bb["depth_v"] * VOX_SIZE
    world_h = bb["height_v"] * VOX_SIZE
    print(
        f"VOX Bog Witch v2: solid={st['solid_voxels']} exposed={st['exposed_voxels']} "
        f"dim={world_w:.3f}W x {world_d:.3f}D x {world_h:.3f}H u "
        f"({bb['width_v']}x{bb['depth_v']}x{bb['height_v']}v) Time_build={t_build:.2f}s",
        flush=True,
    )

    # 2. Setup exact IdleRealm A 2.0 640x640 isometric scene
    scene = C.reset()
    _configure_threads(scene)
    scene.cycles.samples = SAMPLES_SE
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True

    cam = C.camera(FRAME, FRAME, base_from_bottom=BASE_FROM_BOTTOM, ss=1)
    C.lights()
    _compact_shadow_catcher(radius=SHADOW_RADIUS)

    # 3. Build culled-quad Blender mesh
    t1 = time.perf_counter()
    root, _objs, _vox_size, quad_count = build_blender_mesh(
        canvas,
        target_world_height=target_h,
        canonical_height=height_v,
    )
    _tune_emissive_strength(EMISSIVE_STRENGTH)
    t_mesh = time.perf_counter() - t1
    print(f"VOX Mesh: quads={quad_count} Time_mesh={t_mesh:.2f}s", flush=True)

    # row_yaws assumes +Y front; Bog Witch faces -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaw_se = yaws_plus_y[5] + math.pi  # Row 5 = SE
    yaw_ne = yaws_plus_y[3] + math.pi  # Row 3 = NE (back-3/4)

    # 4. Render SE standing pose (16 samples + OIDN)
    t2 = time.perf_counter()
    scene.cycles.samples = SAMPLES_SE
    root.rotation_euler = (0.0, 0.0, yaw_se)
    p_se = os.path.join(WORK_DIR, "bog_witch_v2_se.png")
    C.render(p_se)
    t_se = time.perf_counter() - t2
    print(f"saved {p_se} Time_se={t_se:.2f}s", flush=True)

    # 5. Render NE back-3/4 thumbnail (12 samples + OIDN)
    t3 = time.perf_counter()
    scene.cycles.samples = SAMPLES_NE
    root.rotation_euler = (0.0, 0.0, yaw_ne)
    p_ne = os.path.join(WORK_DIR, "bog_witch_v2_ne.png")
    C.render(p_ne)
    t_ne = time.perf_counter() - t3
    print(f"saved {p_ne} Time_ne={t_ne:.2f}s", flush=True)

    # 6. Verify zero clipping inside 640x640 & compose 3-panel approval montage
    se_rgba = C.load_rgba(p_se)
    ne_rgba = C.load_rgba(p_ne)
    bbox_se = _geom_bbox(se_rgba)
    bbox_ne = _geom_bbox(ne_rgba)
    bbox_se_sh = _alpha_bbox(se_rgba, cutoff=0.05)
    x0, y0, x1, y1 = bbox_se
    clipped = (x0 <= 1) or (y0 <= 1) or (x1 >= FRAME - 2) or (y1 >= FRAME - 2)
    print(
        f"BBOX SE_GEOM=({x0},{y0})..({x1},{y1}) size={x1-x0+1}x{y1-y0+1} clipped={clipped} | "
        f"SE_WITH_SHADOW=({bbox_se_sh[0]},{bbox_se_sh[1]})..({bbox_se_sh[2]},{bbox_se_sh[3]}) | "
        f"NE_GEOM=({bbox_ne[0]},{bbox_ne[1]})..({bbox_ne[2]},{bbox_ne[3]})",
        flush=True,
    )

    _compose_montage(se_rgba, ne_rgba, world_h, world_w, world_d, bbox_se, MONTAGE_PATH)
    print(f"saved {MONTAGE_PATH}", flush=True)
    print(f"Time total={time.perf_counter() - t_all:.2f}s", flush=True)


if __name__ == "__main__":
    main()
