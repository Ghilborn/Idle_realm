"""Soften the jawline of a TRELLIS body: a Taubin smooth confined to the jaw, so the mandible's hard edge and the chin's corner round off
while the head keeps its size and the rest of the figure is untouched.
blender -b --python tools/blender/hero_test/soften_jaw.py -- <in.glb> <out.glb>
The band is measured from the figure itself: the neck is the pinch below the skull, and the jaw is the lower part of the neck-to-crown span.
JAW_LO 0.05 / JAW_HI 0.28 (full strength, as fractions of that span), JAW_FADE 0.10 above and below, JAW_IT 14 passes, JAW_AMT 1.0.
glTF splits a vertex at every UV seam, so the smooth runs on welded positions and every split copy takes the same move: no seam opens up."""
import bpy, sys, os, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
LO = float(os.environ.get("JAW_LO", 0.05)); HI = float(os.environ.get("JAW_HI", 0.28))
FADE = float(os.environ.get("JAW_FADE", 0.10)); IT = int(os.environ.get("JAW_IT", 14)); AMT = float(os.environ.get("JAW_AMT", 1.0))
RES = 1400.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
P = []; E = []; base = 0
for o in objs:
    o.data.calc_loop_triangles(); n = len(o.data.vertices)
    co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co)
    Mw = np.array(o.matrix_world); P.append((o, (np.c_[co.reshape(-1, 3), np.ones(n)] @ Mw.T)[:, :3], base))
    ed = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", ed)
    E.append(ed.reshape(-1, 2) + base); base += n
A = np.concatenate([w for _, w, _ in P]); E = np.concatenate(E)

# ---- the figure's own top and bottom, then the neck: the pinch between the skull and the shoulders
z0r, z1r = A[:, 2].min(), A[:, 2].max()
H = int((z1r - z0r) * RES) + 4
rows = np.zeros(H + 2, np.int64); np.add.at(rows, ((z1r - A[:, 2]) * RES + 1).astype(int), 1)
kk = np.nonzero(rows >= 0.02 * rows.max())[0]; z1 = z1r - (kk.min() - 1) / RES; z0 = z1 - (kk.max() - kk.min()) / RES; hz = z1 - z0
NS = 200; Zh = np.linspace(z1 - 0.25 * hz, z1, NS); wid = np.zeros(NS)
for i, z in enumerate(Zh):
    m = np.abs(A[:, 2] - z) < 0.004 * hz
    wid[i] = np.ptp(-A[m, 1]) if m.sum() > 8 else np.inf
lo_ = int(0.28 * NS); im = lo_ + int(np.argmax(np.where(np.isfinite(wid[lo_:]), wid[lo_:], 0)))
zneck = Zh[lo_ + int(np.argmin(wid[lo_:im + 1]))]; head = z1 - zneck
print("head: neck at %.3f of body height, crown to neck %.3f" % ((zneck - z0) / hz, head / hz))

u = (A[:, 2] - zneck) / head                                                    # 0 at the neck, 1 at the crown
m = np.clip((u - (LO - FADE)) / FADE, 0, 1) * np.clip(((HI + FADE) - u) / FADE, 0, 1) * AMT
print("jaw band: %.3f-%.3f of the head, %d vertices at full strength, %d touched" % (LO, HI, int((m > 0.99).sum()), int((m > 0).sum())))

key = np.round(A / 1e-5).astype(np.int64)
_, inv = np.unique(key.view([("", key.dtype)] * 3).ravel(), return_inverse=True)
n = int(inv.max()) + 1
W = np.zeros((n, 3)); cnt = np.zeros(n); np.add.at(W, inv, A); np.add.at(cnt, inv, 1); W /= cnt[:, None]
mw = np.zeros(n); np.maximum.at(mw, inv, m)
ea, eb = inv[E[:, 0]], inv[E[:, 1]]
ea2 = np.r_[ea, eb]; eb2 = np.r_[eb, ea]; deg = np.maximum(np.bincount(ea2, minlength=n), 1)
for _ in range(IT):
    for lam in (0.55, -0.58):                                                   # Taubin: a shrinking pass then an unshrinking one, so the jaw softens without melting away
        s = np.zeros((n, 3)); np.add.at(s, ea2, W[eb2])
        W += (lam * mw)[:, None] * (s / deg[:, None] - W)
A2 = W[inv]
print("jaw moved by up to %.4f of body height" % (np.linalg.norm(A2 - A, axis=1).max() / hz))

for o, w, b in P:
    me = o.data; k = len(me.vertices); Mw = np.array(o.matrix_world); Mi = np.linalg.inv(Mw)
    me.vertices.foreach_set("co", (np.c_[A2[b:b + k], np.ones(k)] @ Mi.T)[:, :3].astype(np.float32).ravel()); me.update()
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)
