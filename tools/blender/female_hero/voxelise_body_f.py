"""Voxelise a TRELLIS body .glb (single mesh, texture colours) at a given voxel size, scaled to the hero's height.
Saves build/mockups/hero_test/body_<label>.npz (occ, rgb linear, mat, part, origin, zmin, hv).
blender -b --python tools/blender/female_hero/voxelise_body_f.py -- <glb> <vox_per_unit> <label> [height_u=1.65]
e.g. ... -- "A:/IdleRealm/reference_art/models/Female Hero.glb" 250 f250
Unlike the hero_test version this picks the image wired to the BSDF Base Color (the female body glb also carries normal and
roughness maps, and taking the last TEX_IMAGE node gave a grey body).
Skin is MAT_SKIN, the shorts (grey, low saturation, below the waist) MAT_CLOTH."""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
src, RES, label = a[0], float(a[1]), a[2]
HEIGHT_U = float(a[3]) if len(a) > 3 else 1.65
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(REPO, "build", "mockups", "female_hero", f"body_{label}.npz")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
def base_colour_image(me):
    """the image feeding Base Color, else any TEX_IMAGE (glbs here also carry normal / roughness maps)"""
    any_img = None
    for m in me.materials:
        if m is None or m.node_tree is None: continue
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None: any_img = nd.image
        for nd in m.node_tree.nodes:
            if nd.type != "BSDF_PRINCIPLED": continue
            li = nd.inputs.get("Base Color")
            for lk in (li.links if li is not None else []):
                n2 = lk.from_node
                if n2.type == "TEX_IMAGE" and n2.image is not None: return n2.image
    return any_img

rng = np.random.default_rng(7)
pts, cols = [], []
allv = []
for o in objs:
    mw = np.array(o.matrix_world); me = o.data
    v = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    allv.append((np.c_[v, np.ones(len(v))] @ mw.T)[:, :3])
allv = np.concatenate(allv); zmin = allv[:, 2].min(); zmax = allv[:, 2].max()
HV = RES * HEIGHT_U / (zmax - zmin)                      # voxels per glb unit
print("glb height", zmax - zmin, "voxels per glb unit", HV, "height voxels", (zmax - zmin) * HV)
for o in objs:
    me = o.data; me.calc_loop_triangles(); mw = np.array(o.matrix_world)
    vco = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", vco); vco = vco.reshape(-1, 3)
    vco = (np.c_[vco, np.ones(len(vco))] @ mw.T)[:, :3]
    uvl = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
    nt = len(me.loop_triangles)
    tl = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tv = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    img = base_colour_image(me)
    W, H = img.size; tex = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]
    A_ = vco[tv[:, 0]] * HV; B_ = vco[tv[:, 1]] * HV; C_ = vco[tv[:, 2]] * HV
    area = 0.5 * np.linalg.norm(np.cross(B_ - A_, C_ - A_), axis=1)
    ns = np.maximum(1, np.ceil(area * 40).astype(int)); ti = np.repeat(np.arange(nt), ns)
    r1 = np.sqrt(rng.random(len(ti))); r2 = rng.random(len(ti)); w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
    P = A_[ti] * w0[:, None] + B_[ti] * w1[:, None] + C_[ti] * w2[:, None]
    UV = uvl[tl[ti, 0]] * w0[:, None] + uvl[tl[ti, 1]] * w1[:, None] + uvl[tl[ti, 2]] * w2[:, None]
    Pc = np.r_[A_, B_, C_, (A_ + B_) / 2, (B_ + C_) / 2, (C_ + A_) / 2]
    UVc = np.r_[uvl[tl[:, 0]], uvl[tl[:, 1]], uvl[tl[:, 2]], (uvl[tl[:, 0]] + uvl[tl[:, 1]]) / 2, (uvl[tl[:, 1]] + uvl[tl[:, 2]]) / 2, (uvl[tl[:, 2]] + uvl[tl[:, 0]]) / 2]
    P = np.r_[P, Pc]; UV = np.r_[UV, UVc]
    pts.append(P); cols.append(tex[np.clip((UV[:, 1] * H).astype(int), 0, H - 1), np.clip((UV[:, 0] * W).astype(int), 0, W - 1)])
P = np.concatenate(pts); COL = np.concatenate(cols)
P[:, 2] -= zmin * HV
P[:, 0] -= (allv[:, 0].min() + allv[:, 0].max()) / 2 * HV; P[:, 1] -= (allv[:, 1].min() + allv[:, 1].max()) / 2 * HV   # centre x, y
lo = np.floor(P.min(0)) - 2; hi = np.ceil(P.max(0)) + 2
shape = (hi - lo).astype(int) + 1
flat = np.ravel_multi_index(np.floor(P - lo).astype(int).T, shape); n = int(np.prod(shape))
cnt = np.bincount(flat, minlength=n).astype(np.float32)
rgb = (np.stack([np.bincount(flat, COL[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1)[:, None]).reshape(tuple(shape) + (3,))
shell = (cnt > 0).reshape(shape)
outside = np.zeros(shape, bool); outside[0] = outside[-1] = outside[:, 0] = outside[:, -1] = outside[:, :, 0] = outside[:, :, -1] = True
outside &= ~shell
while True:
    g = outside.copy()
    g[1:] |= outside[:-1]; g[:-1] |= outside[1:]; g[:, 1:] |= outside[:, :-1]; g[:, :-1] |= outside[:, 1:]; g[:, :, 1:] |= outside[:, :, :-1]; g[:, :, :-1] |= outside[:, :, 1:]
    g &= ~shell
    if g.sum() == outside.sum(): break
    outside = g
occ = ~outside
rgb[occ & ~shell] = (0.4, 0.28, 0.22)
lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4).astype(np.float32)
r, g_, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
sat = rgb.max(-1) - rgb.min(-1)
kz = (np.arange(shape[2]) + lo[2]) / (HEIGHT_U * RES)            # height as 0..1 of the figure
grey = occ & (sat < 0.09) & (kz[None, None, :] < 0.56) & (kz[None, None, :] > 0.40)
mat = np.where(occ, 1, 0).astype(np.uint8); mat[grey] = 4          # MAT_SKIN / MAT_CLOTH (shorts)
part = np.where(occ, 1, 0).astype(np.uint8)
np.savez_compressed(OUT, occ=occ, rgb=lin, mat=mat, part=part, origin=lo, zmin=zmin, hv=HV)
print("grid", tuple(shape), "solid", int(occ.sum()), "shell", int(shell.sum()), "shorts", int(grey.sum()), "saved", OUT)
