"""Voxelise the split mariner .blend (body / anchor / lantern) at 1/168 u: surface samples coloured from the texture,
interior filled by flooding the outside. Saves build/mockups/mariner_grid/mariner_vox.npz (occ, rgb (linear), mat, part, origin).
blender -b --python voxelise_split.py -- <.blend> [height_vox=302]"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; src = a[0]; HV = float(a[1]) if len(a) > 1 else 302.0
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(REPO, "build", "mockups", "mariner_grid", "mariner_vox.npz")
bpy.ops.wm.open_mainfile(filepath=src)
PART = {"body": 1, "anchor": 2, "lantern": 3}
pts_all, col_all, part_all = [], [], []
rng = np.random.default_rng(7)
dg = bpy.context.evaluated_depsgraph_get()
zmin = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices)
for name, pid in PART.items():
    o = bpy.data.objects[name]; me = o.data; me.calc_loop_triangles()
    mw = np.array(o.matrix_world)
    vco = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", vco); vco = vco.reshape(-1, 3)
    vco = (np.c_[vco, np.ones(len(vco))] @ mw.T)[:, :3]
    uvl = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
    nt = len(me.loop_triangles)
    tl = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tv = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    img = None
    for m in me.materials:
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None: img = nd.image
    W, H = img.size; tex = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]
    A = vco[tv[:, 0]] * HV; B = vco[tv[:, 1]] * HV; C = vco[tv[:, 2]] * HV
    area = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
    ns = np.maximum(1, np.ceil(area * 10).astype(int))
    ti = np.repeat(np.arange(nt), ns)
    r1 = np.sqrt(rng.random(len(ti))); r2 = rng.random(len(ti))
    w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
    # include the triangle corners and edge midpoints so thin parts are never missed
    P = A[ti] * w0[:, None] + B[ti] * w1[:, None] + C[ti] * w2[:, None]
    UV = uvl[tl[ti, 0]] * w0[:, None] + uvl[tl[ti, 1]] * w1[:, None] + uvl[tl[ti, 2]] * w2[:, None]
    Pc = np.r_[A, B, C, (A + B) / 2, (B + C) / 2, (C + A) / 2]
    UVc = np.r_[uvl[tl[:, 0]], uvl[tl[:, 1]], uvl[tl[:, 2]], (uvl[tl[:, 0]] + uvl[tl[:, 1]]) / 2, (uvl[tl[:, 1]] + uvl[tl[:, 2]]) / 2, (uvl[tl[:, 2]] + uvl[tl[:, 0]]) / 2]
    P = np.r_[P, Pc]; UV = np.r_[UV, UVc]
    col = tex[np.clip((UV[:, 1] * H).astype(int), 0, H - 1), np.clip((UV[:, 0] * W).astype(int), 0, W - 1)]
    pts_all.append(P); col_all.append(col); part_all.append(np.full(len(P), pid, np.uint8))
    print(name, "tris", nt, "samples", len(P))
P = np.concatenate(pts_all); COL = np.concatenate(col_all); PT = np.concatenate(part_all)
P[:, 2] -= zmin * HV                                     # feet on z = 0
lo = np.floor(P.min(0)) - 2; hi = np.ceil(P.max(0)) + 2
shape = (hi - lo).astype(int) + 1
idx = np.floor(P - lo).astype(int)
flat = np.ravel_multi_index(idx.T, shape)
# per voxel: mean colour of its samples, part = majority (props win ties so they stay whole)
n = np.prod(shape)
cnt = np.bincount(flat, minlength=n).astype(np.float32)
rgb = np.stack([np.bincount(flat, COL[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1)[:, None]
pv = np.zeros((n, 4), np.float32)
for pid in (1, 2, 3): pv[:, pid] = np.bincount(flat, (PT == pid).astype(np.float32), minlength=n)
pv[:, 2:] *= 1.5
part = pv.argmax(1).astype(np.uint8)
shell = (cnt > 0).reshape(shape); rgb = rgb.reshape(tuple(shape) + (3,)); part = part.reshape(shape)
# lantern: drop the sliver of coat edge that came along with it (keep a slab round the lantern's own centre line)
I, J, Kk = np.nonzero(shell & (part == 3))
r_, g_, b_ = rgb[I, J, Kk, 0], rgb[I, J, Kk, 1], rgb[I, J, Kk, 2]
glassy = (g_ > 0.45) & (b_ > 0.40)
xc = np.median(I[glassy]) if glassy.any() else np.median(I)
far = np.abs(I - xc) > 0.058 * HV
shell[I[far], J[far], Kk[far]] = False; part[I[far], J[far], Kk[far]] = 0
print("lantern sliver voxels removed", int(far.sum()))
# coat: TRELLIS painted the lantern's green glow onto the coat; the lantern has moved, so turn that back into coat brown
I, J, Kk = np.nonzero(shell & (part == 1))
c = rgb[I, J, Kk]; r_, g_, b_ = c.T
xm = (I + lo[0]) / HV; zm = (Kk + lo[2]) / HV + zmin
glow = (r_ < 0.32) & (g_ > r_ * 1.45) & (b_ > r_ * 1.05) & (g_ > 0.12) & (xm > -0.02) & (zm > -0.40) & (zm < 0.22)
lum = c[glow].mean(1, keepdims=True)
brown = np.clip(lum * np.array([[1.25, 0.92, 0.62]]), 0, 0.42)
rgb[I[glow], J[glow], Kk[glow]] = brown
print("coat glow voxels recoloured", int(glow.sum()))
# patch the coat behind the lantern's old place (TRELLIS modelled lantern there, no coat): per z row, rebuild the
# front surface between the coat columns either side of the hole, colour copied from the coat just left of it
def vx(v): return int(round(v * HV - lo[0]))
def vz(v): return int(round((v - zmin) * HV - lo[2]))
X0, X1 = vx(0.112), vx(0.238); Z0, Z1 = vz(-0.15), vz(0.088)          # the lantern's old footprint (front view)
body_sh = shell & (part == 1)
anyb = body_sh.any(1)
yf = np.where(anyb, np.argmax(body_sh, 1), 10**6)                         # front-most body voxel per (x, z)
yb = np.where(anyb, shape[1] - 1 - np.argmax(body_sh[:, ::-1], 1), -1)
patched = 0
for k in range(Z0, Z1 + 1):
    xl = X0 - 1
    while xl > 0 and yf[xl, k] > 10**5: xl -= 1
    if yf[xl, k] > 10**5: continue
    target = int(yf[xl, k])                                              # continue the coat panel's depth sideways
    for i in range(X0, X1 + 1):
        if yf[i, k] <= target + 3: continue                             # coat already there
        if yb[i, k] <= target + 3: continue                             # no coat behind: outside the coat's edge
        back = yb[i, k]
        shell[i, target:back + 1, k] = True; part[i, target:back + 1, k] = 1; rgb[i, target + 1:back, k] = (0.05, 0.04, 0.03)
        src = max(0, xl - (i - X0) - 1)                                  # mirror the coat texture of the panel to the left
        c = rgb[src, yf[src, k], k] if yf[src, k] < 10**5 else rgb[xl, yf[xl, k], k]
        rgb[i, target, k] = c; patched += 1                               # only the new front face shows
print("coat patch columns", patched)
# fill: flood the outside from the border; whatever it cannot reach is inside
outside = np.zeros(shape, bool); outside[0] = outside[-1] = outside[:, 0] = outside[:, -1] = outside[:, :, 0] = outside[:, :, -1] = True
outside &= ~shell
while True:
    g = outside.copy()
    g[1:] |= outside[:-1]; g[:-1] |= outside[1:]; g[:, 1:] |= outside[:, :-1]; g[:, :-1] |= outside[:, 1:]; g[:, :, 1:] |= outside[:, :, :-1]; g[:, :, :-1] |= outside[:, :, 1:]
    g &= ~shell
    if g.sum() == outside.sum(): break
    outside = g
occ = ~outside
inner = occ & ~shell
# inner voxels: copy colour/part from the nearest shell voxel above-ish (only matters where they become visible: never)
rgb[inner] = (0.05, 0.04, 0.03); part[inner] = 0
for _ in range(60):                                       # inner voxels take the part of the nearest shell voxel
    un = occ & (part == 0)
    if not un.any(): break
    for ax in range(3):
        for d in (1, -1):
            nb = np.roll(part, d, ax); take = un & (nb > 0); part[take] = nb[take]; un &= ~take
part[occ & (part == 0)] = 1
# sRGB -> linear for the voxel canvas
lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4).astype(np.float32)
r, g_, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
glass = occ & (part == 3) & (g_ > 0.45) & (b > 0.40) & (g_ > r * 1.25)
mat = np.where(occ, 4, 0).astype(np.uint8); mat[glass] = 8                       # MAT_CLOTH, MAT_EMISSIVE
mat[occ & (part == 2)] = 6; mat[occ & (part == 3) & ~glass] = 6                   # anchor/lantern frame: MAT_STEEL
np.savez_compressed(OUT, occ=occ, rgb=lin, mat=mat, part=part, origin=lo, zmin=zmin, hv=HV)
print("grid", tuple(shape), "solid", int(occ.sum()), "shell", int(shell.sum()), "glass", int(glass.sum()), "saved", OUT)
