"""Renders the voxel building kit: wall bays for the two visible faces (A = the front-left
face the game calls +y, B = the front-right face +x) in each wall style, plus doors, awnings,
chimneys and towers, packed into one atlas (kit.png + kit.json) like render_props.py. The
game (scripts/world/building.gd) assembles buildings from these, one bay per map cell.

    blender -b --python tools/blender/render_kit.py -- <out_dir> <work_dir> [piece-group ...]

Groups: walls, awnings, chimney, towers.  Names:
    <style>_<face>_<variant>   style timber|wood|stone, face a|b, variants g_blank0 g_blank1
        g_window0 g_window1 g_door_open g_door_closed u_blank0 u_blank1 u_window0 u_window1
    awning_<face>_<r|g>, chimney, tower_<1|2>_<red|blue|slate|thatch|flat>
Anchors: a bay's anchor is the centre of its outer face at ground level (the game places it
at the cell's face centre); awnings the same for the door bay; chimney and towers their base.
"""
import math
import os
import shutil
import sys

import bpy
import mathutils
import numpy as np

os.environ["RL_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import render_layers as RL  # noqa: E402
import voxel_buildings as B  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
CW, CH, BASE = 256, 704, 80  # canvas (2x pixels); anchor at (CW/2, CH - BASE)
DEPTH = 0.5  # wall thickness of a bay
GROUND_H = 2.4  # ground storey incl. footing: 94 px in the game
UPPER_H = 2.143  # upper storeys: 84 px in the game
STYLES = {"timber": "timber", "wood": "wood", "stone": "stone"}
VARIANTS = ["g_blank0", "g_blank1", "g_window0", "g_window1", "g_door_open", "g_door_closed",
            "u_blank0", "u_blank1", "u_window0", "u_window1"]
SHUTTERS = {"timber": "wood_d", "wood": None, "stone": "wood_d"}
PX = C.PX_PER_UNIT * 2.0  # pixels per world unit along an axis, at 2x


def bay(mesh, style, face, variant, k, seed):
    """One 1-cell bay. Face 'a': wall along x at slot k, outer face at y = 0 (solid y > 0).
    Face 'b': wall along y at slot k, outer face at x = 0 (solid x < 0)."""
    ground = variant.startswith("g")
    rnd = C.rng(seed)
    z0 = 0.0
    z1 = GROUND_H if ground else UPPER_H
    if face == "a":
        x0, x1, y0, y1 = k - 0.5, k + 0.5, 0.0, DEPTH
    else:
        x0, x1, y0, y1 = -DEPTH, 0.0, k - 0.5, k + 0.5
    wz0 = B.FOOT if ground else 0.0
    if ground:
        mesh.box("stone", V3(((x0 + x1) / 2 + (0 if face == "a" else -0.03), (y0 + y1) / 2 + (-0.03 if face == "a" else 0), B.FOOT / 2)),
                 (x1 - x0 + (0 if face == "a" else 0.06), y1 - y0 + (0.06 if face == "a" else 0), B.FOOT))
    if style == "timber":
        timber_bay(mesh, rnd, face, x0, y0, x1, y1, wz0, z1, k)
    else:
        B._walls(mesh, rnd, STYLES[style], x0, y0, x1, y1, wz0, z1, [])
    kind = variant.split("_", 1)[1].rstrip("01")
    if kind == "window":
        # B._windows draws the y0 face and the x1 face: only the one facing us is wanted
        B._windows(mesh, rnd, x0, y0, x1, y1, B.FOOT if ground else 0.0, 1, "none", 0.0, SHUTTERS[style])
    elif kind.startswith("door"):
        dw = 0.95
        recess = "board" if kind == "door_open" else "door"
        if face == "a":
            c = (k, y0 - 0.05, B.FOOT + 1.0)
            mesh.box(recess, V3(c), (dw, 0.1, 2.0))
            mesh.box("timber", V3((k, y0 - 0.08, B.FOOT + 2.06)), (dw + 0.2, 0.14, 0.14))
            for s in (-1, 1):
                mesh.box("timber", V3((k + s * (dw / 2 + 0.05), y0 - 0.06, B.FOOT + 1.0)), (0.1, 0.12, 2.0))
            mesh.box("stone", V3((k, y0 - 0.3, 0.08)), (dw + 0.3, 0.5, 0.16))
            if kind == "door_closed":
                mesh.box("wood", V3((k + 0.3, y0 - 0.12, B.FOOT + 1.0)), (0.06, 0.05, 0.06))
        else:
            c = (x1 + 0.05, k, B.FOOT + 1.0)
            mesh.box(recess, V3(c), (0.1, dw, 2.0))
            mesh.box("timber", V3((x1 + 0.08, k, B.FOOT + 2.06)), (0.14, dw + 0.2, 0.14))
            for s in (-1, 1):
                mesh.box("timber", V3((x1 + 0.06, k + s * (dw / 2 + 0.05), B.FOOT + 1.0)), (0.12, 0.1, 2.0))
            mesh.box("stone", V3((x1 + 0.3, k, 0.08)), (0.5, dw + 0.3, 0.16))


def timber_bay(mesh, rnd, face, x0, y0, x1, y1, z0, z1, k):
    """Plaster between a timber frame: posts at the bay's edges, rails top and bottom, a
    diagonal brace (alternate bays mirror it)."""
    h = z1 - z0
    mesh.box("plaster", V3(((x0 + x1) / 2, (y0 + y1) / 2, z0 + h / 2)), (x1 - x0, y1 - y0, h))

    def put(m, along, z, sa, sz, out=0.04, depth=0.08):
        if face == "a":
            mesh.box(m, V3((along, y0 - out, z)), (sa, depth, sz))
        else:
            mesh.box(m, V3((x1 + out, along, z)), (depth, sa, sz))
    a0, a1 = (x0, x1) if face == "a" else (y0, y1)
    mid = (a0 + a1) / 2
    for a in (a0 + 0.065, a1 - 0.065):
        put("timber", a, z0 + h / 2, 0.13, h)
    for zl in (z0 + 0.06, z1 - 0.07):
        put("timber", mid, zl, 1.0, 0.13)
    sign = 1 if int(round(k * 2)) % 2 == 0 else -1
    n = 7
    for t in range(n):
        f = (t + 0.5) / n
        put("timber", mid + sign * (f - 0.5) * 0.72, z0 + 0.25 + (h - 0.5) * f, 0.16, 0.14, out=0.03)


def new_scene(w, h, base):
    C.reset()
    B._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = 16
    cam = C.camera(w, h, base_from_bottom=base, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    return scene


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def crop_strip(px, ox, oy, k_dx, k_dy, W, H):
    """The 64-px-wide strip of the row image at offset (k_dx, k_dy) from the row origin,
    pasted onto a CWxCH canvas with its anchor at (CW/2, CH-BASE)."""
    out = np.zeros((CH, CW, 4), dtype=np.float32)
    ax, ay = ox + k_dx, oy + k_dy  # the bay's anchor in the row image
    sx0, sx1 = int(round(ax - 32)), int(round(ax + 32))
    for y in range(CH):
        sy = int(round(ay)) - (CH - BASE) + y
        if 0 <= sy < H:
            out[y, CW // 2 - 32:CW // 2 + 32] = px[sy, sx0:sx1]
    return out


def make_walls(d, order, f0):
    f = f0
    K = len(VARIANTS)
    W, H, RB = K * 64 + 256, 560 + K * 36, 90 + K * 20
    for style in STYLES:
        for face in "ab":
            scene = new_scene(W, H, RB)
            mesh = B.Mesh()
            # Slot k along the face; centre the row on the origin.
            slots = {}
            for i, var in enumerate(VARIANTS):
                k = i - K / 2.0
                slots[var] = k
                bay(mesh, style, face, var, k, 1000 + i)
            objs = mesh.finish("row")
            V.voxelize(objs, 0.022727, world=True)
            raw = os.path.join(d, f"row_{style}_{face}.png")
            render(raw)
            px = C.load_rgba(raw)
            for i, var in enumerate(VARIANTS):
                k = slots[var]
                # x axis: +64 px right, +32 down per unit; y axis: +64 right, -32 down
                dx, dy = (k * 64.0, k * 32.0) if face == "a" else (k * 64.0, -k * 32.0)
                out = crop_strip(px, W / 2.0, H - RB, dx, dy, W, H)
                C.save_rgba(out, os.path.join(d, f"f_{f:04d}.png"))
                order.append((0, f"{style}_{face}_{var}", 0, f))
                f += 1
            print("row", style, face, flush=True)
    return f


def make_single(d, order, f, name, fn, w=CW, h=CH, base=BASE):
    scene = new_scene(w, h, base)
    mesh = B.Mesh()
    extra = fn(mesh) or []
    mesh.finish("p")
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    V.voxelize(objs, 0.022727, world=True)
    render(os.path.join(d, f"f_{f:04d}.png"))
    order.append((0, name, 0, f))
    print("piece", name, flush=True)
    return f + 1


def awning(face, cloth):
    def build(mesh):
        aw = 1.8
        for k in range(int(aw / 0.25) + 1):
            m = f"cloth_{cloth}" if k % 2 == 0 else "cloth_w"
            a = -aw / 2 + 0.125 + k * 0.25
            if face == "a":
                mesh.box(m, V3((a, -0.45, 2.45)), (0.25, 0.95, 0.04), (V3((1, 0, 0)), V3((0, 1, 0.45)).normalized(), V3((0, -0.45, 1)).normalized()))
            else:
                mesh.box(m, V3((0.45, a, 2.45)), (0.95, 0.25, 0.04), (V3((1, 0, -0.45)).normalized(), V3((0, 1, 0)), V3((0.45, 0, 1)).normalized()))
        return []
    return build


def chimney(mesh):
    mesh.box("stone", V3((0, 0, 0.7)), (0.5, 0.5, 1.4))
    mesh.box("stone_l", V3((0, 0, 1.46)), (0.62, 0.62, 0.12))
    return []


def tower(storeys, roof):
    def build(mesh):
        th = (GROUND_H + (storeys - 1) * UPPER_H) + 84 * 0.9 / 39.19
        s = 1.5
        mesh.box("stone", V3((0, 0, th / 2)), (s, s, th))
        rnd = C.rng(5 + storeys)
        B._walls(mesh, rnd, "stone", -s / 2, -s / 2, s / 2, s / 2, 0.0, th, [])
        for z in (th * 0.45, th * 0.75):
            mesh.box("board", V3((0, -s / 2 - 0.03, z)), (0.12, 0.08, 0.5))
            mesh.box("board", V3((s / 2 + 0.03, 0, z)), (0.08, 0.12, 0.5))
        extra = []
        if roof == "flat":
            mesh.box("slate1", V3((0, 0, th + 0.02)), (s, s, 0.06))
            for k in range(4):
                for sg in (-1, 1):
                    mesh.box("stone_l", V3((-s / 2 + 0.2 + k * 0.37, sg * (s / 2 - 0.1), th + 0.25)), (0.25, 0.2, 0.45))
                    mesh.box("stone_l", V3((sg * (s / 2 - 0.1), -s / 2 + 0.2 + k * 0.37, th + 0.25)), (0.2, 0.25, 0.45))
        else:
            cone = C.cone(s * 0.78, 0.0, s * 1.5, (0, 0, th + s * 0.75), verts=4, rotation=(0, 0, math.pi / 4))
            C.assign(cone, B.mat(f"{roof}1"))
            extra.append(cone)
        return extra
    return build


def dormer(kind):
    """A gabled dormer on a front-left-facing roof slope (pitch 36/44): a small window wall under
    its own tiled gable. The walls stop at the slope (the slope itself isn't drawn: the game's
    roof is under it). Anchor: the slope point under the middle of the dormer."""
    def build(mesh):
        r = 36.0 / 44.0
        rnd = C.rng(77)
        y0, y1 = -0.6, 0.6  # front face at y0, back into the slope (the slope is z = r * y)
        zt = 1.15 - r * 0.6
        k = 0
        while y0 + 0.05 * k < y1 - 1e-6:
            y = y0 + 0.025 + 0.05 * k
            zbot = r * (y - 0.025) - 0.01
            if zt - zbot > 0.05:
                mesh.box("plaster", V3((0, y, (zbot + zt) / 2)), (1.1, 0.05, zt - zbot))
            k += 1
        zf = r * y0 - 0.01  # the slope at the front face
        for sx in (-0.55, 0.55):
            mesh.box("timber", V3((sx, y0 - 0.03, (zf + zt) / 2)), (0.1, 0.08, zt - zf))
        wz = (zf + zt) / 2 + 0.1
        mesh.box("glass", V3((0, y0 - 0.04, wz)), (0.42, 0.06, 0.55))
        mesh.box("timber", V3((0, y0 - 0.06, wz)), (0.07, 0.06, 0.55))
        mesh.box("timber", V3((0, y0 - 0.06, wz - 0.3)), (0.56, 0.08, 0.07))
        mesh.box("timber", V3((0, y0 - 0.06, wz + 0.3)), (0.56, 0.08, 0.07))
        B._roof(mesh, rnd, kind, "gable", 0.0, (y0 + y1) / 2 + 0.05, 1.2, 1.55, zt, 0.45, over=0.16)
        return []
    return build


def rock(variant, low=False):
    """A block of mine rock about hero height (the game rings a cave's floor with them);
    `low`: a knee-high one for the near side, so the chamber stays open to the camera."""
    import voxel_props as P

    def build(mesh):
        P.COLS["mine_rock"] = [(0.0, "#2e2a25"), (0.5, "#4a443c"), (1.0, "#6c6458")]
        P.COLS["mine_rock2"] = [(0.0, "#34302a"), (0.5, "#51493f"), (1.0, "#746a58")]
        P._m.clear()
        h = (0.55, 0.45, 0.7, 0.5)[variant] if low else (1.7, 1.5, 1.95, 1.6)[variant]
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, h / 2))
        o = bpy.context.active_object
        o.scale = (1.05, 1.05, h)
        C.roughen(o, amount=0.18, scale=3.5, seed=variant * 7 + 3, levels=2, simple=True)
        C.assign(o, P.mat("mine_rock" if variant % 2 == 0 else "mine_rock2"))
        if variant in (1, 3) and not low:
            r = C.rng(40 + variant)
            for _ in range(6):
                P.ball("copper", (r.uniform(-0.3, 0.3), -0.5, r.uniform(0.4, h - 0.3)), r.uniform(0.07, 0.13))
        return []
    return build


def main():
    argv =sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    groups = argv[2:] or ["walls", "awnings", "chimney", "towers"]
    d = os.path.join(work, "kit")
    if os.environ.get("REPACK"):
        order = []
        names = os.path.join(d, "order.txt")
        for line in open(names):
            f, name = line.split()
            order.append((0, name, 0, int(f)))
        RL.pack("kit", order, d, out_dir, (CW // 2, CH - BASE), False, cutoff=0.06)
        return
    order = []
    f = 1
    names = os.path.join(d, "order.txt")
    if argv[2:] and os.path.exists(names):  # only some groups: keep the frames already rendered
        for line in open(names):
            ff, name = line.split()
            order.append((0, name, 0, int(ff)))
            f = max(f, int(ff) + 1)
    else:
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    if "dormer" in groups:
        for kind in ("red", "blue", "slate"):
            f = make_single(d, order, f, f"dormer_{kind}", dormer(kind))
    if "rock_low" in groups:
        for v in range(4):
            f = make_single(d, order, f, f"rock_low_{v}", rock(v, low=True))
    if "rock" in groups:
        for v in range(4):
            f = make_single(d, order, f, f"rock_{v}", rock(v))
    if "walls" in groups:
        f = make_walls(d, order, f)
    if "awnings" in groups:
        for face in "ab":
            for cloth in "rg":
                f = make_single(d, order, f, f"awning_{face}_{cloth}", awning(face, cloth))
    if "chimney" in groups:
        f = make_single(d, order, f, "chimney", chimney)
    if "towers" in groups:
        for st in (1, 2):
            for roof in ("red", "blue", "slate", "thatch", "flat"):
                f = make_single(d, order, f, f"tower_{st}_{roof}", tower(st, roof))
    with open(os.path.join(d, "order.txt"), "w") as fh:
        for _, name, _, ff in order:
            fh.write(f"{ff} {name}\n")
    RL.pack("kit", order, d, out_dir, (CW // 2, CH - BASE), False, cutoff=0.06)


main()
