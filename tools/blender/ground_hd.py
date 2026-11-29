"""Detail pass on the meadow ground (docs/plans/ground_redesign.md, track A): grass base, long grass carpet,
dirt, shore sand, one farm-field tile and a dry lakebed tile, at A 2.0 (fine voxels, real Cycles light).
Ground cells tile, so blades / stones near an edge are also placed one cell over (wrapped), and the result
is masked to the cell's diamond. Tiles are 128 px (2.0 x 64), the diamond in the bottom 64 px.

    blender -b --python tools/blender/ground_hd.py -- <out_dir> [--only=grass,carpet,dirt,sand,field,lakebed]
            [--var=N] [--samples=16] --art-scale=2.0
Writes <out_dir>/hd_<kind>_<var>.png (the sheet cell). Not wired into the sheets yet (tier 1 mock-up).
"""
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
os.environ["TERRAIN_NO_MAIN"] = "1"
import common as C  # noqa: E402
import voxelize as V  # noqa: E402
import render_terrain as T  # noqa: E402  (the periodic ground material)

VOX = 0.0113636  # half the A 2.0 edge (0.022727): 8x the voxels, finer than the old tier-1 look
_m = {}


def mat(name, lo, hi, scale=14.0):
    if name not in _m:
        _m[name] = C.noise_material(name, [(0.0, lo), (1.0, hi)], scale=scale, bump=0.0)
    return _m[name]


_tmpl = {}


def _template(kind):
    """bpy.ops primitives get slower with every object (O(n^2): 1500 cubes = 90 s); copies of one mesh are instant."""
    if kind not in _tmpl or _tmpl[kind].name not in bpy.data.meshes:
        me = bpy.data.meshes.new("tmpl_" + kind)
        bm = bmesh.new()
        if kind == "cube":
            bmesh.ops.create_cube(bm, size=1.0)
        else:
            bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.5)
        bm.to_mesh(me)
        bm.free()
        _tmpl[kind] = me
    return _tmpl[kind]


def _make(kind, m, c, s, rot):
    o = bpy.data.objects.new("b", _template(kind).copy())
    bpy.context.scene.collection.objects.link(o)
    o.location = c
    o.scale = s
    o.rotation_euler = rot
    C.assign(o, m)
    return o


def box(m, c, s, rot=(0.0, 0.0, 0.0)):
    return _make("cube", m, c, s, rot)


def blob(m, c, s):
    """A rounded stone: a squashed sphere (voxelised later)."""
    return _make("sphere", m, c, s, (0.0, 0.0, 0.0))


def wrapped(x, y, reach=0.12):
    """The cell offsets a thing at (x, y) must also be drawn at, so edges meet the neighbours'."""
    xs = [0.0] + ([-1.0] if x > 0.5 - reach else []) + ([1.0] if x < -0.5 + reach else [])
    ys = [0.0] + ([-1.0] if y > 0.5 - reach else []) + ([1.0] if y < -0.5 + reach else [])
    return [(dx, dy) for dx in xs for dy in ys]


def stalk(m_base, m_tip, x, y, h, lean, w=0.014, wrap=True):
    """A curved blade: a base segment and a leaning, lighter tip segment."""
    for dx, dy in (wrapped(x, y) if wrap else [(0.0, 0.0)]):
        px, py = x + dx, y + dy
        h1 = h * 0.58
        box(m_base, (px + lean[0] * h1 * 0.5, py + lean[1] * h1 * 0.5, h1 / 2), (w, w, h1), (lean[1] * 0.9, -lean[0] * 0.9, 0.0))
        tx, ty = px + lean[0] * h1, py + lean[1] * h1
        h2 = h - h1
        l2 = (lean[0] * 2.2, lean[1] * 2.2)
        box(m_tip, (tx + l2[0] * h2 * 0.5, ty + l2[1] * h2 * 0.5, h1 + h2 / 2), (w * 0.8, w * 0.8, h2), (l2[1] * 0.9, -l2[0] * 0.9, 0.0))


GREEN_BASE = [("gb0", "#223818", "#2e4a22"), ("gb1", "#2e4a20", "#3e5e2a"), ("gb2", "#3a5a26", "#4e7232")]
GREEN_TIP = [("gt0", "#4e7232", "#6a8a3a"), ("gt1", "#5e8238", "#7c9a40"), ("gt2", "#6f9a3e", "#8cb04c")]


