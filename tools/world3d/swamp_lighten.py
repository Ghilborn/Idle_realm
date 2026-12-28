"""Second step of swamp_lighten.gd: takes triangles away where they are seen least, keeps the outline, the picture's seams and the colours."""
import json, sys
import bpy, numpy as np

MOST = {"fern": 420, "cattails": 420, "glowplant": 420, "patch": 480, "shroom_1": 1800, "shroom_2": 1800, "shroom_3": 2000,
        "shroom_1_small": 520, "shroom_2_small": 520, "shroom_3_small": 560}  # (..._small: the little ones at the feet of the great)
work = sys.argv[sys.argv.index("--") + 1]
for name, most in MOST.items():
    with open(f"{work}/{name.replace('_small', '')}.in", "rb") as f:
        n, m, has_col, has_uv = json.loads(f.readline())
        read = lambda k, w, t="<f4": np.frombuffer(f.read(k * w * 4), t).reshape(k, w)
        at, nor = read(n, 3), read(n, 3)
        col = read(n, 4) if has_col else None
        uv = read(n, 2) if has_uv else None
        idx = read(m, 1, "<i4").ravel()
    # one point where several lie on each other: else the skin tears along the seams
    _, first, weld = np.unique(np.round(at, 5), axis=0, return_index=True, return_inverse=True)
    weld = weld.ravel()
    tri = weld[idx].reshape(-1, 3)
    good = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
    once = np.zeros(len(tri), bool)  # a leaf's second side: the shader draws both sides of one
    once[np.unique(np.sort(tri, axis=1), axis=0, return_index=True)[1]] = True
    good &= once
    corner = idx.reshape(-1, 3)[good].ravel()
    tri = tri[good]
    me = bpy.data.meshes.new(name)
    me.from_pydata(at[first].tolist(), [], tri.tolist())
    if len(me.polygons) != len(tri):
        raise SystemExit(f"{name}: triangles lost")
    if has_uv:
        me.uv_layers.new(name="uv").data.foreach_set("uv", uv[corner].ravel())
    if has_col:
        me.color_attributes.new("col", "FLOAT_COLOR", "CORNER").data.foreach_set("color", col[corner].ravel())
    me.attributes.new("nor", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", nor[corner].ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    mod = ob.modifiers.new("less", "DECIMATE")
    mod.ratio = min(1.0, most / len(tri))
    mod.use_collapse_triangulate = True
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    out.calc_loop_triangles()
    loops = np.array([t.loops[:] for t in out.loop_triangles]).ravel()
    get = lambda data, key, w: (lambda a: (data.foreach_get(key, a), a.reshape(-1, w))[1])(np.empty(len(data) * w, "f4"))
    p = get(out.vertices, "co", 3)
    vert = np.empty(len(out.loops), "i4")
    out.loops.foreach_get("vertex_index", vert)
    normal = get(out.attributes["nor"].data, "vector", 3)[loops]
    normal = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-6)
    with open(f"{work}/{name}.out", "wb") as f:
        f.write((json.dumps([len(loops), has_col, has_uv]) + "\n").encode())
        f.write(p[vert[loops]].astype("<f4").tobytes())
        f.write(normal.astype("<f4").tobytes())
        if has_col:
            f.write(get(out.color_attributes["col"].data, "color", 4)[loops].astype("<f4").tobytes())
        if has_uv:
            f.write(get(out.uv_layers["uv"].data, "uv", 2)[loops].astype("<f4").tobytes())
    print("LESS", name, len(tri), "->", len(loops) // 3)
