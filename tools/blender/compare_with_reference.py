"""Generates side-by-side comparison between the user's Figure A reference and our 3D voxel model."""
import math
import os
import sys
import numpy as np
import bpy

def main():
    ref_path = "A:/IdleRealm/build/mockups/hero_voxel_realistic/figure_a_crop.png"
    render_path = "A:/IdleRealm/build/mockups/hero_voxel_realistic/hero_fig_a_match.png"
    iso_path = "A:/IdleRealm/build/mockups/hero_voxel_realistic/hero_fig_a_iso.png"
    closeup_path = "A:/IdleRealm/build/mockups/hero_voxel_realistic/hero_fig_a_closeup.png"
    out_path = "A:/IdleRealm/build/mockups/hero_voxel_realistic/figure_a_comparison.png"

    b_ref = bpy.data.images.load(ref_path)
    b_render = bpy.data.images.load(render_path)
    b_iso = bpy.data.images.load(iso_path)
    b_closeup = bpy.data.images.load(closeup_path)

    arr_ref = np.array(b_ref.pixels[:], dtype=np.float32).reshape((b_ref.size[1], b_ref.size[0], 4))
    arr_ren = np.array(b_render.pixels[:], dtype=np.float32).reshape((b_render.size[1], b_render.size[0], 4))
    arr_iso = np.array(b_iso.pixels[:], dtype=np.float32).reshape((b_iso.size[1], b_iso.size[0], 4))
    arr_close = np.array(b_closeup.pixels[:], dtype=np.float32).reshape((b_closeup.size[1], b_closeup.size[0], 4))

    # Resize/crop to standardized height 600
    H = 600
    # Ref is 572 high, let's pad or scale
    # Canvas: 4 panels:
    # 1. Target Reference (Figure A)
    # 2. Our 3D Voxel Model (Matching View)
    # 3. Our 3D Voxel Model (Game Isometric Angle)
    # 4. Our 3D Voxel Model (Portrait Close-up)
    
    card_w = 340
    card_h = 600
    margin = 16
    total_w = 4 * card_w + 5 * margin
    total_h = card_h + 2 * margin

    canvas = np.zeros((total_h, total_w, 4), dtype=np.float32)
    # Neutral studio grey background matching reference
    canvas[:, :, 0] = 0.82
    canvas[:, :, 1] = 0.82
    canvas[:, :, 2] = 0.84
    canvas[:, :, 3] = 1.0

    card_bg = np.array([0.90, 0.90, 0.92, 1.0], dtype=np.float32)

    panels = [
        ("Reference (Figure A)", arr_ref),
        ("3D Model (Matching View)", arr_ren),
        ("3D Model (In-Game Iso)", arr_iso),
        ("3D Model (Close-up)", arr_close),
    ]

    for idx, (title, arr) in enumerate(panels):
        x_start = margin + idx * (card_w + margin)
        y_start = margin
        canvas[y_start:y_start+card_h, x_start:x_start+card_w] = card_bg

        # Scale / crop arr to fit in card_w x card_h
        # Simple centering
        ah, aw = arr.shape[0], arr.shape[1]
        
        # Scale to match card_h roughly
        scale = min(card_h / ah, card_w / aw)
        # We can do nearest neighbor or simple crop
        if ah > card_h:
            arr_cropped = arr[(ah - card_h)//2 : (ah - card_h)//2 + card_h, :]
        else:
            arr_cropped = arr

        # Center horizontally
        ch, cw = arr_cropped.shape[0], arr_cropped.shape[1]
        if cw > card_w:
            arr_final = arr_cropped[:, (cw - card_w)//2 : (cw - card_w)//2 + card_w, :]
        else:
            pad_left = (card_w - cw) // 2
            arr_final = np.zeros((ch, card_w, 4), dtype=np.float32)
            arr_final[:, pad_left:pad_left+cw, :] = arr_cropped

        cur_h = min(ch, card_h)
        cur_w = min(arr_final.shape[1], card_w)
        y_pos = y_start + (card_h - cur_h) // 2
        
        alpha = arr_final[:cur_h, :cur_w, 3:4]
        rgb = arr_final[:cur_h, :cur_w, :3]
        bg = canvas[y_pos:y_pos+cur_h, x_start:x_start+cur_w, :3]
        canvas[y_pos:y_pos+cur_h, x_start:x_start+cur_w, :3] = rgb * alpha + bg * (1.0 - alpha)

    out_img = bpy.data.images.new("ComparisonOut", width=total_w, height=total_h, alpha=True)
    out_img.pixels.foreach_set(canvas.flatten().tolist())
    out_img.filepath_raw = out_path
    out_img.file_format = "PNG"
    out_img.save()
    print(f"Saved comparison to: {out_path}")

if __name__ == "__main__":
    main()
