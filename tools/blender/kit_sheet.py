"""Tier-2 piece sheet for one district of the 14.11 kit: every piece rendered on its own at game
size (1x), anchored like the game will place it, packed into a grid with an index (JSON).

    blender -b --python tools/blender/kit_sheet.py -- <out.png> slum <characters_dir> [--samples=16] [--only=a,b]

Each cell is CELL_W x CELL_H; the piece's anchor (world origin: edge midpoint, vertex or cell
centre, at its base z) sits at (CELL_W/2, CELL_H - BASE). No shadow catcher: pieces must stack
without doubled shadows (ground shadows are a separate question for tier 3).
Facings: L = wall along X, face -Y (lit); R = wall along Y, face +X (shaded).
"""
import json
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_pieces as K  # noqa: E402
import kit_slum as SL  # noqa: E402
import voxelize as V  # noqa: E402

VOXEL = 0.022727
CELL_W, CELL_H, BASE = 192, 256, 56
COLS = 10

argv = sys.argv[sys.argv.index("--") + 1:]
out, district, sheets = argv[0], argv[1], argv[2]
opts = dict(a[2:].split("=", 1) for a in argv[3:] if a.startswith("--") and "=" in a)
only = set(opts["only"].split(",")) if "only" in opts else None

C.reset()
scene = bpy.context.scene
scene.cycles.samples = int(opts.get("samples", 16))
scene.cycles.use_denoising = True
cam = C.camera(CELL_W, CELL_H, base_from_bottom=BASE, ss=1)
C.lights()
S = K.STOREY
m = SL.mats()
pxh = K.pxh


def rotz(objs, deg=90.0):
    R = mathutils.Matrix.Rotation(math.radians(deg), 4, "Z")
    for o in objs:
        o.matrix_world = R @ o.matrix_world


def facing_wall(f):
    """(axis, line, out) for a facing: L along X facing -Y, R along Y facing +X."""
    return ("x", 0.0, -1) if f == "L" else ("y", 0.0, 1)


# --- Piece builders -------------------------------------------------------------------------

def wall(f, kind="plain", seed=""):
    axis, line, out = facing_wall(f)
    K.wall(f"w{seed}{f}{kind}", axis, line, -0.5, 0.5, 0, S, m, out=out, kind=kind, style="plank")


def door_open(f):
    axis, line, out = facing_wall(f)
    tag = f"wo{f}"
    K.wall(tag, axis, line, -0.5, 0.5, 0, S, m, out=out, kind="door", style="plank")
    for o in list(bpy.data.objects):
        if o.name.startswith((tag + "_d", tag + "_hinge", tag + "_v")):
            bpy.data.objects.remove(o)
    a = -K.DOOR_W / 2
    inside = -out
    K.lbox(f"{tag}_leaf", axis, a, a + 0.05, line + inside * 0.02, line + inside * (K.DOOR_W + 0.02),
           0, K.DOOR_H - 0.02, m["door"])


def interior(f, kind="plain"):
    """A far wall seen from inside: the same wall turned round (outside faces away)."""
    axis, line, out = facing_wall(f)
    K.wall(f"wi{f}{kind}", axis, line, -0.5, 0.5, 0, S, m, out=-out, kind=kind, style="plank")


def stub(f, door=False):
    """Cut-away stub: the near wall cut to 24 px with a dark section top; keeps the door gap."""
    axis, line, out = facing_wall(f)
    h = pxh(24)
    n0, n1 = line - K.WALL_T / 2, line + K.WALL_T / 2
    runs = [(-0.5, -K.DOOR_W / 2), (K.DOOR_W / 2, 0.5)] if door else [(-0.5, 0.5)]
    for i, (a, b) in enumerate(runs):
        K.lbox(f"st{f}{i}", axis, a, b, n0, n1, 0, h, m["plank_" + axis])
        K.lbox(f"stc{f}{i}", axis, a, b, n0 - 0.005, n1 + 0.005, h, h + 0.03, m["section"])
        face = n0 if out < 0 else n1
        K.lbox(f"stm{f}{i}", axis, a, b, face, face + out * 0.03, 0, 0.18 + 0.06 * (i % 2), m["mud"])


