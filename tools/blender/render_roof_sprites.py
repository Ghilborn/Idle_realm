"""Whole voxel roofs as sprites (the approved tile roofs, with overhanging eaves, ridge caps, rake
boards, chimneys and dormers), one per building footprint, roof material and style, packed into
roofs.png + roofs.json like render_kit.py. The game (scripts/world/building.gd) draws the walls
bay by bay and puts the matching roof sprite on top. Anchor: the building's front-most cell
centre at ground level.

    blender -b --python tools/blender/render_roof_sprites.py -- <out_dir> <work_dir> [name-filter]

Names:  roof_<w>x<d>_<kind>_<style>_<stories>   kind red|blue|slate|thatch, style gable|hip|jetty
Footprint cells w x d (game x = u, y = v); the walls top out at 2.4 units (1 storey) or 4.54 (2).
The pitch: rise = clamp(0.5 * min(w, d), 2.0, 3.4) units over half the short side (building.gd
ROOF_RISE must match).
"""
import json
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
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
CW, CH, BASE = 1700, 1300, 300
PX_Z = 39.19  # screen pixels per unit of height
WALL_H = {1: 94.0 / PX_Z, 2: 178.0 / PX_Z}


def rise_for(w, d):
    return max(2.0, min(3.4, 0.5 * min(w, d)))


def specs():
    """Every roof the game can ask for: the home town's buildings and its houses."""
    town = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "data", "town.json")))
    out = []
    for b in town["buildings"]:
        w, d = b["size"]
        style = b.get("roof_style", "hip")
        if style not in ("gable", "hip", "jetty"):
            continue
        if style == "jetty" and int(b.get("stories", 1)) < 2:
            style = "gable"
        for ww, dd in ((w, d), (d, w)):
            out.append((ww, dd, b["roof"], style, int(b.get("stories", 1)), bool(b.get("chimney", False))))
    for w, d in town["house"]["sizes"]:
        for ww, dd in ((w, d), (d, w)):
            for kind in ("thatch", "red", "slate"):
                for style in ("gable", "hip"):
                    out.append((ww, dd, kind, style, 1, True))
    seen, uniq = set(), []
    for s in out:
        key = name_of(*s)
        if key not in seen:
            seen.add(key)
            uniq.append(s)
    return uniq


def name_of(w, d, kind, style, stories, chimney):
    return f"roof_{w}x{d}_{kind}_{style}_{stories}" + ("c" if chimney else "")


def dormer(mesh, rnd, kind, x, y_slope, z_eave, rise, depth_half, over):
    """A small gabled dormer on the front (-y) slope at x; the slope is z = z_eave + rise/depth_half * (y - y_eave)."""
    pass


def build(w, d, kind, style, stories, chimney):
    mesh = B.Mesh()
    rnd = C.rng(hash((w, d, kind, style)) & 0xFFFF)
    z = WALL_H[stories]
    grow = 0.28 if style == "jetty" else 0.0
    cx, cy = 0.5 - w / 2.0, (d - 1) / 2.0  # footprint x in [0.5 - w, 0.5], y in [-0.5, d - 0.5] (y = -v)
    rw, rd = w + 2 * grow, d + 2 * grow
    rise = rise_for(rw, rd)
    ridge_x = B._roof(mesh, rnd, kind, "hip" if style == "hip" else "gable", cx, cy, rw, rd, z, rise, over=0.3, ends=False)
    if chimney:
        # On the back slope side of the ridge, a third of the way along.
        if ridge_x:
            px, py = cx + rw * 0.22, cy + 0.3
        else:
            px, py = cx + 0.3, cy + rd * 0.22
        mesh.box("stone", V3((px, py, z + rise * 0.55)), (0.5, 0.5, rise * 1.1 + 0.8))
        mesh.box("stone_l", V3((px, py, z + rise * 1.1 + 0.42)), (0.62, 0.62, 0.12))
    return mesh.finish("roof")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    flt = argv[2] if len(argv) > 2 else ""
    pack = os.environ.get("ROOF_PACK", "roofs")
    d = os.path.join(work, pack)
    names = os.path.join(d, "order.txt")
    order, f = [], 1
    if flt and os.path.exists(names):
        for line in open(names):
            ff, n = line.split()
            order.append((0, n, 0, int(ff)))
            f = max(f, int(ff) + 1)
    else:
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    have = {n for _, n, _, _ in order}
    for s in specs():
        name = name_of(*s)
        if (flt and flt not in name) or name in have:
            continue
        C.reset()
        B._mats.clear()
        scene = bpy.context.scene
        scene.cycles.samples = 16
        cam = C.camera(CW, CH, base_from_bottom=BASE, ss=1)
        cam.data.ortho_scale /= 2
        C.lights()
        build(*s)
        objs = [o for o in bpy.data.objects if o.type == "MESH"]  # (the hip core and gable ends too)
        V.voxelize(objs, 0.022727, world=True)
        scene.render.filepath = os.path.join(d, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        order.append((0, name, 0, f))
        with open(names, "a") as fh:
            fh.write(f"{f} {name}\n")
        print("roof", name, flush=True)
        f += 1
    RL.pack(pack, order, d, out_dir, (CW // 2, CH - BASE), False, cutoff=0.06)


main()
