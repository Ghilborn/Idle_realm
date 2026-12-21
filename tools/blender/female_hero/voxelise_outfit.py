"""Voxelise a fitted outfit glb (one object per piece) onto the SAME grid frame as a body from voxelise_body_f.py.
blender -b --python tools/blender/female_hero/voxelise_outfit.py -- <fit.glb> <body.glb> <body label e.g. f500> <out label>

Neither outfit glb carries garment colours (the plain one is untextured, the split one holds flat per-part ID colours, a
segmentation mask), so colour does NOT come from the mesh. Each piece gets:
  part  1 hair 2 shirt 3 trousers 4 belt 5 boots 6 bracers   (same ids as the male hero test, so the rig and render scripts match)
  mat   MAT_CLOTH for the woven pieces, MAT_LEATHER for belt, bracers and boots
  zone  the game's dye zone (0 main dye, 1 second dye, 2 leather) saved alongside, so the sheet render can write the
        alpha markers 254 / 253 / 252 that data/looks.json tints per character (hero_base/rig.py MARKERS)
  rgb   a neutral preview colour for that zone only: the real colour is the dye, applied in game.
Shell only (garments are thin): surface samples, no inside fill."""
import bpy, sys, os, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
cloth, bodyglb, blabel, olabel = a[:4]
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(REPO, "build", "mockups", "female_hero")

MAT_CLOTH, MAT_LEATHER = 4, 5
# piece -> (part id, material, dye zone, preview rgb (sRGB))
PIECE = {
    "shirt":    (2, MAT_CLOTH, 0, (0.84, 0.80, 0.70)),
    "trousers": (3, MAT_CLOTH, 1, (0.37, 0.32, 0.27)),
    "belt":     (4, MAT_LEATHER, 2, (0.33, 0.22, 0.14)),
    "boot_l":   (5, MAT_LEATHER, 2, (0.29, 0.19, 0.12)),
    "boot_r":   (5, MAT_LEATHER, 2, (0.29, 0.19, 0.12)),
    "bracer_l": (6, MAT_LEATHER, 2, (0.42, 0.29, 0.18)),
    "bracer_r": (6, MAT_LEATHER, 2, (0.42, 0.29, 0.18)),
}

ref = np.load(os.path.join(D, f"body_{blabel}.npz"))
HV = float(ref["hv"]); zmin = float(ref["zmin"])


def meshes(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def world_verts(o):
    v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    return (np.c_[v, np.ones(len(v))] @ np.array(o.matrix_world).T)[:, :3]


# the body glb's own centring, so the clothes land in the body's grid frame
bv = np.concatenate([world_verts(o) for o in meshes(bodyglb)])
centre = np.array([(bv[:, 0].min() + bv[:, 0].max()) / 2, (bv[:, 1].min() + bv[:, 1].max()) / 2, 0.0])

rng = np.random.default_rng(7)
pts, parts = [], []
for o in meshes(cloth):
    key = o.name.split(".")[0]
    if key not in PIECE:
        print("skip", o.name); continue
    pid = PIECE[key][0]
    me = o.data; me.calc_loop_triangles()
    vco = world_verts(o)
    nt = len(me.loop_triangles)
    tv = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    A_ = (vco[tv[:, 0]] - centre) * HV; B_ = (vco[tv[:, 1]] - centre) * HV; C_ = (vco[tv[:, 2]] - centre) * HV
    area = 0.5 * np.linalg.norm(np.cross(B_ - A_, C_ - A_), axis=1)
    ns = np.maximum(1, np.ceil(area * 40).astype(int)); ti = np.repeat(np.arange(nt), ns)
    r1 = np.sqrt(rng.random(len(ti))); r2 = rng.random(len(ti)); w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
    P = A_[ti] * w0[:, None] + B_[ti] * w1[:, None] + C_[ti] * w2[:, None]
    P = np.r_[P, A_, B_, C_, (A_ + B_) / 2, (B_ + C_) / 2, (C_ + A_) / 2]
    pts.append(P); parts.append(np.full(len(P), pid, np.uint8))
    print("piece %-9s tris %d samples %d" % (key, nt, len(P)))

P = np.concatenate(pts); PA = np.concatenate(parts)
P[:, 2] -= zmin * HV
lo = np.floor(P.min(0)) - 2; hi = np.ceil(P.max(0)) + 2
shape = (hi - lo).astype(int) + 1
idx = np.floor(P - lo).astype(int)
flat = np.ravel_multi_index(idx.T, shape); n = int(np.prod(shape))
# a cell takes the part that put the most samples in it
part = np.zeros(n, np.uint8)
best = np.zeros(n, np.int64)
for pid in np.unique(PA):
    c = np.bincount(flat[PA == pid], minlength=n)
    take = c > best
    part[take] = pid; best[take] = c[take]
part = part.reshape(shape)
occ = part > 0

mat = np.zeros(shape, np.uint8)
zone = np.full(shape, 255, np.uint8)
rgb = np.zeros(tuple(shape) + (3,), np.float32)
for key, (pid, m, z, col) in PIECE.items():
    sel = part == pid
    if not sel.any(): continue
    mat[sel] = m; zone[sel] = z
    c = np.array(col, np.float32)
    rgb[sel] = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

OUT = os.path.join(D, f"clothes_{olabel}.npz")
np.savez_compressed(OUT, occ=occ, rgb=rgb, mat=mat, part=part, zone=zone, origin=lo, zmin=zmin, hv=HV)
print("grid", tuple(shape), "cloth voxels", int(occ.sum()), "saved", OUT)
