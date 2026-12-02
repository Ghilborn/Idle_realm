"""Voxel swamp ground: murky water (the meadow water, dirtier, with duckweed and lily pads) and
swamp carpet tiles (moss, marsh sedge with cattails, mossy bog with mushrooms, muddy bog), each
covering its whole cell so no flat ground shows. Writes the water into terrain.png row 15
(cols 0-5, TerrainArt.WATER_SWAMP) and appends the carpets to grass.png from column 28
(TerrainArt.GRASS_SWAMP_*).

    blender -b --python tools/blender/render_swamp.py -- <assets/rendered dir> <work_dir>
"""
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxelize as V  # noqa: E402

N_WATER = 6
GRASS_FIRST = 28  # first swamp column in grass.png
_m = {}


def mat(name, lo, hi, scale=12.0):
    if name not in _m:
        _m[name] = C.noise_material(name, [(0.0, lo), (1.0, hi)], scale=scale, bump=0.0)
    return _m[name]


def box(m, c, s, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
    o = bpy.context.active_object
    o.scale = s
    o.rotation_euler = rot
    C.assign(o, m)
    return o


def lily(rnd, x, y):
    """A round lily pad with a notch, sometimes a pale flower."""
    pad = mat("lily", "#3e6a24", "#5a8a30")
    r = rnd.uniform(0.05, 0.08)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            px, py = dx * r / 3, dy * r / 3
            if px * px + py * py <= r * r and not (dx > 0 and abs(dy) <= 0):
                box(pad, (x + px, y + py, -0.022), (r / 3 + 0.004, r / 3 + 0.004, 0.012))
    if rnd.random() < 0.3:
        box(mat("lily_fl", "#e8d8e0", "#f8f0f4"), (x, y, -0.005), (0.03, 0.03, 0.025))
        box(mat("lily_c", "#d8b428", "#f0d040"), (x, y, 0.01), (0.012, 0.012, 0.012))


def swamp_water(rnd):
    """The meadow water muddied: olive-brown depths, greenish ripples, scum, duckweed, lily pads."""
    box(mat("sw_deep", "#16303a", "#1e3a42"), (0, 0, -0.06), (1.0, 1.0, 0.04))
    for _ in range(40):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("sw_mid", "#2a4a50", "#365852"), (x, y, -0.035), (rnd.uniform(0.08, 0.22), 0.045, 0.02))
    for _ in range(8):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        box(mat("sw_ripple", "#58786e", "#6c8a7c"), (x, y, -0.028), (rnd.uniform(0.06, 0.16), 0.023, 0.02))
    for _ in range(rnd.randint(2, 7)):  # a little duckweed, in drifts
        cx, cy = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)
        for _ in range(rnd.randint(2, 6)):
            box(mat("duckweed", "#6a8a2a", "#8aa83a"), (cx + rnd.uniform(-0.05, 0.05), cy + rnd.uniform(-0.05, 0.05), -0.026),
                (0.023, 0.023, 0.016))
    for _ in range(1 if rnd.random() < 0.35 else 0):
        lily(rnd, rnd.uniform(-0.32, 0.32), rnd.uniform(-0.32, 0.32))
    if rnd.random() < 0.5:
        box(mat("sw_glint", "#a8b898", "#c8d4b8"), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), -0.024), (0.04, 0.023, 0.02))


MOSS = [("moss0", "#20321a", "#2a3e1c"), ("moss1", "#2c461c", "#3a5622"), ("moss2", "#445c28", "#546c2e"), ("moss3", "#626e2e", "#76803a")]


def base(rnd, kind):
    """A full-cell bed under everything, so the cell never shows flat ground."""
    if kind == "mud":
        box(mat("mud", "#2e2418", "#4a3a26"), (0, 0, 0.006), (1.0, 1.0, 0.012))
    else:
        box(mat("moss_bed", "#24361a", "#30441e"), (0, 0, 0.006), (1.0, 1.0, 0.012))


def moss_mounds(rnd, n, hmax=0.06):
    for _ in range(n):
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        h = rnd.uniform(0.015, hmax)
        m = MOSS[min(3, int(h / hmax * 4))]
        s = rnd.uniform(0.04, 0.12)
        box(mat(*m), (x, y, h / 2), (s, s * rnd.uniform(0.7, 1.3), h))


def sedge(rnd, n, hr=(0.08, 0.3)):
    cols = [("sedge0", "#4a5a22", "#5e6e2a"), ("sedge1", "#6a7430", "#7e8a3a"), ("sedge2", "#8a8440", "#a09a4c")]
    for _ in range(n):
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        h = rnd.uniform(*hr)
        lx, ly = rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)
        box(mat(*cols[rnd.randrange(3)]), (x + lx * h * 0.5, y + ly * h * 0.5, h / 2), (0.024, 0.024, h), (ly * 0.9, -lx * 0.9, 0))


