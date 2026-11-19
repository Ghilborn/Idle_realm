"""Tier-1 mock-up stills of buildings assembled from the 14.11 kit (kit_pieces.py), one SE
view each, game size (1 voxel ~ 1 screen px), samples 8, no denoise, with the hero for scale.

    blender -b --python tools/blender/kit_mockup.py -- <out.png> <shack|shop|hall|gate> <characters_dir>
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
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
VOXEL = 0.022727  # ~1 screen px, as the other voxel art
W_PX, H_PX, BASE = 512, 512, 130

argv = sys.argv[sys.argv.index("--") + 1:]
out, which, sheets = argv[0], argv[1], argv[2]
t0 = time.time()

C.reset()
scene = bpy.context.scene
scene.cycles.samples = 8
scene.cycles.use_denoising = False
cam = C.camera(W_PX, H_PX, base_from_bottom=BASE, ss=1)
C.lights()
C.shadow_catcher(size=16.0)
S = K.STOREY


def shack():
    m = K.mats("slum")
    h = S * 0.92
    x0, y0, x1, y1 = -1.0, -1.0, 1.0, 1.0
    K.wall("f", "x", y0, x0, x1, 0, h, m, out=-1, kind="door", style="daub")
    K.wall("r", "y", x1, y0, y1, 0, h, m, out=1, kind="window", style="daub")
    K.wall("b", "x", y1, x0, x1, 0, h, m, out=1, style="daub")
    K.wall("l", "y", x0, y0, y1, 0, h, m, out=-1, style="daub")
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        K.corner(f"c{x}{y}", x, y, 0, h, m, style="daub")
    K.gable_roof("roof", x0, y0, x1, y1, h, m, ridge="x", pitch=48, over=0.26)
    # Plank lean-to on the shaded side.
    lx0, lx1, ly0, ly1 = x1, x1 + 0.8, -0.9, 0.3
    lh = S * 0.6
    K.box("lt_w", lx1 - 0.08, ly0, 0, lx1, ly1, lh, m["door"])
    K.box("lt_w2", lx0, ly0, 0, lx1, ly0 + 0.08, lh, m["door"])
    K.box("lt_post", lx1 - 0.1, ly0 - 0.02, 0, lx1 + 0.02, ly0 + 0.1, lh + 0.05, m["frame"])
    v = [(lx0, ly0 - 0.15, h * 0.85), (lx0, ly1 + 0.1, h * 0.85), (lx1 + 0.15, ly1 + 0.1, lh),
         (lx1 + 0.15, ly0 - 0.15, lh)]
    K.hexa("lt_roof", v + [(p[0], p[1], p[2] + 0.07) for p in v], m["door"])
    # Rubbish: a broken barrel and a pile of sticks by the door.
    K.box("junk", -0.8, -1.55, 0, -0.5, -1.25, 0.32, m["frame"])
    return (0.2, -1.6)


def shop():
    m = K.mats("common")
    x0, y0, x1, y1 = -1.5, -1.5, 1.5, 1.5
    J = K.JETTY
    # Ground storey: shop front and door on the street (-Y), window on the side.
    K.wall("gf1", "x", y0, x0, 0.0, 0, S, m, out=-1, kind="shop", style="frame")
    K.wall("gf2", "x", y0, 0.0, x1, 0, S, m, out=-1, kind="door", style="frame")
    K.wall("gr", "y", x1, y0, y1, 0, S, m, out=1, kind="window", style="frame")
    K.wall("gb", "x", y1, x0, x1, 0, S, m, out=1, style="frame")
    K.wall("gl", "y", x0, y0, y1, 0, S, m, out=-1, style="frame")
    K.box("plinth", x0 - 0.13, y0 - 0.13, 0, x1 + 0.13, y1 + 0.13, 0.14, m["plinth"])
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        K.corner(f"gc{x}{y}", x, y, 0, S, m)
    K.floor_slab("f1", x0, y0 - J, x1, y1, S + 0.06, m)
    K.jetty_beam("jt", "x", y0, x0, x1, S, -1, m)
    # Upper storey jettied over the street.
    u0 = y0 - J
    K.wall("uf1", "x", u0, x0, 0.0, S, S, m, out=-1, kind="window", style="frame")
    K.wall("uf2", "x", u0, 0.0, x1, S, S, m, out=-1, kind="window", style="frame")
    K.wall("ur", "y", x1, u0, y1, S, S, m, out=1, kind="window", style="frame")
    K.wall("ub", "x", y1, x0, x1, S, S, m, out=1, style="frame")
    K.wall("ul", "y", x0, u0, y1, S, S, m, out=-1, style="frame")
    for x, y in ((x0, u0), (x1, u0), (x1, y1), (x0, y1)):
        K.corner(f"uc{x}{y}", x, y, S, S, m)
    # Gable to the street, red clay tile.
    zr = K.gable_roof("roof", x0, u0, x1, y1, 2 * S, m, ridge="y", pitch=50, over=0.2)
    K.box("chim", 0.7, 0.6, 2 * S, 1.1, 1.0, zr + 0.5, m["plinth"])
    # Hanging trade sign on an iron bracket.
    K.box("sb_arm", x0 + 0.25, u0 - 0.55, S + 0.65, x0 + 0.3, u0, S + 0.7, m["iron"])
    K.box("sb_board", x0 + 0.22, u0 - 0.5, S + 0.25, x0 + 0.33, u0 - 0.15, S + 0.62, m["accent"])
    return (1.9, -2.2)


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
    zr = K.gable_roof("roof", x0, y0, x1, y1, ze, m, ridge="x", pitch=56, over=0.12, end_wall=False)
    for u in (x0, x1):
        K.stepped_gable(f"sg{u}", "x", u, y0 - 0.1, y1 + 0.1, ze, zr, m)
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


hero_at = {"shack": shack, "shop": shop, "hall": hall, "gate": gate}[which]()
t1 = time.time()
V.FILL = False
V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], VOXEL, world=True)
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
