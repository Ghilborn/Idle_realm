"""Voxelise clothes_fit.glb (one object per piece) on the SAME grid scale and origin frame as a body voxelised by voxelise_body.py.
Shell only (garments are thin). part ids: 1 hair 2 shirt 3 trousers 4 belt 5 boots 6 cuffs. Saves build/mockups/hero_test/clothes_<label>.npz
blender -b --python tools/blender/hero_test/voxelise_clothes.py -- <clothes_fit.glb> <body.glb> <body_label e.g. n250>"""
import bpy, sys, os, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; cloth, bodyglb, label = a[:3]
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(REPO, "build", "mockups", "hero_test")
ref = np.load(os.path.join(D, f"body_{label}.npz")); HV = float(ref["hv"]); zmin = float(ref["zmin"])
PART = {"hair": 1, "shirt": 2, "trousers": 3, "belt": 4, "boot_l": 5, "boot_r": 5, "cuff_l": 6, "cuff_r": 6}
def meshes(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]
def world_verts(o):
    v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    return (np.c_[v, np.ones(len(v))] @ np.array(o.matrix_world).T)[:, :3]
bv = np.concatenate([world_verts(o) for o in meshes(bodyglb)]); centre = np.array([(bv[:, 0].min() + bv[:, 0].max()) / 2, (bv[:, 1].min() + bv[:, 1].max()) / 2, 0.0])
rng = np.random.default_rng(7); pts, cols, parts = [], [], []
for o in meshes(cloth):
    pid = PART.get(o.name.split(".")[0], 2); me = o.data; me.calc_loop_triangles()
    vco = world_verts(o)
    uvl = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
    nt = len(me.loop_triangles); tl = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tv = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    img = next(nd.image for m in me.materials for nd in m.node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image is not None)
    W, H = img.size; tex = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]
    A_ = (vco[tv[:, 0]] - centre) * HV; B_ = (vco[tv[:, 1]] - centre) * HV; C_ = (vco[tv[:, 2]] - centre) * HV
    area = 0.5 * np.linalg.norm(np.cross(B_ - A_, C_ - A_), axis=1); ns = np.maximum(1, np.ceil(area * 40).astype(int)); ti = np.repeat(np.arange(nt), ns)
    r1 = np.sqrt(rng.random(len(ti))); r2 = rng.random(len(ti)); w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
    P = A_[ti] * w0[:, None] + B_[ti] * w1[:, None] + C_[ti] * w2[:, None]
    UV = uvl[tl[ti, 0]] * w0[:, None] + uvl[tl[ti, 1]] * w1[:, None] + uvl[tl[ti, 2]] * w2[:, None]
    pts.append(P); cols.append(tex[np.clip((UV[:, 1] * H).astype(int), 0, H - 1), np.clip((UV[:, 0] * W).astype(int), 0, W - 1)]); parts.append(np.full(len(P), pid, np.uint8))
    print("piece", o.name, "tris", nt, "samples", len(P))
P = np.concatenate(pts); COL = np.concatenate(cols); PT = np.concatenate(parts)
P[:, 2] -= zmin * HV
lo = np.floor(P.min(0)) - 1; hi = np.ceil(P.max(0)) + 1; shape = (hi - lo).astype(int) + 1
flat = np.ravel_multi_index(np.floor(P - lo).astype(int).T, shape); n = int(np.prod(shape))
cnt = np.bincount(flat, minlength=n).astype(np.float32)
rgb = (np.stack([np.bincount(flat, COL[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1)[:, None]).reshape(tuple(shape) + (3,))
pv = np.stack([np.bincount(flat, (PT == p).astype(np.float32), minlength=n) for p in range(7)], 1); part = pv.argmax(1).astype(np.uint8).reshape(shape)
occ = (cnt > 0).reshape(shape)
lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4).astype(np.float32)
MATS = np.array([0, 2, 4, 4, 5, 5, 5], np.uint8)       # hair, shirt/trousers cloth, belt/boots/cuffs leather
mat = np.where(occ, MATS[part], 0).astype(np.uint8)
np.savez_compressed(os.path.join(D, f"clothes_{label}.npz"), occ=occ, rgb=lin, mat=mat, part=part, origin=lo, zmin=zmin, hv=HV)
print("grid", tuple(shape), "voxels", int(occ.sum()))