def cattails(rnd, n):
    for _ in range(n):
        x, y = rnd.uniform(-0.38, 0.38), rnd.uniform(-0.38, 0.38)
        h = rnd.uniform(0.3, 0.42)
        box(mat("ct_stem", "#5a6a2a", "#6e7e34"), (x, y, h / 2), (0.022, 0.022, h))
        box(mat("ct_head", "#4a2e18", "#6a4224"), (x, y, h + 0.04), (0.04, 0.04, 0.09))


def puddles(rnd, n):
    for _ in range(n):
        x, y = rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35)
        box(mat("puddle", "#26341e", "#34442a"), (x, y, 0.014), (rnd.uniform(0.12, 0.22), rnd.uniform(0.08, 0.16), 0.006))
        for _ in range(3):
            box(mat("duckweed", "#6a8a2a", "#8aa83a"), (x + rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.04, 0.04), 0.018), (0.023, 0.023, 0.006))


def mushrooms(rnd, n):
    for _ in range(n):
        x, y = rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35)
        cap = mat(*rnd.choice([("mush_tan", "#b89a6a", "#d0b480"), ("mush_red", "#8a2a1e", "#a83a2a"), ("mush_pale", "#c8c4b0", "#e0dccc")]))
        box(mat("stem", "#d8d0bc", "#ece4d0"), (x, y, 0.03), (0.022, 0.022, 0.05))
        box(cap, (x, y, 0.065), (0.06, 0.06, 0.025))


def twig(rnd):
    x, y = rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25)
    box(mat("twig", "#3a2a1a", "#52402a"), (x, y, 0.025), (rnd.uniform(0.2, 0.32), 0.035, 0.035), (0, 0, rnd.uniform(0, 3.14)))


def carpet(k, rnd):
    kind = k // 3  # 0 moss, 1 marsh, 2 mossy bog, 3 muddy bog (3 variants each)
    if kind == 0:
        base(rnd, "moss")
        moss_mounds(rnd, 260)
        sedge(rnd, 40, (0.05, 0.14))
    elif kind == 1:
        base(rnd, "moss")
        moss_mounds(rnd, 120, 0.04)
        puddles(rnd, 1)
        sedge(rnd, 260)
        cattails(rnd, rnd.randint(2, 4))
    elif kind == 2:
        base(rnd, "moss")
        moss_mounds(rnd, 220, 0.07)
        mushrooms(rnd, rnd.randint(2, 4))
        twig(rnd)
        sedge(rnd, 50, (0.05, 0.16))
    else:
        base(rnd, "mud")
        puddles(rnd, 2)
        moss_mounds(rnd, 110, 0.05)
        sedge(rnd, 110, (0.06, 0.22))


N_CARPET = 12


def render(fn, seed, path_out, catcher):
    C.reset()
    _m.clear()
    scene = bpy.context.scene
    scene.cycles.samples = 24
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=1)  # 2x supersampled cell, ART_SCALE px per world px
    cam.data.ortho_scale /= 2
    C.lights()
    if catcher:
        C.shadow_catcher(size=1.0)
    fn(C.rng(seed))
    V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], 0.022727, world=True)
    scene.render.filepath = path_out
    bpy.ops.render.render(write_still=True)
    return C.downsample(C.load_rgba(path_out), 2)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    assets, work = argv[0], argv[1]
    only = argv[2] if len(argv) > 2 else "all"
    os.makedirs(work, exist_ok=True)
    if only in ("all", "water"):
        cells = [render(swamp_water, 900 + k, os.path.join(work, f"swamp_water_{k}.png"), False) for k in range(N_WATER)]
        terr_path = os.path.join(assets, "terrain.png")
        terr = C.load_terrain(terr_path)
        for k, c in enumerate(cells):
            K = round(64 * C.ART_SCALE)
            terr[15 * K:16 * K, k * K:(k + 1) * K] = c
        C.save_terrain(terr, terr_path)
        print("swamp water -> terrain row 15", flush=True)
    if only in ("all", "carpet"):
        cells = [render(lambda r, k=k: carpet(k, r), 950 + k, os.path.join(work, f"swamp_carpet_{k}.png"), True) for k in range(N_CARPET)]
        g_path = os.path.join(assets, "grass.png")
        g = C.load_grass(g_path)[:, :GRASS_FIRST * round(64 * C.ART_SCALE)]
        C.save_grass(np.concatenate([g] + cells, axis=1), g_path)
        print("swamp carpet -> grass cols", GRASS_FIRST, "-", GRASS_FIRST + N_CARPET - 1, flush=True)


main()
