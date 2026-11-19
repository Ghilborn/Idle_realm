"""Tier-1 mock-up stills of buildings assembled from the 14.11 kit (kit_pieces.py), one SE
view each, game size (1 voxel ~ 1 screen px), samples 8, no denoise, with the hero for scale.

    blender -b --python tools/blender/kit_mockup.py -- <out.png> <shack|alley|shop|hall|gate> <characters_dir>
"""
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_pieces as K  # noqa: E402
import kit_slum as SL  # noqa: E402
import kit_common as KC  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
VOXEL = 0.022727  # ~1 screen px, as the other voxel art
argv = sys.argv[sys.argv.index("--") + 1:]
out, which, sheets = argv[0], argv[1], argv[2]
W_PX, H_PX, BASE = 512, 512, (96 if which == "alley" else 108 if which == "shop" else 130)
t0 = time.time()

C.reset()
scene = bpy.context.scene
scene.cycles.samples = 8
scene.cycles.use_denoising = False
cam = C.camera(W_PX, H_PX, base_from_bottom=BASE, ss=1)
C.lights()
C.shadow_catcher(size=16.0)
S = K.STOREY


def storey(tag, x0, y0, x1, y1, z0, h, m, sides=None):
    """Four plank walls with corner posts. sides: {'-y': [kinds per run], '+x': [...]} (the
    far sides are plain). Each side's run is split evenly into len(kinds) runs."""
    sides = sides or {}
    spec = (("-y", "x", y0, x0, x1, -1), ("+x", "y", x1, y0, y1, 1), ("+y", "x", y1, x0, x1, 1),
            ("-x", "y", x0, y0, y1, -1))
    for key, axis, line, u0, u1, out in spec:
        kinds = sides.get(key, ["plain"])
        n = len(kinds)
        for i, k in enumerate(kinds):
            a = u0 + (u1 - u0) * i / n
            b = u0 + (u1 - u0) * (i + 1) / n
            K.wall(f"{tag}{key}{i}", axis, line, a, b, z0, h, m, out=out, kind=k, style="plank")
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        K.box(f"{tag}_cp", x - 0.09, y - 0.09, z0, x + 0.09, y + 0.09, z0 + h + 0.04, m["frame"])


def slum_house(tag, x0, y0, x1, y1, m, floors=2, jut=(0.42, 0.3), ridge="x", lean_deg=(0.0, 2.5),
               balcony_side=None, box_room=None, chimney_at=None, door_side="-y", third=None):
    """A stacked slum house: fieldstone base, plank ground storey, upper storey jutting out on
    crooked posts (and leaning), shaggy thatch on top. Returns the eave height."""
    base = 0.3
    SL.fieldstone_base(f"{tag}_b", x0, y0, x1, y1, base, m)
    gs = {"-y": ["door", "window"] if door_side == "-y" else ["window"],
          "+x": ["door"] if door_side == "+x" else ["window"]}
    storey(f"{tag}_g", x0, y0, x1, y1, base, S, m, gs)
    z = base + S + 0.09
    jy, jx = jut
    ux0, uy0, ux1, uy1 = x0, y0 - jy, x1 + jx, y1
    posts = [(ux1 - 0.06, uy0 + 0.06), (ux0 + 0.08, uy0 + 0.06)]
    if jx > 0.1:
        posts.append((ux1 - 0.06, (uy0 + uy1) / 2))
    SL.deck(f"{tag}_d", ux0, uy0, ux1, uy1, z, m, posts=posts)
    snap = SL.snapshot()
    us = {"-y": ["window", "plain", "window"], "+x": ["window", "window"]}
    if balcony_side == "-y":
        us["-y"] = ["window", "door"]
    if balcony_side == "+x":
        us["+x"] = ["door", "window"]
    storey(f"{tag}_u", ux0, uy0, ux1, uy1, z, S, m, us)
    top = z + S
    if third:
        # A third storey stepping out again, narrower and offset (stacked massing).
        tx0, ty0, tx1, ty1 = third
        K.box(f"{tag}_tfl", tx0 - 0.05, ty0 - 0.05, top, tx1 + 0.05, ty1 + 0.05, top + 0.09, m["frame"])
        storey(f"{tag}_t", tx0, ty0, tx1, ty1, top + 0.09, S * 0.9, m, {"-y": ["window"], "+x": ["window"]})
        ux0, uy0, ux1, uy1 = tx0, ty0, tx1, ty1
        top = top + 0.09 + S * 0.9
    zr = SL.thatch_gable(f"{tag}_th", ux0, uy0, ux1, uy1, top, m, ridge=ridge, pitch=50)
    if balcony_side == "-y":
        SL.balcony(f"{tag}_bal", "x", uy0 if not third else y0 - jy, (x0 + x1 + jx) / 2, x1 + jx - 0.1, z + 0.02,
                   -1, m)
    if balcony_side == "+x":
        SL.balcony(f"{tag}_bal", "y", x1 + jx, y0 - jy + 0.05, (y0 - jy + y1) / 2 - 0.05, z + 0.02, 1, m)
    SL.lean(SL.since(snap), mathutils.Vector(((x0 + x1) / 2, (y0 + y1) / 2, z)), rx=lean_deg[0], ry=lean_deg[1])
    if box_room:
        bx0, by0, bx1, by1, bz = box_room
        SL.deck(f"{tag}_bd", bx0, by0, bx1, by1, bz, m, posts=[(bx1 - 0.06, by0 + 0.06), (bx1 - 0.06, by1 - 0.06)])
        SL.box_room(f"{tag}_box", bx0, by0, bx1, by1, bz, S * 0.78, m, windows=("+x", "-y"), low="+x")
    if chimney_at:
        SL.chimney(f"{tag}_ch", chimney_at[0], chimney_at[1], 0.0, zr + 0.5, m)
    return z


