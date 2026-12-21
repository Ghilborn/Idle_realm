"""Production 2D Cutout Sprite-Sheet Exporter for IdleRealm Beach Enemies.

Generates full 8-direction IdleRealm Godot sprite-sheet atlases (`scale: 2`,
`stance: 4`, `run: 8`, `swing: 4`, `block: 2`, `die: 6` = 192 frames) directly
from our approved 2D voxel-look concept art PNGs — 100% concept-art fidelity,
zero .glb or Blender sculpting needed!

Outputs:
  - assets/rendered/layers/drowned_mariner.png + .json
  - assets/rendered/layers/drowned_quartermaster.png + .json
  - build/mockups/beach/tier3_2d_beach_verification.png (1:1 in-game animation sheet)

Run via Blender Python:
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/export_2d_cutout_sheet.py
"""

from __future__ import annotations

import importlib.util
import math
import os
import shutil
import sys
from collections import deque
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import common as C
from meadow_neon_v2.animals.render_animals import draw_text_centered

REF_DIR = os.path.join(_REPO_ROOT, "reference_art", "enemies", "beach")
LAYERS_DIR = os.path.join(_REPO_ROOT, "assets", "rendered", "layers")
MOCKUP_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach")

# IdleRealm canonical monster animation schedule (192 frames across 8 directions)
ANIMS = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
]

# IdleRealm 8 directions: 0=E, 1=SE, 2=S, 3=SW, 4=W, 5=NW, 6=N, 7=NE
# Mirror horizontally for west-facing directions (3, 4, 5) and apply subtle cool back-shade for north (5, 6, 7)
DIR_CFG = [
    (False, 1.00),  # 0: E
    (False, 1.00),  # 1: SE (primary concept angle)
    (False, 0.98),  # 2: S
    (True,  1.00),  # 3: SW (clean horizontal mirror)
    (True,  0.98),  # 4: W
    (True,  0.86),  # 5: NW (subtle back-facing shade)
    (False, 0.84),  # 6: N
    (False, 0.88),  # 7: NE
]


def extract_clean_cutout(img_rgba: np.ndarray, remove_teal_halo: bool = False) -> np.ndarray:
    """Spotless background & enclosed-hole matte preserving dark coat interiors."""
    h, w, _ = img_rgba.shape
    rgb = img_rgba[..., :3]

    # Sample uniform studio background from top-left and top-right corners
    bg = np.median(
        np.concatenate([rgb[:18, :18].reshape(-1, 3), rgb[:18, -18:].reshape(-1, 3)], axis=0),
        axis=0,
    )
    dist_bg = np.linalg.norm(rgb - bg[None, None, :], axis=-1)
    chroma = np.max(rgb, axis=-1) - np.min(rgb, axis=-1)
    lum = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    bg_lum = float(bg[0] * 0.299 + bg[1] * 0.587 + bg[2] * 0.114)

    # Background + soft neutral studio drop shadow
    is_bg_like = (dist_bg < 0.068) | ((dist_bg < 0.12) & (chroma < 0.055) & (lum < bg_lum + 0.02))

    # 1. Border flood-fill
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

    # 2. Punch enclosed slate-blue background holes (e.g. between anchor & leg, inside ship's wheel spokes!)
    ys_grid = np.arange(h)[:, None]
    is_enclosed_bg = (dist_bg < 0.058) & (rgb[..., 2] >= rgb[..., 0]) & (ys_grid > int(h * 0.35))
    visited |= is_enclosed_bg

    # 3. Optional faint teal halo removal around Mariner's lantern
    if remove_teal_halo:
        is_halo = (rgb[..., 2] > 0.20) & (rgb[..., 1] > 0.20) & (rgb[..., 0] < 0.22) & (lum < 0.35) & (dist_bg < 0.23)
        q2 = deque()
        for y in range(h):
            for x in range(w):
                if is_halo[y, x] and not visited[y, x]:
                    if (y > 0 and visited[y - 1, x]) or (y < h - 1 and visited[y + 1, x]) or (x > 0 and visited[y, x - 1]) or (x < w - 1 and visited[y, x + 1]):
                        visited[y, x] = True
                        q2.append((y, x))
        while q2:
            cy, cx = q2.popleft()
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_halo[ny, nx]:
                    visited[ny, nx] = True
                    q2.append((ny, nx))

    alpha = (~visited).astype(np.float32)

    # Crisp 1px anti-aliased edge feather
    bg_dil = visited.copy()
    bg_dil[1:, :] |= visited[:-1, :]
    bg_dil[:-1, :] |= visited[1:, :]
    bg_dil[:, 1:] |= visited[:, :-1]
    bg_dil[:, :-1] |= visited[:, 1:]
    edge = (~visited) & bg_dil
    alpha = np.where(edge, np.clip((dist_bg - 0.03) / 0.07, 0.30, 1.0), alpha)

    out = img_rgba.copy()
    out[..., 3] = alpha
    # Tightly crop to foreground alpha bbox
    ys_fg, xs_fg = np.where(alpha > 0.25)
    return out[int(ys_fg.min()):int(ys_fg.max()) + 1, int(xs_fg.min()):int(xs_fg.max()) + 1].copy()


