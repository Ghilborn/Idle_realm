"""Orthographic projections of the voxelised crouching wendigo with a voxel-index grid (tick every 20, bold every 100),
to measure joints. blender -b --python tools/blender/desert_boss/grid_wendigo_crouch.py -- <out dir> [npz]"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]
d = np.load(a[1] if len(a) > 1 else "A:/IdleRealm/.claude/worktrees/test-suite-audit-1864d7/build/mockups/wendigo_crouch_grid/wendigo_crouch_vox.npz")
occ = d["occ"]; rgb = np.clip(d["rgb"], 0, 1) ** (1 / 2.2); nx, ny, nz = occ.shape
S = 2
def save(img, name):                                   # img (h, w, 3) top row first
    h, w, _ = img.shape
    im = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = img[::-1]
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = os.path.join(out, name + ".png"); im.file_format = "PNG"; im.save()
def proj(axis, from_max, hname, vname, hs, vs, name):
    o = np.moveaxis(occ, axis, -1); c = np.moveaxis(rgb, axis, 2)               # (h, v, depth)
    if axis == 0: o = occ.transpose(1, 2, 0); c = rgb.transpose(1, 2, 0, 3)
    elif axis == 1: o = occ.transpose(0, 2, 1); c = rgb.transpose(0, 2, 1, 3)
    else: o = occ; c = rgb
    D = o.shape[2]; idx = np.arange(D)
    first = np.where(o.any(2), (D - 1 - np.argmax(o[:, :, ::-1], 2)) if from_max else np.argmax(o, 2), 0)
    hit = o.any(2)
    img = np.take_along_axis(c, first[:, :, None, None], 2)[:, :, 0]
    img = np.where(hit[..., None], img, 0.12)
    H, V = img.shape[:2]
    big = np.repeat(np.repeat(img, S, 0), S, 1).transpose(1, 0, 2)[::-1]       # rows = v (top = high), cols = h
    for t in range(0, H, 20):
        big[:, t * S] = (0.9, 0.9, 0.2) if t % 100 == 0 else (0.35, 0.35, 0.1)
    for t in range(0, V, 20):
        big[big.shape[0] - 1 - t * S, :] = (0.9, 0.9, 0.2) if t % 100 == 0 else (0.35, 0.35, 0.1)
    save(big, name)
proj(1, False, "x", "z", 0, 0, "g_front")   # looks along +y from the front: min-y first; h = x, v = z
proj(0, False, "y", "z", 0, 0, "g_side")    # h = y, v = z, min-x first
# top: h = x, v = y (top of image = high y = back), highest z first
o = occ; c = rgb; hit = o.any(2); first = nz - 1 - np.argmax(o[:, :, ::-1], 2)
img = np.take_along_axis(c, first[:, :, None, None], 2)[:, :, 0]; img = np.where(hit[..., None], img, 0.12)
big = np.repeat(np.repeat(img, S, 0), S, 1).transpose(1, 0, 2)[::-1]
for t in range(0, nx, 20): big[:, t * S] = (0.9, 0.9, 0.2) if t % 100 == 0 else (0.35, 0.35, 0.1)
for t in range(0, ny, 20): big[big.shape[0] - 1 - t * S, :] = (0.9, 0.9, 0.2) if t % 100 == 0 else (0.35, 0.35, 0.1)
save(big, "g_top")
print("shape", occ.shape)
