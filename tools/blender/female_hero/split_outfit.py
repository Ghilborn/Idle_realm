"""Split a female-hero outfit .glb (a sheet of flat-laid garments) into named pieces and save them as one object each in a .blend.
blender -b --python tools/blender/female_hero/split_outfit.py -- <outfit.glb> <out.blend> [--split] [--list]

Two sources, two ways in (the owner supplied both of the same outfit):
  plain   "Female Hero Outfit Common.glb"          one mesh, no colour at all: loose parts are grouped into pieces by where they sit on the sheet.
  --split "Female Hero Outfit Common (Split).glb"  eight objects, each a flat ID colour (a segmentation mask, NOT the garment's colour):
                                                   the pieces are given, so only the naming is ours.
Pieces: shirt, trousers, belt, bracer_l, bracer_r, boot_l, boot_r. --list only prints what it found (no .blend written).
Neither glb carries garment colours; colour comes from the game's dye markers later (see colour_outfit.py)."""
import bpy, bmesh, sys, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
SPLIT = "--split" in a
LIST = "--list" in a

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]


def world_verts(o):
    v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    return (np.c_[v, np.ones(len(v))] @ np.array(o.matrix_world).T)[:, :3]


def groups_plain(o):
    """loose parts of the one mesh, as lists of vertex indices (welded copy, so UV seams do not split it)"""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bm.verts.ensure_lookup_table()
    seen = {}; comps = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen[v.index] = len(comps); comp = []
        while st:
            x = st.pop(); comp.append(np.array(x.co))
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen[y.index] = len(comps); st.append(y)
        comps.append(np.array(comp))
    bm.free()
    return comps


def report(name, V):
    print("PIECE %-9s n=%-8d x %+.3f..%+.3f  y %+.3f..%+.3f  z %+.3f..%+.3f" % (
        name, len(V), V[:, 0].min(), V[:, 0].max(), V[:, 1].min(), V[:, 1].max(), V[:, 2].min(), V[:, 2].max()))


if SPLIT:
    # the split sheet's eight objects, in the order the exporter wrote them (checked against renders of the sheet):
    # 0 shirt (top left)  1 trousers (bottom left)  2 belt (top right)  3 boot  4 bracer  5 a lace speck of that bracer  6 bracer  7 boot
    info = []
    for o in objs:
        V = world_verts(o)
        info.append((o, V, (V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 2].min() + V[:, 2].max()) / 2))
    xs = sorted(c for _, _, c, _ in info)
    xmid = (min(xs) + max(xs)) / 2
    named = {}
    left = [t for t in info if t[2] < xmid]
    right = [t for t in info if t[2] >= xmid]
    left.sort(key=lambda t: -t[3])
    if len(left) >= 2:
        named["shirt"] = [left[0]]; named["trousers"] = [left[1]]
    right.sort(key=lambda t: -t[3])
    zr = [t[3] for t in right]
    belt = right[0]
    named["belt"] = [belt]
    rest = right[1:]
    zs = sorted(t[3] for t in rest)
    cut = (zs[0] + zs[-1]) / 2
    brac = [t for t in rest if t[3] >= cut]; boot = [t for t in rest if t[3] < cut]
    rx = (belt[2])
    for grp, tag in ((brac, "bracer"), (boot, "boot")):
        grp.sort(key=lambda t: t[2])
        half = len(grp) // 2 if len(grp) > 2 else 1
        # the speck (a lace) belongs to whichever bracer it sits inside: group by x against the group's own middle
        mids = [t[2] for t in grp]; m = (min(mids) + max(mids)) / 2
        named[tag + "_l"] = [t for t in grp if t[2] < m]
        named[tag + "_r"] = [t for t in grp if t[2] >= m]
    pieces = {k: np.concatenate([t[1] for t in v]) for k, v in named.items()}
    members = {k: [t[0] for t in v] for k, v in named.items()}
else:
    o = objs[0]
    comps = groups_plain(o)
    comps.sort(key=len, reverse=True)
    allv = np.concatenate(comps)
    xmid = (allv[:, 0].min() + allv[:, 0].max()) / 2
    named = {k: [] for k in ("shirt", "trousers", "belt", "bracer_l", "bracer_r", "boot_l", "boot_r")}
    big = [c for c in comps if len(c) > len(allv) * 0.002]
    rightz = [((c[:, 2].min() + c[:, 2].max()) / 2) for c in big if (c[:, 0].min() + c[:, 0].max()) / 2 >= xmid]
    for c in comps:
        cx = (c[:, 0].min() + c[:, 0].max()) / 2; cz = (c[:, 2].min() + c[:, 2].max()) / 2
        if cx < xmid:
            named["shirt" if cz > 0 else "trousers"].append(c)
        else:
            rx = xmid + (allv[:, 0].max() - xmid) / 2
            if cz > 0.45: named["belt"].append(c)
            elif cz > -0.25: named["bracer_r" if cx > rx else "bracer_l"].append(c)
            else: named["boot_r" if cx > rx else "boot_l"].append(c)
    pieces = {k: np.concatenate(v) for k, v in named.items() if v}
    members = None

for k in sorted(pieces): report(k, pieces[k])
if LIST:
    print("LIST only, nothing written"); sys.exit(0)

# write one object per piece
bpy.ops.object.select_all(action="DESELECT")
if SPLIT:
    for k, objs_k in members.items():
        for i, o in enumerate(objs_k):
            o.name = k if i == 0 else f"{k}.{i:03d}"
    for k, objs_k in members.items():
        if len(objs_k) > 1:
            for o in objs_k: o.select_set(True)
            bpy.context.view_layer.objects.active = objs_k[0]
            bpy.ops.object.join()
            bpy.context.view_layer.objects.active.name = k
            bpy.ops.object.select_all(action="DESELECT")
else:
    src_obj = objs[0]
    me = src_obj.data
    vco = world_verts(src_obj)
    for k, comps_k in named.items():
        if not comps_k: continue
        P = np.concatenate(comps_k)
        lo = P.min(0) - 1e-5; hi = P.max(0) + 1e-5
        keep = np.all((vco >= lo) & (vco <= hi), 1)
        new = src_obj.copy(); new.data = me.copy(); new.name = k
        bpy.context.scene.collection.objects.link(new)
        bm = bmesh.new(); bm.from_mesh(new.data); bm.verts.ensure_lookup_table()
        drop = [v for v in bm.verts if not keep[v.index]]
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
        bm.to_mesh(new.data); bm.free()
    bpy.data.objects.remove(src_obj, do_unlink=True)

bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out, "objects", [o.name for o in bpy.context.scene.objects if o.type == "MESH"])