def blades(rnd, n, hr, spread=0.5):
    for _ in range(n):
        x, y = rnd.uniform(-spread, spread), rnd.uniform(-spread, spread)
        h = rnd.uniform(*hr)
        k = min(2, int((h - hr[0]) / max(1e-6, hr[1] - hr[0]) * 3))
        lean = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4))
        stalk(mat(*GREEN_BASE[rnd.randrange(3) if k == 0 else k]), mat(*GREEN_TIP[min(2, k + rnd.randrange(2))]), x, y, h, lean)


def clover(rnd, n):
    m1, m2 = mat("cl_a", "#2e5a26", "#3e7232"), mat("cl_b", "#4a8238", "#62a048")
    for _ in range(n):
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        for dx, dy in wrapped(x, y):
            for a in range(3):  # three leaflets round a point
                ang = a * 2.094 + rnd.uniform(0, 0.5)
                box(m1 if a else m2, (x + dx + 0.03 * math.cos(ang), y + dy + 0.03 * math.sin(ang), 0.022), (0.05, 0.04, 0.016), (0, 0, ang))


def flowers(rnd, n, cols):
    for _ in range(n):
        x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.45, 0.45)
        petal, heart = rnd.choice(cols)
        h = rnd.uniform(0.07, 0.13)
        box(mat("fstem", "#3a5a26", "#4e7232"), (x, y, h / 2), (0.016, 0.016, h))
        pm = mat("fp_" + petal, petal, petal)
        for dx, dy in ((0.026, 0), (-0.026, 0), (0, 0.026), (0, -0.026)):
            box(pm, (x + dx, y + dy, h + 0.008), (0.03, 0.03, 0.02))
        box(mat("fh_" + heart, heart, heart), (x, y, h + 0.016), (0.03, 0.03, 0.022))


FLOWER_COLS = [("#e8e4d0", "#d8b428"), ("#f0d040", "#c89a20"), ("#c860a0", "#f0d040"), ("#8a52c0", "#e8e0c8")]


def pebbles(rnd, n, lo="#6a665e", hi="#a09a8c", r=(0.04, 0.09)):
    for _ in range(n):
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        s = rnd.uniform(*r)
        for dx, dy in wrapped(x, y, 0.1):
            blob(mat(f"pb{rnd.randrange(4)}", lo, hi), (x + dx, y + dy, s * 0.2), (s * rnd.uniform(1.0, 1.5), s, s * 0.7))


def ground_plane(kind, seed):
    spec = dict(T.GROUNDS[kind])
    spec["bump"] = spec["bump"] * 0.6
    m = T._periodic_ground(f"{kind}hd{seed}", seed=seed, **spec)
    bpy.ops.mesh.primitive_plane_add(size=1.03, location=(0, 0, 0))
    o = bpy.context.active_object
    C.assign(o, m)
    return o


# --- the tiles -----------------------------------------------------------------------------

def build_grass(rnd, seed):
    """Lawn: tonal grass underneath, a dense short sward of curved two-tone blades, clover, dry stalks, tiny flowers."""
    ground_plane("grass", seed)
    blades(rnd, 520, (0.035, 0.1))
    blades(rnd, 90, (0.1, 0.17))
    clover(rnd, 10)
    for _ in range(12):  # dry, straw-coloured stalks
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        stalk(mat("dry_b", "#4a7a30", "#5e9038"), mat("dry_t", "#7ea844", "#9cc058"), x, y, rnd.uniform(0.08, 0.14), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)))
    flowers(rnd, 4, FLOWER_COLS)
    pebbles(rnd, 2, r=(0.03, 0.05))


def build_carpet(rnd, seed):
    """Long grass over a cell (drawn over a ground tile, so no plane): tall curved blades dark at the root, light at
    the tip, seed heads, a few flowers and clover at the foot."""
    blades(rnd, 260, (0.05, 0.12))
    blades(rnd, 380, (0.14, 0.34))
    for _ in range(22):  # seed heads on tall stems
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        h = rnd.uniform(0.26, 0.38)
        lean = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3))
        stalk(mat("sh_b", "#4a7a30", "#5e9038"), mat("sh_t", "#7ea844", "#9cc058"), x, y, h, lean, w=0.011)
        for dx, dy in wrapped(x, y):
            box(mat("seed", "#7ea844", "#a2c25e"), (x + dx + lean[0] * h * 0.85, y + dy + lean[1] * h * 0.85, h), (0.03, 0.03, 0.07))
    flowers(rnd, 7, FLOWER_COLS)
    clover(rnd, 8)


