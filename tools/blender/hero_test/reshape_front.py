"""Reshape a body glb so its FRONT silhouette follows a front-view reference image (depth is left alone; see reshape_profile.py for the side).
blender -b --python tools/blender/hero_test/reshape_front.py -- <in.glb> <front_ref.png> <out.glb> [strength=1.0] [overlay.png]
Each image row's silhouette runs (arm | torso | arm, the two legs, ...) are matched to the reference's runs BY COUNT, and x is remapped
piecewise-linearly between the matched run edges, so a limb maps to that limb and the torso to the torso. Edge curves are smoothed along z
inside each band of constant run count and the displacement fades out at a band's ends; a row whose run counts differ is left untouched.
Reference: figure facing the camera, whole body in frame, plain white or transparent background."""
import bpy, sys, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, ref, out = a[0], a[1], a[2]
STR = float(a[3]) if len(a) > 3 else 1.0
OV = a[4] if len(a) > 4 else ""

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]

# ---- reference mask ----------------------------------------------------------------
img = bpy.data.images.load(ref); W, H = img.size
px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[::-1]                      # row 0 = top
R = (px[..., 3] > 0.5) if px[..., 3].min() < 0.5 else (px[..., :3].min(2) < 0.965)   # transparent or plain-white background

def body_rows(m, f=0.02):                                                            # top/bottom row of the figure, ignoring specks
    c = m.sum(1); k = np.nonzero(c >= f * c.max())[0]; return int(k.min()), int(k.max())

r0, r1 = body_rows(R); ppu = r1 - r0 + 1                                             # pixels per body height
crc = float(np.average(np.arange(W), weights=R[r0:r1 + 1].sum(0) + 1e-9))      # centre of mass, not the extremes: a speck must not move it

# ---- mesh front silhouette ---------------------------------------------------------
P = []
for o in objs:
    o.data.calc_loop_triangles()
    n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co)
    Mw = np.array(o.matrix_world); P.append((o, (np.c_[co.reshape(-1, 3), np.ones(n)] @ Mw.T)[:, :3]))
A = np.concatenate([w for _, w in P])
xmin, xmax, zmin, zmax = A[:, 0].min(), A[:, 0].max(), A[:, 2].min(), A[:, 2].max()
RES = ppu / (zmax - zmin)                                                            # mesh raster at about the reference's resolution
IW = int((xmax - xmin) * RES) + 4; IH = int((zmax - zmin) * RES) + 4

def raster():
    S = np.zeros((IH + 2, IW + 2), bool)                                             # last row/col stay empty: they are the out-of-range sentinel
    for o, w in P:
        for t in o.data.loop_triangles:
            v = w[list(t.vertices)]
            q = np.c_[(v[:, 0] - xmin) * RES + 1, (zmax - v[:, 2]) * RES + 1]
            x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
            x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, IW); y1 = min(y1, IH)
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
            if abs(d) < 1e-9: continue
            aa = ((q[1, 1] - q[2, 1]) * (gx - q[2, 0]) + (q[2, 0] - q[1, 0]) * (gy - q[2, 1])) / d
            bb = ((q[2, 1] - q[0, 1]) * (gx - q[2, 0]) + (q[0, 0] - q[2, 0]) * (gy - q[2, 1])) / d
            ins = (aa >= -0.02) & (bb >= -0.02) & (aa + bb <= 1.02)
            S[gy[ins], gx[ins]] = True
    return S

S = raster()
m0, m1 = body_rows(S)
cmc = float(np.average(np.arange(S.shape[1]), weights=S[m0:m1 + 1].sum(0) + 1e-9))
k = (m1 - m0) / float(r1 - r0)                                                       # mesh pixels per reference pixel

ri = np.round(m0 + (np.arange(H) - r0) * k).astype(int); ri[(ri < 0) | (ri > IH)] = IH + 1
ci = np.round(cmc + (np.arange(W) - crc) * k).astype(int); ci[(ci < 0) | (ci > IW)] = IW + 1

def to_ref(S):                                                                        # the mesh silhouette in the reference's pixel grid
    return S[ri[:, None], ci[None, :]]

