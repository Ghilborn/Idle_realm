"""Voxelisation pilot (owner 2026-12-13: "Do the voxelization pilot only"): one fitted, skinned outfit with hair,
voxelised at 1/168 u with the hero 1.65 u tall, in the rest pose and in chosen animation frames.

blender -b --python tools/blender/char_pipeline/voxelise_pilot.py -- <sex> <outfit> [--hair=loose_ponytail]
        [--poses=REST,Run_03@0.25,Walking@0.25]

Reads  working/outfit_<outfit>_rigged.blend (+ working/hair_<style>_rigged.blend)
Writes working/voxel_pilot/<outfit>_<pose>.npz: occ, rgb (linear), mat (hero_v6 MAT_*), part (slot id), zone (alpha
       marker: 248 skin, 247 hair, 254 main dye, 253 second dye, 252 leather), origin, vpm (voxels per metre)

Each pose is voxelised from the posed meshes (not a posed voxel model): every frame is a clean grid. Colours are the
Meshy textures (owner 2026-12-11: texture colour by default, zone marker for tinting); a voxel takes the mean colour
of its samples from the OUTERMOST object that reaches it (body < legs < feet < chest < waist < hands < hair < head);
the inside is filled (flood fill from the grid's edge) so no gap shows between shells.
"""
import bpy, sys, os, json, glob, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C

a = C.args()
sex, outfit = a[0], a[1]
opt = {k: v for k, v in (x[2:].split("=", 1) for x in a if x.startswith("--") and "=" in x)}
hair_style = opt.get("hair", "loose_ponytail" if sex == "female" else "short")
poses = opt.get("poses", "REST,Run_03@0.25").split(",")
VOX_PER_U, HEIGHT_U = 168.0, 1.65
tag = sex[0]
P = C.paths(sex)
OUT = os.path.join(P["working"], "voxel_pilot"); os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_rigged.blend")
rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
pieces = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig and o is not body]
if "mix" in opt:          # owner 2026-12-13: a test outfit from two outfits' pieces: --mix=<outfit>:<slot,slot,..>
    mo, ms = opt["mix"].split(":"); ms = ms.split(",")
    for o in [p for p in pieces if p.name.split("_")[1].split(".")[0] in ms]:
        pieces.remove(o); bpy.data.objects.remove(o)
    with bpy.data.libraries.load(P["working"] + f"/outfit_{mo}_rigged.blend") as (src, dst):
        dst.objects = [n for n in src.objects if n == f"body_{tag}" or (n.startswith(f"{tag}_") and n.split("_")[1].split(".")[0] in ms)]
    ob = next(o for o in dst.objects if o.name.startswith(f"body_{tag}"))       # the other outfit's copy of the body
    for o in dst.objects:
        if o is ob: continue
        bpy.context.scene.collection.objects.link(o); o.parent = rig
        for m in o.modifiers:
            if m.type == "ARMATURE": m.object = rig
        pieces.append(o)
        src_g = ob.vertex_groups.get("hide." + o.name)       # the body skin this piece covers (same body mesh)
        if src_g is not None:
            g = body.vertex_groups.get("hide." + o.name) or body.vertex_groups.new(name="hide." + o.name)
            for v in ob.data.vertices:
                for gg in v.groups:
                    if gg.group == src_g.index and gg.weight > 0: g.add([v.index], gg.weight, "REPLACE")
    bpy.data.objects.remove(ob)
    worn = body.vertex_groups["hide.worn"]; grp = {g.index: g.name for g in body.vertex_groups}
    shown = {"hide." + o.name for o in pieces}
    on = [v.index for v in body.data.vertices if any(grp.get(g.group) in shown and g.weight > 0.5 for g in v.groups)]
    worn.remove(list(range(len(body.data.vertices)))); worn.add(on, 1.0, "REPLACE")
    print("PILOT MIX", [o.name for o in pieces], "hidden skin verts", len(on))