def build_dirt(rnd, seed):
    """Trodden earth: packed soil, loose clods and grit in several tones, small stones, cracks, hoof dents and root threads."""
    ground_plane("dirt", seed)
    tones = (("dt_a", "#4a3c2a", "#6a5a42"), ("dt_b", "#3a2e20", "#52442f"), ("dt_c", "#6a5a44", "#8a7858"))
    for _ in range(110):  # clods / grit, low
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        s = rnd.uniform(0.03, 0.09)
        for dx, dy in wrapped(x, y, 0.1):
            box(mat(*rnd.choice(tones)), (x + dx, y + dy, s * 0.25), (s * rnd.uniform(1, 1.8), s, s * 0.5), (0, 0, rnd.uniform(0, 3.14)))
    for _ in range(9):  # hairline cracks
        x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)
        a = rnd.uniform(0, 3.14)
        for dx, dy in wrapped(x, y, 0.2):
            for k in range(4):
                box(mat("crack", "#1e1810", "#2a2218"), (x + dx + math.cos(a) * k * 0.045, y + dy + math.sin(a) * k * 0.045, 0.004), (0.05, 0.016, 0.012), (0, 0, a + rnd.uniform(-0.3, 0.3)))
    pebbles(rnd, 9, "#6d675c", "#a49c8c", (0.03, 0.07))
    for _ in range(3):  # a root or straw thread
        x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)
        a = rnd.uniform(0, 3.14)
        box(mat("root", "#5a4630", "#7a6244"), (x, y, 0.02), (0.22, 0.02, 0.025), (0, 0, a))
    for _ in range(5):  # a few dry grass blades at the edges
        stalk(mat("dry_b", "#6a5a2e", "#8a7a3a"), mat("dry_t", "#a08c46", "#c0aa5c"), rnd.choice((-0.5, 0.5)) + rnd.uniform(-0.05, 0.05), rnd.uniform(-0.5, 0.5), rnd.uniform(0.05, 0.1), (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)))


def build_sand(rnd, seed):
    """Sandy bank: wind ripples with lit crests and dark troughs, damp patches, grains, shell, pebbles, a strand of dry weed."""
    box(mat("s_base", "#9a845a", "#b39a6a"), (0, 0, -0.01), (1.03, 1.03, 0.02))
    for row in range(10):  # ripples run across the cell, each broken into dashes
        y = -0.46 + row * 0.1 + rnd.uniform(-0.015, 0.015)
        x = -0.5
        while x < 0.5:
            ln = rnd.uniform(0.14, 0.32)
            cx = x + ln / 2
            box(mat("s_crest", "#c0aa7a", "#d8c490"), (cx, y, 0.012), (ln, 0.034, 0.024))
            box(mat("s_trough", "#7e6a46", "#9a8458"), (cx + rnd.uniform(-0.02, 0.02), y + 0.05, 0.004), (ln * 0.9, 0.026, 0.012))
            x += ln + rnd.uniform(0.02, 0.1)
    for _ in range(70):  # grain patches
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        box(mat(*rnd.choice((("s_a", "#a8905f", "#c0a878"), ("s_b", "#8c7650", "#a38c60"), ("s_c", "#b8a070", "#d0bb8c")))), (x, y, 0.018), (rnd.uniform(0.03, 0.08), rnd.uniform(0.03, 0.05), 0.016))
    for _ in range(3):  # damp, darker patches
        box(mat("s_damp", "#6e5c3c", "#84703f"), (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0.006), (rnd.uniform(0.12, 0.22), rnd.uniform(0.08, 0.14), 0.012))
    pebbles(rnd, 6, "#767068", "#a09888", (0.03, 0.06))
    for _ in range(2):
        x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)
        blob(mat("s_shell", "#e0d4bc", "#f2ead8"), (x, y, 0.02), (0.06, 0.045, 0.03))
    x, y = rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)  # a strand of dry weed
    for k in range(5):
        box(mat("weed", "#4a3e28", "#6a5a38"), (x + k * 0.04, y + math.sin(k) * 0.02, 0.025), (0.06, 0.02, 0.025), (0, 0, 0.4 * math.sin(k)))


