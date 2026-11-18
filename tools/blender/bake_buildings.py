"""Procedural building designs, baked in the approved voxel style (tools/blender/voxel_buildings.py).

A design is a whole building chosen for its function: footprint in map cells (1 cell ~ 1 m; the
hero is 1.75 tall), storeys, wall style, roof, chimneys, shutters, awning, tower, and the furniture
of every floor and the dressing outside, all in the design's own grid (x along the front wall,
y = 0 the front row, door at x = w // 2 on the front). The game (scripts/world/building_designs.gd)
places a design on a lot facing any of four ways and draws the baked exterior for that facing.

Each design is built and voxelized once (split into its loose boxes first, which makes the
voxelizing far quicker) and rendered turned four ways; the cut-away walls of each facing are
rendered separately. Frames go to <work>/buildings/<sprite>.png, so several bakes can run at once.

    blender -b --python tools/blender/bake_buildings.py -- <out_dir> <work_dir> [design ...]
    PACK=1 blender -b --python tools/blender/bake_buildings.py -- <out_dir> <work_dir>   (pack only)
Writes data/building_designs.json and <out_dir>/buildings.png + .json (sprites "<design>_<side>",
"<design>_<side>_cutb" / "_cutf"; side +y|+x|-y|-x; anchored at the front-most map cell).
"""
import json
import math
import os
import sys

import bpy
import mathutils

