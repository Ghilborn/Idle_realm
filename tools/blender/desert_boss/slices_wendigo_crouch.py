"""Horizontal slices (top-down) of the voxelised crouching wendigo, one montage, to find the limbs.
blender -b --python tools/blender/desert_boss/slices_wendigo_crouch.py -- <out.png> z0,z1,z2,...   (thin 4-voxel slices; x right, back of the creature up)"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; zs = [int(v) for v in a[1].split(",")]
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "build/mockups/wendigo_crouch_grid/wendigo_crouch_vox.npz")
d = np.load(B); occ = d["occ"]; rgb = np.clip(d["rgb"], 0, 1) ** (1 / 2.2); nx, ny, nz = occ.shape
S = 1.5; cols = 3; tiles = []
for z in zs:
    o = occ[:, :, z:z + 4].any(2); c = rgb[:, :, z]
    img = np.where(o[..., None], np.where(c.sum(-1, keepdims=True) < 0.15, 0.25, c), 0.1)
    img = np.repeat(np.repeat(img, 2, 0), 2, 1).transpose(1, 0, 2)[::-1]                    # 2 px per voxel; rows = y (top high)
    for t in range(0, nx, 20): img[:, t * 2] = (0.9, 0.9, 0.2) if t % 100 == 0 else (0.3, 0.3, 0.1)
    for t in range(0, ny, 20): img[img.shape[0] - 1 - t * 2, :] = (0.9, 0.9, 0.2) if t % 100 == 0 else (0.3, 0.3, 0.1)
    img[:6, :40] = 1.0; img[:6, :int(40 * (z / 100 + 0.5))] = (1, 0.3, 0.3)                  # crude z marker
    tiles.append(img)
h, w, _ = tiles[0].shape; rows = (len(tiles) + cols - 1) // cols
M = np.full((rows * h, cols * w, 3), 0.0, np.float32)
for i, t in enumerate(tiles): M[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = t
H, W, _ = M.shape
im = bpy.data.images.new("m", W, H, alpha=False); px = np.ones((H, W, 4), np.float32); px[..., :3] = M[::-1]
im.pixels.foreach_set(px.ravel()); im.filepath_raw = out; im.file_format = "PNG"; im.save(); print("saved", out, W, H)