def build_lakebed(rnd, seed):
    """The dry bed under water (no water colour; the shader tints it): rippled silt, sand and mud patches, rounded stones of
    many sizes, shell and a few dark weed tufts."""
    box(mat("l_base", "#5a5242", "#74694f"), (0, 0, -0.01), (1.03, 1.03, 0.02))
    for row in range(8):  # slow current ripples in the silt
        y = -0.44 + row * 0.125 + rnd.uniform(-0.02, 0.02)
        for _ in range(3):
            x, ln = rnd.uniform(-0.5, 0.5), rnd.uniform(0.15, 0.35)
            for dx, dy in wrapped(x, y, 0.2):
                box(mat("l_rip", "#807458", "#a09470"), (x + dx, y + dy, 0.012), (ln, 0.04, 0.022))
    for _ in range(5):  # sand and dark mud patches
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        for dx, dy in wrapped(x, y, 0.2):
            box(mat(*rnd.choice((("l_sand", "#a8966a", "#c2ae80"), ("l_mud", "#3e362a", "#52483a")))), (x + dx, y + dy, 0.006), (rnd.uniform(0.15, 0.3), rnd.uniform(0.1, 0.2), 0.012))
    pebbles(rnd, 46, "#5e5a52", "#948c7c", (0.03, 0.1))
    pebbles(rnd, 8, "#7a6a50", "#a89270", (0.05, 0.1))
    for _ in range(3):
        x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)
        blob(mat("l_shell", "#cfc6b0", "#e6dfca"), (x, y, 0.02), (0.07, 0.05, 0.03))
    for _ in range(4):  # dark weed tufts
        x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)
        for _b in range(5):
            stalk(mat("wd_b", "#2e3a20", "#3e4c2a"), mat("wd_t", "#4e5e32", "#667440"), x + rnd.uniform(-0.04, 0.04), y + rnd.uniform(-0.04, 0.04), rnd.uniform(0.05, 0.1), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)), wrap=False)


def build_field(rnd, seed):
    """Ploughed furrows, ridges with clods and crumbs, dark damp furrow floors, stones, and wheat: curved leaves round each
    stalk with a golden ear on top (furrows along x)."""
    box(mat("soil", "#2e2216", "#42301d"), (0, 0, -0.01), (1.03, 1.03, 0.02))
    ridges = (-0.375, -0.125, 0.125, 0.375)
    for v in ridges:
        for k in range(5):
            u = -0.4 + k * 0.2
            box(mat("ridge", "#4e3a24", "#6a5035"), (u, v + rnd.uniform(-0.01, 0.01), 0.025), (0.21, 0.14, rnd.uniform(0.04, 0.06)))
        for _ in range(26):  # crumbs and clods on the ridge
            s = rnd.uniform(0.02, 0.05)
            box(mat(*rnd.choice((("cr_a", "#5e4630", "#7e6444"), ("cr_b", "#3e2e1c", "#56402a")))), (rnd.uniform(-0.5, 0.5), v + rnd.uniform(-0.06, 0.06), 0.055 + s * 0.3), (s * 1.4, s, s * 0.6), (0, 0, rnd.uniform(0, 3.1)))
    for v in (-0.25, 0.0, 0.25, 0.5, -0.5):  # damp furrow floors
        box(mat("furrow", "#241a10", "#33261a"), (0, v, 0.004), (1.03, 0.05, 0.012))
    pebbles(rnd, 4, "#6d675c", "#a49c8c", (0.025, 0.045))
    for v in ridges:
        for k in range(8):
            u = -0.44 + k * 0.125 + rnd.uniform(-0.03, 0.03)
            for _s in range(3):
                h = rnd.uniform(0.45, 0.7)
                du, dv = rnd.uniform(-0.035, 0.035), rnd.uniform(-0.035, 0.035)
                lean = (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12))
                stalk(mat("stalk_b", "#8a7a30", "#a89038"), mat("stalk_t", "#b89a44", "#d0b050"), u + du, v + dv, h, lean, w=0.012, wrap=False)
                tx, ty = u + du + lean[0] * h * 0.9, v + dv + lean[1] * h * 0.9
                box(mat("ear", "#d0a848", "#ecc864"), (tx, ty, 0.04 + h + 0.04), (0.04, 0.04, 0.1))
                box(mat("awn", "#e8d68a", "#f6e8a8"), (tx, ty, 0.04 + h + 0.115), (0.02, 0.02, 0.05))
            for _l in range(2):  # low green leaves
                a = rnd.uniform(0, 6.28)
                box(mat("wleaf", "#5a7a2e", "#7a9a3a"), (u + math.cos(a) * 0.04, v + math.sin(a) * 0.04, 0.1), (0.02, 0.02, 0.14), (math.sin(a) * 0.5, -math.cos(a) * 0.5, 0))