def shack():
    """One stacked 2-storey slum house with a box room on stilts, a lean-to, a balcony and
    a laundry line (owner rev 3: warm, stacked, ramshackle)."""
    m = SL.mats()
    z = slum_house("h", -1.0, -0.9, 0.9, 1.0, m, jut=(0.45, 0.35), balcony_side="+x",
                   box_room=(1.25, 0.25, 1.95, 0.95, S + 0.75), chimney_at=(-0.65, 0.7))
    SL.lean_to("lt", 0.9, -0.85, 1.75, 0.2, S * 0.55, S * 0.82, m, low="+x")
    SL.pole("lp", 2.45, -1.9, 2.6, m)
    SL.laundry_line("ll", (1.6, -1.0, z + 0.5), (2.45, -1.9, 2.55), m, n=3)
    SL.barrel("b1", -1.35, -0.55, m)
    SL.barrel("b2", -1.3, -0.15, m, h=0.3)
    SL.crate("c1", 0.75, -1.85, 0.3, m)
    SL.crate("c2", 0.75, -1.85, 0.22, m, z=0.3)
    SL.sack("s1", -0.75, -1.65, m)
    SL.sack("s2", -0.5, -1.75, m, s=0.12)
    SL.puddle("p1", 0.1, -2.1, 0.45, 0.28, m)
    return (-1.4, -2.0)


