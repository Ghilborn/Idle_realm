"""Renders every voxel prop (outdoor, interior, desert extras) as one trimmed sprite each,
packed into one atlas like render_layers.py: props.png + props.json, "anims": {prop: [[frame]]}
(one direction, one frame), offsets from the prop's cell centre at 2x world size. Walls and
gates are rendered running along x; the game mirrors them for _y.

    blender -b --python tools/blender/render_props.py -- <out_dir> <work_dir> [prop ...]
"""
import math
import os
import shutil
import sys

import bpy
import mathutils

os.environ["RL_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import render_layers as RL  # noqa: E402
import voxel_buildings as B  # noqa: E402
import voxel_props as P  # noqa: E402
import voxel_props_extra as PE  # noqa: E402
import voxel_props_interior as PI  # noqa: E402
import voxel_stalls as ST  # noqa: E402
import voxelize as V  # noqa: E402

CW, CH, BASE = 448, 640, 120
PACK_NAME = os.environ.get("PROPS_NAME", "props")


def all_props():
    out = dict(P.OUTDOOR)
    out.update(PI.INTERIOR)
    out.update(PE.EXTRA)
    out.update(ST.STALLS)
    # The game's names for some: walls and gates run along x or y; a few share a model.
    for k in ("wall", "gate"):  # (the game mirrors these for _y)
        out[k + "_x"] = out.pop(k)
    out["wall_tower"] = out["tower"]
    out["shelf"] = out["bookshelf"]
    out["stairs"] = out["stairs_up"]
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    props = all_props()
    if argv[2:]:
        props = {k: v for k, v in props.items() if k in argv[2:]}
    d = os.path.join(work, "props")
    if os.environ.get("REPACK"):  # just pack frames already rendered in work/props
        order = [(0, name, 0, f) for f, name in enumerate(props, start=1) if os.path.exists(os.path.join(d, f"f_{f:04d}.png"))]
        RL.pack(PACK_NAME, order, d, out_dir, (CW // 2, CH - BASE), False, cutoff=0.06)
        return
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    order = []
    for f, (name, fn) in enumerate(props.items(), start=1):
        C.reset()
        P._m.clear()
        ST._m.clear()
        B._mats.clear()
        scene = bpy.context.scene
        scene.cycles.samples = 16
        cam = C.camera(CW, CH, base_from_bottom=BASE, ss=1)
        cam.data.ortho_scale /= 2
        C.lights()
        C.shadow_catcher(size=6.0)
        turn = isinstance(fn, tuple)
        (fn[1] if turn else fn)()
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher]
        if turn:
            rot = mathutils.Matrix.Rotation(math.pi / 2, 4, "Z")
            mws = {o.name: o.matrix_world.copy() for o in meshes}
            for o in meshes:  # bake each part into world space, then turn the mesh itself
                o.parent = None
                o.data = o.data.copy()
                o.data.transform(rot @ mws[o.name])
                o.matrix_world = mathutils.Matrix.Identity(4)
        V.voxelize(meshes, 0.022727, world=True)
        scene.render.filepath = os.path.join(d, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        order.append((0, name, 0, f))
        print("prop", name, flush=True)
    RL.pack(PACK_NAME, order, d, out_dir, (CW // 2, CH - BASE), False, cutoff=0.06)


main()
