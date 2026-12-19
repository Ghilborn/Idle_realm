"""Shared voxel helpers for sprite production (sprite_vox.py, sprite_render.py, item_vox.py): surface samples with
texture colours (as voxelise_pilot.py) and culled-cube meshes."""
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


def samples(o, dg, vpm, off):
    """surface samples (voxel units, centred on `off`) and their sRGB colours (as voxelise_pilot.samples)"""
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    mw = np.array(oe.matrix_world)
    nv = len(me.vertices); nt = len(me.loop_triangles)
    if nt == 0: oe.to_mesh_clear(); return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, int)
    v = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    v = ((np.c_[v, np.ones(nv)] @ mw.T)[:, :3] - off) * vpm
    tv = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get("material_index", tm)
    uvl = None
    if me.uv_layers.active is not None:
        uvl = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
    A_, B_, C_ = v[tv[:, 0]], v[tv[:, 1]], v[tv[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(B_ - A_, C_ - A_), axis=1)
    ns = np.maximum(1, np.ceil(area * 24).astype(int)); ti = np.repeat(np.arange(nt), ns)
    r1 = np.sqrt(rng.random(len(ti))); r2 = rng.random(len(ti)); w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    Pp = A_[ti] * w[:, :1] + B_[ti] * w[:, 1:2] + C_[ti] * w[:, 2:]
    Pp = np.r_[Pp, A_, B_, C_]; wt = np.r_[w, np.tile([1, 0, 0], (nt, 1)), np.tile([0, 1, 0], (nt, 1)), np.tile([0, 0, 1], (nt, 1))]
    ti = np.r_[ti, np.arange(nt), np.arange(nt), np.arange(nt)]
    col = np.zeros((len(Pp), 3), np.float32)
    mats = list(me.materials)
    for mi in np.unique(tm):
        sel = tm[ti] == mi; m = mats[mi] if mi < len(mats) else None
        img = base_image(m)
        if img is not None and uvl is not None:
            uv = (uvl[tl[ti[sel], 0]] * wt[sel, :1] + uvl[tl[ti[sel], 1]] * wt[sel, 1:2] + uvl[tl[ti[sel], 2]] * wt[sel, 2:])
            T = tex_of(img); H, W = T.shape[:2]
            col[sel] = T[np.clip((uv[:, 1] % 1.0 * H).astype(int), 0, H - 1), np.clip((uv[:, 0] % 1.0 * W).astype(int), 0, W - 1)]
        else:
            col[sel] = flat_colour(m)
    oe.to_mesh_clear()
    src_v = tv[ti, np.argmax(wt, 1)]              # each sample's nearest triangle corner (its vertex)
    return Pp, col, src_v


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