def alley():
    """A cramped slum alley (runs along X): three stacked houses behind it, a stall and a
    shed in front, laundry strung across, mud and puddles."""
    m = SL.mats()
    K.box("alley_mud", -3.8, -0.6, 0, 3.2, 0.6, 0.006, m["mud"])
    za = slum_house("A", -3.4, 0.6, -1.7, 2.3, m, jut=(0.4, 0.0), chimney_at=(-3.0, 1.9), lean_deg=(-2.0, -1.5))
    zb = slum_house("B", -1.45, 0.65, 0.2, 2.2, m, jut=(0.3, 0.25), lean_deg=(-1.5, 2.0),
                    third=(-1.25, 0.45, 0.25, 1.7), door_side="-y")
    zc = slum_house("C", 0.55, 0.6, 2.5, 2.5, m, jut=(0.35, 0.3), ridge="y", balcony_side="-y",
                    chimney_at=(2.1, 2.1), lean_deg=(-2.5, 1.0))
    # Front row: a market stall with a cloth awning, and a box shed.
    for x, y in ((-2.7, -1.75), (-1.1, -1.75), (-2.7, -0.75), (-1.1, -0.75)):
        K.box(f"stp{x}{y}", x - 0.05, y - 0.05, 0, x + 0.05, y + 0.05, 1.35 if y > -1 else 1.1, m["frame"])
    K.box("st_ctr", -2.75, -0.85, 0.6, -1.05, -0.65, 0.68, m["plank_x"])
    K.box("st_back", -2.75, -1.8, 0, -1.05, -1.72, 1.0, m["plank_x"])

    def awn(fu, fv):
        x = -2.9 + 2.0 * fu
        y = -0.55 - 1.35 * fv
        return (x, y, 1.42 - 0.38 * fv - 0.09 * math.sin(math.pi * fu) * math.sin(math.pi * fv))
    K.surface("st_awn", awn, 8, 5, 0.025, m["cloths"][0])
    for i, x in enumerate((-2.5, -2.15, -1.8, -1.45)):
        SL.sack(f"sts{i}", x, -0.75, m, s=0.08) if i % 2 else SL.crate(f"stc{i}", x, -0.75, 0.16, m, z=0.68)
    SL.box_room("E", 1.9, -2.0, 2.9, -0.95, 0.0, S * 0.85, m, windows=("-y",), low="-y", door="+x")
    SL.lean_to("Elt", 0.9, -1.7, 1.9, -1.05, S * 0.45, S * 0.7, m, low="-x")
    # Laundry across the alley.
    SL.pole("p1", -1.0, -0.65, 2.6, m)
    SL.pole("p2", 0.9, -0.65, 3.0, m)
    SL.laundry_line("l1", (-2.8, 0.25, za + 0.7), (-1.0, -0.65, 2.55), m, n=4)
    SL.laundry_line("l2", (-0.6, 0.35, zb + 1.2), (0.9, -0.65, 2.95), m, n=3)
    SL.laundry_line("l3", (1.4, 0.2, zc + 0.6), (2.4, -0.95, S * 0.85 + 0.45), m, n=3)
    # Clutter.
    SL.barrel("ab1", -3.6, 0.35, m)
    SL.barrel("ab2", 0.35, 0.4, m, h=0.3)
    SL.crate("ac1", 2.75, 0.35, 0.28, m)
    SL.hide_rack("hr", -0.35, -1.3, m)
    SL.puddle("pa", -0.6, 0.0, 0.4, 0.22, m)
    SL.puddle("pb", 1.7, 0.05, 0.3, 0.2, m)
    return (0.0, -1.4)


