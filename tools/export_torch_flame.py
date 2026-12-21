"""Exports the owner-chosen torch flame (option C) as a 6-frame RGBA strip: assets/rendered/fx/torch_flame.png.
Run with Blender's Python (numpy, no PIL): A:/Tools/blender/5.3/python/bin/python.exe tools/export_torch_flame.py
The flame is drawn by build/anim_new/flame/flame_options.py (opt_c); this keeps the colour + alpha of each frame
(the embers and glow are drawn by the game). Frames are 20x37 px at the 2x sheet scale (3 px = 1 world px at the
hero's art scale 1.5); the rag-head base is at (BASE_X, BASE_Y) in a frame (written to data/torch_flame.json by hand)."""
import os, sys, zlib, struct
import numpy as np
sys.path.insert(0, "A:/IdleRealm/build/anim_new/flame")
import flame_options as fo

X0, X1, Y0, Y1 = 6, 26, 9, 46
frames = []
for f in range(fo.NF):
    col, a, _ = fo.opt_c(f)
    rgba = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8)
    rgba[..., :3] = np.clip(col[Y0:Y1, X0:X1], 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(a[Y0:Y1, X0:X1] * 255 + 0.5, 0, 255).astype(np.uint8)
    frames.append(rgba)
img = np.concatenate(frames, 1)
h, w = img.shape[:2]
raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))
ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
out = "A:/IdleRealm/assets/rendered/fx/torch_flame.png"
open(out, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                      + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))
print(out, w, h, "frame", X1 - X0, Y1 - Y0, "base", fo.BX - X0, fo.BY - Y0)
