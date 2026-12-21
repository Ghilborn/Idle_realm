"""Fit the owner's garment MESHES onto the female body in 3D, in mesh space, and export them deformed.
blender -b --python tools/blender/female_hero/fit_mesh.py -- <pieces.blend> <body.glb> <out.glb> [--ease=0.008] [--loose=1.12]

This replaces the voxel-space fitting in dress.py, which scaled each z-slice independently and shredded the garments into
horizontal slabs: a slice's component centre jumps between slices (a sleeve merging into the torso, a boot's section
changing shape), so neighbouring slices slid apart. Voxel slices carry no continuity between them, so NO per-slice
transform can be safe. A mesh deformation is continuous by construction.

  place     the measured target box per piece (as fit_outfit.py), which gets position and rough size right
  loose     one uniform scale per piece: 1.0 hugs the body, higher keeps more of the modelled bagginess
  shrinkwrap wrap_mode OUTSIDE: moves ONLY the vertices that ended up inside the target, out to its surface plus `ease`.
            Vertices that already clear are untouched, so the collar, placket, rolled cuffs, pouches and laces survive.
  smooth    a light corrective smooth, so the pushed-out vertices do not leave faceted dents

STAGES: garments are fitted in layers, and each layer is wrapped onto the body PLUS everything already worn. Wrapping
every piece onto the bare body is why the belt sat under the shirt and the trousers covered the boots: nothing told the
belt to clear the shirt, or the boot shaft to clear the trouser leg. The belt is wrapped onto body+shirt+trousers, the
boots onto body+trousers, the bracers onto body+shirt.

Voxelise the result with voxelise_outfit.py, then compose it with compose.py (layering and hiding the covered skin)."""
import bpy, sys, mathutils
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, bodyglb, out = a[0], a[1], a[2]
EASE = float(next((x.split("=")[1] for x in a if x.startswith("--ease=")), 0.005))
LOOSE = float(next((x.split("=")[1] for x in a if x.startswith("--loose=")), 1.0))
# --only=shirt[,trousers] fits just those pieces and drops the rest, for judging one garment on the bare body.
# The stages still run in order, so a piece that normally sits on an inner layer only clears what is also kept.
ONLY = next((set(x.split("=")[1].split(",")) for x in a if x.startswith("--only=")), None)

# piece -> (x min, x max, y min, y max, z min, z max, z mode); measured off the body, body glb units (feet -0.95, crown 0.95)
TARGET = {
    "shirt":    (-0.285, 0.285, -0.125, 0.155, 0.030, 0.655, "fit"),   # to the base of the neck: lower and it slid off the shoulders
    "trousers": (-0.215, 0.215, -0.115, 0.145, -0.900, 0.165, "fit"),
    "belt":     (-0.235, 0.235, -0.125, 0.155, 0.013, 0.193, "top"),   # clear of the shirt-hem flare; pouches up off the thigh   # clear of the shirt-hem flare; pouches up off the hem line   # clear of the shirt-hem flare
    "bracer_l": (-0.325, -0.230, -0.038, 0.038, 0.000, 0.185, "fit"),   # measured: forearm is 0.094 deep; the shrinkwrap stops it going inside the arm, so this only trims the slack   # owner 2026-12-10: too wide in side view, i.e. too deep in y   # owner 2026-12-10: too wide in side view, i.e. too deep in y
    "bracer_r": (0.230, 0.325, -0.038, 0.038, 0.000, 0.185, "fit"),
    "boot_l":   (-0.222, -0.068, -0.195, 0.142, -0.962, -0.420, "fit"),   # roomy enough to contain the foot: the toe and sole poked through
    "boot_r":   (0.068, 0.222, -0.195, 0.142, -0.962, -0.420, "fit"),
}

bpy.ops.wm.open_mainfile(filepath=src)
before = {o.name for o in bpy.data.objects}
bpy.ops.import_scene.gltf(filepath=bodyglb)
body = [o for o in bpy.data.objects if o.name not in before and o.type == "MESH"][0]
body.name = "BODY"
print("body target:", body.name, len(body.data.vertices), "verts")


