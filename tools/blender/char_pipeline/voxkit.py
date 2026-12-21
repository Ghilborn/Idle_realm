"""Shared voxel helpers for sprite production (sprite_vox.py, sprite_render.py, item_vox.py): surface samples with
texture colours (as voxelise_pilot.py) and culled-cube meshes."""
import hashlib, inspect, os, zipfile
import numpy as np
import bpy


def base_image(mat):
    if mat is None or not mat.use_nodes: return None
    for nd in mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            li = nd.inputs.get("Base Color")
            for lk in (li.links if li is not None else []):
                if lk.from_node.type == "TEX_IMAGE" and lk.from_node.image is not None: return lk.from_node.image
    for nd in mat.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None: return nd.image
    return None


_tex = {}
def tex_of(img):
    if img.name not in _tex:
        W, H = img.size; _tex[img.name] = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]
    return _tex[img.name]


def flat_colour(mat):
    if mat is None: return np.array([0.5, 0.5, 0.5], np.float32)
    if mat.name.startswith("zone_"): return np.array(mat.diffuse_color[:3], np.float32)
    if mat.use_nodes:
        for nd in mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                c = nd.inputs["Base Color"].default_value; return np.array(c[:3], np.float32)
    return np.array(mat.diffuse_color[:3], np.float32)


rng = np.random.default_rng(7)


def mesh_data(o, dg, vpm, off):
    """the evaluated mesh as arrays, vertices in voxel units centred on `off` (everything sampling reads)"""
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    mw = np.array(oe.matrix_world)
    nv = len(me.vertices); nt = len(me.loop_triangles)
    if nt == 0: oe.to_mesh_clear(); return None
    v = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    v = ((np.c_[v, np.ones(nv)] @ mw.T)[:, :3] - off) * vpm
    tv = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get("material_index", tm)
    uvl = None
    if me.uv_layers.active is not None:
        uvl = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
    mats = list(me.materials)
    md = {"v": v, "tv": tv, "tl": tl, "tm": tm, "uvl": uvl, "mats": mats}
    md["clear"] = oe.to_mesh_clear
    return md


def sample_mesh(md, gen):
    v, tv, tl, tm, uvl, mats = (md[k] for k in ("v", "tv", "tl", "tm", "uvl", "mats"))
    nt = len(tv)
    A_, B_, C_ = v[tv[:, 0]], v[tv[:, 1]], v[tv[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(B_ - A_, C_ - A_), axis=1)
    ns = np.maximum(1, np.ceil(area * 24).astype(int)); ti = np.repeat(np.arange(nt), ns)
    r1 = np.sqrt(gen.random(len(ti))); r2 = gen.random(len(ti)); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    Pp = A_[ti] * w[:, :1] + B_[ti] * w[:, 1:2] + C_[ti] * w[:, 2:]
    Pp = np.r_[Pp, A_, B_, C_]; wt = np.r_[w, np.tile([1, 0, 0], (nt, 1)), np.tile([0, 1, 0], (nt, 1)), np.tile([0, 0, 1], (nt, 1))]
    ti = np.r_[ti, np.arange(nt), np.arange(nt), np.arange(nt)]
    col = np.zeros((len(Pp), 3), np.float32)
    for mi in np.unique(tm):
        sel = tm[ti] == mi; m = mats[mi] if mi < len(mats) else None
        img = base_image(m)
        if img is not None and uvl is not None:
            uv = (uvl[tl[ti[sel], 0]] * wt[sel, :1] + uvl[tl[ti[sel], 1]] * wt[sel, 1:2] + uvl[tl[ti[sel], 2]] * wt[sel, 2:])
            T = tex_of(img); H, W = T.shape[:2]
            col[sel] = T[np.clip((uv[:, 1] % 1.0 * H).astype(int), 0, H - 1), np.clip((uv[:, 0] % 1.0 * W).astype(int), 0, W - 1)]
        else:
            col[sel] = flat_colour(m)
    src_v = tv[ti, np.argmax(wt, 1)]              # each sample's nearest triangle corner (its vertex)
    return Pp, col, src_v


def arm_side(o, dg):
    """per vertex of the evaluated garment: 0 torso, 1 left arm, 2 right arm (upper arm, forearm, hand; not the clavicle)"""
    gi = {g.index: g.name.split(":")[-1] for g in o.vertex_groups}
    oe = o.evaluated_get(dg); me = oe.to_mesh()
    w = np.array([[sum(g.weight for g in v.groups if gi.get(g.group, "").startswith((s + "Arm", s + "ForeArm", s + "Hand")))
                   for s in ("Left", "Right")] for v in me.vertices])
    oe.to_mesh_clear()
    return np.where(w.sum(1) > 0.5, np.where(w[:, 0] >= w[:, 1], 1, 2), 0).astype(np.int8)


def seed_of(*parts):
    return int.from_bytes(hashlib.sha1("|".join(str(p) for p in parts).encode()).digest()[:8], "little")


def samples(o, dg, vpm, off, seed=None):
    """surface samples (voxel units, centred on `off`) and their sRGB colours (as voxelise_pilot.samples); with
    `seed` the result does not depend on what was sampled before"""
    md = mesh_data(o, dg, vpm, off)
    if md is None: return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, int)
    out = sample_mesh(md, rng if seed is None else np.random.default_rng(seed))
    md["clear"]()
    return out