# --- all 28 carpet cells (same table as render_grass.VARIANTS: blades, flower, flowers, pebbles, height range) ---
ANKLE, SHORT, LONG = (0.05, 0.16), (0.025, 0.07), (0.12, 0.32)
CARPETS = [(420, None, 0, 0, ANKLE), (380, None, 0, 0, ANKLE), (460, None, 0, 0, ANKLE), (340, None, 0, 1, ANKLE), (420, None, 0, 0, ANKLE),
           (400, None, 0, 0, ANKLE), (380, "yellow", 9, 0, ANKLE), (380, "yellow", 5, 0, ANKLE), (380, "white", 8, 0, ANKLE),
           (380, "red", 5, 0, ANKLE), (380, "violet", 6, 0, ANKLE), (300, None, 0, 3, ANKLE),
           (150, None, 0, 0, ANKLE), (120, None, 0, 1, ANKLE), (170, None, 0, 0, SHORT), (130, None, 0, 0, ANKLE),
           (520, None, 0, 0, SHORT), (480, None, 0, 0, SHORT), (560, None, 0, 1, SHORT), (500, None, 0, 0, SHORT), (540, None, 0, 0, SHORT), (500, None, 0, 0, SHORT),
           (380, None, 0, 0, LONG), (420, None, 0, 0, LONG), (360, None, 0, 0, LONG), (400, None, 0, 0, LONG), (380, None, 0, 0, LONG), (420, None, 0, 0, LONG)]
FLOWER_PAL = {"yellow": ("#f0d040", "#c88a18"), "white": ("#f2f0e4", "#e0b830"), "red": ("#d03a30", "#f0d040"), "violet": ("#8a52c0", "#f0e090")}
TIPS = [("t0", "#4e7232", "#6a8a3a"), ("t1", "#5e8238", "#7c9a40"), ("t2", "#6f9a3e", "#8cb04c"), ("t3", "#6a8a30", "#88a63c")]
BASES = [("b0", "#223818", "#2e4a22"), ("b1", "#2e4a20", "#3e5e2a"), ("b2", "#3a5a26", "#4e7232"), ("b3", "#2a4a28", "#3a6232")]


def clump(rnd, cx, cy, n, hr):
    """A tuft: n blades fanning out from one root, each curving over, in a tone of their own."""
    tone = rnd.randrange(4)
    for _ in range(n):
        a = rnd.uniform(0, 6.283)
        out = rnd.uniform(0.1, 0.45)
        h = rnd.uniform(*hr)
        stalk(mat(*BASES[(tone + rnd.randrange(2)) % 4]), mat(*TIPS[(tone + rnd.randrange(2)) % 4]),
              cx + math.cos(a) * 0.015, cy + math.sin(a) * 0.015, h, (math.cos(a) * out, math.sin(a) * out))