for hb in ([opt["hair_file"]] if "hair_file" in opt else glob.glob(P["working"] + f"/hair_{hair_style}_rigged.blend")):
    with bpy.data.libraries.load(hb) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("hair_")]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o); o.parent = rig
        for m in o.modifiers:
            if m.type == "ARMATURE": m.object = rig
        sk = o.data.shape_keys; hg = json.loads(o.get("headgear", "{}"))
        if sk:      # r20: the hair files are saved with every key at 1: start from the fitted hair (as anim_test)
            for kb in sk.key_blocks[1:]: kb.value = 0.0
        worn = [p.name.split(".")[0] for p in pieces if p.name.startswith(f"{tag}_head_")]
        for wn in worn:          # the same headgear rules as anim_test: hood hides the hair, band "hat", helmet "helm"
            if wn in hg.get("hides_hair", []): o.hide_render = True
            for kn in ("hat", "helm"):
                if wn in hg.get(kn, []) and sk and kn in sk.key_blocks: sk.key_blocks[kn].value = 1.0
        if not hg and sk and "hat" in sk.key_blocks and worn: sk.key_blocks["hat"].value = 1.0
        for wn in worn:          # owner 2026-12-13: each head piece's own key (hair never over the piece)
            if wn in hg.get("on", []) and sk and "on_" + wn in sk.key_blocks:
                for kb in sk.key_blocks[1:]: kb.value = 0.0
                sk.key_blocks["on_" + wn].value = 1.0
        pieces.append(o)

SLOT_ORDER = ["body", "legs", "feet", "chest", "waist", "hands", "hair", "head"]     # inner -> outer
SLOT_ID = {s: i + 1 for i, s in enumerate(SLOT_ORDER)}
# slot -> (hero_v6 material for shading, default dye zone marker); the zone per piece is a pilot default, to be
# set per outfit later (decision for the owner)
SLOT_MAT = {"body": (1, 248), "hair": (2, 247), "legs": (4, 253), "chest": (4, 254), "head": (4, 254),
            "feet": (5, 252), "waist": (5, 252), "hands": (5, 252)}


def slot_of(o):
    if o is body: return "body"
    if o.name.startswith("hair_"): return "hair"
    return o.name.split("_")[1].split(".")[0]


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
    if mat.name.startswith("zone_"):        # fit_hair's zone material: its colour is diffuse_color (nodes left white)
        return np.array(mat.diffuse_color[:3], np.float32)
    if mat.use_nodes:
        for nd in mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                c = nd.inputs["Base Color"].default_value; return np.array(c[:3], np.float32)
    return np.array(mat.diffuse_color[:3], np.float32)


rng = np.random.default_rng(7)