def post(kind):
    if kind == "outer":
        K.box("cp", -0.1, -0.1, 0, 0.1, 0.1, S + 0.05, m["frame"])
    else:  # T-joint / inner corner: a thinner post
        K.box("tp", -0.08, -0.08, 0, 0.08, 0.08, S + 0.04, m["frame"])


def base_piece(f):
    if f == "L":
        SL.fieldstone_base("bL", -0.5, -0.11, 0.5, 0.11, 0.3, m)
    elif f == "R":
        SL.fieldstone_base("bR", -0.11, -0.5, 0.11, 0.5, 0.3, m)
    else:
        SL.fieldstone_base("bC", -0.14, -0.14, 0.14, 0.14, 0.3, m)


def jetty_posts(f):
    """One tile of deck jutting 0.45 out on a crooked post with a knee strut (deck at 1 storey
    + base; anchor z 0 = ground)."""
    z = 0.3 + S + 0.09
    if f == "L":
        SL.deck("jL", -0.5, -0.45, 0.5, 0.0, z, m, posts=[(0.42, -0.4)])
    else:
        SL.deck("jR", 0.0, -0.5, 0.45, 0.5, z, m, posts=[])
        SL.strut("jR_post", (0.4, -0.42, 0), (0.43, -0.38, z - 0.09), m["frame"], w=0.06)
        SL.strut("jR_strut", (0.41, -0.4, z - 0.65), (0.0, -0.4, z - 0.15), m["frame"])


def balcony(f):
    if f == "L":
        SL.balcony("baL", "x", 0.0, -0.5, 0.5, 0.6, -1, m)
    else:
        SL.balcony("baR", "y", 0.0, -0.5, 0.5, 0.6, 1, m)


def mono(f, key="shingle"):
    if f == "L":
        SL.mono_roof(f"mL{key}", -0.5, -1.0, 0.5, 0.0, 0.45, 0.0, m, low="-y", key=key)
    else:
        SL.mono_roof(f"mR{key}", 0.0, -0.5, 1.0, 0.5, 0.45, 0.0, m, low="+x", key=key)


def lean_post():
    SL.strut("lp", (0, 0, 0), (0.04, -0.03, S * 0.6 + 0.06), m["frame"], w=0.06)


def thatch(ridge, span, part):
    """One-tile slice of thatch along the ridge; eaves at z 0. part: mid | near | far."""
    half = span / 2
    ends = {"mid": "", "near": ("b" if ridge == "x" else "a"), "far": ("a" if ridge == "x" else "b")}[part]
    if ridge == "x":
        SL.thatch_gable(f"t{ridge}{span}{part}", -0.5, -half, 0.5, half, 0.0, m, ridge="x", pitch=50, sag=0.0,
                        ends=ends)
    else:
        SL.thatch_gable(f"t{ridge}{span}{part}", -half, -0.5, half, 0.5, 0.0, m, ridge="y", pitch=50, sag=0.0,
                        ends=ends)


def chimney():
    SL.chimney("ch", 0, 0, 0, 3.4, m)


def awning(f):
    def fn(fu, fv):
        u = -0.5 + fu
        n = -0.02 - 0.62 * fv
        z = 2.15 - 0.3 * fv - 0.08 * math.sin(math.pi * fu) * fv
        return (u, n, z) if f == "L" else (-n, u, z)
    K.surface(f"aw{f}", fn, 6, 4, 0.02, m["cloths"][0])
    for su in (-0.45, 0.45):
        a = (su, -0.62, 0) if f == "L" else (0.62, su, 0)
        SL.strut(f"aws{f}{su}", a, (a[0], a[1], 1.86), m["frame"], w=0.03)


