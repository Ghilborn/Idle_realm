"""Voxel ground tiles: water (ripples, glints, depth), dirt paths (ruts, pebbles, tufts at the
edges) and major roads (flagstones with mortar, worn kerb stones), in the approved voxel_hd look.
Each tile covers one map cell; rows of 64 x 64 tiles (the diamond in the bottom 32 px), rendered
at 2x and halved. Also a preview scene (pond, path, road, grass carpet, hero for scale).

    blender -b --python tools/blender/render_ground.py -- <out_dir> <work_dir> <sheets_dir> [--only=shore_sand,...] [--nvar=2]
Writes ground_water.png, ground_path.png, ground_road.png and ground_preview.png.
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
N_VAR = 6
_m = {}


def mat(name, lo, hi, scale=12.0):
    if name not in _m:
        _m[name] = C.noise_material(name, [(0.0, lo), (1.0, hi)], scale=scale, bump=0.0)
    return _m[name]


def box(m, c, s):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
    o = bpy.context.active_object
    o.scale = s
    C.assign(o, m)
    return o


def water(rnd, ox=0.0, oy=0.0):
    """Still water: a deep base, a lighter surface broken into ripple bands, and white glints."""
    box(mat("w_deep", "#123a5a", "#1a4a6e"), (ox, oy, -0.06), (1.0, 1.0, 0.04))
    for _ in range(40):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("w_mid", "#1e5a82", "#2a6e98"), (ox + x, oy + y, -0.035), (rnd.uniform(0.08, 0.22), 0.045, 0.02))
    for _ in range(8):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("w_ripple", "#4a8ab8", "#6aa6d0"), (ox + x, oy + y, -0.028), (rnd.uniform(0.06, 0.16), 0.023, 0.02))
    for _ in range(2):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("w_glint", "#d8ecf8", "#ffffff"), (ox + x, oy + y, -0.024), (rnd.uniform(0.023, 0.06), 0.023, 0.02))


def path(rnd, ox=0.0, oy=0.0):
    """A trodden dirt track: packed earth, two darker ruts, scattered pebbles and grass tufts."""
    box(mat("d_base", "#5e4a32", "#7a6244"), (ox, oy, -0.01), (1.0, 1.0, 0.02))
    for k in range(70):
        x, y = rnd.uniform(-0.48, 0.48), rnd.uniform(-0.48, 0.48)
        box(mat("d_spot", "#6e5a3e", "#8e7652"), (ox + x, oy + y, 0.004), (rnd.uniform(0.03, 0.09), rnd.uniform(0.03, 0.09), 0.02))
    for rut in (-0.2, 0.2):
        for k in range(10):
            y = -0.45 + k * 0.1
            box(mat("d_rut", "#3e3020", "#4e3c28"), (ox + rut + rnd.uniform(-0.02, 0.02), oy + y, 0.002), (0.07, 0.11, 0.015))
    for _ in range(9):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("d_peb", "#7a766c", "#a8a296"), (ox + x, oy + y, 0.02), (rnd.uniform(0.03, 0.06), rnd.uniform(0.03, 0.05), 0.035))
    for _ in range(6):
        x = rnd.choice((-0.45, 0.45)) + rnd.uniform(-0.04, 0.04)
        y = rnd.uniform(-0.45, 0.45)
        for _b in range(5):
            h = rnd.uniform(0.05, 0.11)
            box(mat("d_tuft", "#3e5a26", "#5a7a32"), (ox + x + rnd.uniform(-0.03, 0.03), oy + y + rnd.uniform(-0.03, 0.03), h / 2), (0.023, 0.023, h))


def road(rnd, ox=0.0, oy=0.0):
    """A paved road: a bed of mortar under 2 x 2 flagstones a cell, each a little raised, worn and
    tinted; a pebble or a weed in the cracks now and then."""
    box(mat("r_bed", "#3e3a34", "#4e4840"), (ox, oy, -0.01), (1.0, 1.0, 0.02))
    for i in range(2):
        for j in range(2):
            cx, cy = -0.25 + i * 0.5 + rnd.uniform(-0.02, 0.02), -0.25 + j * 0.5 + rnd.uniform(-0.02, 0.02)
            tone = rnd.choice((("r_s0", "#7e776a", "#9a9384"), ("r_s1", "#8a8274", "#a69e8e"), ("r_s2", "#6e685c", "#888172")))
            box(mat(*tone), (ox + cx, oy + cy, 0.025), (rnd.uniform(0.4, 0.45), rnd.uniform(0.4, 0.45), rnd.uniform(0.04, 0.06)))
            if rnd.random() < 0.5:  # a chip or a worn dip
                box(mat("r_wear", "#5e584e", "#6e685c"), (ox + cx + rnd.uniform(-0.12, 0.12), oy + cy + rnd.uniform(-0.12, 0.12), 0.05),
                    (rnd.uniform(0.05, 0.1), rnd.uniform(0.05, 0.1), 0.012))
    if rnd.random() < 0.4:
        x = rnd.choice((-0.5, 0.0, 0.5)) * 0.98
        for _b in range(4):
            h = rnd.uniform(0.04, 0.08)
            box(mat("r_weed", "#3e5a26", "#5a7a32"), (ox + x + rnd.uniform(-0.02, 0.02), oy + rnd.uniform(-0.4, 0.4), h / 2), (0.023, 0.023, h))


def shore_sand(rnd, ox=0.0, oy=0.0):
    """A sandy bank: damp sand in low steps, drifts of paler dry sand, a few pebbles and bits of shell."""
    box(mat("s_base", "#9a845a", "#b39a6a"), (ox, oy, -0.01), (1.0, 1.0, 0.02))
    for _ in range(60):  # grain: flat patches a step up, in the sand's own tones
        x, y = rnd.uniform(-0.48, 0.48), rnd.uniform(-0.48, 0.48)
        box(mat(*rnd.choice((("s_a", "#a8905f", "#c0a878"), ("s_b", "#8c7650", "#a38c60"), ("s_c", "#b8a070", "#d0bb8c")))),
            (ox + x, oy + y, 0.006), (rnd.uniform(0.05, 0.2), rnd.uniform(0.03, 0.07), 0.023))
    for _ in range(7):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("s_peb", "#767068", "#a09888"), (ox + x, oy + y, 0.02), (rnd.uniform(0.03, 0.06), rnd.uniform(0.03, 0.05), 0.035))
    for _ in range(2):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("s_shell", "#e0d4bc", "#f2ead8"), (ox + x, oy + y, 0.016), (0.03, 0.03, 0.03))


def shore_pebble(rnd, ox=0.0, oy=0.0):
    """A pebbly river bank: damp brown silt almost covered in rounded stones of many sizes."""
    box(mat("p_base", "#5a5042", "#6e6352"), (ox, oy, -0.01), (1.0, 1.0, 0.02))
    tones = (("p_a", "#6c675e", "#8a847a"), ("p_b", "#7c756a", "#9c958a"), ("p_c", "#5a564f", "#746e64"), ("p_d", "#867a66", "#a3967e"))
    for _ in range(70):
        x, y = rnd.uniform(-0.47, 0.47), rnd.uniform(-0.47, 0.47)
        r = rnd.choice((0.03, 0.04, 0.04, 0.06, 0.08))
        m = mat(*rnd.choice(tones))
        box(m, (ox + x, oy + y, 0.012), (r * 1.5, r, 0.03))
        box(m, (ox + x, oy + y, 0.012), (r, r * 1.5, 0.03))
        box(m, (ox + x, oy + y, 0.012 + r * 0.35), (r, r, 0.03))


def fallen_log(rnd, ox=0.0, oy=0.0):
    """A fallen trunk: ridged bark, a pale sawn end with rings, two branch stubs (a prop, not a ground tile)."""
    a = rnd.uniform(0.2, 0.6) if rnd.random() < 0.5 else rnd.uniform(1.0, 1.4)
    d = V3((math.cos(a), math.sin(a), 0.0))
    side = V3((-d.y, d.x, 0.0))
    up = V3((0.0, 0.0, 1.0))
    rot = (math.pi / 2, 0, a + math.pi / 2)
    C.assign(C.cylinder(0.13, 0.84, (ox, oy, 0.13), rotation=rot, verts=16), mat("l_bark", "#3e2c1c", "#5e4630", 18.0))
    for k in range(26):  # bark ridges along the trunk
        t = rnd.uniform(-0.38, 0.3)
        g = rnd.uniform(0.0, math.pi)
        c = V3((ox, oy, 0.13)) + d * t + (side * math.cos(g) + up * math.sin(g)) * 0.13
        o = box(mat(*rnd.choice((("l_r1", "#6a5038", "#7e6248"), ("l_r2", "#33241a", "#443022")))), c, (rnd.uniform(0.08, 0.22), 0.03, 0.03))
        o.rotation_euler = (0, 0, a)
    for e in (-1, 1):
        C.assign(C.cylinder(0.11, 0.02, V3((ox, oy, 0.13)) + d * 0.425 * e, rotation=rot, verts=16), mat("l_end", "#b08a58", "#c8a470"))
        C.assign(C.cylinder(0.065, 0.024, V3((ox, oy, 0.13)) + d * 0.428 * e, rotation=rot, verts=12), mat("l_ring", "#8a6840", "#9a784c"))
    for t, g in ((0.1, 0.9), (-0.2, 2.0)):
        n = side * math.cos(g) + up * math.sin(g)
        box(mat("l_bark", "", "", 18.0), V3((ox, oy, 0.13)) + d * t + n * 0.17, (0.05, 0.05, 0.1))


KINDS = {"water": water, "path": path, "road": road, "shore_sand": shore_sand, "shore_pebble": shore_pebble, "fallen_log": fallen_log}


def render_tile(fn, seed, path_out):
    C.reset()
    _m.clear()
    scene = bpy.context.scene
    scene.cycles.samples = 24
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=1)  # 2x supersampled cell, ART_SCALE px per world px
    cam.data.ortho_scale /= 2
    C.lights()
    fn(C.rng(seed))
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.022727, world=True)
    if fn is fallen_log:
        C.shadow_catcher()
    scene.render.filepath = path_out
    bpy.ops.render.render(write_still=True)
    return C.downsample(C.load_rgba(path_out), 2)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work, sheets = argv[0], argv[1], argv[2]
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    tiles = {}
    n_var = next((int(a[7:]) for a in argv if a.startswith("--nvar=")), N_VAR)
    only = next((a[7:].split(",") for a in argv if a.startswith("--only=")), ["water", "path", "road"])
    for name in only:
        fn = KINDS[name]
        cells = [render_tile(fn, 50 + 7 * k + len(name), os.path.join(work, f"{name}_{k}.png")) for k in range(n_var)]
        tiles[name] = cells
        C.save_rgba(np.concatenate(cells, axis=1), os.path.join(out_dir, f"ground_{name}.png"))
        print("ground", name, flush=True)
    if C.ART_SCALE != 1.0 or "road" not in tiles:
        return  # (the preview scene below is laid out for 64 px cells)
    # Preview: a 12 x 12 patch, grass carpet everywhere, a pond, a winding path, a road; the hero.
    grass = C.load_grass(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered", "grass.png"))
    gcells = [grass[:, k * 64:(k + 1) * 64] for k in range(grass.shape[1] // 64)]
    n = 12
    W, H = n * 64 + 64, n * 32 + 160
    canvas = np.zeros((H, W, 4), dtype=np.float32)
    canvas[..., 0:3] = (0.12, 0.11, 0.09)
    canvas[..., 3] = 1.0
    base = C.load_rgba(os.path.join(os.path.dirname(__file__), "..", "..", "assets", "rendered", "terrain.png"))
    ground = base[64:128, 0:64]  # a plain grass ground tile from the terrain sheet

    def paste(img, i, j):
        sx, sy = W // 2 + (i - j) * 32 - 32, 100 + (i + j) * 16 - 32
        h, w = img.shape[:2]
        reg = canvas[sy:sy + h, sx:sx + w]
        a = img[..., 3:4]
        reg[..., 0:3] = img[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)

    rnd = C.rng(3)
    for s in range(2 * n - 1):
        for i in range(n):
            j = s - i
            if not 0 <= j < n:
                continue
            pond = (i - 3) ** 2 + (j - 8) ** 2 < 7
            on_road = i in (8, 9)
            on_path = i < 8 and j in (1 + i // 2, 2 + i // 2)
            if pond:
                paste(tiles["water"][(i * 3 + j) % N_VAR], i, j)
            elif on_road:
                paste(tiles["road"][(i * 5 + j) % N_VAR], i, j)
            elif on_path:
                paste(tiles["path"][(i + j * 2) % N_VAR], i, j)
            else:
                paste(ground, i, j)
                paste(gcells[rnd.randrange(len(gcells))], i, j)
    f = 256
    hero = None
    for name in ("clothes", "male_head1", "longsword"):
        layer = C.load_rgba(os.path.join(sheets, f"{name}.png"))[5 * f:6 * f, 0:f]
        layer = C.downsample(layer, 2)
        if hero is None:
            hero = layer.copy()
        else:
            a = layer[..., 3:4]
            hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
            hero[..., 3:4] = np.maximum(hero[..., 3:4], a)
    sx, sy = W // 2 + (6 - 5) * 32 - 64, 100 + (6 + 5) * 16 - 98
    reg = canvas[sy:sy + 128, sx:sx + 128]
    a = hero[..., 3:4]
    reg[..., 0:3] = hero[..., 0:3] * a + reg[..., 0:3] * (1.0 - a)
    big = np.repeat(np.repeat(canvas, 2, axis=0), 2, axis=1)
    C.save_rgba(big, os.path.join(out_dir, "ground_preview.png"))
    print("preview done", flush=True)


main()
