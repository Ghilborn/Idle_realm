"""Side-by-side voxel density comparison for IdleRealm Hero V4: 160 vs 220 vs 340 voxels tall.

Renders apples-to-apples studio full-body iso, face/torso close-up, and exact IdleRealm
A 2.0 game-scale (1:1 and 3x pixel-zoomed) comparisons using hero_v4_sculpt.py.

Usage:
    blender -b --python tools/blender/hero_v4_res_compare.py -- A:/IdleRealm/build/mockups/hero_v4_res [--samples=36]
"""
import json
import math
import os
import sys
import time
import numpy as np
import bpy

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import render_characters as R  # noqa: E402
import hero_v4_sculpt as H4  # noqa: E402


def hstack_images(paths, out_path, pad=14, bg=(0.10, 0.11, 0.13)):
    imgs = [C.load_rgba(p) for p in paths]
    h = imgs[0].shape[0]
    w_tot = sum(im.shape[1] for im in imgs) + pad * (len(imgs) + 1)
    board = np.zeros((h + pad * 2, w_tot, 4), dtype=np.float32)
    board[..., :3] = np.array(bg, dtype=np.float32)
    board[..., 3] = 1.0
    x = pad
    for im in imgs:
        ih, iw = im.shape[:2]
        board[pad:pad + ih, x:x + iw] = im
        x += iw + pad
    C.save_rgba(board, out_path)
    print(f"saved {out_path}", flush=True)


def render_ingame_se(out_path, hero, samples=24):
    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    F = 256
    cam = C.camera(F, F, base_from_bottom=44, ss=1)
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)

    root, _, _, _ = H4.build_blender_mesh(hero, target_world_height=1.65)
    yaws = R.row_yaws(cam)
    # Row 5 (SE front-3/4) + Row 6 (S front) side by side
    frames = []
    for row in (5, 6):
        root.rotation_euler = (0.0, 0.0, yaws[row])
        tmp = out_path + f".r{row}.png"
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        px = C.load_rgba(tmp)
        frames.append(px[58:226, 74:182])  # 108x168 crop around character
        os.remove(tmp)

    bg = np.array([0.14, 0.16, 0.19], dtype=np.float32)
    fh, fw = frames[0].shape[:2]
    pair = np.zeros((fh, fw * 2 + 8, 4), dtype=np.float32)
    pair[..., :3] = bg
    pair[..., 3] = 1.0
    for idx, fr in enumerate(frames):
        x0 = idx * (fw + 8)
        a = fr[..., 3:4]
        pair[:, x0:x0 + fw, :3] = fr[..., :3] * a + bg * (1.0 - a)
    C.save_rgba(pair, out_path)
    return pair


def main():
    t0 = time.time()
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0] if argv else "A:/IdleRealm/build/mockups/hero_v4_res"
    samples = 36
    for a in argv[1:]:
        if a.startswith("--samples="):
            samples = int(a.split("=")[1])
    os.makedirs(out_dir, exist_ok=True)

    heights = [160, 220, 340]
    iso_paths, close_paths, game_imgs = [], [], []
    stats = {}

    for h in heights:
        th0 = time.time()
        hero = H4.calibrate_hero_height(target_height=h, underwear=True)
        dt_gen = time.time() - th0

        # Studio renders (iso front-3/4 + close-up face/upper torso)
        scene = H4.setup_studio_scene(samples=samples)
        root, objs, vox_size, n_faces = H4.build_blender_mesh(hero, target_world_height=1.65)
        print(
            f"H={h}: {hero['surface_count']:,} surface ({hero['count']:,} solid), "
            f"{n_faces:,} faces, vox={vox_size:.5f}u, gen={dt_gen:.2f}s",
            flush=True,
        )
        stats[str(h)] = {
            "height_v": hero["height_v"],
            "surface_voxels": hero["surface_count"],
            "solid_voxels": hero["count"],
            "exposed_faces": n_faces,
            "vox_size_world": round(float(vox_size), 5),
            "px_per_vox_ingame_2x": round(132.0 / hero["height_v"], 2),
            "gen_seconds": round(dt_gen, 2),
        }

        r_iso = 6.2
        el = math.radians(19.5)
        az = math.radians(34.0)
        p_iso = os.path.join(out_dir, f"iso_{h}.png")
        H4.render_camera_view(
            scene, p_iso,
            (r_iso * math.cos(el) * math.sin(az), r_iso * math.cos(el) * math.cos(az), 0.79 + r_iso * math.sin(el)),
            (0.0, 0.0, 0.79),
            res=(560, 880),
            ortho_scale=1.94,
        )
        iso_paths.append(p_iso)

        p_close = os.path.join(out_dir, f"close_{h}.png")
        H4.render_camera_view(
            scene, p_close,
            (0.56, 1.48, 1.54),
            (0.0, 0.02, 1.32),
            res=(560, 880),
            ortho_scale=None,
            lens=85.0,
        )
        close_paths.append(p_close)

        # In-game exact A 2.0 scale (SE + S pair)
        p_game = os.path.join(out_dir, f"game_{h}.png")
        game_imgs.append(render_ingame_se(p_game, hero, samples=24))

    with open(os.path.join(out_dir, "res_compare_stats.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2)

    hstack_images(iso_paths, os.path.join(out_dir, "compare_iso_160_220_340.png"))
    hstack_images(close_paths, os.path.join(out_dir, "compare_closeup_160_220_340.png"))

    # Build in-game comparison board: top row = 1:1 native game pixels, bottom row = 3x nearest zoom!
    pad = 16
    gh, gw = game_imgs[0].shape[:2]
    z3 = [np.repeat(np.repeat(im, 3, axis=0), 3, axis=1) for im in game_imgs]
    zh, zw = z3[0].shape[:2]
    board_w = zw * 3 + pad * 4
    board_h = gh + zh + pad * 3
    gb = np.zeros((board_h, board_w, 4), dtype=np.float32)
    gb[..., :3] = np.array([0.09, 0.10, 0.12], dtype=np.float32)
    gb[..., 3] = 1.0
    for i in range(3):
        x_col = pad + i * (zw + pad)
        # Center 1:1 native above its 3x zoomed version
        x_nat = x_col + (zw - gw) // 2
        gb[pad:pad + gh, x_nat:x_nat + gw] = game_imgs[i]
        gb[pad * 2 + gh:pad * 2 + gh + zh, x_col:x_col + zw] = z3[i]
    p_gb = os.path.join(out_dir, "compare_ingame_160_220_340.png")
    C.save_rgba(gb, p_gb)
    print(f"saved {p_gb}", flush=True)
    print(f"All resolution comparisons complete in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