Sm = to_ref(S)
best = (0, -1)                                                                        # sideways alignment: the shift with the most overlap
R4 = R[::4, ::4]; S4 = Sm[::4, ::4]
for d in range(-int(0.15 * ppu) // 4, int(0.15 * ppu) // 4 + 1):
    ov = int((np.roll(S4, d, axis=1) & R4).sum())
    if ov > best[1]: best = (d, ov)
dx = best[0] * 4
Sm = np.roll(Sm, dx, axis=1); before = Sm.copy()

# ---- match the runs of each row ----------------------------------------------------
MINW = max(3, int(0.012 * ppu))

def runs(row):
    d = np.diff(np.r_[0, row.astype(np.int8), 0])
    s = np.nonzero(d == 1)[0]; e = np.nonzero(d == -1)[0] - 1
    keep = (e - s + 1) >= MINW; return s[keep].astype(float), e[keep].astype(float)

rowsinfo = {}
for r in range(r0, r1 + 1):
    ms, me_ = runs(Sm[r]); rs, re_ = runs(R[r])
    if len(ms) and len(ms) == len(rs):
        rowsinfo[r] = (np.ravel(np.c_[ms, me_]), np.ravel(np.c_[rs, re_]))
print("rows %d, matched %d (%.0f%%)" % (ppu, len(rowsinfo), 100.0 * len(rowsinfo) / ppu))

maps = {}; rr = sorted(rowsinfo); i = 0
while i < len(rr):
    j = i
    while j + 1 < len(rr) and rr[j + 1] == rr[j] + 1 and len(rowsinfo[rr[j + 1]][0]) == len(rowsinfo[rr[i]][0]): j += 1
    band = rr[i:j + 1]
    if len(band) >= 8:
        Km = np.array([rowsinfo[r][0] for r in band]); Kr = np.array([rowsinfo[r][1] for r in band])
        w = min(21, ((len(band) // 2) * 2) - 1)
        if w >= 3:
            ker = np.hanning(w); ker /= ker.sum()
            sm = lambda v: np.convolve(np.pad(v, w // 2, mode="edge"), ker, "valid")
            Km = np.apply_along_axis(sm, 0, Km); Kr = np.apply_along_axis(sm, 0, Kr)
        tap = max(2, min(15, len(band) // 4))
        for n_, r in enumerate(band):
            maps[r] = (Km[n_], Kr[n_], STR * min(min(n_, len(band) - 1 - n_) / float(tap), 1.0))
    i = j + 1
print("bands applied to %d rows" % len(maps))

# ---- remap x -----------------------------------------------------------------------
for o, w in P:
    colm = (w[:, 0] - xmin) * RES + 1; rowm = (zmax - w[:, 2]) * RES + 1
    cref = crc + dx + (colm - cmc) / k
    rref = np.clip(np.round(r0 + (rowm - m0) / k).astype(int), r0, r1)
    new = cref.copy()
    for r, (km, kr, g) in maps.items():
        sel = rref == r
        if not sel.any(): continue
        kmx = np.r_[km[0] - 1e4, km, km[-1] + 1e4]; krx = np.r_[kr[0] - 1e4, kr, kr[-1] + 1e4]
        kmx = np.maximum.accumulate(kmx) + np.arange(len(kmx)) * 1e-6                 # np.interp needs strictly increasing knots
        mapped = np.interp(cref[sel], kmx, krx)
        new[sel] = cref[sel] + g * (mapped - cref[sel])
    w[:, 0] = xmin + (cmc + (new - crc - dx) * k - 1) / RES
    me = o.data; n = len(me.vertices); Mw = np.array(o.matrix_world); Mi = np.linalg.inv(Mw)
    me.vertices.foreach_set("co", (np.c_[w, np.ones(n)] @ Mi.T)[:, :3].astype(np.float32).ravel()); me.update()

after = np.roll(to_ref(raster()), dx, axis=1)
f = lambda S: (100.0 * (S ^ R).sum() / R.sum())
print("silhouette mismatch: before %.1f%% of the figure, after %.1f%%" % (f(before), f(after)))
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)

if OV:                                                                                 # blue = reference only, red = mesh only, purple = both
    o3 = np.ones((H, 2 * W, 3), np.float32)
    for p, S in ((0, before), (1, after)):
        t = o3[:, p * W:(p + 1) * W]; t[R & ~S] = (0.2, 0.3, 1.0); t[S & ~R] = (1.0, 0.2, 0.2); t[S & R] = (0.75, 0.55, 0.85)
    im = bpy.data.images.new("ov", 2 * W, H)
    im.pixels = np.dstack([o3[::-1], np.ones((H, 2 * W, 1), np.float32)]).ravel().tolist()
    im.filepath_raw = OV; im.file_format = "PNG"; im.save(); print("overlay", OV)
