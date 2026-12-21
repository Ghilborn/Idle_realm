"""Reshape a TRELLIS body glb so its SIDE silhouette follows a side-view reference image (TRELLIS cannot use a side image as a view: it has no camera poses).
Per height slice, the glb's front/back extents (y) are remapped to the reference silhouette's, smoothed and limited. UVs/textures are kept.
blender -b --python tools/blender/hero_test/reshape_profile.py -- <in.glb> <side_ref.png|webp> <out.glb> [strength=1.0]
Reference: figure facing RIGHT, plain white background, feet to crown = glb height 1.0 (feet z -0.5)."""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, ref, out = a[0], a[1], a[2]; STR = float(a[3]) if len(a) > 3 else 1.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
img = bpy.data.images.load(ref); W, H = img.size; px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[::-1]       # row 0 = top
m = (px[..., 3] > 0.5) if px[..., 3].min() < 0.5 else (px[..., :3].min(2) < 0.965)      # transparent background (alpha) or plain white
ys, xs = np.nonzero(m); y0, y1 = ys.min(), ys.max(); ppu = (y1 - y0 + 1)                                              # pixels per glb unit (height = 1)
NS = 160; zs = np.linspace(-0.5, 0.5, NS + 1); zc = (zs[:-1] + zs[1:]) / 2
rf = np.full(NS, np.nan); rb = np.full(NS, np.nan)                                                                      # reference front/back extent in x_img
for i in range(NS):
    r0 = int(y1 - (zs[i + 1] + 0.5) * ppu); r1 = int(y1 - (zs[i] + 0.5) * ppu); band = m[max(r0, 0):max(r1, r0 + 1)]
    cols = np.nonzero(band.any(0))[0]
    if len(cols): rb[i], rf[i] = cols.min(), cols.max()
# mesh extents per slice (world coords after import: x right, -y front, z up)
V = []; 
for o in objs:
    n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); V.append((np.c_[co, np.ones(n)] @ M.T)[:, :3])
P = np.concatenate(V); z0 = P[:, 2].min(); hz = P[:, 2].max() - z0; P[:, 2] = (P[:, 2] - z0) / hz - 0.5                  # normalise height to 1, feet -0.5
mf = np.full(NS, np.nan); mb = np.full(NS, np.nan)                                                                      # mesh front (-y) / back (+y) extents in y
for i in range(NS):
    s = P[(P[:, 2] >= zs[i]) & (P[:, 2] < zs[i + 1])]
    if len(s): mf[i], mb[i] = s[:, 1].min(), s[:, 1].max()
def fill(v):
    ok = ~np.isnan(v); return np.interp(np.arange(len(v)), np.nonzero(ok)[0], v[ok])
def smooth(v, k=4):
    p = np.pad(v, k, mode="edge"); w = np.hanning(2 * k + 1); return np.convolve(p, w / w.sum(), "valid")
rf, rb, mf, mb = smooth(fill(rf)), smooth(fill(rb)), smooth(fill(mf)), smooth(fill(mb))
# align the references: put the reference's ankle-level centre on the mesh's (z -0.45..-0.40)
ank = (zc > -0.34) & (zc < -0.24); rcx = ((rf + rb) / 2)[ank].mean() / ppu; mcy = -((mf + mb) / 2)[ank].mean()          # reference x/ppu (front +) vs mesh -y (front +)
tf = (rf / ppu - rcx) + mcy; tb = (rb / ppu - rcx) + mcy                                                               # target front/back in "front-positive" units
sf, sb = -mf, -mb                                                                                                       # mesh front/back in front-positive units
depth_s = sf - sb; depth_t = tf - tb; ratio = np.clip(depth_t / np.maximum(depth_s, 1e-4), float(os.environ.get("RESHAPE_LO", 0.75)), 1.35)   # RESHAPE_LO=0.55 lets a bulge shrink more
# keep the back-front mapping but limit the stretch: new extents = centre +- ratio*depth/2 around the TARGET centre
cen_t = (smooth(rf / ppu - rcx + mcy) + smooth(rb / ppu - rcx + mcy)) / 2; cen_s = (sf + sb) / 2
fade = np.clip((zc + 0.42) / 0.12, 0, 1)                                  # leave the feet alone (toes make the reference 'centre' meaningless)
newc = cen_s + STR * fade * (cen_t - cen_s); newd = depth_s * (1 + STR * fade * (ratio - 1))
nf, nb = newc + newd / 2, newc - newd / 2
print("slice error front/back (mean abs, units): before %.4f/%.4f" % (np.abs(sf - tf)[zc > -0.4].mean(), np.abs(sb - tb)[zc > -0.4].mean()))
print("mean depth src %.3f tgt %.3f ratio %.2f  centre shift max %.3f" % (depth_s.mean(), depth_t.mean(), ratio.mean(), np.abs(newc - cen_s).max()))
print('after %.4f/%.4f' % (np.abs(nf - tf)[zc > -0.4].mean(), np.abs(nb - tb)[zc > -0.4].mean()))
for o in objs:
    me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); Mi = np.linalg.inv(M); w = (np.c_[co, np.ones(n)] @ M.T)[:, :3]
    zn = (w[:, 2] - z0) / hz - 0.5; idx = np.clip(((zn + 0.5) * NS).astype(int), 0, NS - 1)
    u = np.clip((-w[:, 1] - sb[idx]) / np.maximum(sf[idx] - sb[idx], 1e-4), -0.3, 1.3)                                   # 0 back .. 1 front, in the mesh's own slice
    w[:, 1] = -(nb[idx] + u * (nf[idx] - nb[idx]))
    co2 = (np.c_[w, np.ones(n)] @ Mi.T)[:, :3].astype(np.float32); me.vertices.foreach_set("co", co2.ravel()); me.update()
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)