def samples(o, dg, vpm):
    """surface samples (voxel units, world frame) and their sRGB colours"""
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    mw = np.array(oe.matrix_world)
    nv = len(me.vertices); nt = len(me.loop_triangles)
    if nt == 0: oe.to_mesh_clear(); return np.zeros((0, 3)), np.zeros((0, 3))
    v = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    v = (np.c_[v, np.ones(nv)] @ mw.T)[:, :3] * vpm
    tv = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get("material_index", tm)
    uvl = None
    if me.uv_layers.active is not None:
        uvl = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
    A_, B_, C_ = v[tv[:, 0]], v[tv[:, 1]], v[tv[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(B_ - A_, C_ - A_), axis=1)
    ns = np.maximum(1, np.ceil(area * 24).astype(int)); ti = np.repeat(np.arange(nt), ns)     # ~24 samples per voxel face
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
    return Pp, col


report = {}
C.rest(rig)
dg = bpy.context.evaluated_depsgraph_get()
bz = []
# the WHOLE body in the rest pose (its mesh data, not the evaluated mesh: the worn-mask hides the covered skin and
# left only head and hands: 0.70 m, the first pilot run came out 2.9x too fine)
vv = np.empty(len(body.data.vertices) * 3); body.data.vertices.foreach_get("co", vv)
vv = (np.c_[vv.reshape(-1, 3), np.ones(len(body.data.vertices))] @ np.array(body.matrix_world).T)[:, :3]
body_h = float(vv[:, 2].max() - vv[:, 2].min())
vpm = VOX_PER_U * HEIGHT_U / body_h            # voxels per metre: the bare body is HEIGHT_U tall
print("PILOT body height m", round(body_h, 3), "voxels per metre", round(vpm, 2), "body voxels", round(body_h * vpm, 1))

for pose in poses:
    t0 = time.time()
    if pose == "REST":
        C.rest(rig); fr_lbl = "REST"
    else:
        clip, at = pose.split("@"); act = C.set_clip(rig, clip); f0, f1 = act.frame_range
        fr = f0 + (f1 - f0) * float(at); bpy.context.scene.frame_set(int(fr), subframe=fr - int(fr))
        fr_lbl = f"{clip}_{int(round(float(at) * 100))}"
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in [body] + pieces if not o.hide_render]
    objs.sort(key=lambda o: SLOT_ORDER.index(slot_of(o)))
    S = [(o, *samples(o, dg, vpm)) for o in objs]
    allp = np.concatenate([s[1] for s in S])
    lo = np.floor(allp.min(0)).astype(int) - 2; hi = np.ceil(allp.max(0)).astype(int) + 2
    shape = tuple((hi - lo + 1).tolist()); n = int(np.prod(shape))
    rgb = np.zeros((n, 3), np.float32); mat = np.zeros(n, np.uint8); part = np.zeros(n, np.uint8); zone = np.zeros(n, np.uint8)
    shell = np.zeros(n, bool); per = {}
    for o, Pp, col in S:          # inner first, so outer objects overwrite the cells they reach
        idx = np.ravel_multi_index(np.floor(Pp - lo).astype(int).T, shape)
        cnt = np.bincount(idx, minlength=n); hit = cnt > 0
        mean = np.stack([np.bincount(idx, col[:, k], minlength=n) for k in range(3)], 1)[hit] / cnt[hit][:, None]
        rgb[hit] = mean; sl = slot_of(o); mat[hit] = SLOT_MAT[sl][0]; part[hit] = SLOT_ID[sl]; zone[hit] = SLOT_MAT[sl][1]
        shell |= hit; per[o.name] = int(hit.sum())
    shell = shell.reshape(shape)
    outside = np.zeros(shape, bool)
    outside[0] = outside[-1] = outside[:, 0] = outside[:, -1] = outside[:, :, 0] = outside[:, :, -1] = True
    outside &= ~shell
    while True:
        g = outside.copy()
        g[1:] |= outside[:-1]; g[:-1] |= outside[1:]; g[:, 1:] |= outside[:, :-1]; g[:, :-1] |= outside[:, 1:]
        g[:, :, 1:] |= outside[:, :, :-1]; g[:, :, :-1] |= outside[:, :, 1:]
        g &= ~shell
        if g.sum() == outside.sum(): break
        outside = g
    occ = ~outside
    inner = occ & ~shell
    rgb = rgb.reshape(shape + (3,)); mat = mat.reshape(shape); part = part.reshape(shape); zone = zone.reshape(shape)
    rgb[inner] = (0.35, 0.25, 0.2); mat[inner] = 1; part[inner] = 1; zone[inner] = 248
    if "tint" in opt:      # owner 2026-12-13: "every piece extremely vibrant yellow": a dye like the game's marker
        # tint - the colour times the voxel's own light/dark (luminance), so the detail stays; clothes only
        tc = np.array([float(x) for x in opt["tint"].split(",")])
        cl = ((zone != 248) & (zone != 247) & shell).reshape(-1)
        rgb_f = rgb.reshape(-1, 3); lum = rgb_f[cl] @ np.array([0.299, 0.587, 0.114])
        if opt.get("tint_mode") == "piece":     # owner 2026-12-14 "make all outfits a bright yellow": every piece
            pt_ = part.reshape(-1)[cl]                # to full yellow (its own brightest voxels), shading kept
            for pid in np.unique(pt_):
                m_ = pt_ == pid; lum[m_] = lum[m_] / max(float(np.percentile(lum[m_], 95)), 1e-3)
            rgb_f[cl] = np.clip(tc[None, :] * (0.55 + 0.50 * np.clip(lum, 0, 1.1))[:, None], 0, 1)
        else:
            lum = lum / max(float(np.percentile(lum, 95)), 1e-3)          # the brightest cloth goes to the full colour
            rgb_f[cl] = np.clip(tc[None, :] * (0.30 + 0.85 * np.clip(lum, 0, 1.2))[:, None], 0, 1)
        rgb = rgb_f.reshape(shape + (3,))
    if "vivid" in opt:     # owner 2026-12-13: "bright and vibrant": saturation x s, brightness x b (sRGB, per voxel)
        # HSV: saturation x ks, value lifted (v' = lo + (1 - lo) v^g): dark cloth turns bright, black lace dark grey;
        # greys (metal, lace) keep no hue; clothes only (not skin, not hair)
        ks, kb = (float(x) for x in opt["vivid"].split(","))
        cl = ((zone != 248) & (zone != 247) & shell).reshape(-1)
        rgb_f = rgb.reshape(-1, 3); c = rgb_f[cl]; mx = c.max(1); mn = c.min(1); dl = mx - mn
        h = np.zeros(len(c)); nz_ = dl > 1e-6
        r_, g_, b_ = c[:, 0], c[:, 1], c[:, 2]
        h = np.where(mx == r_, ((g_ - b_) / np.maximum(dl, 1e-6)) % 6, np.where(mx == g_, (b_ - r_) / np.maximum(dl, 1e-6) + 2, (r_ - g_) / np.maximum(dl, 1e-6) + 4))
        sat = np.where(mx > 1e-6, dl / np.maximum(mx, 1e-6), 0)
        sat = np.where(sat > 0.12, np.clip(sat * ks, 0, 1), sat * 0.5)
        val = np.clip(0.22 + 0.78 * mx ** (1.0 / kb), 0, 1)
        C_ = val * sat; X_ = C_ * (1 - np.abs(h % 2 - 1)); m0 = val - C_
        hi_ = np.floor(h).astype(int) % 6
        rr = np.select([hi_ == 0, hi_ == 1, hi_ == 2, hi_ == 3, hi_ == 4, hi_ == 5], [C_, X_, 0 * C_, 0 * C_, X_, C_])
        gg = np.select([hi_ == 0, hi_ == 1, hi_ == 2, hi_ == 3, hi_ == 4, hi_ == 5], [X_, C_, C_, X_, 0 * C_, 0 * C_])
        bb_ = np.select([hi_ == 0, hi_ == 1, hi_ == 2, hi_ == 3, hi_ == 4, hi_ == 5], [0 * C_, 0 * C_, X_, C_, C_, X_])
        rgb_f[cl] = np.stack([rr + m0, gg + m0, bb_ + m0], 1); rgb = rgb_f.reshape(shape + (3,))
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4).astype(np.float32)
    fr_lbl = fr_lbl + opt.get("suffix", "")
    path = os.path.join(OUT, f"{outfit}_{fr_lbl}.npz")
    np.savez_compressed(path, occ=occ, rgb=lin, mat=mat, part=part, zone=zone, origin=lo, vpm=vpm)
    hz = np.nonzero(occ.any((0, 1)))[0]
    report[fr_lbl] = {"grid": list(shape), "voxels": int(occ.sum()), "surface": int(shell.sum()),
                      "height_vox": int(hz.max() - hz.min() + 1), "per_object_surface": per, "secs": round(time.time() - t0, 1)}
    print("PILOT", fr_lbl, json.dumps(report[fr_lbl]), flush=True)
json.dump(report, open(os.path.join(OUT, f"{outfit}_report.json"), "w"), indent=1)
print("PILOT DONE")
