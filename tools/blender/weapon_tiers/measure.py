"""Measure the four tiers of a reference sheet (reference_art/weapons/tiers): the black outline's left and right edge, row by
row, from each figure's middle line, in 1/2000 of the sheet's width. Also a close-up of each figure.

    blender -b --factory-startup --python tools/blender/weapon_tiers/measure.py -- <sheet.png> <close-up.png> <x0,x1,middle> x4
"""
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
im = bpy.data.images.load(a[0])
w, h = im.size
p = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3]
k = w / 2000
H = int(h / k)
p = p[(np.arange(H) * k).astype(int)][:, (np.arange(2000) * k).astype(int)]
lum = p @ np.array([0.3, 0.59, 0.11])
tiles = []
for t, spec in enumerate(a[2:], 1):
    x0, x1, cx = map(int, spec.split(","))
    d = lum[:, x0:x1] < 0.19
    rows = [y for y in range(125, H - 10) if d[y].sum() > 1]
    top, end = rows[0], rows[-1]
    out = []
    for y in range(top, end + 1, 10):
        q = np.where(d[max(top, y - 1):y + 2].any(0))[0]
        if len(q) and (y < top + 560 or (y - top) % 40 == 0):
            out.append(f"{y}:{q[0] + x0 - cx},{q[-1] + x0 - cx}")
    print("TIER", t, "rows", top, end, " ".join(out))
    tiles.append(p[top - 5:top + 545, x0:x1])
hh, ww = 550, max(t.shape[1] for t in tiles)
s = np.zeros((hh, ww * len(tiles), 4), np.float32)
s[..., 3] = 1
for i, t in enumerate(tiles):
    s[:t.shape[0], i * ww:i * ww + t.shape[1], :3] = t
out = bpy.data.images.new("o", s.shape[1], hh)
out.pixels = s[::-1].ravel()
out.filepath_raw, out.file_format = a[1], "PNG"
out.save()