def bbox(o):
    v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    w = (np.c_[v, np.ones(len(v))] @ np.array(o.matrix_world).T)[:, :3]
    return w.min(0), w.max(0)


# layer -> (pieces, what they must clear besides the body)
STAGES = [
    (["shirt", "trousers"], []),
    (["belt"], ["shirt", "trousers"]),
    (["bracer_l", "bracer_r"], ["shirt"]),
    (["boot_l", "boot_r"], ["trousers"]),
]
PIECE_LOOSE = {"boot_l": 1.13, "boot_r": 1.13, "belt": 1.05, "trousers": 0.95, "bracer_l": 0.95, "bracer_r": 0.95}   # a boot shaft must stand proud of the trouser leg, not match its width
# multiplier on x and y at the piece's BOTTOM, easing to 1.0 at its top: a straight slab leg or a stiff flared hem
# reads as cardboard. Below 1 narrows the bottom (trouser calf), above 1 widens it.
TAPER = {"trousers": 0.85, "shirt": 0.84}
# The sleeves cannot be tapered by height like a hem: the arms hang vertically, so a z-taper narrows the torso with
# them. These narrow the shirt's SLEEVE vertices only - those beyond the torso's half width - toward the rolled cuff.
SLEEVE = {"shirt": (0.195, 0.88)}           # |x| past which a vertex is sleeve, and the factor at the cuff
# The belt measured 157 voxels tall (~0.36 glb units) and read as a leather apron. Profiling it by height showed the
# BAND is only the top ~46 voxels (about 10 cm, a normal belt); the other 110 are pouches and straps hanging to the
# thigh. Squashing the whole piece would have flattened the pouches, so this shortens only what hangs below the band.
HANG = {"belt": (0.106, 0.70)}              # band depth in glb units, and the factor applied to everything below it
EXTRA_EASE = {"shirt": 0.003, "belt": 0.010, "boot_l": 0.008, "boot_r": 0.008, "bracer_l": 0.0, "bracer_r": 0.0}

# prune before the drop loop below, so a piece left out is removed from the scene instead of being exported where it lies
if ONLY is not None:
    for k in [k for k in TARGET if k not in ONLY]: del TARGET[k]

pieces = {o.name.split(".")[0]: o for o in bpy.context.scene.objects if o.type == "MESH" and o is not body}
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and o is not body and o.name.split(".")[0] not in TARGET:
        print("drop", o.name); bpy.data.objects.remove(o, do_unlink=True)


def combined_target(names):
    """body plus the already-fitted garments this layer has to sit on top of, joined into one shrinkwrap target"""
    if not names: return body, None
    dups = []
    for src in [body] + [pieces[n] for n in names if n in pieces]:
        d = src.copy(); d.data = src.data.copy(); bpy.context.scene.collection.objects.link(d); dups.append(d)
    bpy.ops.object.select_all(action="DESELECT")
    for d in dups: d.select_set(True)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.join()
    t = bpy.context.view_layer.objects.active; t.name = "TARGET_" + "_".join(names)
    bpy.ops.object.select_all(action="DESELECT")
    return t, t


if ONLY is not None:
    STAGES = [([p for p in l if p in ONLY], [o_ for o_ in ov if o_ in ONLY]) for l, ov in STAGES]
    STAGES = [st for st in STAGES if st[0]]
    print("only:", sorted(ONLY))