os.environ["RL_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import render_layers as RL  # noqa: E402
import voxel_buildings as B  # noqa: E402
import voxelize as V  # noqa: E402

CW, CH, BASE = 2000, 1700, 140
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
SIDES = ["+y", "+x", "-y", "-x"]
TURN = {"+y": 0.0, "+x": 90.0, "-y": 180.0, "-x": 270.0}  # door on -Y, +X, +Y, -X in Blender


def P(x, y, kind, block=True):
    return {"x": x, "y": y, "kind": kind, "block": block}


def row(kind, xs, y, block=True):
    return [P(x, y, kind, block) for x in xs]


def design(id_, kind, w, d, storeys, walls, roof, style, floors, outside, **extra):
    dz = dict(id=id_, kind=kind, w=w, d=d, storeys=storeys, walls=walls, roof=roof, style=style, floors=floors, outside=outside)
    dz.update(extra)
    return dz


def designs():
    out = []
    # Taverns: a big common room (bar, stools, kegs, hearth, tables, booths, cards), rooms above.
    g = row("bar_counter", range(4, 10), 8) + row("stool", range(4, 10), 7, False)
    g += [P(2, 8, "keg"), P(3, 8, "keg"), P(11, 8, "painting", False), P(12, 4, "hearth")]
    for tx in (4, 10):
        g += [P(tx, 4, "round_table"), P(tx - 1, 4, "chair", False), P(tx + 1, 4, "chair", False)]
    g += [P(1, 3, "booth"), P(1, 5, "booth"), P(10, 6, "table_chairs"), P(9, 6, "candles", False), P(12, 2, "barrel"),
          P(12, 7, "barrel"), P(7, 4, "rug", False), P(5, 2, "candles", False)]
    u = [P(2, 2, "bed"), P(2, 6, "bed"), P(11, 2, "bed"), P(11, 6, "bed"), P(3, 2, "chest"), P(10, 6, "chest"),
         P(7, 5, "rug", False), P(7, 8, "table"), P(8, 8, "chair", False), P(6, 8, "candles", False), P(4, 8, "painting", False)]
    o = [P(4, -1, "bench"), P(10, -1, "bench"), P(2, -1, "barrel"), P(6, -1, "lantern"), P(8, -1, "lantern"), P(12, -1, "flowerbed")]
    out.append(design("tavern_a", "tavern", 14, 10, 2, "timber", "red", "cross", [g, u], o, jetty=True,
                      chimneys=[(0.15, 0.6), (0.85, 0.6)], shutters="wood_d", rise=0.55, win_step=2.2))
    g = row("bar_counter", range(3, 8), 7) + row("stool", range(3, 8), 6, False) + [P(1, 7, "keg"), P(2, 7, "keg"), P(10, 3, "hearth")]
    g += [P(3, 3, "round_table"), P(2, 3, "chair", False), P(4, 3, "chair", False), P(8, 5, "table_chairs"), P(1, 2, "booth"),
          P(1, 4, "booth"), P(10, 6, "barrel"), P(9, 1, "barrel"), P(7, 3, "candles", False)]
    u = [P(2, 2, "bed"), P(2, 5, "bed"), P(9, 2, "bed"), P(9, 5, "bed"), P(5, 6, "chest"), P(6, 4, "rug", False)]
    o = [P(3, -1, "bench"), P(9, -1, "bench"), P(5, -1, "lantern"), P(1, -1, "barrel")]
    out.append(design("tavern_b", "tavern", 12, 9, 2, "stone", "thatch", "gable", [g, u], o,
                      chimneys=[(0.85, 0.55)], shutters="wood_d", rise=0.6, win_step=2.0))
    # Bank: a long counter, strongboxes behind it, a clerk's room above; a corner tower.
    g = row("counter", range(2, 8), 4) + [P(2, 6, "strongbox"), P(4, 6, "strongbox"), P(6, 6, "strongbox"), P(8, 6, "chest"),
                                           P(1, 6, "bookshelf"), P(8, 2, "candles", False), P(5, 2, "rug", False)]
    u = [P(2, 6, "bookshelf"), P(3, 6, "bookshelf"), P(5, 4, "table"), P(6, 4, "chair", False), P(7, 6, "strongbox"), P(5, 2, "rug", False)]
    out.append(design("bank_a", "bank", 10, 8, 2, "stone", "slate", "hip", [g, u], [P(3, -1, "lantern"), P(7, -1, "lantern")],
                      tower=(0.92, 0.12), rise=0.7, win_step=2.0))
    # General store: counter and shelves of goods; a white shop with a blue roof and awning.
    g = row("counter", range(3, 7), 2) + [P(1, 6, "bookshelf"), P(2, 6, "bookshelf"), P(7, 6, "crates"), P(8, 6, "sacks"),
                                           P(8, 4, "barrel"), P(1, 4, "crates"), P(5, 5, "table")]
    u = [P(2, 5, "bed"), P(7, 5, "chest"), P(4, 3, "rug", False), P(7, 2, "table")]
    out.append(design("store_a", "general_store", 10, 8, 2, "plaster", "blue", "gable", [g, u], [P(2, -1, "crates"), P(8, -1, "barrel")],
                      chimneys=[(0.2, 0.6)], awning="g", rise=0.75, win_step=1.8))
    # Provisioner: food and supplies.
    g = row("counter", range(2, 5), 2) + [P(1, 5, "sacks"), P(2, 5, "sacks"), P(5, 5, "barrel"), P(6, 5, "barrel"), P(6, 2, "crates"),
                                           P(4, 4, "table"), P(1, 3, "herbs")]
    out.append(design("provisioner_a", "provisioner", 8, 7, 1, "wood", "thatch", "gable", [g], [P(1, -1, "veg_patch"), P(6, -1, "sacks")],
                      chimneys=[(0.8, 0.5)], awning="r", rise=0.85))
    # Smithy: forge, anvil, quench barrel, grindstone, racks, counter by the door.
    g = [P(7, 5, "forge"), P(6, 3, "anvil"), P(8, 4, "barrel"), P(2, 5, "grindstone"), P(3, 6, "tool_rack"),
         P(6, 6, "weapon_rack"), P(8, 2, "ingot_pile"), P(2, 2, "workbench"), P(3, 1, "counter")]
    out.append(design("forge_a", "blacksmith", 10, 8, 1, "stone", "slate", "hip", [g],
                      [P(1, -1, "woodpile"), P(8, -1, "crates"), P(3, -1, "torch"), P(7, -1, "torch")],
                      chimneys=[(0.8, 0.55)], awning="r", rise=0.8, win_step=2.0))
    # Carpenter: benches, lumber, sawhorses.
    g = [P(2, 5, "workbench"), P(6, 5, "workbench"), P(8, 2, "lumber"), P(8, 4, "lumber"), P(3, 2, "sawhorse"), P(1, 6, "tool_rack"),
         P(5, 2, "counter")]
    out.append(design("carpenter_a", "carpenter", 10, 8, 1, "wood", "red", "gable", [g],
                      [P(1, -1, "woodpile"), P(8, -1, "lumber"), P(2, -1, "sawhorse")], door_w=1.6, rise=0.8, win_step=2.0))
    # Bowyer: bows on racks, a bench; archery butts outside.
    g = [P(2, 4, "workbench"), P(5, 5, "weapon_rack"), P(6, 5, "weapon_rack"), P(4, 2, "counter"), P(1, 2, "lumber")]
    out.append(design("bowyer_a", "bowyer", 8, 7, 1, "wood", "thatch", "hip", [g], [P(1, -1, "target"), P(6, -1, "target")],
                      chimneys=[(0.25, 0.5)], awning="g", rise=0.85))
    # Tailor: loom, spinning wheel, bolts of cloth; a timber house with an overhanging upper floor.
    g = [P(2, 5, "loom"), P(5, 5, "spinning_wheel"), P(6, 3, "cloth_bolts"), P(1, 3, "cloth_bolts"), P(3, 2, "counter"), P(4, 3, "table")]
    u = [P(2, 4, "bed"), P(5, 4, "chest"), P(3, 2, "rug", False)]
    out.append(design("tailor_a", "tailor", 8, 7, 2, "timber", "blue", "gable", [g, u], [P(2, -1, "flowerbed")], jetty=True,
                      chimneys=[(0.8, 0.5)], shutters="wood_d", rise=0.75))
    # Healer: beds for the sick, herbs, a cauldron.
    g = [P(1, 2, "bed"), P(1, 5, "bed"), P(6, 5, "cauldron"), P(6, 2, "herbs"), P(4, 5, "table"), P(5, 3, "candles", False), P(4, 1, "bookshelf")]
    out.append(design("healer_a", "healer", 8, 8, 1, "plaster", "slate", "hip", [g], [P(1, -1, "herbs"), P(6, -1, "flowerbed")],
                      chimneys=[(0.75, 0.5)], shutters="cloth_g", rise=0.8))
    # Warriors' Guild: a drill hall (dummies, racks, armour stands) under battlements, with a tower.
    g = [P(3, 3, "dummy"), P(8, 3, "dummy"), P(1, 7, "weapon_rack"), P(2, 7, "weapon_rack"), P(10, 7, "armor_stand"), P(9, 7, "armor_stand"),
         P(5, 6, "bench"), P(6, 6, "bench"), P(10, 2, "target")]
    out.append(design("warriors_a", "warriors_guild", 12, 9, 1, "stone", "red", "flat", [g],
                      [P(2, -1, "dummy"), P(9, -1, "torch"), P(3, -1, "torch")], tower=(0.9, 0.15), win_step=2.4))
    # Mages' Guild: books, an orb, a cauldron; a study above; a tower with a cone roof.
    g = row("bookshelf", range(1, 4), 7) + [P(6, 4, "orb"), P(3, 3, "table"), P(4, 3, "candles", False), P(7, 6, "cauldron"), P(5, 7, "bookshelf")]
    u = row("bookshelf", range(1, 4), 7) + [P(6, 3, "orb"), P(6, 6, "bed"), P(3, 4, "table"), P(2, 2, "rug", False)]
    out.append(design("mages_a", "mages_guild", 9, 9, 2, "stone", "blue", "hip", [g, u], [P(2, -1, "lantern"), P(6, -1, "lantern")],
                      tower=(0.88, 0.12), rise=0.9, win_step=2.0))
    # Rangers' Guild: a lodge with racks and a long table; archery butts down a lane outside.
    g = [P(2, 5, "weapon_rack"), P(3, 5, "weapon_rack"), P(6, 3, "table_chairs"), P(8, 5, "hearth"), P(1, 2, "bench"), P(7, 1, "barrel")]
    out.append(design("rangers_a", "rangers_guild", 10, 8, 1, "wood", "thatch", "gable", [g],
                      [P(1, -1, "target"), P(3, -1, "target"), P(8, -1, "woodpile")], chimneys=[(0.8, 0.5)], rise=0.85, win_step=2.0))
    # Houses.
    g = [P(3, 3, "table_chairs"), P(6, 4, "hearth"), P(1, 5, "bookshelf"), P(5, 5, "chest"), P(2, 2, "rug", False), P(6, 1, "barrel"), P(1, 1, "sacks")]
    u = [P(2, 4, "bed"), P(5, 4, "bed"), P(5, 2, "chest"), P(4, 5, "painting", False), P(3, 3, "rug", False), P(6, 2, "candles", False)]
    out.append(design("house_a", "house", 8, 7, 2, "ochre", "red", "hip", [g, u], [P(2, -1, "flowerbed"), P(6, -1, "flowerbed"), P(3, -1, "lantern")],
                      chimneys=[(0.3, 0.5)], shutters="cloth_g", rise=0.75))
    g = [P(2, 4, "bed"), P(4, 2, "table_chairs"), P(5, 4, "hearth"), P(1, 1, "chest"), P(3, 3, "rug", False)]
    out.append(design("house_b", "house", 7, 6, 1, "timber", "thatch", "gable", [g], [P(1, -1, "veg_patch"), P(5, -1, "woodpile")],
                      chimneys=[(0.75, 0.5)], shutters="wood_d", rise=1.0))
    g = [P(2, 4, "bed"), P(5, 4, "bed"), P(3, 2, "table_chairs"), P(6, 1, "hearth"), P(1, 1, "barrel")]
    out.append(design("house_c", "house", 8, 6, 1, "stone", "slate", "gable", [g], [P(2, -1, "bench"), P(6, -1, "flowerbed")],
                      chimneys=[(0.2, 0.5)], rise=0.9))
    g = [P(2, 2, "table_chairs"), P(5, 5, "hearth"), P(1, 5, "bookshelf"), P(5, 1, "barrel"), P(3, 4, "rug", False)]
    u = [P(2, 4, "bed"), P(5, 4, "bed"), P(1, 1, "chest"), P(3, 2, "rug", False)]
    out.append(design("house_d", "house", 7, 7, 2, "wood", "red", "hip", [g, u], [P(1, -1, "woodpile"), P(5, -1, "flowerbed")],
                      chimneys=[(0.7, 0.5)], rise=0.8))
    return out


def canon_spec(dz):
    """The voxel_buildings spec for the design facing +y (door on Blender -Y), footprint in the
    anchor's frame: x in [0.5 - w, 0.5], y in [-0.5, d - 0.5]."""
    w, d = dz["w"], dz["d"]
    ox, oy = 0.5 - w, -0.5
    spec = dict(w=w, d=d, storeys=dz["storeys"], walls=dz["walls"], roof=dz["roof"], style=dz["style"],
                jetty=dz.get("jetty", False), shutters=dz.get("shutters"), rise=dz.get("rise", 0.75), seed=sum(map(ord, dz["id"])),
                chimneys=dz.get("chimneys", []), awning=dz.get("awning"), tower=dz.get("tower"), door="y",
                door_w=dz.get("door_w", 0.9), all_faces=True, win_step=dz.get("win_step", 1.6))
    spec["door_off"] = (w // 2 - (w - 1)) - (ox + ox + w) / 2
    return spec, (ox, oy)


def turn_matrix(dz, side):
    """Turns the +y-facing build to face `side` and moves it back so the front-most map cell
    (largest x, smallest y in Blender) is the anchor again."""
    rot = mathutils.Matrix.Rotation(math.radians(TURN[side]), 4, "Z")
    w, d = dz["w"], dz["d"]
    corners = [mathutils.Vector((x, y, 0.0)) for x in (0.5 - w, 0.5) for y in (-0.5, d - 0.5)]
    turned = [rot @ c for c in corners]
    dx = 0.5 - max(c.x for c in turned)
    dy = -0.5 - min(c.y for c in turned)
    return mathutils.Matrix.Translation((round(dx * 2) / 2, round(dy * 2) / 2, 0.0)) @ rot


def split_loose():
    """Each box its own object: the voxelizer casts rays across each object's bounds, so many
    small objects are much quicker than one big object per material."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.polygons) > 12]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="LOOSE")
        bpy.ops.object.mode_set(mode="OBJECT")


def cut_walls(W, D, walls, part):
    """The ground floor seen cut away: `back` = the two far walls at full storey height (their
    inner faces toward the camera), `front` = the two near walls cut low."""
    mesh = B.Mesh()
    rnd = C.rng(11)
    x0, y0 = 0.5 - W, -0.5
    x1, y1 = x0 + W, y0 + D
    t = 0.3
    if part == "back":
        slabs, top = [(x0, y1 - t, x1, y1), (x0, y0, x0 + t, y1 - t)], B.FOOT + B.STOREY
    else:
        slabs, top = [(x0, y0, x1, y0 + t), (x1 - t, y0 + t, x1, y1)], B.FOOT + 0.45
    for sx0, sy0, sx1, sy1 in slabs:
        mesh.box("stone", B.V3(((sx0 + sx1) / 2, (sy0 + sy1) / 2, B.FOOT / 2)), (sx1 - sx0, sy1 - sy0, B.FOOT))
        B._walls(mesh, rnd, walls, sx0, sy0, sx1, sy1, B.FOOT, top, [])
    return mesh.finish("cut_" + part)


def new_scene():
    C.reset()
    B._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(CW, CH, base_from_bottom=BASE, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    return scene


def bake(dz, d):
    names = [f"{dz['id']}_{s}" for s in SIDES]
    if not all(os.path.exists(os.path.join(d, n + ".png")) for n in names):
        scene = new_scene()
        spec, origin = canon_spec(dz)
        B.build(spec, origin)
        V.FILL = False  # only the surface voxels show; the solid insides of walls and roofs cost GBs
        objs = [o for o in bpy.data.objects if o.type == "MESH"]
        V.voxelize(objs, 0.022727, world=True)
        base = {o.name: o.matrix_world.copy() for o in objs}
        for side, name in zip(SIDES, names):
            m = turn_matrix(dz, side)
            for o in objs:
                o.matrix_world = m @ base[o.name]
            scene.render.filepath = os.path.join(d, name + ".png")
            bpy.ops.render.render(write_still=True)
            print("building", name, flush=True)
    for side in SIDES:
        W, D = (dz["w"], dz["d"]) if side in ("+y", "-y") else (dz["d"], dz["w"])
        for part in ("back", "front"):
            name = f"{dz['id']}_{side}_cut{part[0]}"
            if os.path.exists(os.path.join(d, name + ".png")):
                continue
            scene = new_scene()
            cut_walls(W, D, dz["walls"], part)
            V.FILL = False
            V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.022727, world=True)
            scene.render.filepath = os.path.join(d, name + ".png")
            bpy.ops.render.render(write_still=True)
            print("cut", name, flush=True)


def pack(d, out_dir):
    """One small atlas per design and facing (bld_<design>_<side>: the exterior and its two
    cut-away halves), so the game loads only the buildings a town actually has."""
    files = sorted(f[:-4] for f in os.listdir(d) if f.endswith(".png") and not f.startswith("f_"))
    groups = {}
    for name in files:
        key = name[:-5] if name.endswith(("_cutb", "_cutf")) else name
        groups.setdefault(key, []).append(name)
    for key, names in groups.items():
        order = []
        for k, name in enumerate(names, start=1):
            os.replace(os.path.join(d, name + ".png"), os.path.join(d, f"f_{k:04d}.png"))
            order.append((0, name, 0, k))
        try:
            RL.pack("bld_" + key, order, d, out_dir, (CW // 2, CH - BASE), False, cutoff=0.06)
        finally:
            for _r, name, _i, k in order:  # put the frames back under their names
                os.replace(os.path.join(d, f"f_{k:04d}.png"), os.path.join(d, name + ".png"))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    only = argv[2:]
    d = os.path.join(work, "buildings")
    os.makedirs(d, exist_ok=True)
    all_designs = designs()
    with open(os.path.join(ROOT, "data", "building_designs.json"), "w") as fh:
        json.dump({"_comment": "Written by tools/blender/bake_buildings.py: procedural building designs (grid: x along the front, "
                   "y = 0 the front row, door at x = w // 2). floors[f] = furniture of floor f; outside = dressing in front (y < 0).",
                   "designs": all_designs}, fh, indent=1)
    if os.environ.get("PACK"):
        pack(d, out_dir)
        return
    for dz in all_designs:
        if only and dz["id"] not in only:
            continue
        bake(dz, d)


main()