def uniq3(ijk):
    """np.unique(ijk, axis=0, return_inverse=True, return_counts=True) for int16-range voxels, much faster"""
    k = ijk.astype(np.int64) + 32768
    k = (k[:, 0] << 32) | (k[:, 1] << 16) | k[:, 2]
    k, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
    u = np.stack([k >> 32, (k >> 16) & 65535, k & 65535], 1) - 32768
    return u.astype(np.int32), inv.reshape(-1), cnt


def voxel_layer(Pp, col):
    """samples -> (voxels int16, mean colour uint8)"""
    u, inv, cnt = uniq3(np.floor(Pp).astype(np.int32))
    rgb = np.stack([np.bincount(inv, col[:, k], minlength=len(u)) for k in range(3)], 1) / cnt[:, None]
    return u.astype(np.int16), np.clip(np.round(rgb * 255), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- body cache
# The body's voxels are the same in every job of one pose. The key is the CONTENT that goes in (the evaluated, posed
# mesh in voxel units, its UVs and textures, the arm split, the shoulder fix's joints, this file's code), so outfit,
# sex, clip, grip file, fist keys, vpm and hips offset are all covered without naming them. The covered-skin masks
# differ per outfit: the entry keeps the (voxel, body vertex) pairs, from which any mask's cover voxels follow.
_img_sig = {}
_code_sig = None


def _image_sig(img):
    if img.name not in _img_sig:
        if img.packed_file is not None:
            d = hashlib.sha1(img.packed_file.data).hexdigest()
        else:
            f = bpy.path.abspath(img.filepath)
            d = f"{f}:{os.path.getsize(f)}:{os.path.getmtime(f)}" if os.path.exists(f) else hashlib.sha1(tex_of(img).tobytes()).hexdigest()
        _img_sig[img.name] = f"{d}:{tuple(img.size)}"
    return _img_sig[img.name]


def _body_key(md, arm, fix, fix_sig):
    global _code_sig
    if _code_sig is None:
        _code_sig = hashlib.sha1(open(__file__, "rb").read()).hexdigest() + np.__version__
    h = hashlib.sha1()
    h.update(_code_sig.encode())
    h.update((inspect.getsource(fix) if fix is not None else "nofix").encode())
    for x in (md["v"], md["tv"], md["tl"], md["tm"], md["uvl"], arm, fix_sig):
        if x is None: h.update(b"none"); continue
        x = np.ascontiguousarray(x); h.update(f"{x.dtype}{x.shape}".encode()); h.update(x.tobytes())
    for m in md["mats"]:
        img = base_image(m)
        h.update((_image_sig(img) if img is not None and md["uvl"] is not None else str(flat_colour(m).tolist())).encode())
    return h.hexdigest()


def body_voxels(o, dg, vpm, off, arm, fix=None, fix_args=(), fix_sig=None, cache=None):
    """-> (entry, hit). entry: `<layer>__idx/__rgb` for body (and arm_l, arm_r, if `arm` is a vertex array 0 body / 1 left / 2 right), `pair_vox` (all
    surface voxels), `pair_i`/`pair_v` (voxel row, vertex index pairs). `fix(*fix_args, Pp, col, off, vpm)` recolours."""
    md = mesh_data(o, dg, vpm, off)
    if md is None: return None, False
    key = _body_key(md, arm, fix, fix_sig)
    path = os.path.join(cache, key[:2], key + ".npz") if cache else None
    if path and os.path.exists(path):
        try:
            with np.load(path) as z:
                e = {k: z[k] for k in z.files}
            md["clear"]()
            return e, True
        except (OSError, ValueError, EOFError, zipfile.BadZipFile) as ex:
            print("SPRITE body cache unreadable", path, ex, flush=True)
    Pp, col, sv = sample_mesh(md, np.random.default_rng(int(key[:16], 16)))
    md["clear"]()
    if fix is not None: col = fix(*fix_args, Pp, col, off, vpm)
    e = {}
    if arm is not None:
        a_ = arm[sv]
        for ly, sel in (("arm_l", a_ == 1), ("arm_r", a_ == 2), ("body", a_ == 0)):
            e[ly + "__idx"], e[ly + "__rgb"] = voxel_layer(Pp[sel], col[sel])
    else:
        e["body__idx"], e["body__rgb"] = voxel_layer(Pp, col)
    u, inv, _ = uniq3(np.floor(Pp).astype(np.int32))
    nv = len(md["v"])
    pr = np.unique(inv.astype(np.int64) * nv + sv)
    e["pair_vox"] = u.astype(np.int16)
    e["pair_i"] = (pr // nv).astype(np.int32)
    e["pair_v"] = (pr % nv).astype(np.int32)
    if path:
        tmp = f"{path[:-4]}.{os.getpid()}.tmp.npz"
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            np.savez_compressed(tmp, **e)
            os.replace(tmp, path)        # atomic: the other lanes see a whole file or none
        except OSError as ex:            # another lane holds it, or the disk is full: go on without
            print("SPRITE body cache not written", path, ex, flush=True)
            if os.path.exists(tmp): os.remove(tmp)
    return e, False


FACES = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
         (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
         (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}


def dense(idx, lo, shape):
    g = np.zeros(shape, bool); q = idx - lo; g[q[:, 0], q[:, 1], q[:, 2]] = True; return g


def dilate(g, r):
    for ax in range(3):
        h = g.copy()
        for s in range(1, r + 1):
            h |= np.roll(g, s, ax); h |= np.roll(g, -s, ax)
        g = h
    return g


def make_obj(name, idx, rgb, zone, mat, VOX):
    """culled cube faces of the voxels idx (int, any order) with colour rgb (uint8 sRGB) and dye zone"""
    lo = idx.min(0) - 1; shape = tuple((idx.max(0) - lo + 2).tolist())
    g = dense(idx, lo, shape)
    q = idx - lo
    verts, cols = [], []
    for d, corners in FACES.items():
        nb = q + np.array(d)
        open_ = ~g[nb[:, 0], nb[:, 1], nb[:, 2]]
        v = idx[open_]
        if len(v) == 0: continue
        verts.append((v[:, None, :] + np.array(corners)[None]).reshape(-1, 3))
        cols.append(rgb[open_])
    V = np.concatenate(verts).astype(np.float32) * VOX
    col = np.concatenate(cols)
    nf = len(col)
    me = bpy.data.meshes.new(name)
    me.vertices.add(nf * 4); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(nf * 4); me.loops.foreach_set("vertex_index", np.arange(nf * 4, dtype=np.int32))
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(nf, 4, np.int32))
    me.update(calc_edges=True)
    ca = me.color_attributes.new("col", "BYTE_COLOR", "CORNER")
    c4 = np.ones((nf, 4), np.float32); c4[:, :3] = col / 255.0
    ca.data.foreach_set("color_srgb", np.repeat(c4, 4, axis=0).ravel())
    za = me.color_attributes.new("zone", "BYTE_COLOR", "CORNER")
    z4 = np.zeros((nf, 4), np.float32); z4[:, 0] = zone / 255.0; z4[:, 3] = 1.0
    za.data.foreach_set("color_srgb", np.repeat(z4, 4, axis=0).ravel())
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob, nf


