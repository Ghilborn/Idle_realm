"""Fit the split outfit pieces onto the female body and export one glb with one object per piece.
blender -b --python tools/blender/female_hero/fit_outfit.py -- <pieces.blend> <out.glb>

The outfit glbs are SHEETS of flat-laid garments at an arbitrary scale (the plain sheet is ~1.9 units tall, the split one ~0.12),
so nothing is scaled by a fixed factor: every piece is mapped onto a target box measured off the voxelised body
(build/mockups/female_hero/body_*.npz, cross-sections; body glb units, feet z -0.95, crown +0.95, x right, -y front).
TARGET boxes below are those measurements with a little slack, so the garment sits just outside the skin.
z mode "fit" stretches the piece to the z range; "top" keeps the piece's own aspect (scaled with x) and hangs it from zmax,
which is what the belt needs: its pouches and straps hang below the band and must not be squashed into it."""
import bpy, sys, mathutils, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]

# piece: (x min, x max, y min, y max, z min, z max, z mode)
TARGET = {
    "shirt":    (-0.285, 0.285, -0.125, 0.155, 0.030, 0.600, "fit"),
    "trousers": (-0.215, 0.215, -0.115, 0.145, -0.900, 0.165, "fit"),
    "belt":     (-0.235, 0.235, -0.125, 0.155, 0.000, 0.180, "top"),
    "bracer_l": (-0.325, -0.230, -0.100, 0.100, 0.000, 0.185, "fit"),
    "bracer_r": (0.230, 0.325, -0.100, 0.100, 0.000, 0.185, "fit"),
    "boot_l":   (-0.215, -0.075, -0.160, 0.130, -0.950, -0.420, "fit"),
    "boot_r":   (0.075, 0.215, -0.160, 0.130, -0.950, -0.420, "fit"),
}

bpy.ops.wm.open_mainfile(filepath=src)


def bbox(o):
    v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    w = (np.c_[v, np.ones(len(v))] @ np.array(o.matrix_world).T)[:, :3]
    return w.min(0), w.max(0)


for o in list(bpy.context.scene.objects):
    if o.type != "MESH": continue
    key = o.name.split(".")[0]
    if key not in TARGET:
        print("drop", o.name); bpy.data.objects.remove(o, do_unlink=True); continue
    x0, x1, y0, y1, z0, z1, mode = TARGET[key]
    mn, mx = bbox(o)
    size = np.maximum(mx - mn, 1e-6)
    sx = (x1 - x0) / size[0]
    sy = (y1 - y0) / size[1]
    sz = (z1 - z0) / size[2] if mode == "fit" else sx
    # scale about the piece's own centre, then move its box onto the target
    c = (mn + mx) / 2
    tcx, tcy = (x0 + x1) / 2, (y0 + y1) / 2
    tcz = (z0 + z1) / 2 if mode == "fit" else z1 - size[2] * sz / 2
    M = (mathutils.Matrix.Translation((tcx, tcy, tcz))
         @ mathutils.Matrix.Diagonal((sx, sy, sz, 1))
         @ mathutils.Matrix.Translation((-c[0], -c[1], -c[2])))
    o.data.transform(o.matrix_world); o.matrix_world = mathutils.Matrix.Identity(4); o.data.transform(M)
    mn, mx = bbox(o)
    print("FIT %-9s scale %.3f %.3f %.3f  ->  x %+.3f..%+.3f y %+.3f..%+.3f z %+.3f..%+.3f"
          % (key, sx, sy, sz, mn[0], mx[0], mn[1], mx[1], mn[2], mx[2]))

bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)