def _bilinear_sample(img: np.ndarray, sx: np.ndarray, sy: np.ndarray) -> np.ndarray:
    h, w, _ = img.shape
    x0 = np.floor(sx).astype(np.int32)
    y0 = np.floor(sy).astype(np.int32)
    fx = (sx - x0)[..., None]
    fy = (sy - y0)[..., None]
    valid = (x0 >= 0) & (x0 < w - 1) & (y0 >= 0) & (y0 < h - 1)
    x0c = np.clip(x0, 0, w - 2)
    y0c = np.clip(y0, 0, h - 2)
    res = (
        img[y0c, x0c] * (1.0 - fx) * (1.0 - fy)
        + img[y0c, x0c + 1] * fx * (1.0 - fy)
        + img[y0c + 1, x0c] * (1.0 - fx) * fy
        + img[y0c + 1, x0c + 1] * fx * fy
    )
    res *= valid[..., None]
    return res.astype(np.float32)


def _rot2d(dx: np.ndarray, dy: np.ndarray, ang: float):
    ca, sa = math.cos(ang), math.sin(ang)
    return dx * ca - dy * sa, dx * sa + dy * ca


def render_frame(
    tight: np.ndarray,
    anim: str,
    frame_idx: int,
    n_frames: int,
    mirror_x: bool,
    shade_mult: float,
    target_h_px: int = 160,
    cell: int = 256,
    foot_y: float = 212.0,
) -> np.ndarray:
    """Render one crisp 256x256 animated 2D cutout frame with grounded contact shadow."""
    src = tight[:, ::-1, :].copy() if mirror_x else tight
    th, tw, _ = src.shape
    scale = float(target_h_px) / float(th)

    t = frame_idx / float(max(n_frames, 1))
    ph = t * 2.0 * math.pi

    # Clean, non-distorting procedural 2D animation parameters
    bob_y = 0.0
    lunge_x = 0.0
    squash_x = 1.0
    squash_y = 1.0
    torso_tilt = 0.0
    whole_rot = 0.0
    r_leg_dx, r_leg_dy = 0.0, 0.0
    l_leg_dx, l_leg_dy = 0.0, 0.0
    shadow_scale = 1.0
    alpha_mult = 1.0

    if anim == "stance":
        bob_y = -2.4 * math.sin(ph)
        torso_tilt = 0.025 * math.sin(ph)
        squash_y = 1.0 + 0.014 * math.sin(ph)
        squash_x = 1.0 - 0.008 * math.sin(ph)
    elif anim == "run":
        stride = math.sin(ph)
        lift = abs(math.cos(ph))
        bob_y = -4.2 * lift
        torso_tilt = -0.055 * stride
        r_leg_dx = -5.5 * stride
        r_leg_dy = -3.0 * max(0.0, stride)
        l_leg_dx = 5.5 * stride
        l_leg_dy = -3.0 * max(0.0, -stride)
    elif anim == "swing":
        # Punchy 4-frame melee cleave: wind-up -> forward smash -> follow-through -> recover
        if frame_idx == 0:
            torso_tilt = 0.14
            lunge_x = 6.0
            bob_y = -3.0
            squash_y = 1.04
        elif frame_idx == 1:
            torso_tilt = -0.18
            lunge_x = -12.0
            bob_y = 3.0
            squash_x = 1.08
            squash_y = 0.94
        elif frame_idx == 2:
            torso_tilt = -0.10
            lunge_x = -7.0
            bob_y = 1.5
            squash_x = 1.03
        else:
            torso_tilt = -0.02
            lunge_x = -2.0
    elif anim == "block":
        # Brace backward & hunker down
        torso_tilt = 0.07 if frame_idx == 0 else 0.11
        lunge_x = 4.0 if frame_idx == 0 else 6.0
        squash_y = 0.94
        squash_x = 1.05
        bob_y = 3.5
    elif anim == "die":
        # Topple smoothly sideways centered right over the ground shadow (never clips frame edge!)
        u_die = min(1.0, frame_idx / float(max(n_frames - 1, 1)))
        ease = u_die * u_die * (3.0 - 2.0 * u_die)
        whole_rot = ease * 1.44  # ~82 deg fall
        bob_y = ease * (target_h_px * 0.36)
        lunge_x = -ease * (target_h_px * 0.14)
        shadow_scale = 1.0 + 0.45 * ease
        alpha_mult = 1.0 - 0.15 * max(0.0, (u_die - 0.7) / 0.3)

    if mirror_x:
        lunge_x = -lunge_x
        torso_tilt = -torso_tilt
        whole_rot = -whole_rot

    gy, gx = np.mgrid[0:cell, 0:cell].astype(np.float32)
    cx_dst = cell * 0.5 + lunge_x

    # Whole-body fall rotation (for `die`) around center-of-mass pivot so corpse lands centered on shadow
    px_f, py_f = cx_dst, foot_y - target_h_px * 0.42
    if abs(whole_rot) > 1e-4:
        dx, dy = _rot2d(gx - px_f, (gy - bob_y) - py_f, -whole_rot)
        gx_u = px_f + dx
        gy_u = py_f + dy
    else:
        gx_u, gy_u = gx, gy

    # Map destination -> source pixels with clean squash/stretch around foot baseline
    sx0 = (gx_u - cx_dst) / (scale * squash_x) + tw * 0.5
    sy0 = (gy_u - (foot_y - target_h_px * squash_y)) / (scale * squash_y)
    u = sx0 / float(tw)
    v = sy0 / float(th)

    w_upper = np.clip((0.64 - v) / 0.18, 0.0, 1.0)
    w_legs = np.clip((v - 0.62) / 0.15, 0.0, 1.0)
    u_ref = (1.0 - u) if mirror_x else u
    w_r_leg = w_legs * np.clip((0.54 - u_ref) / 0.14, 0.0, 1.0)
    w_l_leg = w_legs * np.clip((u_ref - 0.46) / 0.14, 0.0, 1.0)

    sx = sx0.copy()
    sy = sy0 - (bob_y / scale) * w_upper

    if abs(torso_tilt) > 1e-4:
        px = tw * 0.5
        py = th * 0.60
        rx, ry = _rot2d(sx - px, sy - py, -torso_tilt)
        sx = sx * (1.0 - w_upper) + (px + rx) * w_upper
        sy = sy * (1.0 - w_upper) + (py + ry) * w_upper

    sx = sx - (r_leg_dx / scale) * w_r_leg - (l_leg_dx / scale) * w_l_leg
    sy = sy - (r_leg_dy / scale) * w_r_leg - (l_leg_dy / scale) * w_l_leg

    sprite = _bilinear_sample(src, sx, sy)
    sprite[..., :3] *= np.float32(shade_mult)
    sprite[..., 3] *= np.float32(alpha_mult)

    # Crisp grounded isometric contact shadow
    sh_rx = (target_h_px * 0.27) * shadow_scale
    sh_ry = (target_h_px * 0.09) * shadow_scale
    sh_dx = (gx - cx_dst) / sh_rx
    sh_dy = (gy - (foot_y - 2.0)) / sh_ry
    sh_a = np.clip(1.0 - (sh_dx * sh_dx + sh_dy * sh_dy), 0.0, 1.0) ** 1.6 * 0.42

    out = np.zeros((cell, cell, 4), dtype=np.float32)
    out[..., 3] = sh_a
    sa = sprite[..., 3:4]
    out_a = sa + out[..., 3:4] * (1.0 - sa)
    out[..., :3] = (sprite[..., :3] * sa) / np.maximum(out_a, 1e-5)
    out[..., 3:4] = out_a
    return np.clip(out, 0.0, 1.0)


