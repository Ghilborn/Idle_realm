"""Shop signs: preview renders on the kit camera and lights (docs/art/shop_signs.md).

    python tools/blender/signs/sign_preview.py -- <out_dir> [--only=bank,inn] [--samples=16] [--zoom=3] [--wall=timber]
              [--side=y|x] [--blend=<file.blend>]
    python tools/blender/signs/sign_preview.py -- <out_dir> --street=bank,inn,tavern [--zoom=1] [--name=street]

One PNG per sign (<out_dir>/sign_<type>.png): the sign on a short piece of kit v4 wall, seen by the game camera
(--zoom=1 is the game's sheet scale, art scale 2.0; --zoom=3 is three times closer for judging detail). --side=x turns the
sign onto a wall facing +x (the other street side). No glow or shadow passes (quick previews). --blend saves every
sign built in this run into one .blend (kit v4 material, each sign its own object, in its sign frame).
"""
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
sys.path.append(os.path.dirname(HERE))
import bpy  # noqa: E402
import kit3_render as KR  # noqa: E402
import kit4_solid as KS  # noqa: E402
import wall3d as W  # noqa: E402
import sign_parts as S  # noqa: E402
import sign_designs as D  # noqa: E402


def backdrop(style, seed=3.0, cells=2):
    """Cells of wall along x (from x = -1) on the line y = 0, facing -y, with its plinth; returns the object and the y
    of its outer face behind the sign (x near 0, bracket height). Every other cell has a window, the others a door."""
    st = W.STYLES[style]
    T = st["T"]
    parts = []
    A, U, N = (-1.0, 0, 0), (1, 0, 0), (0, -1, 0)
    z0 = W.PL if st.get("plinth") else 0.0
    if st.get("plinth"):
        pp = W.Part()
        W.plinth(W.WF(A, U, N), "fieldstone", float(cells), 0.0, W.PL, T, (0.0, 0.0), pp, seed)
        parts.append(pp)
    ops = []
    for i in range(cells):
        if i % 2 == 0:
            ops.append(dict(kind="window", s0=i + 0.24, s1=i + 0.76, z0=0.98, z1=1.76))
        else:
            ops.append(dict(kind="door", s0=i + 0.5 - W.DOOR_W / 2 + 0.02, s1=i + 0.5 + W.DOOR_W / 2 + 0.02, z0=z0,
                            z1=W.PL + W.DOOR_H))
    if cells == 2:
        ops = ops[:1]
    parts.append(W.wall(style, A, U, N, float(cells), z0, W.TOP, ops, (0.0, 0.0), seed=seed, lit=False))
    allp = W.Part()
    for p in parts:
        allp.add(p)
    bm = KS.to_bmesh(allp.solids + allp.glow, allp.sheets)
    vs = np.array([v.co[:] for v in bm.verts])
    sel = vs[(np.abs(vs[:, 0]) < 0.08) & (vs[:, 2] > 1.85) & (vs[:, 2] < 2.4)]
    yface = float(sel[:, 1].min()) if len(sel) else -T / 2
    ob = KS.to_object(bm, "wall")
    bm.free()
    return ob, yface


def place(ob, dy, side):
    ob.location = (0.0, dy, 0.0)
    if side == "x":
        # onto a wall facing +x: turn the sign frame by +90 degrees about z (out of the wall = +x)
        ob.rotation_euler = (0.0, 0.0, math.radians(90.0))
        ob.location = (-dy, 0.0, 0.0)
    bpy.context.view_layer.update()


def bbox(ob):
    M = np.array(ob.matrix_world)
    vs = np.array([(M @ np.array([*v.co, 1.0]))[:3] for v in ob.data.vertices])
    return vs.min(0), vs.max(0)


def street(scene, o, out_dir, wall_style):
    """Several signs on one long wall, one every two cells, at the game's scale (or --zoom): how they read in town."""
    names = o["street"].split(",")
    cells = 2 * len(names) + 1
    wall_ob, yface = backdrop(wall_style, cells=cells)
    objs = [wall_ob]
    for i, nm in enumerate(names):
        B = S.Build()
        D.SIGNS[nm](B)
        ob = B.object("sign_" + nm)
        place(ob, yface, "y")
        ob.location.x = 2.0 * i
        objs.append(ob)
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render = False
    KR.RIG["bounce"].hide_render = True
    win = KR.win_of(KR.corners(np.array((-1.0, -1.2, 0.0)), np.array((cells - 1.0, 0.3, W.TOP + 0.1))))
    KR.window(scene, win)
    zoom = float(o.get("zoom", 1))
    scene.render.resolution_x, scene.render.resolution_y = int(win[2] * zoom), int(win[3] * zoom)
    path = os.path.join(out_dir, o.get("name", "street") + ".png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("saved", path, scene.render.resolution_x, "x", scene.render.resolution_y, flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out_dir = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    os.makedirs(out_dir, exist_ok=True)
    names = o["only"].split(",") if o.get("only") else list(D.SIGNS)
    side = o.get("side", "y")
    scene = KR.setup(int(o.get("samples", 16)))
    scene.render.threads_mode = "FIXED"
    scene.render.threads = max(1, (os.cpu_count() or 2))
    KR.RIG["ground"].location.z = 0.0
    wall_style = o.get("wall", "timber")
    if o.get("street"):
        street(scene, o, out_dir, wall_style)
        return
    wall_ob, yface = (None, 0.0) if wall_style == "none" else backdrop(wall_style)
    if wall_ob is not None and side == "x":
        wall_ob.rotation_euler = (0.0, 0.0, math.radians(90.0))
    built = []
    for nm in names:
        t0 = time.time()
        B = S.Build()
        D.SIGNS[nm](B)
        ob = B.object("sign_" + nm)
        place(ob, yface, side)
        lo, hi = bbox(ob)
        lo = lo - 0.08
        hi = hi + 0.08
        objs = [ob] + ([wall_ob] if wall_ob else [])
        KR.set_mode(scene, "day", objs, [])
        KR.RIG["bounce"].hide_render = True
        win = KR.win_of(KR.corners(lo, hi))
        KR.window(scene, win)
        zoom = float(o.get("zoom", 1))
        scene.render.resolution_x, scene.render.resolution_y = int(win[2] * zoom), int(win[3] * zoom)
        path = os.path.join(out_dir, f"sign_{nm}" + ("_x" if side == "x" else "") + ".png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("saved", path, win[2], "x", win[3], f"{time.time() - t0:.1f}s", len(ob.data.polygons), "faces", flush=True)
        if o.get("blend"):
            ob.hide_render = True
            built.append(ob)
        else:
            me = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
    if o.get("blend"):
        for i, ob in enumerate(built):
            ob.hide_render = False
            ob.location = (0.0, 0.0, 0.0)
            ob.rotation_euler = (0.0, 0.0, 0.0)
            ob.location.x = 1.5 * i
        if wall_ob is not None:
            bpy.data.objects.remove(wall_ob)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(o["blend"]))
        print("saved", o["blend"], flush=True)


if __name__ == "__main__":
    main()