def shop():
    """Common district (rev 3): a tall, narrow 3-storey amber-oak shop-house, each floor jutting
    on carved brackets, slate shingle gable to the street with bargeboards and a finial, a
    dormer, glowing arched leaded windows, an arched door in a stone arch with steps, and
    muddy puddled cobbles."""
    m = KC.mats()
    x0, x1, y0, y1 = -1.0, 1.0, -1.5, 1.5
    # Street: cobbles with mud and puddles.
    K.box("street_mud", -1.9, -2.75, 0, 2.0, y0, 0.01, m["mud"])
    for i in range(22):
        for j in range(7):
            cx = -1.85 + i * 0.18 + (0.09 if j % 2 else 0.0)
            cy = -2.7 + j * 0.17
            if SL._h("cob", i, j) < 0.18 or cx > 1.95:
                continue
            K.box("cob", cx, cy, 0, cx + 0.15, cy + 0.14, 0.03 + 0.015 * SL._h("cz", i, j), m["stone"])
    SL.puddle("pd1", 0.9, -2.3, 0.4, 0.22, m)
    SL.puddle("pd2", -1.3, -2.55, 0.25, 0.15, m)
    base = 0.15
    K.box("base", x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, base, m["stone"])
    # Ground storey: arched door and a wide arched shop window to the street, rubble panels.
    KC.panel_wall("g_s", "x", y0, x0, x1, base, S, m, out=-1, openings=[("adoor", -0.5), ("awide", 0.45)],
                  rubble=True)
    KC.panel_wall("g_e", "y", x1, y0, y1, base, S, m, out=1, openings=[("awin", -0.75), ("awin", 0.75)], rubble=True)
    KC.panel_wall("g_n", "x", y1, x0, x1, base, S, m, out=1)
    KC.panel_wall("g_w", "y", x0, y0, y1, base, S, m, out=-1)
    z = base + S
    floors = [((x0, y0, x1, y1), (0.32, 0.25)), ((x0, y0 - 0.32, x1 + 0.25, y1), (0.3, 0.0))]
    # Storey 2 and 3, each jutting out on brackets.
    fx0, fy0, fx1, fy1 = x0, y0, x1, y1
    for k, ((ax0, ay0, ax1, ay1), (jy, jx)) in enumerate(floors):
        KC.jetty(f"j{k}s", "x", ay0, ax0, ax1, z, -1, m, depth=jy)
        if jx > 0:
            KC.jetty(f"j{k}e", "y", ax1, ay0, ay1, z, 1, m, depth=jx)
        fx0, fy0, fx1, fy1 = ax0, ay0 - jy, ax1 + jx, ay1
        K.box(f"fl{k}", fx0, fy0, z, fx1, fy1, z + 0.1, m["frame"])
        z += 0.1
        if k == 0:
            south, east = [("awin", -0.45), ("awin", 0.6)], [("awin", -1.0), ("awin", 0.0), ("awin", 0.95)]
        else:
            south, east = [("awin", 0.12)], [("awin", -1.0), ("awin", 0.5)]
        KC.panel_wall(f"u{k}_s", "x", fy0, fx0, fx1, z, S, m, out=-1, openings=south)
        KC.panel_wall(f"u{k}_e", "y", fx1, fy0, fy1, z, S, m, out=1, openings=east)
        KC.panel_wall(f"u{k}_n", "x", fy1, fx0, fx1, z, S, m, out=1)
        KC.panel_wall(f"u{k}_w", "y", fx0, fy0, fy1, z, S, m, out=-1)
        z += S
    for (cx, cy) in ((x0, y0), (x1, y0), (x1, y1)):
        K.box("cpost", cx - 0.09, cy - 0.09, base, cx + 0.09, cy + 0.09, base + S, m["frame"])
    # Steep slate gable to the street, with a dormer on the east slope.
    pitch = 58.0
    zr = KC.shingle_gable("roof", fx0, fy0, fx1, fy1, z, m, ridge="y", pitch=pitch)
    tp = math.tan(math.radians(pitch))
    dx = fx1 - 0.05
    KC.dormer("dm", dx, 0.2, 0.9, z + 0.05 * tp + 0.04, m)
    K.box("chim", -0.75, 0.75, z - 0.5, -0.4, 1.1, zr + 0.45, m["stone"])
    K.box("chim_cap", -0.8, 0.7, zr + 0.45, -0.35, 1.15, zr + 0.55, m["trim"])
    # Hanging sign on an iron bracket from the first jetty corner.
    K.box("sb_arm", x1 - 0.05, y0 - 0.32 - 0.6, base + S + 0.35, x1, y0 - 0.32, base + S + 0.4, m["iron"])
    K.box("sb_board", x1 - 0.07, y0 - 0.85, base + S - 0.12, x1 + 0.02, y0 - 0.45, base + S + 0.33, m["door"])
    # Street clutter.
    SL.barrel("b1", -1.3, -1.35, m)
    SL.barrel("b2", -1.3, -1.0, m, h=0.3)
    SL.crate("c1", 1.35, -1.75, 0.32, m)
    SL.crate("c2", 1.35, -1.75, 0.24, m, z=0.32)
    SL.crate("c3", 1.65, -1.45, 0.26, m)
    return (-1.5, -2.25)