def stall():
    for x, y in ((-0.9, -0.45), (0.9, -0.45), (-0.9, 0.45), (0.9, 0.45)):
        K.box("sp", x - 0.05, y - 0.05, 0, x + 0.05, y + 0.05, 1.35 if y > 0 else 1.1, m["frame"])
    K.box("sc", -0.95, -0.55, 0.6, 0.95, -0.35, 0.68, m["plank_x"])
    K.box("sb", -0.95, 0.42, 0, 0.95, 0.5, 1.0, m["plank_x"])

    def fn(fu, fv):
        return (-1.05 + 2.1 * fu, 0.6 - 1.3 * fv, 1.42 - 0.36 * fv - 0.08 * math.sin(math.pi * fu) * math.sin(math.pi * fv))
    K.surface("sa", fn, 8, 5, 0.025, m["cloths"][1])
    SL.crate("sc1", -0.5, -0.45, 0.16, m, z=0.68)
    SL.sack("ss1", 0.0, -0.45, m, s=0.08)
    SL.crate("sc2", 0.45, -0.45, 0.14, m, z=0.68)


def laundry(f):
    a, b = ((-0.95, 0, 1.7), (0.95, 0, 1.6)) if f == "L" else ((0, -0.95, 1.7), (0, 0.95, 1.6))
    SL.laundry_line(f"ll{f}", a, b, m, n=3)


def clutter(kind):
    if kind == "barrel":
        SL.barrel("b", 0, 0, m)
    elif kind == "crate":
        SL.crate("c", 0, 0, 0.32, m)
    elif kind == "crates":
        SL.crate("c1", -0.12, 0.05, 0.32, m)
        SL.crate("c2", -0.1, 0.05, 0.24, m, z=0.32)
        SL.crate("c3", 0.22, -0.2, 0.26, m)
    elif kind == "sacks":
        SL.sack("s1", -0.15, 0.05, m)
        SL.sack("s2", 0.12, 0.08, m, s=0.13)
        SL.sack("s3", 0.0, -0.18, m, s=0.12)
    elif kind == "hide_L":
        SL.hide_rack("h", 0, 0, m)
    elif kind == "hide_R":
        before = SL.snapshot()
        SL.hide_rack("h", 0, 0, m)
        rotz(SL.since(before))
    elif kind == "puddle":
        SL.puddle("p", 0, 0, 0.42, 0.3, m)
    elif kind == "pole":
        SL.pole("pl", 0, 0, 2.6, m)


def floor(kind):
    mat = m["mud"] if kind == "earth" else m["plank_x"]
    K.box(f"fl{kind}", -0.5, -0.5, -0.05, 0.5, 0.5, 0.0, mat)


PIECES = [("hero", None)]
for f in ("L", "R"):
    PIECES += [
        (f"wall_plain_{f}", lambda f=f: wall(f)),
        (f"wall_plain2_{f}", lambda f=f: wall(f, seed="v2")),
        (f"wall_window_{f}", lambda f=f: wall(f, "window")),
        (f"wall_door_closed_{f}", lambda f=f: wall(f, "door")),
        (f"wall_door_open_{f}", lambda f=f: door_open(f)),
        (f"interior_plain_{f}", lambda f=f: interior(f)),
        (f"interior_window_{f}", lambda f=f: interior(f, "window")),
        (f"interior_door_{f}", lambda f=f: interior(f, "door")),
        (f"stub_plain_{f}", lambda f=f: stub(f)),
        (f"stub_door_{f}", lambda f=f: stub(f, True)),
    ]
