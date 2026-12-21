"""Repaint the near-black patches a TRELLIS texture leaves where the single input image saw nothing (backs of hands, inside arms, under limbs).
blender -b --python tools/blender/hero_test/lift_dark_tex.py -- <in.glb> <out.glb> [threshold=0.30] [keep_above=0.82]
A texel is dark if its luminance is below threshold x the median of the figure's own skin; it is then refilled from the nearest good texels
(a masked flood of colour, so the fill follows the limb it is on). Texels on the head (height above keep_above of the body) are never touched,
so eyes, brows and lips stay. Geometry and UVs are untouched."""
import bpy, sys, os, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
T = float(a[2]) if len(a) > 2 else 0.30
KEEP = float(a[3]) if len(a) > 3 else 0.82

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
im = [i for i in bpy.data.images if i.size[0]][0]
W, H = im.size
px = np.array(im.pixels[:], np.float32).reshape(H, W, 4)
rgb = px[..., :3]

# ---- each texel's height on the body, by rasterising the UV triangles -----------------
zmap = np.full((H, W), np.nan, np.float32)
A = []
for o in objs:
    o.data.calc_loop_triangles(); n = len(o.data.vertices)
    co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co)
    Mw = np.array(o.matrix_world); A.append((o, (np.c_[co.reshape(-1, 3), np.ones(n)] @ Mw.T)[:, :3]))
Z = np.concatenate([w for _, w in A])[:, 2]; z0, z1 = Z.min(), Z.max()
for o, w in A:
    uvl = o.data.uv_layers.active.data
    zn = (w[:, 2] - z0) / (z1 - z0)
    for t in o.data.loop_triangles:
        uv = np.array([[uvl[l].uv[0] * (W - 1), (1 - uvl[l].uv[1]) * (H - 1)] for l in t.loops])
        zz = zn[list(t.vertices)]
        x0, y0 = np.floor(uv.min(0)).astype(int) - 1; x1, y1 = np.ceil(uv.max(0)).astype(int) + 1
        x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, W - 1); y1 = min(y1, H - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (uv[1, 1] - uv[2, 1]) * (uv[0, 0] - uv[2, 0]) + (uv[2, 0] - uv[1, 0]) * (uv[0, 1] - uv[2, 1])
        if abs(d) < 1e-9: continue
        wa = ((uv[1, 1] - uv[2, 1]) * (gx - uv[2, 0]) + (uv[2, 0] - uv[1, 0]) * (gy - uv[2, 1])) / d
        wb = ((uv[2, 1] - uv[0, 1]) * (gx - uv[2, 0]) + (uv[0, 0] - uv[2, 0]) * (gy - uv[2, 1])) / d
        ins = (wa >= -0.03) & (wb >= -0.03) & (wa + wb <= 1.03)
        zmap[gy[ins], gx[ins]] = wa[ins] * zz[0] + wb[ins] * zz[1] + (1 - wa[ins] - wb[ins]) * zz[2]

cov = ~np.isnan(zmap)
lum = rgb @ np.array([0.3, 0.6, 0.1], np.float32)
med = float(np.median(lum[cov & (zmap < KEEP)]))
bad = cov & (zmap < KEEP) & (lum < T * med)
good = cov & ~bad & (lum >= T * med)
print("texels: covered %.1f%%, repainted %.2f%% (median skin %.3f, cut %.3f)" % (100.0 * cov.mean(), 100.0 * bad.mean(), med, T * med))

# ---- flood the good colour into the dark patches ---------------------------------------
s = 4; h, w = H // s, W // s
v = good.reshape(h, s, w, s).sum((1, 3)).astype(np.float32)
c = (rgb * good[..., None]).reshape(h, s, w, s, 3).sum((1, 3))
k = v > 0; col = np.zeros((h, w, 3), np.float32); col[k] = c[k] / v[k, None]
for _ in range(80):
    if k.all(): break
    acc = np.zeros_like(col); cnt = np.zeros((h, w), np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        acc += np.roll(np.roll(col * k[..., None], dy, 0), dx, 1); cnt += np.roll(np.roll(k.astype(np.float32), dy, 0), dx, 1)
    f = (~k) & (cnt > 0); col[f] = acc[f] / cnt[f, None]; k |= cnt > 0
for _ in range(3):                                                                    # soften, so the fill has no blocky edges
    acc = col.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): acc += np.roll(np.roll(col, dy, 0), dx, 1)
    col = acc / 5.0
fill = np.repeat(np.repeat(col, s, 0), s, 1)[:H, :W]
rgb[bad] = fill[bad]
px[..., :3] = rgb
im.pixels = px.ravel().tolist()

tmp = os.path.join(os.path.dirname(out), "_lifted_tex.png")
im.filepath_raw = tmp; im.file_format = "PNG"; im.save()
im.source = "FILE"; im.filepath = tmp; im.reload()
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
os.remove(tmp)
print("exported", out)
