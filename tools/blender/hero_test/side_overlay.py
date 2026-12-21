"""Overlay a glb's side silhouette (red) on a side-view reference image (blue) to see where they differ (purple = both).
blender -b --python tools/blender/hero_test/side_overlay.py -- <in.glb> <side_ref.webp> <out.png>   (reference faces RIGHT; the glb's front is -y)"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, ref, out = a[0], a[1], a[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
img = bpy.data.images.load(ref); W, H = img.size; px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[::-1]
m = (px[..., 3] > 0.5) if px[..., 3].min() < 0.5 else (px[..., :3].min(2) < 0.965); ys, xs = np.nonzero(m); y0, y1 = ys.min(), ys.max(); ppu = y1 - y0 + 1
P = []
for o in objs:
    o.data.calc_loop_triangles(); n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    Mx = np.array(o.matrix_world); w = (np.c_[co, np.ones(n)] @ Mx.T)[:, :3]; P.append((o, w))
A = np.concatenate([w for _, w in P]); z0 = A[:, 2].min(); hz = A[:, 2].max() - z0
S = np.zeros((H, W), bool)
# mesh side silhouette: y (front = -y -> image right), z up; scale so height matches the reference's; ankle centre aligned
sc = ppu / hz; tris = []
for o, w in P:
    for t in o.data.loop_triangles: tris.append(w[list(t.vertices)])
tris = np.array(tris); zn_ = (A[:, 2] - z0) / hz - 0.5; ank = A[(zn_ > -0.34) & (zn_ < -0.24)]      # align on the shins (toes distort an ankle alignment)
rowank = np.arange(int(y1 - 0.26 * ppu), int(y1 - 0.16 * ppu)); rcx = np.mean([np.nonzero(m[r])[0].mean() for r in rowank if m[r].any()])
mcx = -(ank[:, 1].min() + ank[:, 1].max()) / 2
for t in tris:
    q = np.c_[(-t[:, 1] - mcx) * sc + rcx, y1 - (t[:, 2] - z0) * sc]
    x0, yy0 = np.floor(q.min(0)).astype(int); x1, yy1 = np.ceil(q.max(0)).astype(int)
    if x1 < 0 or x0 >= W or yy1 < 0 or yy0 >= H: continue
    gx, gy = np.meshgrid(np.arange(max(x0, 0), min(x1, W - 1) + 1), np.arange(max(yy0, 0), min(yy1, H - 1) + 1)); d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
    if abs(d) < 1e-9: continue
    a_ = ((q[1, 1] - q[2, 1]) * (gx - q[2, 0]) + (q[2, 0] - q[1, 0]) * (gy - q[2, 1])) / d; b_ = ((q[2, 1] - q[0, 1]) * (gx - q[2, 0]) + (q[0, 0] - q[2, 0]) * (gy - q[2, 1])) / d
    ins = (a_ >= -0.02) & (b_ >= -0.02) & (a_ + b_ <= 1.02); S[gy[ins], gx[ins]] = True
o3 = np.ones((H, W, 3), np.float32); o3[m & ~S] = (0.2, 0.3, 1.0); o3[S & ~m] = (1.0, 0.2, 0.2); o3[S & m] = (0.75, 0.55, 0.85)
im = bpy.data.images.new("ov", W, H); im.pixels = np.dstack([o3[::-1], np.ones((H, W, 1), np.float32)]).ravel().tolist(); im.filepath_raw = out; im.file_format = "PNG"; im.save()
print("only mesh %d only ref %d both %d px" % ((S & ~m).sum(), (m & ~S).sum(), (S & m).sum()))