def hall():
    m = K.mats("civic")
    x0, y0, x1, y1 = -2.5, -1.5, 2.5, 1.5
    kinds = ["loop", "tall", "double", "tall", "loop"]
    for i, k in enumerate(kinds):
        K.wall(f"gf{i}", "x", y0, x0 + i, x0 + i + 1, 0, S, m, out=-1,
               kind=("plain" if k == "tall" else k), style="ashlar")
        K.wall(f"uf{i}", "x", y0, x0 + i, x0 + i + 1, S, S * 1.25, m, out=-1,
               kind=("tall" if i != 2 else "window"), style="ashlar")
    for i in range(3):
        K.wall(f"gr{i}", "y", x1, y0 + i, y0 + i + 1, 0, S, m, out=1, kind=("loop" if i != 1 else "plain"),
               style="ashlar")
        K.wall(f"ur{i}", "y", x1, y0 + i, y0 + i + 1, S, S * 1.25, m, out=1, kind=("tall" if i == 1 else "plain"),
               style="ashlar")
    K.wall("gb", "x", y1, x0, x1, 0, S * 2.25, m, out=1, style="ashlar")
    K.wall("gl", "y", x0, y0, y1, 0, S * 2.25, m, out=-1, style="ashlar")
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        K.corner(f"c{x}{y}", x, y, 0, S * 2.25, m, style="ashlar")
    # Stepped buttresses between bays on the street front.
    for i in (1, 4):
        bx = x0 + i
        K.box(f"bt{i}", bx - 0.12, y0 - 0.45, 0, bx + 0.12, y0, S * 0.9, m["wall"])
        K.box(f"bt{i}b", bx - 0.12, y0 - 0.28, S * 0.9, bx + 0.12, y0, S * 1.7, m["wall"])
        K.box(f"bt{i}c", bx - 0.14, y0 - 0.48, S * 0.9 - 0.08, bx + 0.14, y0, S * 0.9, m["trim"])
    # Steps up to the double door.
    K.box("step1", -0.7, y0 - 0.55, 0, 0.7, y0, 0.1, m["plinth"])
    K.box("step2", -0.6, y0 - 0.3, 0.1, 0.6, y0, 0.2, m["plinth"])
    # Banners either side of the door.
    for bx in (-0.55, 0.55):
        K.box(f"ban{bx}", bx - 0.17, y0 - 0.1, S * 1.05, bx + 0.17, y0 - 0.04, S * 1.95, m["accent"])
        K.box(f"banp{bx}", bx - 0.22, y0 - 0.14, S * 1.95, bx + 0.22, y0, S * 2.0, m["iron"])
    ze = S * 2.25
    zr = K.gable_roof("roof", x0, y0, x1, y1, ze, m, ridge="x", pitch=54, over=0.12, end_wall=False,
                      over_end=0.0)
    for u in (x0, x1):
        K.coped_gable(f"cg{u}", "x", u, y0, y1, ze, 54, m)
    # A small belfry on the ridge.
    K.box("bel", -0.3, -0.3, zr - 0.3, 0.3, 0.3, zr + 0.75, m["wall"])
    K.box("belv", -0.31, -0.12, zr + 0.2, 0.31, 0.12, zr + 0.6, m["void"])
    K.box("belv2", -0.12, -0.31, zr + 0.2, 0.12, 0.31, zr + 0.6, m["void"])
    K.hip_roof("belr", -0.3, -0.3, 0.3, 0.3, zr + 0.75, m, pitch=60, over=0.08)
    return (-1.4, -2.4)