def export_enemy_sheet(
    name: str,
    ref_png: str,
    target_h_px: int,
    remove_teal_halo: bool = False,
) -> dict[str, list[np.ndarray]]:
    """Export full 8-dir IdleRealm atlas to assets/rendered/layers/<name>.png + .json."""
    raw = C.load_rgba(ref_png)
    tight = extract_clean_cutout(raw, remove_teal_halo=remove_teal_halo)

    work = os.path.join(MOCKUP_DIR, f"_pack_{name}")
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work, exist_ok=True)

    order = []
    f_num = 1
    preview_se: dict[str, list[np.ndarray]] = {}

    for row in range(8):
        mirror_x, shade = DIR_CFG[row]
        for anim, count in ANIMS:
            for i in range(count):
                fr = render_frame(tight, anim, i, count, mirror_x, shade, target_h_px=target_h_px)
                C.save_rgba(fr, os.path.join(work, f"f_{f_num:04d}.png"))
                order.append((row, anim, i, f_num))
                if row == 1:  # SE preview row
                    preview_se.setdefault(anim, []).append(fr)
                f_num += 1

    # Pack with IdleRealm's official render_layers.py atlas packer!
    os.environ["RL_NO_MAIN"] = "1"
    spec = importlib.util.spec_from_file_location("RL_pack", os.path.join(_BLENDER_DIR, "render_layers.py"))
    RL = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(RL)
    os.makedirs(LAYERS_DIR, exist_ok=True)
    RL.pack(name, order, work, LAYERS_DIR, (128, 212), False)
    shutil.rmtree(work, ignore_errors=True)
    print(f"[2d_cutout] Exported IdleRealm atlas -> assets/rendered/layers/{name}.png + .json ({f_num - 1} frames)")
    return preview_se


