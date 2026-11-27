"""Stitches Front, Isometric, Side, Back, Face Portrait, and Torso into a showcase montage."""
import math
import os
import sys
import numpy as np
import bpy

def create_montage(work_dir):
    views = [
        ("Front View", os.path.join(work_dir, "hero_front.png")),
        ("Isometric (Game)", os.path.join(work_dir, "hero_iso_game.png")),
        ("Side Profile", os.path.join(work_dir, "hero_side.png")),
        ("Back View", os.path.join(work_dir, "hero_back.png")),
        ("Face Portrait", os.path.join(work_dir, "hero_closeup_face.png")),
        ("Torso Anatomy", os.path.join(work_dir, "hero_closeup_torso.png")),
    ]

    imgs = []
    for title, path in views:
        b_img = bpy.data.images.load(path)
        w, h = b_img.size
        arr = np.array(b_img.pixels[:], dtype=np.float32).reshape((h, w, 4))
        imgs.append(arr)

    card_w = 380
    card_h = 512
    margin = 14
    total_w = len(imgs) * card_w + (len(imgs) + 1) * margin
    total_h = card_h + 2 * margin

    canvas = np.zeros((total_h, total_w, 4), dtype=np.float32)
    # Modern dark gallery background
    canvas[:, :, 0] = 0.08
    canvas[:, :, 1] = 0.085
    canvas[:, :, 2] = 0.105
    canvas[:, :, 3] = 1.0

    card_bg = np.array([0.12, 0.13, 0.16, 1.0], dtype=np.float32)

    for idx, arr in enumerate(imgs):
        x_start = margin + idx * (card_w + margin)
        y_start = margin

        # Center crop from 512x512 to card_w x 512
        crop_x0 = (arr.shape[1] - card_w) // 2
        crop_x1 = crop_x0 + card_w
        cropped = arr[:, crop_x0:crop_x1, :]

        # Place card background
        canvas[y_start:y_start+card_h, x_start:x_start+card_w] = card_bg

        alpha = cropped[:, :, 3:4]
        rgb = cropped[:, :, :3]
        bg_rgb = canvas[y_start:y_start+card_h, x_start:x_start+card_w, :3]

        blended = rgb * alpha + bg_rgb * (1.0 - alpha)
        canvas[y_start:y_start+card_h, x_start:x_start+card_w, :3] = blended

    montage_path = os.path.join(work_dir, "hero_realistic_voxel_showcase.png")
    out_b_img = bpy.data.images.new("MontageOut2", width=total_w, height=total_h, alpha=True)
    out_b_img.pixels.foreach_set(canvas.flatten().tolist())
    out_b_img.filepath_raw = montage_path
    out_b_img.file_format = "PNG"
    out_b_img.save()
    print(f"Saved showcase montage to: {montage_path}")

def main():
    work_dir = "A:/IdleRealm/build/mockups/hero_voxel_realistic"
    create_montage(work_dir)

if __name__ == "__main__":
    main()