PIECES += [
    ("post_outer", lambda: post("outer")), ("post_t", lambda: post("t")),
    ("base_L", lambda: base_piece("L")), ("base_R", lambda: base_piece("R")), ("base_corner", lambda: base_piece("C")),
    ("jetty_posts_L", lambda: jetty_posts("L")), ("jetty_posts_R", lambda: jetty_posts("R")),
    ("balcony_L", lambda: balcony("L")), ("balcony_R", lambda: balcony("R")),
    ("mono_shingle_L", lambda: mono("L")), ("mono_shingle_R", lambda: mono("R")),
    ("mono_metal_L", lambda: mono("L", "metal")), ("mono_metal_R", lambda: mono("R", "metal")),
    ("lean_post", lean_post),
]
for ridge in ("x", "y"):
    for part in ("mid", "near", "far"):
        PIECES.append((f"thatch_{ridge}{2}_{part}", lambda r=ridge, p=part: thatch(r, 2, p)))
    for part in ("mid", "near"):
        PIECES.append((f"thatch_{ridge}{3}_{part}", lambda r=ridge, p=part: thatch(r, 3, p)))
PIECES += [
    ("chimney", chimney), ("awning_L", lambda: awning("L")), ("awning_R", lambda: awning("R")),
    ("stall", stall), ("laundry_L", lambda: laundry("L")), ("laundry_R", lambda: laundry("R")),
    ("pole", lambda: clutter("pole")), ("barrel", lambda: clutter("barrel")), ("crate", lambda: clutter("crate")),
    ("crates", lambda: clutter("crates")), ("sacks", lambda: clutter("sacks")),
    ("hide_rack_L", lambda: clutter("hide_L")), ("hide_rack_R", lambda: clutter("hide_R")),
    ("puddle", lambda: clutter("puddle")), ("floor_earth", lambda: floor("earth")),
    ("floor_planks", lambda: floor("planks")),
]
m["section"] = C.flat_material("section", "#140d07", 1.0)
if only:
    PIECES = [p for p in PIECES if p[0] in only]

t0 = time.time()
rows = (len(PIECES) + COLS - 1) // COLS
sheet = np.zeros((rows * CELL_H, COLS * CELL_W, 4), dtype=np.float32)
index = {"cell": [CELL_W, CELL_H], "anchor": [CELL_W // 2, CELL_H - BASE], "pieces": {}}
tmp = out + ".cell.png"
for i, (name, build) in enumerate(PIECES):
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o)
    r, c = divmod(i, COLS)
    y0, x0 = r * CELL_H, c * CELL_W
    index["pieces"][name] = [c, r]
    if build is None:  # the hero for scale, standing SE on the anchor
        f = 128
        hero = None
        for layer_name in ("clothes", "male_head1", "shortsword"):
            p = os.path.join(sheets, f"{layer_name}.png")
            if os.path.exists(p):
                layer = C.load_rgba(p)[5 * f:6 * f, 0:f]
                if hero is None:
                    hero = layer.copy()
                else:
                    a = layer[..., 3:4]
                    hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
                    hero[..., 3:4] = a + hero[..., 3:4] * (1.0 - a)
        if hero is not None:
            ax, ay = CELL_W // 2, CELL_H - BASE
            sheet[y0 + ay - 98:y0 + ay - 98 + f, x0 + ax - 64:x0 + ax - 64 + f] = hero
        continue
    build()
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    V.voxelize([o for o in objs if not o.get("smooth")], VOXEL, world=True)
    for o in objs:
        if o.get("smooth"):
            K.recalc(o)
    C.render(tmp)
    sheet[y0:y0 + CELL_H, x0:x0 + CELL_W] = C.load_rgba(tmp)
    print(f"piece {i + 1}/{len(PIECES)} {name} {time.time() - t0:.0f}s", flush=True)
if os.path.exists(tmp):
    os.remove(tmp)
C.save_rgba(sheet, out)
with open(os.path.splitext(out)[0] + ".json", "w") as fh:
    json.dump(index, fh, indent=1)
print(f"saved {out} {len(PIECES)} pieces in {time.time() - t0:.0f}s", flush=True)
