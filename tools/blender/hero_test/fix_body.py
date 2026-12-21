"""Repaint the invented dark back/sides of a voxel body from its own front colours, and split the shorts by the FRONT silhouette
(every voxel in a column whose front surface is the grey shorts). body_<label>.npz -> body_<label>_fix.npz
blender -b --python tools/blender/hero_test/fix_body.py -- <label>   (e.g. v250)"""
import bpy, sys, os, numpy as np
A_ = sys.argv[sys.argv.index("--") + 1:]; label = A_[0]; REPAINT = "--norepaint" not in A_      # --norepaint: only split the shorts (body already has a shaded back)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(REPO, "build", "mockups", "hero_test")
d = np.load(os.path.join(D, f"body_{label}.npz")); occ = d["occ"]; lin = d["rgb"].copy(); org = d["origin"]
nx, ny, nz = occ.shape
srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - 0.055)
anyc = occ.any(1)
yf = np.where(anyc, np.argmax(occ, 1), 0); yb = np.where(anyc, ny - 1 - np.argmax(occ[:, ::-1], 1), 0)   # front (-y) and back surface per column
ii, kk = np.meshgrid(np.arange(nx), np.arange(nz), indexing="ij")
front = srgb[ii, yf, kk]                                   # (nx, nz, 3) colour of the front surface
lum = front.mean(-1); sat = front.max(-1) - front.min(-1)
zf = (kk + org[2]) / (nz * 0.97)                           # rough height fraction of the figure
ztot = occ.any((0, 1)).nonzero()[0].max() + 1
zf = (kk + org[2]) / ztot
shorts_col = anyc & (sat < 0.10) & (zf > 0.40) & (zf < 0.58) & (lum > 0.25)
# the front grey must be the waist band or hem: keep only the largest z-run per x-column band by closing small gaps
print("shorts columns", int(shorts_col.sum()))
skin_col = anyc & ~shorts_col
def blur(img, w, r):                                       # masked box blur over (x, z), normalised by the mask
    def box(a, ax):
        c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)]), axis=ax)
        n = a.shape[ax]; sl = lambda s: tuple(s if i == ax else slice(None) for i in range(a.ndim))
        return c[sl(slice(2 * r + 1, 2 * r + 1 + n))] - c[sl(slice(0, n))]
    num = box(box(img * w[..., None], 0), 1); den = box(box(w, 0), 1)
    return num / np.maximum(den, 1e-6)[..., None], den
W = skin_col.astype(np.float32); sm_skin, _ = blur(front, W, 10)
Ws = shorts_col.astype(np.float32); sm_short, _ = blur(front, Ws, 6)
# which voxels to repaint: the back half of every column (invented side), plus anything under a very dark texel
mid = (yf + yb) / 2.0
J = np.arange(ny)[None, :, None]
back_half = occ & (J > mid[:, None, :] - 0.5) & REPAINT
col_short = shorts_col[:, None, :] & occ
new = srgb.copy()
for sel, src in ((back_half & ~col_short, sm_skin), (back_half & col_short, sm_short)):
    ix, iy, iz = np.nonzero(sel); new[ix, iy, iz] = src[ix, iz]
# thin parts (arms, fingers) have no skin neighbour in a column only at the very ends: leave the original there
ix, iy, iz = np.nonzero(back_half & ~col_short & (W[:, None, :] == 0).repeat(ny, 1)); 
# keep a little of the original shading so the back is not flat
mix = 0.35
new = np.where(back_half[..., None], mix * srgb + (1 - mix) * new, new)
mat = np.where(occ, 1, 0).astype(np.uint8); mat[col_short] = 4          # MAT_SKIN / MAT_CLOTH
mat[occ & ~shorts_col[:, None, :] & (zf[:, None, :] > 0)] = np.where(mat[occ & ~shorts_col[:, None, :] & (zf[:, None, :] > 0)] == 4, 1, 1)
fixed = np.where(new <= 0.04045, new / 12.92, ((new + 0.055) / 1.055) ** 2.4).astype(np.float32)
np.savez_compressed(os.path.join(D, f"body_{label}_fix.npz"), occ=occ, rgb=fixed, mat=mat, part=d["part"], origin=org, zmin=d["zmin"], hv=d["hv"])
print("saved", label, "repainted", int(back_half.sum()), "shorts voxels", int(col_short.sum()))