def main():
    os.makedirs(MOCKUP_DIR, exist_ok=True)

    mariner_se = export_enemy_sheet(
        name="drowned_mariner",
        ref_png=os.path.join(REF_DIR, "drowned_mariner_v1_ref.png"),
        target_h_px=158,
        remove_teal_halo=True,
    )
    qm_se = export_enemy_sheet(
        name="drowned_quartermaster",
        ref_png=os.path.join(REF_DIR, "drowned_quartermaster_ref.png"),
        target_h_px=182,  # Noticeably taller & broader heavy tank!
        remove_teal_halo=False,
    )

    # Build a crisp 1:1 in-game verification sheet on wet coastal sand
    samples = [
        ("DROWNED MARINER (1:1 SE)", [
            ("STANCE", mariner_se["stance"][0]),
            ("RUN 1",  mariner_se["run"][1]),
            ("RUN 2",  mariner_se["run"][5]),
            ("SWING",  mariner_se["swing"][1]),
            ("DIE",    mariner_se["die"][5]),
        ]),
        ("DROWNED QUARTERMASTER (1:1 SE)", [
            ("STANCE", qm_se["stance"][0]),
            ("RUN 1",  qm_se["run"][1]),
            ("RUN 2",  qm_se["run"][5]),
            ("SWING",  qm_se["swing"][1]),
            ("DIE",    qm_se["die"][5]),
        ]),
    ]

    cell = 256
    hdr = 38
    row_lbl = 26
    foot_lbl = 22
    ncols = 5
    W = cell * ncols
    H = hdr + len(samples) * (row_lbl + cell + foot_lbl)

    sand = np.array([0x7E / 255.0, 0x78 / 255.0, 0x6A / 255.0], dtype=np.float32)
    bar = np.array([0.10, 0.12, 0.135], dtype=np.float32)

    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = sand
    board[..., 3] = 1.0
    board[:hdr, :, :3] = bar
    draw_text_centered(board, "IDLE REALM - 2D CUTOUT BEACH ENEMIES (EXPORTED ATLAS VERIFICATION)", W // 2, 13, scale=2, color=(0.86, 0.96, 0.94))

    for r_i, (r_title, cols) in enumerate(samples):
        y_top = hdr + r_i * (row_lbl + cell + foot_lbl)
        y_img = y_top + row_lbl
        y_ft = y_img + cell
        board[y_top:y_img, :, :3] = bar
        board[y_ft:y_ft + foot_lbl, :, :3] = bar
        draw_text_centered(board, r_title, W // 2, y_top + 7, scale=2, color=(0.92, 0.93, 0.88))
        for c_i, (lbl, fr) in enumerate(cols):
            x0 = c_i * cell
            a = fr[..., 3:4]
            bg = board[y_img:y_img + cell, x0:x0 + cell, :3]
            board[y_img:y_img + cell, x0:x0 + cell, :3] = fr[..., :3] * a + bg * (1.0 - a)
            draw_text_centered(board, lbl, x0 + cell // 2, y_ft + 5, scale=2, color=(0.76, 0.84, 0.88))

    out_verify = os.path.join(MOCKUP_DIR, "tier3_2d_beach_verification.png")
    C.save_rgba(board, out_verify)
    print(f"[2d_cutout] Verification board -> {out_verify}")


if __name__ == "__main__":
    main()
