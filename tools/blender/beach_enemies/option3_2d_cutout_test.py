"""Option 3 Prototype — 2D Cutout / Soft-Skinned Voxel-Look Sprite Sheet from Concept Art.

Takes `reference_art/enemies/beach/drowned_mariner_v1_ref.png` directly (100% concept-art look):
  1. Flood-fills the uniform studio backdrop from the image border to create a razor-clean
     alpha cutout (preserving dark interior coat/shadow pixels with zero holes).
  2. Applies soft-weighted 2D bone deformation (pelvis bob, torso lean, alternating leg stride,
     heavy right-arm anchor swing, left-arm + lantern counter-sway) with zero seam cracks.
  3. Renders a 1:1 IdleRealm In-Game Scale (256x256, scale=2) sprite preview board on wet
     coastal sand showing STANCE (4f), RUN (4f), SWING (4f), and SE vs SW mirrored facing!

Run via Blender Python:
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/option3_2d_cutout_test.py
"""

from __future__ import annotations

import math
import os
import sys
from collections import deque
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import common as C
from meadow_neon_v2.animals.render_animals import draw_text_centered

REF_PNG = os.path.join(_REPO_ROOT, "reference_art", "enemies", "beach", "drowned_mariner_v1_ref.png")
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach")


def extract_clean_cutout(img_rgba: np.ndarray) -> np.ndarray:
    """Border flood-fill background matte preserving dark coat interiors and soft edges."""
    h, w, _ = img_rgba.shape
    rgb = img_rgba[..., :3]

    # Sample background color from top-left & top-right corners
    bg = np.median(
        np.concatenate([rgb[:20, :20].reshape(-1, 3), rgb[:20, -20:].reshape(-1, 3)], axis=0),
        axis=0,
    )
    # Also detect soft floor shadow color (slightly darker slate near bottom)
    dist_bg = np.linalg.norm(rgb - bg[None, None, :], axis=-1)
    # Shadow pixels are neutral dark grey-blue slightly darker than bg
    chroma = np.max(rgb, axis=-1) - np.min(rgb, axis=-1)
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    bg_lum = float(bg[0] * 0.299 + bg[1] * 0.587 + bg[2] * 0.114)
    is_bg_like = (dist_bg < 0.068) | ((dist_bg < 0.115) & (chroma < 0.055) & (lum < bg_lum + 0.02))

    # BFS flood-fill strictly from image borders so dark coat interior is NEVER punched through
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg_like[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg_like[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_like[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Also remove enclosed background holes (between anchor & leg, between legs) and faint dark studio shadow
    # Studio bg is uniform cool blue-slate; shadow is darker cool blue-slate; lantern halo is smooth low-detail teal on bg
    is_enclosed_bg = (dist_bg < 0.072) | ((dist_bg < 0.125) & (chroma < 0.06) & (lum < bg_lum + 0.015) & (rgb[..., 2] > rgb[..., 0]))
    # Only punch enclosed holes in the lower half (y > 45% height) so we never touch the dark coat interior
    ys_grid = np.arange(h)[:, None]
    visited |= is_enclosed_bg & (ys_grid > int(h * 0.48))

    # Remove faint teal halo on background right of lantern (low-saturation cyan-slate outside solid bright lantern)
    is_teal_halo = (rgb[..., 2] > 0.22) & (rgb[..., 1] > 0.22) & (rgb[..., 0] < 0.22) & (lum < 0.36) & (dist_bg < 0.24)
    # Flood-expand visited into contiguous teal halo pixels touching background
    q2 = deque()
    for y in range(h):
        for x in range(w):
            if is_teal_halo[y, x] and not visited[y, x]:
                if (y > 0 and visited[y - 1, x]) or (y < h - 1 and visited[y + 1, x]) or (x > 0 and visited[y, x - 1]) or (x < w - 1 and visited[y, x + 1]):
                    visited[y, x] = True
                    q2.append((y, x))
    while q2:
        cy, cx = q2.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_teal_halo[ny, nx]:
                visited[ny, nx] = True
                q2.append((ny, nx))

    alpha = (~visited).astype(np.float32)

    # 1px soft edge feather only on boundary pixels adjacent to background
    bg_dil = visited.copy()
    bg_dil[1:, :] |= visited[:-1, :]
    bg_dil[:-1, :] |= visited[1:, :]
    bg_dil[:, 1:] |= visited[:, :-1]
    bg_dil[:, :-1] |= visited[:, 1:]
    edge = (~visited) & bg_dil
    edge_alpha = np.clip((dist_bg - 0.035) / 0.075, 0.25, 1.0)
    alpha = np.where(edge, edge_alpha, alpha)

    out = img_rgba.copy()
    out[..., 3] = alpha
    return out


def _bilinear_sample(img: np.ndarray, sx: np.ndarray, sy: np.ndarray) -> np.ndarray:
    h, w, c = img.shape
    x0 = np.floor(sx).astype(np.int32)
    y0 = np.floor(sy).astype(np.int32)
    fx = (sx - x0)[..., None]
    fy = (sy - y0)[..., None]

    valid = (x0 >= 0) & (x0 < w - 1) & (y0 >= 0) & (y0 < h - 1)
    x0c = np.clip(x0, 0, w - 2)
    y0c = np.clip(y0, 0, h - 2)

    c00 = img[y0c, x0c]
    c10 = img[y0c, x0c + 1]
    c01 = img[y0c + 1, x0c]
    c11 = img[y0c + 1, x0c + 1]

    res = (
        c00 * (1.0 - fx) * (1.0 - fy)
        + c10 * fx * (1.0 - fy)
        + c01 * (1.0 - fx) * fy
        + c11 * fx * fy
    )
    res *= valid[..., None]
    return res.astype(np.float32)


def _rot2d(dx: np.ndarray, dy: np.ndarray, ang: float):
    ca, sa = math.cos(ang), math.sin(ang)
    return dx * ca - dy * sa, dx * sa + dy * ca


def render_deformed_frame(
    cutout: np.ndarray,
    bob_y: float = 0.0,
    torso_tilt: float = 0.0,
    r_arm_rot: float = 0.0,
    l_arm_rot: float = 0.0,
    r_leg_dx: float = 0.0,
    r_leg_dy: float = 0.0,
    l_leg_dx: float = 0.0,
    l_leg_dy: float = 0.0,
    target_h_px: int = 162,
    cell: int = 256,
    mirror_x: bool = False,
) -> np.ndarray:
    """Soft-skinned 2D cutout deformation -> 256x256 IdleRealm in-game sprite with ground shadow."""
    # Crop tightly around foreground alpha bbox first
    ys_fg, xs_fg = np.where(cutout[..., 3] > 0.25)
    y_min, y_max = int(ys_fg.min()), int(ys_fg.max()) + 1
    x_min, x_max = int(xs_fg.min()), int(xs_fg.max()) + 1
    tight = cutout[y_min:y_max, x_min:x_max]
    if mirror_x:
        tight = tight[:, ::-1, :].copy()

    th, tw, _ = tight.shape
    scale = float(target_h_px) / float(th)

    # Destination pixel grid (cell x cell), feet grounded at y = 212 (matching IdleRealm base_from_bottom~44-60)
    gy, gx = np.mgrid[0:cell, 0:cell].astype(np.float32)
    foot_y = 216.0
    cx_dst = cell * 0.5

    # Map destination -> normalized source coordinates u in [0,1] (left->right), v in [0,1] (top->bottom)
    sx0 = (gx - cx_dst) / scale + tw * 0.5
    sy0 = (gy - (foot_y - target_h_px)) / scale
    u = sx0 / float(tw)
    v = sy0 / float(th)

    # Soft region weights in source space (note: if mirrored, left/right swap cleanly)
    # Top of head ~ v=0.0, shoulders ~ v=0.28, belt ~ v=0.52, knees ~ v=0.72, feet ~ v=0.98
    w_upper = np.clip((0.60 - v) / 0.16, 0.0, 1.0)
    w_legs = np.clip((v - 0.56) / 0.14, 0.0, 1.0)

    # Right arm + anchor region (viewer's left: u < 0.44, v in 0.26..0.95)
    u_ref = (1.0 - u) if mirror_x else u
    w_r_arm = np.clip((0.46 - u_ref) / 0.12, 0.0, 1.0) * np.clip((v - 0.24) / 0.10, 0.0, 1.0)
    # Left arm + lantern region (viewer's right: u > 0.64, v in 0.26..0.78)
    w_l_arm = np.clip((u_ref - 0.62) / 0.12, 0.0, 1.0) * np.clip((v - 0.24) / 0.10, 0.0, 1.0) * np.clip((0.82 - v) / 0.10, 0.0, 1.0)

    w_r_leg = w_legs * np.clip((0.55 - u_ref) / 0.14, 0.0, 1.0) * (1.0 - w_r_arm * 0.85)
    w_l_leg = w_legs * np.clip((u_ref - 0.45) / 0.14, 0.0, 1.0)

    # Inverse-map displacement for clean sampling
    sx = sx0.copy()
    sy = sy0.copy()

    # Global breathing / stride vertical bob on upper body
    sy = sy - (bob_y / scale) * w_upper

    # Torso tilt around waist pivot (0.54, 0.54)
    if abs(torso_tilt) > 1e-4:
        px = tw * (0.46 if mirror_x else 0.54)
        py = th * 0.54
        ang = -torso_tilt if mirror_x else torso_tilt
        rx, ry = _rot2d(sx - px, sy - py, -ang)
        sx = sx * (1.0 - w_upper) + (px + rx) * w_upper
        sy = sy * (1.0 - w_upper) + (py + ry) * w_upper

    # Right arm + anchor pivot at right shoulder
    if abs(r_arm_rot) > 1e-4:
        px = tw * (0.62 if mirror_x else 0.38)
        py = th * 0.28
        ang = -r_arm_rot if mirror_x else r_arm_rot
        rx, ry = _rot2d(sx - px, sy - py, -ang)
        sx = sx * (1.0 - w_r_arm) + (px + rx) * w_r_arm
        sy = sy * (1.0 - w_r_arm) + (py + ry) * w_r_arm

    # Left arm + lantern pivot at left shoulder
    if abs(l_arm_rot) > 1e-4:
        px = tw * (0.34 if mirror_x else 0.66)
        py = th * 0.28
        ang = -l_arm_rot if mirror_x else l_arm_rot
        rx, ry = _rot2d(sx - px, sy - py, -ang)
        sx = sx * (1.0 - w_l_arm) + (px + rx) * w_l_arm
        sy = sy * (1.0 - w_l_arm) + (py + ry) * w_l_arm

    # Leg stride offsets
    sx = sx - (r_leg_dx / scale) * w_r_leg - (l_leg_dx / scale) * w_l_leg
    sy = sy - (r_leg_dy / scale) * w_r_leg - (l_leg_dy / scale) * w_l_leg

    sprite = _bilinear_sample(tight, sx, sy)

    # Composite grounded soft isometric shadow underneath feet
    sh_dx = (gx - cx_dst) / 42.0
    sh_dy = (gy - (foot_y - 2.0)) / 14.0
    sh_a = np.clip(1.0 - (sh_dx * sh_dx + sh_dy * sh_dy), 0.0, 1.0) ** 1.6 * 0.42

    out = np.zeros((cell, cell, 4), dtype=np.float32)
    # Shadow layer
    out[..., 3] = sh_a
    # Over-composite sprite onto shadow
    sa = sprite[..., 3:4]
    out_a = sa + out[..., 3:4] * (1.0 - sa)
    out_rgb = (sprite[..., :3] * sa) / np.maximum(out_a, 1e-5)
    out[..., :3] = out_rgb
    out[..., 3:4] = out_a
    return np.clip(out, 0.0, 1.0)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    raw = C.load_rgba(REF_PNG)
    cutout = extract_clean_cutout(raw)
    C.save_rgba(cutout, os.path.join(OUT_DIR, "option3_drowned_mariner_cutout.png"))

    # 3 animation rows x 4 frames at 1:1 IdleRealm in-game scale (256x256)
    rows = [
        ("STANCE (IDLE)", [
            render_deformed_frame(cutout, bob_y=0.0,  torso_tilt=0.00,  r_arm_rot=0.00,  l_arm_rot=0.00),
            render_deformed_frame(cutout, bob_y=-2.2, torso_tilt=0.02,  r_arm_rot=0.03,  l_arm_rot=-0.04),
            render_deformed_frame(cutout, bob_y=-3.2, torso_tilt=0.01,  r_arm_rot=0.02,  l_arm_rot=0.02),
            render_deformed_frame(cutout, bob_y=-1.2, torso_tilt=-0.01, r_arm_rot=-0.02, l_arm_rot=0.04),
        ]),
        ("RUN (SHAMBLE)", [
            render_deformed_frame(cutout, bob_y=-3.5, torso_tilt=-0.05, r_arm_rot=-0.10, l_arm_rot=0.14,  r_leg_dx=-5.0, r_leg_dy=-3.0, l_leg_dx=5.0,  l_leg_dy=1.0),
            render_deformed_frame(cutout, bob_y=1.0,  torso_tilt=-0.02, r_arm_rot=0.00,  l_arm_rot=0.02,  r_leg_dx=0.0,  r_leg_dy=0.0,  l_leg_dx=0.0,  l_leg_dy=-2.0),
            render_deformed_frame(cutout, bob_y=-3.5, torso_tilt=0.04,  r_arm_rot=0.12,  l_arm_rot=-0.14, r_leg_dx=5.0,  r_leg_dy=1.0,  l_leg_dx=-5.0, l_leg_dy=-3.0),
            render_deformed_frame(cutout, bob_y=1.0,  torso_tilt=0.01,  r_arm_rot=0.02,  l_arm_rot=-0.02, r_leg_dx=0.0,  r_leg_dy=-2.0, l_leg_dx=0.0,  l_leg_dy=0.0),
        ]),
        ("SWING (ANCHOR CLEAVE) + MIRRORED SW", [
            render_deformed_frame(cutout, bob_y=-2.0, torso_tilt=0.10,  r_arm_rot=0.38,  l_arm_rot=-0.18),
            render_deformed_frame(cutout, bob_y=-4.0, torso_tilt=-0.12, r_arm_rot=-0.36, l_arm_rot=0.22),
            render_deformed_frame(cutout, bob_y=1.0,  torso_tilt=-0.05, r_arm_rot=-0.16, l_arm_rot=0.10),
            render_deformed_frame(cutout, bob_y=0.0,  torso_tilt=0.00,  r_arm_rot=0.00,  l_arm_rot=0.00, mirror_x=True),
        ]),
    ]

    cell = 256
    hdr = 36
    row_lbl = 24
    ncols = 4
    W = cell * ncols
    H = hdr + len(rows) * (row_lbl + cell)

    sand = np.array([0x7E / 255.0, 0x78 / 255.0, 0x6A / 255.0], dtype=np.float32)
    bar = np.array([0.10, 0.12, 0.135], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = sand
    board[..., 3] = 1.0
    board[:hdr, :, :3] = bar
    draw_text_centered(board, "OPTION 3 - 2D CUTOUT FROM CONCEPT ART (1:1 IN-GAME SCALE)", W // 2, 12, scale=2, color=(0.86, 0.96, 0.94))

    for r_idx, (r_title, frames) in enumerate(rows):
        y_lbl = hdr + r_idx * (row_lbl + cell)
        y_img = y_lbl + row_lbl
        board[y_lbl:y_img, :, :3] = bar
        draw_text_centered(board, r_title, W // 2, y_lbl + 6, scale=2, color=(0.82, 0.88, 0.90))
        for c_idx, fr in enumerate(frames):
            x0 = c_idx * cell
            a = fr[..., 3:4]
            bg = board[y_img:y_img + cell, x0:x0 + cell, :3]
            board[y_img:y_img + cell, x0:x0 + cell, :3] = fr[..., :3] * a + bg * (1.0 - a)

    out_path = os.path.join(OUT_DIR, "option3_2d_cutout_preview.png")
    C.save_rgba(board, out_path)
    print(f"[option3_2d] DONE -> {out_path}")


if __name__ == "__main__":
    main()
