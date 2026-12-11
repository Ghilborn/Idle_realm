"""Contact sheet of animation frames. blender -b --python montage.py -- <dir> <view> <n> <out.png> [anim=run]"""
import bpy, sys, os, numpy as np
args = sys.argv[sys.argv.index("--") + 1:]; d, view, n, out = args[:4]; n = int(n); anim = args[4] if len(args) > 4 else "run"
tiles = []
for i in range(n):
    im = bpy.data.images.load(os.path.join(d, f"{anim}_{view}_{i}.png")); w, h = im.size
    tiles.append(np.array(im.pixels[:], np.float32).reshape(h, w, 4)[:, :, :3])
cols = 4; rows = (n + cols - 1) // cols; h, w, _ = tiles[0].shape
M = np.zeros((rows * h, cols * w, 3), np.float32)
for i, t in enumerate(tiles):
    r = rows - 1 - i // cols                       # pixels are bottom-up
    M[r * h:(r + 1) * h, (i % cols) * w:(i % cols + 1) * w] = t
im = bpy.data.images.new("m", M.shape[1], M.shape[0], alpha=False); px = np.ones((*M.shape[:2], 4), np.float32); px[..., :3] = M
im.pixels.foreach_set(px.ravel()); im.filepath_raw = out; im.file_format = "PNG"; im.save()
