"""Make a TRELLIS body's torso left/right symmetric at the waist and hips, and tilt the head back to stand upright.
blender -b --python tools/blender/hero_test/shape_front.py -- <in.glb> <out.glb> [head_tilt_deg=0] [zlo=-0.12] [zhi=0.22]
Torso = the central x-cluster of each height slice (arms are separate clusters at the waist). Each side's distance from the body centre is rescaled to the
mean of the two sides, smoothed along z and faded at the ends of the range. Head: vertices above the neck turn about the x axis (positive = chin up)."""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src, out = a[0], a[1]
TILT = float(a[2]) if len(a) > 2 else 0.0; ZLO = float(a[3]) if len(a) > 3 else -0.12; ZHI = float(a[4]) if len(a) > 4 else 0.22
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
W = []
for o in objs:
    me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); W.append((np.c_[co, np.ones(n)] @ M.T)[:, :3].astype(np.float64))
P = np.concatenate(W); z0 = P[:, 2].min(); hz = P[:, 2].max() - z0
zn = lambda w: (w[:, 2] - z0) / hz - 0.5
head = P[zn(P) > 0.40]; xc = (head[:, 0].min() + head[:, 0].max()) / 2                                            # body centre line = head centre
NS = 120; zs = np.linspace(ZLO, ZHI, NS + 1); zc = (zs[:-1] + zs[1:]) / 2
# front silhouette: rasterise every triangle's (x, z) at RES px per unit, then per row take the run that holds the centre line (arms are separate runs at the waist)
RES = 1500; xmin = P[:, 0].min() - 0.02; ztop = P[:, 2].max()
IW = int((P[:, 0].max() - xmin + 0.04) * RES) + 2; IH = int(hz * RES) + 2; m = np.zeros((IH, IW), bool)
for o, w in zip(objs, W):
    o.data.calc_loop_triangles()
    for t in o.data.loop_triangles:
        q = np.array([[(w[i][0] - xmin) * RES, (ztop - w[i][2]) * RES] for i in t.vertices])
        x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
        if abs(d) < 1e-9: continue
        a_ = ((q[1, 1] - q[2, 1]) * (gx - q[2, 0]) + (q[2, 0] - q[1, 0]) * (gy - q[2, 1])) / d; b_ = ((q[2, 1] - q[0, 1]) * (gx - q[2, 0]) + (q[0, 0] - q[2, 0]) * (gy - q[2, 1])) / d
        ins = (a_ >= -0.02) & (b_ >= -0.02) & (a_ + b_ <= 1.02); m[np.clip(gy[ins], 0, IH - 1), np.clip(gx[ins], 0, IW - 1)] = True
hl = np.full(NS, np.nan); hr = np.full(NS, np.nan); cx = int((xc - xmin) * RES)
for i in range(NS):
    r = int((ztop - (z0 + (zc[i] + 0.5) * hz)) * RES)
    row = m[r]
    if not row[cx]: continue
    l = cx
    while l > 0 and row[l - 1]: l -= 1
    h = cx
    while h < len(row) - 1 and row[h + 1]: h += 1
    if (h - l) / RES < 0.30: hl[i], hr[i] = xmin + l / RES, xmin + h / RES      # absolute x of the left/right torso edge                                         # a merged torso+arm run is wider than a torso: skip it
xc = np.nanmean((hl + hr) / 2); hl, hr = xc - hl, hr - xc         # mirror axis = mean torso centre over the range (a vertical line)
ok = ~np.isnan(hl) & ~np.isnan(hr)
def fill(v): return np.interp(np.arange(len(v)), np.nonzero(ok)[0], v[ok])
def smooth(v, k=5): p = np.pad(v, k, mode="edge"); w = np.hanning(2 * k + 1); return np.convolve(p, w / w.sum(), "valid")
hl, hr = smooth(fill(hl)), smooth(fill(hr)); tgt = {"right": hr, "left": hl}.get(os.environ.get("MIRROR", ""), (hl + hr) / 2)      # MIRROR=right copies the +x (right in the front view) side onto the other; default = mean of both
fade = np.clip(np.minimum(zc - ZLO, ZHI - zc) / float(os.environ.get("FADE", 0.04)), 0, 1)      # FADE = height over which the effect eases in/out
kl = 1 + fade * (tgt / hl - 1); kr = 1 + fade * (tgt / hr - 1)
print("half-width L/R before: max diff %.4f mean diff %.4f; xc %.4f" % (np.abs(hl - hr).max(), np.abs(hl - hr).mean(), xc))
for o, w in zip(objs, W):
    me = o.data; n = len(me.vertices); M = np.array(o.matrix_world); Mi = np.linalg.inv(M); z = zn(w); idx = np.clip(((z - ZLO) / (ZHI - ZLO) * NS).astype(int), 0, NS - 1)
    inr = (z >= ZLO) & (z < ZHI); d = w[:, 0] - xc
    torso = inr & (d > -hl[idx] - 1e-4) & (d < hr[idx] + 1e-4)
    k = np.where(d < 0, kl[idx], kr[idx]); w[torso, 0] = xc + d[torso] * k[torso]
    if TILT:                                                                                                         # head: pivot at the neck (z .36, y of the neck column)
        hd = z > 0.36; neck = w[(z > 0.33) & (z < 0.37)]; py = neck[:, 1].mean(); pz = z0 + (0.36 + 0.5) * hz
        t = np.radians(TILT) * np.clip((z[hd] - 0.36) / 0.04, 0, 1); y = w[hd, 1] - py; zz = w[hd, 2] - pz
        w[hd, 1] = py + y * np.cos(t) - zz * np.sin(t); w[hd, 2] = pz + y * np.sin(t) + zz * np.cos(t)
    co2 = (np.c_[w, np.ones(n)] @ Mi.T)[:, :3].astype(np.float32); me.vertices.foreach_set("co", co2.ravel()); me.update()
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True); print("exported", out)