def build_carpet_n(rnd, k):
    n, flower, nf, nb, hr = CARPETS[k]
    tall = hr[1] > 0.2
    for _ in range(int(n / 5.5)):  # tufts
        clump(rnd, rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.randint(4, 7), hr)
    blades(rnd, int(n * 0.3), (hr[0], (hr[0] + hr[1]) / 2))  # loose short blades between the tufts
    clover(rnd, 6 if hr[1] <= 0.16 else 3)
    for _ in range(3 if not tall else 14):  # seed heads
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        h = hr[1] * rnd.uniform(1.0, 1.15)
        lean = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3))
        stalk(mat("sh_b", "#4a7a30", "#5e9038"), mat("sh_t", "#7ea844", "#9cc058"), x, y, h, lean, w=0.011)
        for dx, dy in wrapped(x, y):
            box(mat("seed", "#7ea844", "#a2c25e"), (x + dx + lean[0] * h * 0.85, y + dy + lean[1] * h * 0.85, h), (0.026, 0.026, 0.05))
    if flower:
        petal, heart = FLOWER_PAL[flower]
        for _ in range(nf):
            x, y = rnd.uniform(-0.42, 0.42), rnd.uniform(-0.42, 0.42)
            h = rnd.uniform(0.12, 0.2)
            stalk(mat("fs_b", "#2e4a20", "#3e5e2a"), mat("fs_t", "#4e7232", "#5e8238"), x, y, h, (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15)), w=0.011, wrap=False)
            pm = mat("fp_" + flower + str(rnd.randrange(2)), petal, petal)
            for a in range(8):  # a ring of petals, tilted outward, and a heart
                ang = a * 0.785
                box(pm, (x + math.cos(ang) * 0.03, y + math.sin(ang) * 0.03, h + 0.01), (0.034, 0.02, 0.016), (0, 0, ang))
            box(mat("fh_" + flower, heart, heart), (x, y, h + 0.02), (0.026, 0.026, 0.02))
            for _b in range(2):  # leaves at the foot
                a = rnd.uniform(0, 6.28)
                box(mat("fl_leaf", "#3e6a2a", "#5e8a3a"), (x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, 0.03), (0.06, 0.025, 0.014), (0, 0, a))
    pebbles(rnd, nb, r=(0.03, 0.06))


KINDS = {"grass": build_grass, "carpet": build_carpet, "dirt": build_dirt, "sand": build_sand, "field": build_field, "lakebed": build_lakebed}
for _k in range(28):
    KINDS[f"c{_k}"] = (lambda rnd, seed, _k=_k: build_carpet_n(rnd, _k))
NO_PLANE = {"carpet"} | {f"c{k}" for k in range(28)}  # drawn over another tile: shadows only
PLANE_KINDS = {"grass", "dirt"}  # smooth periodic ground underneath (not voxelised)
DIAMOND = {"carpet": False, "field": False}  # tall things stay unmasked


def diamond_mask(px, k):
    """Alpha to the cell's diamond (bottom half of the tile), 1 px soft; the ground tiles' own shape."""
    h, w = px.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy, hw, hh = w / 2, h * 0.75, w / 2 * 1.015, h / 4 * 1.015
    d = np.abs(xs + 0.5 - cx) / hw + np.abs(ys + 0.5 - cy) / hh
    a = np.clip((1.0 - d) * hh / 1.0, 0.0, 1.0)
    px = px.copy()
    px[..., 3] = np.minimum(px[..., 3], a) if True else px[..., 3]
    return px


def render(kind, seed, out, samples):
    C.reset()
    _m.clear()
    _tmpl.clear()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    if kind in NO_PLANE:
        C.shadow_catcher(size=1.0)
    KINDS[kind](C.rng(seed), seed)
    objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher]
    if kind in PLANE_KINDS:  # keep the periodic plane smooth: it is the first mesh made
        objs = [o for o in objs if not (o.name.startswith("Plane"))]
    V.voxelize(objs, VOX, world=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    px = C.downsample(C.load_rgba(out), 2)
    if DIAMOND.get(kind, True) and kind not in NO_PLANE:
        px = diamond_mask(px, 1)
    C.save_rgba(px, out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    os.makedirs(out_dir, exist_ok=True)
    only = next((a[7:].split(",") for a in argv if a.startswith("--only=")), [k for k in KINDS if not k.startswith("c") or k == "carpet"])
    nvar = next((int(a[6:]) for a in argv if a.startswith("--var=")), 1)
    samples = next((int(a[10:]) for a in argv if a.startswith("--samples=")), 16)
    if only == ["carpets"]:
        only = [f"c{k}" for k in range(28)]
    for kind in only:
        for v in range(nvar):
            t = time.time()
            render(kind, (300 + int(kind[1:]) if kind[1:].isdigit() else 900 + 13 * v + len(kind)), os.path.join(out_dir, f"hd_{kind}_{v}.png"), samples)
            print(f"hd {kind} {v} {time.time() - t:.1f}s", flush=True)


main()