def gate():
    m = K.mats("castle")
    H = S * 2.0  # curtain wall
    TH = S * 3.0  # towers
    wy0, wy1 = -0.5, 0.5
    # Curtain wall stubs with a wall walk parapet.
    for x0, x1 in ((-4.5, -3.0), (3.0, 4.5)):
        K.box(f"cw{x0}", x0, wy0, 0, x1, wy1, H, m["wall"])
        K.box(f"cwb{x0}", x0, wy0 - 0.1, 0, x1, wy1, 0.35, m["plinth"])
        K.crenels(f"cwc{x0}", x0, wy0, x1, wy1, H, m, sides="S")
    # Flanking towers, projecting toward the field (-Y).
    for i, (x0, x1) in enumerate(((-3.0, -1.0), (1.0, 3.0))):
        ty0, ty1 = -1.6, 0.5
        K.box(f"tw{i}", x0, ty0, 0, x1, ty1, TH, m["wall"])
        K.box(f"twb{i}", x0 - 0.12, ty0 - 0.12, 0, x1 + 0.12, ty1, 0.45, m["plinth"])
        K.box(f"twr{i}", x0 - 0.06, ty0 - 0.06, TH - 0.12, x1 + 0.06, ty1 + 0.06, TH, m["trim"])
        K.crenels(f"twc{i}", x0 - 0.06, ty0 - 0.06, x1 + 0.06, ty1 + 0.06, TH, m)
        for lz in (0.6, S + 0.5, 2 * S + 0.4):
            K.box(f"lp{i}{lz}", (x0 + x1) / 2 - 0.04, ty0 - 0.01, lz, (x0 + x1) / 2 + 0.04, ty0 + 0.05, lz + 0.8,
                  m["void"])
            K.box(f"lq{i}{lz}", x1 - 0.05, (ty0 + ty1) / 2 - 0.04, lz, x1 + 0.01, (ty0 + ty1) / 2 + 0.04, lz + 0.8,
                  m["void"])
    # Gate block over the passage, set between the towers.
    gy0, gy1 = -1.0, 0.5
    gz = K.pxh(116)  # gate opening height
    K.box("gb_l", -1.0, gy0, 0, -0.62, gy1, S * 2.5, m["wall"])
    K.box("gb_r", 0.62, gy0, 0, 1.0, gy1, S * 2.5, m["wall"])
    K.box("gb_t", -0.62, gy0, gz, 0.62, gy1, S * 2.5, m["wall"])
    K.box("gb_void", -0.62, gy0 + 0.25, 0, 0.62, gy1, gz, m["void"])
    # Stepped corbels instead of an arch (no curves in the kit).
    K.box("gb_cor", -0.62, gy0 - 0.02, gz - 0.14, 0.62, gy0 + 0.2, gz, m["trim"])
    K.box("gb_cor2", -0.68, gy0 - 0.04, gz, 0.68, gy0 + 0.05, gz + 0.12, m["trim"])
    # Portcullis half down: vertical and horizontal iron bars.
    pz0 = gz * 0.45
    for k in range(7):
        x = -0.54 + k * 0.18
        K.box(f"pc_v{k}", x - 0.025, gy0 + 0.12, pz0, x + 0.025, gy0 + 0.17, gz, m["iron"])
        K.box(f"pc_t{k}", x - 0.015, gy0 + 0.12, pz0 - 0.12, x + 0.015, gy0 + 0.17, pz0, m["iron"])
    for k in range(4):
        z = pz0 + 0.15 + k * 0.42
        K.box(f"pc_h{k}", -0.6, gy0 + 0.1, z, 0.6, gy0 + 0.19, z + 0.04, m["iron"])
    # Machicolations: corbels carrying a projecting parapet over the gate.
    top = S * 2.5
    for k in range(6):
        x = -0.85 + k * 0.34
        K.box(f"mc{k}", x - 0.06, gy0 - 0.3, top - 0.35, x + 0.06, gy0, top, m["trim"])
    K.crenels("gbc", -1.0, gy0 - 0.32, 1.0, gy1, top, m, sides="S")
    K.box("gbp", -1.0, gy0 - 0.32, top - 0.04, 1.0, gy0, top + 0.14, m["wall"])
    # Banner over the gate.
    K.box("gban", -0.22, gy0 - 0.36, top - 1.25, 0.22, gy0 - 0.32, top - 0.2, m["accent"])
    return (-0.1, -1.9)


hero_at = {"shack": shack, "alley": alley, "shop": shop, "hall": hall, "gate": gate}[which]()
t1 = time.time()
V.FILL = False
V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher and not o.get("smooth")],
           VOXEL, world=True)
for o in bpy.data.objects:
    if o.get("smooth"):
        K.recalc(o)
t2 = time.time()
tmp = out + ".raw.png"
C.render(tmp)
t3 = time.time()

# Composite: hero (SE, standing) from the character sheets, over a dark mud ground.
img = C.load_rgba(tmp)
os.remove(tmp)
f = 128
hero = None
for name in ("clothes", "male_head1", "shortsword"):
    p = os.path.join(sheets, f"{name}.png")
    if not os.path.exists(p):
        continue
    layer = C.load_rgba(p)[5 * f:6 * f, 0:f]
    if hero is None:
        hero = layer.copy()
    else:
        a = layer[..., 3:4]
        hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
        hero[..., 3:4] = a + hero[..., 3:4] * (1.0 - a)
if hero is not None:
    uv = world_to_camera_view(scene, cam, V3((hero_at[0], hero_at[1], 0.0)))
    px, py = int(uv.x * W_PX), int((1.0 - uv.y) * H_PX)
    x0, y0 = px - 64, py - 98
    region = img[y0:y0 + f, x0:x0 + f]
    a = hero[..., 3:4]
    region[..., 0:3] = hero[..., 0:3] * a + region[..., 0:3] * (1.0 - a)
    region[..., 3:4] = a + region[..., 3:4] * (1.0 - a)
bg = np.zeros_like(img)
bg[..., 0:3] = (0.075, 0.066, 0.05)
bg[..., 3] = 1.0
al = img[..., 3:4]
bg[..., 0:3] = img[..., 0:3] * al + bg[..., 0:3] * (1.0 - al)
C.save_rgba(bg, out)
print(f"saved {out}  build {t1 - t0:.1f}s voxelize {t2 - t1:.1f}s render {t3 - t2:.1f}s", flush=True)