for layer, over in STAGES:
    target, temp = combined_target(over)
    print("layer %-24s wraps onto %s" % (",".join(layer), target.name), flush=True)
    for key in layer:
        o = pieces.get(key)
        if o is None: continue
        x0, x1, y0, y1, z0, z1, mode = TARGET[key]
        mn, mx = bbox(o)
        size = np.maximum(mx - mn, 1e-6)
        pl = LOOSE * PIECE_LOOSE.get(key, 1.0)
        sx = (x1 - x0) / size[0] * pl
        sy = (y1 - y0) / size[1] * pl
        sz = ((z1 - z0) / size[2] if mode == "fit" else (x1 - x0) / size[0])
        c = (mn + mx) / 2
        tcx, tcy = (x0 + x1) / 2, (y0 + y1) / 2
        tcz = (z0 + z1) / 2 if mode == "fit" else z1 - size[2] * sz / 2
        M = (mathutils.Matrix.Translation((tcx, tcy, tcz))
             @ mathutils.Matrix.Diagonal((sx, sy, sz, 1))
             @ mathutils.Matrix.Translation((-c[0], -c[1], -c[2])))
        o.data.transform(o.matrix_world); o.matrix_world = mathutils.Matrix.Identity(4); o.data.transform(M)

        t = TAPER.get(key)
        if t is not None:
            mn3, mx3 = bbox(o)
            cx3, cy3 = (mn3[0] + mx3[0]) / 2, (mn3[1] + mx3[1]) / 2
            zlo, zhi = mn3[2], mx3[2]
            co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            w = np.clip((zhi - co[:, 2]) / max(zhi - zlo, 1e-6), 0.0, 1.0)      # 0 at the top, 1 at the bottom
            f_ = 1.0 + (t - 1.0) * w
            co[:, 0] = cx3 + (co[:, 0] - cx3) * f_
            co[:, 1] = cy3 + (co[:, 1] - cy3) * f_
            o.data.vertices.foreach_set("co", co.reshape(-1)); o.data.update()
            print("    taper %-9s bottom x%.2f" % (key, t))

        hg = HANG.get(key)
        if hg is not None:
            band, hf = hg
            co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            split = co[:, 2].max() - band
            low = co[:, 2] < split
            co[low, 2] = split - (split - co[low, 2]) * hf
            o.data.vertices.foreach_set("co", co.reshape(-1)); o.data.update()
            print("    hang %-9s below %.3f x%.2f (%d verts)" % (key, split, hf, int(low.sum())))

        sv = SLEEVE.get(key)
        if sv is not None:
            arm_x, sf = sv
            co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            for sign in (-1, 1):
                sel = (co[:, 0] * sign) > arm_x
                if sel.sum() < 10: continue
                zs = co[sel, 2]; ztop, zbot = zs.max(), zs.min()
                cx4 = co[sel, 0].mean(); cy4 = co[sel, 1].mean()
                w = np.clip((ztop - co[sel, 2]) / max(ztop - zbot, 1e-6), 0.0, 1.0)
                f4 = 1.0 + (sf - 1.0) * w
                co[sel, 0] = cx4 + (co[sel, 0] - cx4) * f4
                co[sel, 1] = cy4 + (co[sel, 1] - cy4) * f4
            o.data.vertices.foreach_set("co", co.reshape(-1)); o.data.update()
            print("    sleeve taper %-9s cuff x%.2f" % (key, sv[1]))

        sw = o.modifiers.new("fit", "SHRINKWRAP")
        sw.target = target
        sw.wrap_method = "NEAREST_SURFACEPOINT"
        sw.wrap_mode = "OUTSIDE"
        sw.offset = EASE + EXTRA_EASE.get(key, 0.0)
        sm = o.modifiers.new("relax", "CORRECTIVE_SMOOTH")
        sm.factor = 0.5; sm.iterations = 8; sm.use_only_smooth = True
        # the smooth pulls vertices back UNDER the surface over convex areas - the bust, the shoulder cap, the forearm -
        # which punched skin through the middle of the fabric. Wrap again afterwards so the last word is "outside".
        sw2 = o.modifiers.new("fit2", "SHRINKWRAP")
        sw2.target = target
        sw2.wrap_method = "NEAREST_SURFACEPOINT"
        sw2.wrap_mode = "OUTSIDE"
        sw2.offset = sw.offset
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
        mn2, mx2 = bbox(o)
        print("FIT %-9s -> x %+.3f..%+.3f y %+.3f..%+.3f z %+.3f..%+.3f" % (key, mn2[0], mx2[0], mn2[1], mx2[1], mn2[2], mx2[2]), flush=True)
    if temp is not None: bpy.data.objects.remove(temp, do_unlink=True)

bpy.data.objects.remove(body, do_unlink=True)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)
