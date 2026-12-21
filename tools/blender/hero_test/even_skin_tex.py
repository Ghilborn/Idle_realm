"""Bring the colour of a TRELLIS body's INVENTED surfaces (the back and undersides, which the single input image never saw) to the skin the
image did see, keeping each texel's own shading.
blender -b --python tools/blender/hero_test/even_skin_tex.py -- <in.glb> <out.glb> [strength=1.0] [keep_above=0.82]
Each texel's surface normal says how much of it is invented (facing away from the camera or downwards); the gain that takes the invented
skin's median colour to the seen skin's median is applied in that proportion. Cloth (pale, unsaturated) and the head are left alone."""
import bpy, sys, os, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
STR = float(a[2]) if len(a) > 2 else 1.0
KEEP = float(a[3]) if len(a) > 3 else 0.82

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
im = [i for i in bpy.data.images if i.size[0]][0]
W, H = im.size
px = np.array(im.pixels[:], np.float32).reshape(H, W, 4); rgb = px[..., :3]

nmap = np.zeros((H, W, 3), np.float32); zmap = np.full((H, W), np.nan, np.float32)
A = []
for o in objs:
    o.data.calc_loop_triangles(); n = len(o.data.vertices)
    co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co)
    no = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("normal", no)
    Mw = np.array(o.matrix_world); Rn = np.linalg.inv(Mw[:3, :3]).T
    A.append((o, (np.c_[co.reshape(-1, 3), np.ones(n)] @ Mw.T)[:, :3], no.reshape(-1, 3) @ Rn.T))
Z = np.concatenate([w for _, w, _ in A])[:, 2]; z0, z1 = Z.min(), Z.max()
for o, w, nv in A:
    uvl = o.data.uv_layers.active.data; zn = (w[:, 2] - z0) / (z1 - z0)
    for t in o.data.loop_triangles:
        uv = np.array([[uvl[l].uv[0] * (W - 1), (1 - uvl[l].uv[1]) * (H - 1)] for l in t.loops])
        i3 = list(t.vertices)
        x0, y0 = np.floor(uv.min(0)).astype(int) - 1; x1, y1 = np.ceil(uv.max(0)).astype(int) + 1
        x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, W - 1); y1 = min(y1, H - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (uv[1, 1] - uv[2, 1]) * (uv[0, 0] - uv[2, 0]) + (uv[2, 0] - uv[1, 0]) * (uv[0, 1] - uv[2, 1])
        if abs(d) < 1e-9: continue
        wa = ((uv[1, 1] - uv[2, 1]) * (gx - uv[2, 0]) + (uv[2, 0] - uv[1, 0]) * (gy - uv[2, 1])) / d
        wb = ((uv[2, 1] - uv[0, 1]) * (gx - uv[2, 0]) + (uv[0, 0] - uv[2, 0]) * (gy - uv[2, 1])) / d
        ins = (wa >= -0.03) & (wb >= -0.03) & (wa + wb <= 1.03); wc = 1 - wa - wb
        yy, xx = gy[ins], gx[ins]
        zmap[yy, xx] = wa[ins] * zn[i3[0]] + wb[ins] * zn[i3[1]] + wc[ins] * zn[i3[2]]
        nmap[yy, xx] = (wa[ins, None] * nv[i3[0]] + wb[ins, None] * nv[i3[1]] + wc[ins, None] * nv[i3[2]])

ln = np.linalg.norm(nmap, axis=2) + 1e-9; nrm = nmap / ln[..., None]
cov = ~np.isnan(zmap)
lum = rgb @ np.array([0.3, 0.6, 0.1], np.float32)
sat = rgb.max(2) - rgb.min(2)
skin = cov & (zmap < KEEP) & ~((sat < 0.10) & (lum > 0.50))                    # not the bra or the briefs
wback = np.clip((nrm[..., 1] - 0.15) / 0.5, 0, 1)                              # +y faces away from the camera (front is -y)
wdown = np.clip((-nrm[..., 2] - 0.25) / 0.5, 0, 1)                             # undersides: soles, under the arms
wi = np.maximum(wback, wdown) * (lum > 0.04)                                   # how invented a texel is
seen = skin & (nrm[..., 1] < -0.35) & (wi < 0.05)
inv = skin & (wi > 0.6)
if seen.sum() < 100 or inv.sum() < 100:
    print("not enough texels (seen %d, invented %d)" % (seen.sum(), inv.sum())); raise SystemExit
NB = 48                                                                       # per height band: the tan on the back differs from band to band
bi = np.clip((zmap * NB).astype(int), 0, NB - 1); bi[~cov] = -1
gains = np.ones((NB, 3), np.float32); have = np.zeros(NB, bool)
for k in range(NB):
    sk = seen & (bi == k); ik = inv & (bi == k)
    if sk.sum() > 300 and ik.sum() > 300:
        gains[k] = np.clip(np.median(rgb[sk], 0) / np.maximum(np.median(rgb[ik], 0), 1e-4), 0.6, 2.0); have[k] = True
if have.sum() < 4:
    print("not enough bands (%d)" % have.sum()); raise SystemExit
x = np.arange(NB)
for c in range(3): gains[:, c] = np.interp(x, x[have], gains[have, c])        # fill the bands with too few texels
ker = np.hanning(9); ker /= ker.sum()
for c in range(3): gains[:, c] = np.convolve(np.pad(gains[:, c], 4, mode="edge"), ker, "valid")
print("band gains: feet %.2f, knee %.2f, hip %.2f, waist %.2f, chest %.2f, shoulder %.2f"
      % (gains[2, 0], gains[14, 0], gains[26, 0], gains[31, 0], gains[36, 0], gains[40, 0]))
print("overall gain %.2f %.2f %.2f over %.1f%% of texels" % (*gains.mean(0), 100.0 * inv.mean()))
gmap = gains[np.clip(bi, 0, NB - 1)]
g = 1 + (STR * wi * skin)[..., None] * (gmap - 1)
rgb[:] = np.clip(rgb * g, 0, 1)
px[..., :3] = rgb; im.pixels = px.ravel().tolist()

tmp = os.path.join(os.path.dirname(out), "_even_tex.png")
im.filepath_raw = tmp; im.file_format = "PNG"; im.save(); im.source = "FILE"; im.filepath = tmp; im.reload()
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True); os.remove(tmp)
print("exported", out)
