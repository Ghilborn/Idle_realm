#!/usr/bin/env python3
"""AAA High-to-Low Cycles Sculptor & PBR Atlas Baker for S5-12 Crypts & Tombs.

Matches the owner's gothic crypt reference art (3d assets/neon/crypt_ref_1.jpg & crypt_ref_2.jpg)
at finished $100 game quality using the repo's fine/ dense-mesh + Cycles PBR baking pipeline:
  - Builds high-poly displaced, chipped, beveled gothic ashlar masonry, arches, recessed ossuary
    bone niches with sculpted anatomical skulls, forged wrought-iron portcullis grilles, fluted
    pillars, carved knight-effigy sarcophagi, melted wax candle clusters, sunken 8-point star floor
    medallions, glowing-abyss iron floor grates, stepped gothic stairs, altar, monumental boss
    throne, and hooded weeping stone angel statue.
  - Bakes 4 shared Cycles PBR atlases (albedo + packed tangent-normal/roughness/AO):
      cr_walls_{col,nrm}.png     (2048px: 9 tall wall, arch, alcove, bone-niche, grille & corner pieces)
      cr_stubs_{col,nrm}.png     (1024px: 6 cutaway broken front-rim & rubble/bones pieces)
      cr_furnish_{col,nrm}.png   (2048px: 11 pillars, sarcophagi, medallion, grate, candles, urns, web, rail, chandelier)
      cr_monuments_{col,nrm}.png (2048px: 5 stairs, altar, monumental boss throne, weeping angel statue)
  - Bakes a seamless 1024px tileable Cycles sculpted flagstone floor map (cr_floor_albedo.png, cr_floor_nrm.png)
    plus a matching tileable gothic stone map (cr_stone_albedo.png, cr_stone_nrm.png).
  - Reworks owner Google Colab crypt props at 1024px PBR (cr_floor_light, cr_shackles, cr_skull_mounted, cr_lantern_wall)
    while Crypt3D reuses untouched latest origin/world3d models (st_brazier, st_chest, st_statue_knight,
    st_statue_scholar, st_tomb_cross, st_cage, st_fence_iron) and our reworked Colab mi_torch_wall.

Run from repo root:
  blender -b --python tools/world3d/pieces/crypt.py -- [--group=all|floor|walls|stubs|furnish|monuments|colab] [--quick]
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
FINE_DIR = os.path.join(ROOT, "tools", "world3d", "fine")
if FINE_DIR not in sys.path:
    sys.path.insert(0, FINE_DIR)

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

import paint
import shapes
from grounds import hewn
from last import ball, limb, melt, oval, robe, squared, veins, weathered
from shapes import at, fbm, grid, lathe, low, nail, noise, normals, plank, put, rnd, sweep, unit
from yard import rock

OUT_DIR = os.path.join(ROOT, "assets", "world3d", "pieces")
BLEND_PATH = os.path.join(ROOT, "tools", "world3d", "pieces", "crypt.blend")
CAT_PATH = os.path.join(ROOT, "data", "world3d", "pieces", "crypt.json")
COLAB_REL = os.path.join("3d assets", "Google Colab Assets", "Outputs")

V = lambda *a: np.array(a, float)
t0 = time.time()


def say(*a):
    print(f"[crypt_aaa {time.time() - t0:6.1f}s]", *a, flush=True)


# ============================================================================================================
# CYCLES PBR MATERIALS (Authentic cold dark charcoal-slate gothic limestone, blackened iron, aged bone & wax)
# ============================================================================================================

def _mat_crypt_stone(name="crypt_stone", tones=("#2f3136", "#4f5258", "#76797e"), moss=0.34, dark_foot=0.85):
    """Ancient weathered dark gothic limestone/granite: chipped light edges, deep mortar grime, subtle moss."""
    p = paint.Paint(name)
    g, q = p.grain, p.place.outputs["Position"]
    big = p.noise(g, 2.8, 5, 0.62)
    mid = p.noise(g, 13.0, 5, 0.66)
    fine = p.noise(g, 68.0, 4, 0.72)
    x = p.m("ADD", p.m("MULTIPLY", big, 0.50),
            p.m("ADD", p.m("MULTIPLY", mid, 0.36),
                p.m("ADD", p.m("MULTIPLY", fine, 0.24),
                    p.m("ADD", p.m("MULTIPLY", p.part(0), 0.52), -0.06))))
    col = p.ramp(x, (0.20, tones[0]), (0.52, tones[1]), (0.86, tones[2]))
    # Subtle warm mineral dust vein (gives natural stone complexity under orange torchlight without yellowing!)
    col = p.mix(p.m("MULTIPLY", p.step(p.noise(g, 2.2, 4, 0.6), 0.54, 0.76), 0.16), col, "#6b6458")
    # Pitted stone pores
    pits = p.m("MULTIPLY", p.m("SUBTRACT", 1.0, p.step(p.cells(g, 28.0), 0.05, 0.20)), p.step(p.noise(g, 5.5, 3), 0.44, 0.62))
    col = p.mix(p.m("MULTIPLY", pits, 0.65), col, "#1f2023")
    # Crisp chiseled weathered edges (catches warm torchlight bevels like crypt_ref_1!)
    edge = p.m("MULTIPLY", p.edge(0.515, 0.585), p.step(p.noise(q, 10.0, 3), 0.34, 0.58))
    col = p.mix(p.m("MULTIPLY", edge, 0.55), col, "#9e9d98")
    # Vertical damp soot streaks down walls
    run = p.step(p.noise(p.scale(q, (8.0, 8.0, 1.3)), 1.0, 5, 0.62), 0.50, 0.70)
    side = p.m("SUBTRACT", 1.0, p.step(p.xyz(2, True), 0.55, 0.92))
    col = p.mix(p.m("MULTIPLY", p.m("MULTIPLY", run, side), 0.48), col, "#1c1d20")
    # Deep dark crevice & mortar shadow grime
    dirt = p.sat(p.m("ADD", p.m("MULTIPLY", p.hollow(0.14), 1.05), p.m("MULTIPLY", p.hollow(0.03), 0.75)))
    col = p.mix(p.m("MULTIPLY", dirt, 0.68), col, "#151618")
    # Subtle damp olive-green crypt moss in wall crevices & upward-facing ledges
    if moss > 0.0:
        tuft = p.ramp(p.noise(q, 55.0, 3), (0.30, "#242c16"), (0.58, "#3a4522"), (0.82, "#546030"))
        grow = p.m("ADD", p.m("MULTIPLY", p.noise(q, 4.8, 5, 0.65), 0.95),
                   p.m("ADD", p.m("MULTIPLY", dirt, 0.35), p.m("MULTIPLY", p.xyz(2, True), 0.14)))
        green = p.m("MULTIPLY", p.step(grow, 0.78 - 0.12 * moss, 0.88 - 0.08 * moss), 0.75)
        col = p.mix(green, col, tuft)
    rough = p.m("ADD", 0.82, p.m("MULTIPLY", edge, -0.10), clamp=True)
    if dark_foot > 0.0:
        col, rough = paint.foot(p, col, rough, dark_foot * 0.55, 0.18)
    high = p.m("ADD", p.m("ADD", p.m("MULTIPLY", mid, 0.85), p.m("MULTIPLY", fine, 0.55)), p.m("MULTIPLY", pits, -0.95))
    return p.done(col, rough, high, 0.92, 0.007)


def _mat_crypt_iron(name="crypt_iron"):
    """Forged blackened wrought iron with low roughness (0.24) so mine_colab.gdshader renders dark gunmetal specular!"""
    p = paint.Paint(name)
    q = p.place.outputs["Position"]
    beat = p.cells(p.grain, 36.0, "SMOOTH_F1")
    fine = p.noise(q, 65.0, 4, 0.6)
    col = p.ramp(p.m("ADD", p.m("MULTIPLY", beat, 0.7), p.m("MULTIPLY", fine, 0.5)),
                 (0.20, "#1c1e22"), (0.55, "#32363d"), (0.95, "#565c66"))
    rot = p.step(p.m("ADD", p.noise(q, 10.0, 5, 0.65), p.m("MULTIPLY", p.hollow(0.04), 0.25)), 0.60, 0.78)
    col = p.mix(p.m("MULTIPLY", rot, 0.65), col, p.ramp(p.noise(q, 45.0, 4, 0.7), (0.3, "#361a0c"), (0.7, "#6b3317")))
    edge = p.edge(0.51, 0.58)
    col = p.mix(p.m("MULTIPLY", edge, 0.55), col, "#8b929e")
    rough = p.m("ADD", 0.23, p.m("MULTIPLY", rot, 0.16), clamp=True)
    return p.done(col, rough, p.m("ADD", p.m("MULTIPLY", beat, 0.8), p.m("MULTIPLY", fine, 0.3)), 0.75, 0.003)


def _mat_crypt_bone(name="crypt_bone"):
    """Aged ancient catacomb bone & skull patina (crevice-darkened muted ivory, never cartoonish pure white)."""
    p = paint.Paint(name)
    g, q = p.grain, p.place.outputs["Position"]
    m1 = p.noise(g, 9.0, 4, 0.6)
    m2 = p.noise(g, 42.0, 3, 0.65)
    x = p.m("ADD", p.m("MULTIPLY", m1, 0.60), p.m("ADD", p.m("MULTIPLY", m2, 0.30), p.m("MULTIPLY", p.part(0), 0.40)))
    col = p.ramp(x, (0.20, "#4f473a"), (0.55, "#837763"), (0.88, "#aba08a"))
    dirt = p.sat(p.m("ADD", p.m("MULTIPLY", p.hollow(0.06), 1.3), p.m("MULTIPLY", p.hollow(0.015), 0.7)))
    col = p.mix(p.m("MULTIPLY", dirt, 0.82), col, "#1a1510")
    return p.done(col, 0.76, p.m("ADD", p.m("MULTIPLY", m1, 0.4), p.m("MULTIPLY", m2, 0.5)), 0.65, 0.003)


def _mat_crypt_wax(name="crypt_wax"):
    """Warm cream-amber dripped beeswax candles."""
    p = paint.Paint(name)
    q = p.place.outputs["Position"]
    n = p.noise(q, 18.0, 3, 0.55)
    col = p.ramp(p.m("ADD", n, p.m("MULTIPLY", p.part(0), 0.3)), (0.25, "#9c7e4c"), (0.60, "#d4bc88"), (0.90, "#f2e5c4"))
    col = p.mix(p.m("MULTIPLY", p.hollow(0.03), 0.45), col, "#4a371e")
    return p.done(col, 0.52, n, 0.40, 0.002)


def _mat_crypt_glow(name="crypt_glow"):
    """Hot warm orange-gold ember/candle-flame core (bright red>>blue triggers ember_glow in mine_colab.gdshader!)."""
    p = paint.Paint(name)
    q = p.place.outputs["Position"]
    n = p.noise(q, 24.0, 3, 0.6)
    col = p.ramp(n, (0.20, "#a82c05"), (0.55, "#f07210"), (0.85, "#ffc838"))
    return p.done(col, 0.85, n, 0.25, 0.002)


def _mat_crypt_clay(name="crypt_clay"):
    """Aged dusty funerary terracotta amphorae."""
    p = paint.Paint(name)
    g, q = p.grain, p.place.outputs["Position"]
    n = p.noise(g, 14.0, 4, 0.6)
    col = p.ramp(p.m("ADD", n, p.m("MULTIPLY", p.part(0), 0.4)), (0.20, "#352820"), (0.55, "#594335"), (0.88, "#7e6452"))
    col = p.mix(p.m("MULTIPLY", p.hollow(0.08), 0.65), col, "#1a1410")
    col, rough = paint.foot(p, col, 0.82, 0.6, 0.14)
    return p.done(col, rough, n, 0.65, 0.003)


def _mat_crypt_cloth(name="crypt_cloth"):
    """Tattered dark crimson-charcoal altar cloth."""
    return paint.cloth(name, tones=("#261214", "#441e22", "#622c30"), weave=260.0, stained=0.55, soil=0.70)


def _mat_crypt_web(name="crypt_web"):
    """Dusty pale-grey draped cobweb filaments."""
    p = paint.Paint(name)
    q = p.place.outputs["Position"]
    n = p.noise(q, 32.0, 3, 0.6)
    col = p.ramp(n, (0.2, "#46484c"), (0.6, "#787c82"), (0.9, "#a4a8ae"))
    return p.done(col, 0.90, n, 0.30, 0.001)


MAT_FACTORY = {
    "stone": lambda: _mat_crypt_stone("crypt_stone", ("#2f3136", "#4f5258", "#76797e"), moss=0.32, dark_foot=0.80),
    "stone_dark": lambda: _mat_crypt_stone("crypt_dark", ("#181a1e", "#2b2e33", "#42464c"), moss=0.22, dark_foot=0.90),
    "carved": lambda: _mat_crypt_stone("crypt_carved", ("#3d3f44", "#64676c", "#8e9094"), moss=0.20, dark_foot=0.55),
    "iron": lambda: _mat_crypt_iron("crypt_iron"),
    "bone": lambda: _mat_crypt_bone("crypt_bone"),
    "wax": lambda: _mat_crypt_wax("crypt_wax"),
    "glow": lambda: _mat_crypt_glow("crypt_glow"),
    "clay": lambda: _mat_crypt_clay("crypt_clay"),
    "cloth": lambda: _mat_crypt_cloth("crypt_cloth"),
    "web": lambda: _mat_crypt_web("crypt_web"),
    "void": lambda: paint.void("crypt_void", 0.96),
}


# ============================================================================================================
# SHARED HIGH-POLY / LOW-POLY SCULPTING HELPERS (Exact fine/ architecture -> zero flat boxes!)
# ============================================================================================================

def _mesh_from_arrays(name, v, f, smooth, grain=None, par=None):
    me = bpy.data.meshes.new(name)
    loops = np.fromiter((i for q in f for i in q), np.int32)
    sizes = np.fromiter((len(q) for q in f), np.int32)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.asarray(smooth, bool) if np.ndim(smooth) else np.full(len(f), bool(smooth)))
    if grain is not None:
        a = me.attributes.new("grain", "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.asarray(grain, np.float32).ravel())
        a = me.attributes.new("par", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.asarray(par, np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _join(list_):
    n, V_, F_, S_ = 0, [], [], []
    for v, f, s in list_:
        V_.append(v)
        F_ += [[i + n for i in q] for q in f]
        S_ += [s] * len(f)
        n += len(v)
    return np.concatenate(V_), F_, S_


def ashlar(cx, cy, cz, w, d, h, kind="stone", tone=0.0, chips=0.85, wear=0.95, r=None, segs=1, make_low=True, up=(0, -1, 0)):
    """One real individually chiseled weathered stone ashlar block with worn beveled edges & random chisel dents."""
    p = V(cx - w * 0.5, cy, cz)
    q = V(cx + w * 0.5, cy, cz)
    rr = min(w, d, h) * 0.14 if r is None else r
    plank(
        p, q, h, d, up=up,
        kind=kind, tone=tone + rnd(0.28), age=0.0, wear=wear, chips=chips,
        split=0.0, segs=segs, r=rr, bend=(0.0, 0.0), make_low=make_low,
    )


def vstone(cx, cy, z0, z1, w, d, kind="stone", tone=0.0, chips=0.80, r=None, segs=2, make_low=True):
    """Vertical chiseled stone block / pilaster drum / jamb from z0 to z1."""
    rr = min(w, d) * 0.12 if r is None else r
    plank(
        V(cx, cy, z0), V(cx, cy, z1), w, d, up=(0, -1, 0),
        kind=kind, tone=tone + rnd(0.24), age=0.0, wear=0.90, chips=chips,
        split=0.0, segs=segs, r=rr, bend=(0.0, 0.0), make_low=make_low,
    )


def stone_course(y_mid, z0, h, cuts, depth=0.40, kind="stone", chips=0.88, jitter_y=0.014, jitter_h=0.008, gap=0.008, make_low=True):
    """Builds a full staggered course of real beveled ashlar blocks across X intervals `cuts`."""
    for a, b in zip(cuts, cuts[1:]):
        w = (b - a) - gap
        if w < 0.06:
            continue
        cx = 0.5 * (a + b)
        cy = y_mid + rnd(jitter_y)
        hh = h - gap + rnd(jitter_h)
        dd = depth + rnd(0.018)
        ashlar(cx, cy, z0 + h * 0.5, w, dd, hh, kind=kind, tone=rnd(0.32), chips=chips, make_low=make_low)


def gothic_wall_body(variant=0, broken=False):
    """Monumental 1.04m-wide weathered gothic ashlar wall with plinth, 5 staggered courses & stepped ruined battlements!"""
    # Heavy chamfered base plinth (y_front ~ -0.23, back ~ +0.23)
    stone_course(0.0, 0.00, 0.22, (-0.52, -0.02 + rnd(0.06), 0.52), depth=0.46, chips=0.90)
    # 5 staggered ashlar courses up to 1.46m (each block individually chiseled!)
    courses = [
        (0.22, 0.25, (-0.52, -0.18, 0.20, 0.52), 0.41),
        (0.47, 0.24, (-0.52, -0.32, 0.04, 0.34, 0.52), 0.40),
        (0.71, 0.25, (-0.52, -0.10, 0.26, 0.52), 0.40),
        (0.96, 0.24, (-0.52, -0.28, 0.08, 0.38, 0.52), 0.39),
        (1.20, 0.24, (-0.52, -0.14, 0.22, 0.52), 0.39),
    ]
    for ci, (z0, h, cuts, dp) in enumerate(courses):
        if broken and ci == 4:
            # Ruined diagonal break on top course!
            stone_course(0.0, z0, h * 0.88, (-0.52, -0.12), depth=dp, chips=1.15)
            stone_course(0.0, z0, h * 0.55, (0.18, 0.52), depth=dp * 0.92, chips=1.15)
            continue
        shift = (variant * 0.11) * (1 if ci % 2 == 0 else -1)
        sc = [-0.52] + [max(-0.44, min(0.44, x + shift)) for x in cuts[1:-1]] + [0.52]
        stone_course(0.0, z0, h, sc, depth=dp, chips=0.92)

    # Projecting weathered stone cornice / stepped ruined top stones (matching crypt_ref_1!)
    if not broken:
        if variant == 0:
            stone_course(-0.01, 1.44, 0.12, (-0.52, -0.04, 0.52), depth=0.45, chips=1.0)
            ashlar(-0.24, 0.01, 1.62, 0.38, 0.38, 0.14, chips=1.1)
        elif variant == 1:
            stone_course(-0.01, 1.44, 0.11, (-0.52, 0.14, 0.52), depth=0.45, chips=1.0)
            ashlar(0.24, 0.01, 1.61, 0.42, 0.37, 0.13, chips=1.1)
            ashlar(-0.34, 0.02, 1.59, 0.24, 0.36, 0.10, chips=1.15)
        else:
            # Stepped crenellated ruin crown
            stone_course(0.0, 1.44, 0.12, (-0.52, -0.12, 0.26, 0.52), depth=0.44, chips=1.05)
            ashlar(0.06, 0.01, 1.62, 0.34, 0.38, 0.15, chips=1.15)
    # Recessed dark backing core (guarantees zero light leaks through deep mortar gaps!)
    ashlar(0.0, 0.08, 0.72, 1.00, 0.16, 1.32 if not broken else 1.12, kind="stone_dark", chips=0.2, make_low=True)


def gothic_arch_frame(has_back=True, recess_depth=0.26, has_sill=False):
    """Monumental gothic recessed stone archway: fluted pilasters, bases, corbelled capitals, 9 radial voussoirs + proud keystone!"""
    # Left & Right heavy pilaster piers (x = +-0.40)
    for s in (-1, 1):
        px = s * 0.40
        # Stepped plinth base
        ashlar(px, -0.02, 0.10, 0.26, 0.48, 0.20, chips=0.85)
        ashlar(px, -0.02, 0.23, 0.23, 0.45, 0.08, chips=0.80)
        # Pilaster shaft built from 3 stacked weathered jamb blocks
        for z0, h in ((0.27, 0.26), (0.53, 0.26), (0.79, 0.24)):
            ashlar(px, -0.01, z0 + h * 0.5, 0.21, 0.43, h - 0.008, chips=0.90)
        # Corbelled gothic capital
        ashlar(px, -0.02, 1.07, 0.25, 0.47, 0.09, kind="carved", chips=0.75)
        ashlar(px, -0.03, 1.14, 0.28, 0.50, 0.07, kind="carved", chips=0.75)
        # Upper spandrel masonry above arch haunch
        ashlar(s * 0.39, 0.0, 1.32, 0.26, 0.40, 0.28, chips=0.92)

    # 9 Radial beveled arch voussoirs + proud central carved keystone (arch center at z=1.06, R=0.34)
    n_v = 9
    r_mid = 0.355
    for k in range(n_v):
        t = (k + 0.5) / n_v
        ang = math.pi * (0.06 + 0.88 * t)
        is_key = (k == n_v // 2)
        vx = math.cos(ang) * r_mid
        vz = 1.05 + math.sin(ang) * r_mid
        rad_h = 0.17 if is_key else 0.135
        tang_w = 0.125 if is_key else 0.115
        dp = 0.48 if is_key else 0.43
        ky = -0.035 if is_key else -0.015
        # Radial unit vector along stone height, tangent vector along arch
        r_dir = V(math.cos(ang), 0.0, math.sin(ang))
        t_dir = V(-math.sin(ang), 0.0, math.cos(ang))
        p0 = V(vx, ky, vz) - r_dir * (rad_h * 0.5)
        p1 = V(vx, ky, vz) + r_dir * (rad_h * 0.5)
        plank(
            p0, p1, tang_w, dp, up=(0, -1, 0),
            kind="carved" if is_key else "stone", tone=(0.14 if is_key else rnd(0.28)),
            age=0.0, wear=0.92, chips=0.82, split=0.0, segs=1, r=0.016, bend=(0.0, 0.0),
        )

    # Top spandrel parapet & weathered cornice stones tying into neighboring 1.56m walls cleanly!
    stone_course(0.0, 1.44, 0.14, (-0.52, -0.14, 0.18, 0.52), depth=0.43, chips=0.95)
    ashlar(-0.32, 0.01, 1.63, 0.34, 0.38, 0.12, chips=1.10)

    if has_back:
        # Solid deeply shadowed masonry back wall inside recess (y = +0.12..+0.24 -> ZERO back-face holes!)
        ashlar(0.0, 0.16, 0.78, 0.96, 0.18, 1.46, kind="stone_dark", tone=-0.20, chips=0.75)
    if has_sill:
        # 2-step shrine altar sill at base of alcove (crypt_ref_1!)
        ashlar(0.0, -0.06, 0.07, 0.64, 0.42, 0.14, kind="stone", chips=0.80)
        ashlar(0.0, 0.00, 0.18, 0.58, 0.32, 0.10, kind="carved", chips=0.72)


def _sculpt_skull(cx, cy, cz, scale=1.0, yaw=0.0, pitch=0.0):
    """High-poly sculpted anatomical human cranium with brow ridge, cheekbones, hollow eye sockets & jaw via melt()."""
    parts = [
        # Cranium dome + occipital back
        ball(0.0, 0.012, 0.036, 0.058, 0.068, 0.056),
        # Brow ridge
        limb((-0.034, -0.044, 0.046), (0.034, -0.044, 0.046), 0.016),
        # Cheekbones (zygomatic arches)
        ball(-0.036, -0.036, 0.016, 0.022, 0.022, 0.018),
        ball(0.036, -0.036, 0.016, 0.022, 0.022, 0.018),
        # Maxilla / upper jaw & chin
        ball(0.0, -0.042, -0.004, 0.030, 0.026, 0.022),
        limb((-0.024, -0.038, -0.022), (0.024, -0.038, -0.022), 0.013),
    ]

    def push_skull(v, n, fine):
        x, y, z = v.T
        front = (y < -0.015)
        # Deep hollow eye sockets + dark nasal cavity!
        eyes = sum(np.exp(-(((x - s * 0.023) / 0.014) ** 2 + ((z - 0.028) / 0.013) ** 2)) for s in (-1, 1)) * front
        nose = np.exp(-((x / 0.009) ** 2 + ((z - 0.010) / 0.013) ** 2)) * front
        teeth = np.sin(x * 220.0) * np.exp(-(((z + 0.016) / 0.008) ** 2)) * (np.abs(x) < 0.026) * front
        d = np.outer((eyes * 0.024 + nose * 0.018), (0.0, 1.0, 0.0))
        if fine:
            d = d + n * (0.0018 * teeth + 0.0012 * fbm(v * 35.0, 2))[:, None]
        return d

    def skull_tone(v, n):
        x, y, z = v.T
        front = (y < -0.015)
        eyes = sum(np.exp(-(((x - s * 0.023) / 0.015) ** 2 + ((z - 0.028) / 0.014) ** 2)) for s in (-1, 1)) * front
        nose = np.exp(-((x / 0.010) ** 2 + ((z - 0.010) / 0.014) ** 2)) * front
        dark = np.clip(eyes + nose, 0.0, 1.0)
        return np.stack([0.12 - 2.2 * dark, 0 * x, 0 * x, np.full(len(x), 0.8)], 1)

    c_y, s_y = math.cos(yaw), math.sin(yaw)
    c_p, s_p = math.cos(pitch), math.sin(pitch)
    R = np.array([[c_y, -s_y, 0], [s_y, c_y, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, c_p, -s_p], [0, s_p, c_p]])
    R *= scale
    with at((cx, cy, cz), R):
        melt("bone", parts, voxel=0.0065, tris=110, tone=skull_tone, soft=2, push=push_skull)


def _sculpt_femur(p0, p1, r=0.012):
    """Real femur bone with flared condyle ends."""
    p0, p1 = V(*p0), V(*p1)
    t = np.linspace(0, 1, 9)
    mid = p0 + (p1 - p0) * t[:, None]
    rad = r * (1.0 + 0.55 * (np.exp(-((t / 0.14) ** 2)) + np.exp(-(((1.0 - t) / 0.14) ** 2))))
    sweep(mid, rad, "bone", sides=5, dense=10, low_every=2, par=(rnd(0.25), 0, 0, 0.7), rough=0.001)


# ============================================================================================================
# GROUP A: WALLS & CORNERS (9 pieces on one 2048x2048 Cycles PBR atlas)
# ============================================================================================================

def build_wall_plain_1():
    gothic_wall_body(variant=0, broken=False)


def build_wall_plain_2():
    gothic_wall_body(variant=1, broken=False)


def build_wall_plain_3():
    gothic_wall_body(variant=2, broken=False)


def build_wall_broken():
    gothic_wall_body(variant=1, broken=True)


def build_wall_arch():
    gothic_arch_frame(has_back=True, has_sill=False)
    # Recessed dark gothic doorway shadow & recessed inner frame
    ashlar(0.0, 0.09, 0.58, 0.58, 0.06, 1.12, kind="void", chips=0.0)


def build_wall_alcove():
    gothic_arch_frame(has_back=True, has_sill=True)
    # Carved stone relief niche back panel + 2 small melted votive candles on the stone sill!
    ashlar(0.0, 0.06, 0.68, 0.46, 0.06, 0.72, kind="stone_dark", chips=0.65)
    for sx, sz in ((-0.20, 0.23), (-0.14, 0.23), (0.19, 0.23)):
        h = 0.09 + rnd(0.04)
        lathe([(0.0, sz), (0.022, sz), (0.019, sz + h), (0.006, sz + h + 0.008), (0.0, sz + h + 0.008)],
              "wax", (rnd(0.2), 0, 0, 0.6), dense=0.005, lo_segs=7, center=(sx, -0.06), shake=0.002)
        lathe([(0.0, sz + h), (0.010, sz + h + 0.012), (0.005, sz + h + 0.032), (0.0, sz + h + 0.038)],
              "glow", (0, 0, 0, 0.5), dense=0.005, lo_segs=6, center=(sx, -0.06), shake=0.001)


def build_wall_niche_bones():
    """Deeply recessed solid gothic catacomb ossuary arch with 2 embedded stone shelves + real sculpted skulls & femurs!"""
    gothic_arch_frame(has_back=True, has_sill=False)
    # Deep pitch-shadow ossuary backing (flush against inner arch so ZERO floating parts!)
    ashlar(0.0, 0.08, 0.64, 0.62, 0.08, 1.24, kind="stone_dark", tone=-0.35, chips=0.50)
    # Lower stone base ledge & 2 thick carved stone shelves embedded firmly into left & right pilasters!
    for sz in (0.12, 0.48, 0.80):
        ashlar(0.0, -0.01, sz, 0.66, 0.26, 0.075, kind="stone", chips=0.85)
    # Sculpted anatomical skulls & crossed femurs nestled in shadow on BOTH shelves (exact crypt_ref_2 ossuary!)
    for row_z, xs in ((0.57, (-0.19, -0.06, 0.07, 0.19)), (0.89, (-0.15, 0.0, 0.15))):
        for sx in xs:
            _sculpt_skull(sx + rnd(0.012), -0.04 + rnd(0.015), row_z + rnd(0.008),
                          scale=0.88 + rnd(0.10), yaw=rnd(0.45), pitch=rnd(0.18))
        # Stacked crossed femur bones tucked behind & beside the skulls
        _sculpt_femur((-0.24, -0.02, row_z - 0.032), (0.22, -0.01, row_z - 0.022), r=0.013)
        _sculpt_femur((-0.18, -0.06, row_z - 0.035), (0.14, -0.03, row_z - 0.028), r=0.011)
    # Bottom ossuary bone heap
    for sx in (-0.14, 0.02, 0.16):
        _sculpt_skull(sx, -0.05, 0.22, scale=0.92, yaw=rnd(0.7), pitch=rnd(0.25))
    _sculpt_femur((-0.23, -0.07, 0.18), (0.18, -0.05, 0.19), r=0.014)


def build_wall_grille():
    """Thick gothic stone archway enclosing a deeply recessed blackened forged wrought-iron portcullis grille!"""
    gothic_arch_frame(has_back=True, has_sill=False)
    # Deep pitch-black catacomb passage behind the iron bars
    ashlar(0.0, 0.10, 0.68, 0.62, 0.06, 1.32, kind="void", chips=0.0)
    # Stone threshold curb
    ashlar(0.0, -0.02, 0.06, 0.68, 0.34, 0.12, kind="stone", chips=0.80)
    # 7 Thick forged square wrought-iron vertical bars (y = -0.03) with spear tips under the stone arch!
    for k in range(7):
        bx = -0.27 + k * 0.09
        top_z = 1.05 + math.sqrt(max(0.02, 0.31 ** 2 - bx ** 2))
        plank(V(bx, -0.03, 0.11), V(bx, -0.03, top_z), 0.024, 0.024, up=(0, -1, 0),
              kind="iron", split=0, chips=0.1, wear=0.8, segs=2, r=0.004, bend=(0, 0))
    # 3 Riveted horizontal wrought-iron cross-straps
    for bz in (0.34, 0.68, 1.00):
        plank(V(-0.31, -0.044, bz), V(0.31, -0.044, bz), 0.036, 0.016, up=(0, -1, 0),
              kind="iron", split=0, chips=0.1, wear=0.8, segs=1, r=0.003, bend=(0, 0))
        for k in range(7):
            nail((-0.27 + k * 0.09, -0.056, bz), (0, -1, 0), 0.012, "iron")


def build_corner_tall():
    """Heavy stepped gothic corner buttress pier sealing every 90-deg crypt wall junction cleanly!"""
    # Moulded base plinth + 6 stacked chiseled corner ashlar drums + weathered cap!
    squared([(0.29, 0.0), (0.29, 0.18), (0.26, 0.22), (0.26, 0.26)], "stone", tone=-0.12, chips=0.90, seed=1.0)
    for z0, h, s in ((0.26, 0.24, 0.245), (0.50, 0.24, 0.240), (0.74, 0.24, 0.244), (0.98, 0.24, 0.238), (1.22, 0.22, 0.242)):
        ashlar(0.0, 0.0, z0 + h * 0.5, s * 2.0, s * 2.0, h - 0.008, chips=0.95)
    squared([(0.25, 1.44), (0.285, 1.48), (0.285, 1.56), (0.25, 1.60), (0.0, 1.61)], "carved", tone=0.08, chips=0.85, seed=7.0)


# ============================================================================================================
# GROUP B: CUTAWAY FRONT STUBS, CORNER STUB, RUBBLE & BONES (6 pieces on one 1024x1024 PBR atlas)
# ============================================================================================================

def build_stub_1():
    """Low broken cutaway front masonry rim (2 jagged weathered stone courses matching crypt_ref_1 foreground!)."""
    stone_course(0.0, 0.00, 0.21, (-0.52, -0.14, 0.22, 0.52), depth=0.40, chips=1.05)
    stone_course(0.0, 0.21, 0.18, (-0.52, -0.26, 0.08, 0.42), depth=0.36, chips=1.15)
    ashlar(-0.34, 0.01, 0.44, 0.28, 0.30, 0.11, chips=1.20)
    ashlar(0.28, -0.01, 0.42, 0.26, 0.30, 0.09, chips=1.20)


def build_stub_2():
    """Asymmetrical broken stepped cutaway front rim."""
    stone_course(0.0, 0.00, 0.22, (-0.52, -0.02, 0.32, 0.52), depth=0.40, chips=1.05)
    stone_course(0.0, 0.22, 0.19, (-0.38, 0.04, 0.52), depth=0.35, chips=1.18)
    ashlar(0.02, 0.0, 0.46, 0.32, 0.30, 0.12, chips=1.20)


def build_stub_rubble():
    """Collapsed cutaway front rim spilling tumbled chiseled stone blocks & rubble onto the crypt floor!"""
    stone_course(0.0, 0.00, 0.20, (-0.52, -0.10, 0.26, 0.52), depth=0.39, chips=1.15)
    ashlar(-0.32, 0.01, 0.30, 0.32, 0.34, 0.18, chips=1.20)
    ashlar(0.32, 0.00, 0.28, 0.30, 0.32, 0.16, chips=1.20)
    # Tumbled fallen ashlar stones & rubble chunks spilling inward toward -Y
    for bx, by, bz, bw, bd, bh, ang in (
        (-0.08, -0.22, 0.07, 0.22, 0.16, 0.13, 18),
        (0.14, -0.26, 0.06, 0.18, 0.15, 0.11, -24),
        (-0.24, -0.28, 0.05, 0.15, 0.13, 0.10, 32),
        (0.02, -0.14, 0.15, 0.20, 0.16, 0.12, -12),
    ):
        with at((bx, by, bz), ang):
            ashlar(0, 0, 0, bw, bd, bh, chips=1.25)
    for k in range(7):
        rock((rnd(0.42), -0.18 - abs(rnd(0.22)), 0.0), 0.055 + abs(rnd(0.045)), flat=0.65, sides=5)


def build_corner_stub():
    """Low broken corner pier sealing cutaway front corners cleanly."""
    squared([(0.27, 0.0), (0.27, 0.18), (0.24, 0.22), (0.24, 0.38), (0.26, 0.42), (0.22, 0.46), (0.0, 0.47)],
            "stone", tone=-0.05, chips=1.05, seed=11.0)


def build_rubble():
    """Natural tumbled cluster of broken carved masonry blocks & angular stone debris."""
    for bx, by, bz, bw, bd, bh, ang in (
        (-0.12, -0.06, 0.08, 0.24, 0.18, 0.15, 22),
        (0.14, 0.08, 0.07, 0.22, 0.16, 0.13, -34),
        (0.02, -0.14, 0.06, 0.18, 0.14, 0.11, 48),
        (-0.04, 0.12, 0.12, 0.16, 0.14, 0.11, -15),
    ):
        with at((bx, by, bz), ang):
            ashlar(0, 0, 0, bw, bd, bh, chips=1.25)
    for k in range(9):
        a = k * math.tau / 9 + rnd(0.3)
        r = 0.12 + abs(rnd(0.22))
        rock((math.cos(a) * r, math.sin(a) * r, 0.0), 0.042 + abs(rnd(0.04)), flat=0.62, sides=5)


def build_bones():
    """Scattered ancient catacomb skeletal remains: real sculpted skull, ribs & crossed femurs."""
    _sculpt_skull(-0.10, -0.04, 0.065, scale=1.08, yaw=0.65, pitch=-0.22)
    _sculpt_femur((-0.22, 0.12, 0.016), (0.18, -0.08, 0.018), r=0.014)
    _sculpt_femur((-0.14, -0.18, 0.015), (0.22, 0.10, 0.022), r=0.013)
    _sculpt_femur((0.04, -0.16, 0.014), (0.26, -0.02, 0.015), r=0.011)
    # Curved rib cage fragments
    for k in range(4):
        t = np.linspace(-0.8, 0.8, 9)
        y0 = 0.04 + k * 0.042
        sweep(np.stack([0.08 + 0.10 * np.cos(t), np.full(9, y0) + 0.02 * np.sin(t), 0.012 + 0.035 * (1 - t ** 2)], 1),
              0.008, "bone", sides=4, dense=8, low_every=2, par=(rnd(0.2), 0, 0, 0.7))


# ============================================================================================================
# GROUP C: HERO CRYPT FURNISHINGS (11 pieces on one 2048x2048 PBR atlas)
# ============================================================================================================

def build_pillar_tall():
    """Monumental coursed-ashlar gothic crypt pillar (matches studio_crypt_walls segmented stonework + stepped plinth/capital!)."""
    # 2-step heavy chamfered base plinth
    squared([(0.31, 0.0), (0.31, 0.12), (0.285, 0.15), (0.25, 0.16), (0.25, 0.24), (0.22, 0.28)],
            "stone", tone=-0.10, chips=0.90, seed=2.0)
    # 5 stacked weathered coursed stone pillar drums with real recessed mortar joints & chipped corners!
    for z0, h in ((0.28, 0.21), (0.49, 0.20), (0.69, 0.21), (0.90, 0.20), (1.10, 0.20)):
        ashlar(0.0, 0.0, z0 + h * 0.5, 0.39, 0.39, h - 0.008, kind="stone", tone=rnd(0.26), chips=0.95)
    # Corbelled gothic capital & beveled square abacus slab
    squared([(0.20, 1.30), (0.24, 1.35), (0.28, 1.42), (0.31, 1.45), (0.31, 1.55), (0.28, 1.58), (0.0, 1.59)],
            "stone", tone=0.06, chips=0.88, seed=8.0)


def build_pillar_broken():
    """Ruined gothic pillar snapped diagonally at ~0.88m with fallen fractured drum & rubble at its foot!"""
    squared([(0.30, 0.0), (0.30, 0.12), (0.28, 0.15), (0.24, 0.16), (0.24, 0.24), (0.21, 0.28)],
            "stone", tone=-0.10, chips=0.95, seed=12.0)
    squared([(0.195, 0.27), (0.185, 0.30), (0.182, 0.76), (0.165, 0.84)],
            "carved", tone=0.02, chips=1.05, seed=14.0)
    # Jagged snapped crown stones
    ashlar(-0.06, 0.04, 0.90, 0.22, 0.22, 0.16, chips=1.25)
    ashlar(0.08, -0.05, 0.84, 0.18, 0.18, 0.10, chips=1.25)
    # Fallen broken pillar drum lying beside base
    with at((0.30, -0.18, 0.13), 28):
        ashlar(0, 0, 0, 0.34, 0.26, 0.24, kind="carved", chips=1.15)
    for k in range(6):
        rock((0.18 + rnd(0.24), -0.16 + rnd(0.24), 0.0), 0.045 + abs(rnd(0.035)), flat=0.62, sides=5)


def _sarcophagus_base():
    """Stepped moulded limestone tomb base + carved recessed-arch gothic side chest (exact crypt_ref_1!)."""
    # 2-step moulded plinth (1.38 x 0.80m)
    ashlar(0.0, 0.0, 0.055, 1.38, 0.80, 0.11, kind="stone", tone=-0.12, chips=0.85)
    ashlar(0.0, 0.0, 0.150, 1.24, 0.68, 0.09, kind="stone", tone=-0.04, chips=0.82)
    # Main tomb chest body (1.12 x 0.56 x 0.44m)
    ashlar(0.0, 0.0, 0.40, 1.12, 0.56, 0.42, kind="carved", tone=0.04, chips=0.72)
    # Carved gothic side pilasters framing recessed tomb panels on BOTH long sides!
    for sy in (-0.285, 0.285):
        for px in (-0.48, -0.16, 0.16, 0.48):
            vstone(px, sy, 0.19, 0.61, 0.085, 0.055, kind="stone", tone=0.08, chips=0.65)
        # Upper & lower carved moulding rails along long faces
        ashlar(0.0, sy, 0.22, 1.12, 0.06, 0.055, kind="stone", chips=0.65)
        ashlar(0.0, sy, 0.59, 1.14, 0.07, 0.065, kind="stone", chips=0.65)
    # Corner finials / end pilasters
    for sx in (-0.565, 0.565):
        ashlar(sx, 0.0, 0.40, 0.055, 0.54, 0.40, kind="stone", chips=0.70)


def build_sarcophagus():
    """Monumental carved gothic limestone sarcophagus with beveled relief cross, diamond tracery & forged corner rings!"""
    _sarcophagus_base()
    # Heavy 2-tier chamfered gothic gabled tomb lid (zero uncanny smooth mannequin — crisp architectural stonework!)
    ashlar(0.0, 0.0, 0.65, 1.24, 0.66, 0.085, kind="stone", tone=0.06, chips=0.82)
    ashlar(0.0, 0.0, 0.72, 1.12, 0.54, 0.065, kind="carved", tone=0.10, chips=0.75)
    # Raised perimeter chamfered stone border frame on top of lid
    for sy in (-0.21, 0.21):
        ashlar(0.0, sy, 0.768, 1.04, 0.055, 0.036, kind="stone", tone=0.08, chips=0.72)
    for sx in (-0.49, 0.49):
        plank(V(sx, -0.22, 0.768), V(sx, 0.22, 0.768), 0.055, 0.036, up=(0, 0, 1),
              kind="stone", tone=0.08, chips=0.72, split=0, segs=1, r=0.006, bend=(0, 0))
    # Proud carved Gothic Cross & stepped stone sword-crest relief running along the tomb lid!
    ashlar(0.0, 0.0, 0.778, 0.84, 0.095, 0.044, kind="carved", tone=0.16, chips=0.60)
    plank(V(-0.22, -0.17, 0.782), V(-0.22, 0.17, 0.782), 0.095, 0.048, up=(0, 0, 1),
          kind="carved", tone=0.16, chips=0.60, split=0, segs=1, r=0.008, bend=(0, 0))
    # Carved gothic medallion ring at the cross intersection!
    for i in range(12):
        a0 = i * math.tau / 12
        a1 = (i + 1) * math.tau / 12
        plank(V(-0.22 + math.cos(a0) * 0.115, math.sin(a0) * 0.115, 0.784),
              V(-0.22 + math.cos(a1) * 0.115, math.sin(a1) * 0.115, 0.784),
              0.036, 0.032, up=(0, 0, 1), kind="carved", tone=0.18, chips=0.50, split=0, segs=1, r=0.005, bend=(0, 0))
    # Corner iron lifting rings bolted to the stone lid corners!
    for sx in (-0.54, 0.54):
        for sy in (-0.28, 0.28):
            nail((sx, sy, 0.65), (sx, sy, 0.0), 0.018, "iron")


def build_sarcophagus_open():
    """Desecrated open limestone sarcophagus: heavy lid slid askew over dark hollow cavity with ancient bones inside!"""
    _sarcophagus_base()
    # Hollow dark tomb rim & deep shadow interior
    ashlar(0.0, 0.0, 0.56, 0.94, 0.40, 0.10, kind="void", chips=0.0)
    # Ancient skull & femur peeking out inside the open sarcophagus
    _sculpt_skull(-0.26, 0.02, 0.59, scale=0.95, yaw=0.3, pitch=-0.2)
    _sculpt_femur((-0.10, -0.08, 0.58), (0.28, 0.06, 0.59), r=0.015)
    # Heavy carved lid slab pushed askew diagonally across one end
    with at((0.14, 0.18, 0.655), -19.0):
        ashlar(0.0, 0.0, 0.0, 1.22, 0.64, 0.095, kind="stone", tone=0.08, chips=0.90)
        ashlar(0.0, 0.0, 0.06, 1.06, 0.48, 0.045, kind="carved", tone=0.14, chips=0.80)


def build_floor_medallion():
    """Flush stone-on-stone carved 8-point interlaced gothic star floor medallion (NO black sticker disc — exact crypt_ref_1!)."""
    # Matching weathered slate-stone circular slab base flush with the flagstones
    lathe([(0.0, 0.008), (0.86, 0.008), (0.90, 0.002), (0.0, 0.0)], "stone", (-0.06, 0, 0, 0.6), dense=0.016, lo_segs=24)
    # 24 individually chiseled outer circular ring stone blocks
    n_seg = 24
    for i in range(n_seg):
        a0 = i * math.tau / n_seg
        a1 = (i + 1) * math.tau / n_seg
        p0 = V(math.cos(a0) * 0.84, math.sin(a0) * 0.84, 0.015)
        p1 = V(math.cos(a1) * 0.84, math.sin(a1) * 0.84, 0.015)
        plank(p0, p1, 0.13, 0.020, up=(0, 0, 1), kind="stone", tone=rnd(0.22),
              chips=0.75, split=0, segs=1, r=0.006, bend=(0, 0))
    # Two interlocked rotated carved stone squares forming the recessed 8-point gothic star relief!
    for rot in (0.0, math.pi * 0.25):
        r = 0.72
        for k in range(4):
            a0 = rot + k * math.pi * 0.5
            a1 = rot + (k + 1) * math.pi * 0.5
            p0 = V(math.cos(a0) * r, math.sin(a0) * r, 0.016)
            p1 = V(math.cos(a1) * r, math.sin(a1) * r, 0.016)
            plank(p0, p1, 0.075, 0.018, up=(0, 0, 1), kind="carved", tone=0.06,
                  chips=0.60, split=0, segs=2, r=0.005, bend=(0, 0))
    # Inner carved octagonal ring + subtle central carved stone boss
    for i in range(8):
        a0 = i * math.tau / 8
        a1 = (i + 1) * math.tau / 8
        plank(V(math.cos(a0) * 0.34, math.sin(a0) * 0.34, 0.016), V(math.cos(a1) * 0.34, math.sin(a1) * 0.34, 0.016),
              0.058, 0.018, up=(0, 0, 1), kind="carved", tone=0.08, chips=0.55, split=0, segs=1, r=0.005, bend=(0, 0))
    lathe([(0.0, 0.022), (0.14, 0.018), (0.16, 0.008)], "carved", (0.10, 0, 0, 0.7), dense=0.008, lo_segs=10)


def build_floor_grate():
    """Chiseled stone curb + blackened riveted wrought-iron lattice over a DEEP shadowed catacomb shaft (NO bright LED panel!)."""
    for s in (-1, 1):
        ashlar(0.0, s * 0.44, 0.024, 0.96, 0.14, 0.048, kind="stone", chips=0.85)
        plank(V(s * 0.44, -0.37, 0.024), V(s * 0.44, 0.37, 0.024), 0.14, 0.048, up=(0, 0, 1),
              kind="stone", tone=rnd(0.24), chips=0.85, split=0, segs=1, r=0.008, bend=(0, 0))
    # Deep pitch-dark recessed stone shaft with ONLY a very dark, subtle deep coal shimmer at center (exact crypt_ref_2!)
    ashlar(0.0, 0.0, 0.003, 0.76, 0.76, 0.006, kind="stone_dark", tone=-0.65, chips=0.2)
    # 5x5 Forged blackened wrought-iron lattice bars with corner rivets
    for k in range(5):
        o = -0.28 + k * 0.14
        plank(V(-0.37, o, 0.032), V(0.37, o, 0.032), 0.028, 0.022, up=(0, 0, 1),
              kind="iron", split=0, chips=0.1, wear=0.85, segs=1, r=0.004, bend=(0, 0))
        plank(V(o, -0.37, 0.028), V(o, 0.37, 0.028), 0.028, 0.022, up=(0, 0, 1),
              kind="iron", split=0, chips=0.1, wear=0.85, segs=1, r=0.004, bend=(0, 0))
    for sx in (-0.35, 0.35):
        for sy in (-0.35, 0.35):
            nail((sx, sy, 0.044), (0, 0, 1), 0.016, "iron")


def build_candle_cluster():
    """5 dripped beeswax pillars on a melted wax pool & iron saucer, with glowing warm-orange candle tips (crypt_ref_1!)."""
    # Small blackened iron drip tray + melted wax pool
    lathe([(0.0, 0.0), (0.125, 0.0), (0.135, 0.016), (0.115, 0.018), (0.0, 0.010)], "iron", (0, 0.4, 0, 0.8), dense=0.006, lo_segs=12)
    lathe([(0.0, 0.018), (0.095, 0.016), (0.112, 0.010)], "wax", (0, 0, 0, 0.5), dense=0.006, lo_segs=10, shake=0.004)
    specs = [
        (0.00, 0.00, 0.25, 0.026),
        (-0.058, -0.028, 0.18, 0.023),
        (0.055, -0.035, 0.14, 0.021),
        (-0.028, 0.056, 0.21, 0.022),
        (0.048, 0.046, 0.11, 0.019),
    ]
    for cx, cy, h, r in specs:
        lathe([(r * 1.15, 0.012), (r * 1.02, 0.04), (r, h * 0.72), (r * 0.94, h), (r * 0.55, h - 0.008), (0.0, h - 0.006)],
              "wax", (rnd(0.25), 0, 0, 0.6), dense=0.005, lo_segs=8, center=(cx, cy), shake=0.003)
        # Glowing teardrop candle flame core!
        lathe([(0.0, h - 0.002), (0.014, h + 0.016), (0.011, h + 0.038), (0.004, h + 0.056), (0.0, h + 0.064)],
              "glow", (0, 0, 0, 0.5), dense=0.005, lo_segs=6, center=(cx, cy), shake=0.001)


def build_urns():
    """Cluster of 2 ribbed ancient clay funerary amphorae (one cracked/tilted) matching crypt_ref_1!"""
    # Tall ribbed funerary amphora
    lathe([(0.0, 0.0), (0.085, 0.004), (0.145, 0.13), (0.160, 0.24), (0.125, 0.34), (0.072, 0.40),
           (0.088, 0.44), (0.095, 0.46), (0.074, 0.46), (0.064, 0.41), (0.0, 0.36)],
          "clay", (0.05, 0, 0, 0.7), dense=0.006, lo_segs=14, center=(-0.10, 0.02), shake=0.003)
    # Twin handles on main urn
    for s in (-1, 1):
        t = np.linspace(0, math.pi, 11)
        sweep(np.stack([-0.10 + s * (0.095 + 0.055 * np.sin(t)), np.full(11, 0.02), 0.28 + 0.12 * np.cos(t)], 1),
              0.012, "clay", sides=4, dense=8, low_every=2, par=(0, 0, 0, 0.7))
    # Smaller ancient vessel beside it
    lathe([(0.0, 0.0), (0.070, 0.004), (0.115, 0.10), (0.120, 0.19), (0.082, 0.26), (0.056, 0.30), (0.072, 0.33), (0.052, 0.33), (0.0, 0.28)],
          "clay", (-0.15, 0, 0, 0.7), dense=0.006, lo_segs=12, center=(0.14, -0.08), shake=0.003)


def build_cobweb():
    """Delicate gothic corner cobweb drape spanning wall-corner & arch haunch."""
    origin = V(-0.20, 0.18, 0.68)
    tips = [V(0.22, 0.18, 0.66), V(0.18, 0.06, 0.44), V(0.08, -0.08, 0.22), V(-0.12, -0.18, 0.14), V(-0.20, -0.18, 0.56)]
    for tp in tips:
        t = np.linspace(0, 1, 7)
        pts = origin + (tp - origin) * t[:, None] - V(0, 0, 0.04) * np.sin(math.pi * t)[:, None]
        sweep(pts, 0.0055, "web", sides=3, dense=6, low_every=2, par=(0, 0, 0, 0.5))
    for ring_t in (0.30, 0.55, 0.78, 0.94):
        rpts = []
        for a, b in zip(tips, tips[1:]):
            pa = origin + (a - origin) * ring_t
            pb = origin + (b - origin) * ring_t
            mid = 0.5 * (pa + pb) - V(0, 0, 0.045 * ring_t)
            rpts += [pa, mid]
        rpts.append(origin + (tips[-1] - origin) * ring_t)
        sweep(np.array(rpts), 0.0045, "web", sides=3, dense=6, low_every=2, par=(0, 0, 0, 0.5))


def build_iron_rail():
    """Forged gothic wrought-iron spear balustrade between twin stone low piers."""
    for s in (-1, 1):
        squared([(0.09, 0.0), (0.09, 0.12), (0.075, 0.15), (0.075, 0.74), (0.095, 0.78), (0.095, 0.83), (0.0, 0.84)],
                "stone", tone=rnd(0.2), chips=0.80, seed=s * 3.0)
        # Shift via wrapper? Better: use `at`!
    # Wait: squared() builds at origin -> place piers via `at` below!


def build_iron_rail_clean():
    """Forged gothic wrought-iron spear balustrade between twin weathered stone end piers."""
    for s in (-1, 1):
        with at((s * 0.46, 0.0, 0.0), 0.0):
            squared([(0.09, 0.0), (0.09, 0.12), (0.072, 0.15), (0.072, 0.74), (0.095, 0.78), (0.095, 0.83), (0.0, 0.84)],
                    "stone", tone=rnd(0.2), chips=0.85, seed=3.0 + s)
    for bz in (0.14, 0.66):
        plank(V(-0.40, 0.0, bz), V(0.40, 0.0, bz), 0.028, 0.022, up=(0, -1, 0),
              kind="iron", split=0, chips=0.1, wear=0.85, segs=1, r=0.004, bend=(0, 0))
    for k in range(7):
        bx = -0.30 + k * 0.10
        plank(V(bx, 0.0, 0.08), V(bx, 0.0, 0.76), 0.018, 0.018, up=(0, -1, 0),
              kind="iron", split=0, chips=0.1, wear=0.85, segs=1, r=0.003, bend=(0, 0))
        lathe([(0.0, 0.74), (0.022, 0.77), (0.012, 0.81), (0.0, 0.85)], "iron", (0, 0.4, 0, 0.9), dense=0.005, lo_segs=6, center=(bx, 0.0))


def build_chandelier_fallen():
    """Fallen riveted blackened wrought-iron wheel chandelier with melted candle stubs & snapped chains."""
    # Bent forged iron wheel ring resting slightly tilted on flagstones
    with at((0.0, 0.0, 0.08), np.array([[1, 0, 0], [0, 0.96, -0.28], [0, 0.28, 0.96]])):
        c = np.arange(32) * math.tau / 32
        r = 0.42
        sweep(np.stack([r * np.cos(c), r * np.sin(c), 0.015 * np.sin(c * 2)], 1),
              0.024, "iron", sides=5, dense=10, low_every=2, closed=True, par=(0, 0.4, 0, 0.9))
        # 4 radial forged iron spokes + central boss
        for k in range(4):
            a = k * math.pi * 0.5
            plank(V(0, 0, 0), V(math.cos(a) * r, math.sin(a) * r, 0), 0.024, 0.018, up=(0, 0, 1),
                  kind="iron", split=0, chips=0.1, wear=0.8, segs=1, r=0.004, bend=(0, 0))
        lathe([(0.0, -0.05), (0.075, -0.03), (0.085, 0.02), (0.055, 0.06), (0.0, 0.08)], "iron", (0, 0.4, 0, 0.9), dense=0.006, lo_segs=10)
        # 6 iron candle cups & broken wax stubs round the fallen ring
        for k in range(6):
            a = k * math.tau / 6 + 0.3
            cx, cy = math.cos(a) * r, math.sin(a) * r
            lathe([(0.0, 0.01), (0.052, 0.022), (0.056, 0.034), (0.044, 0.036), (0.0, 0.022)], "iron", (0, 0.4, 0, 0.9), dense=0.005, lo_segs=8, center=(cx, cy))
            if k % 2 == 0:
                lathe([(0.020, 0.024), (0.017, 0.095), (0.0, 0.092)], "wax", (rnd(0.2), 0, 0, 0.6), dense=0.005, lo_segs=6, center=(cx, cy))


# ============================================================================================================
# GROUP D: MONUMENTS, STAIRS, ALTAR, BOSS THRONE & WEEPING ANGEL STATUE (5 pieces on one 2048x2048 PBR atlas)
# ============================================================================================================

def build_stairs_up():
    """Grand weathered gothic stone stairs rising under stepped cheek-walls & capped newel piers (crypt_ref_1!)."""
    # 6 wide chipped stone treads rising from -Y (front) toward +Y (back)
    for i in range(6):
        z_top = (i + 1) * 0.165
        y_c = -0.44 + (i + 0.5) * 0.165
        ashlar(0.0, y_c, z_top * 0.5, 0.84, 0.19, z_top, kind="stone", tone=rnd(0.22), chips=0.90)
    # Left & Right stepped ashlar cheek-walls & front capped newel piers
    for s in (-1, 1):
        for step_k, (yc, zh) in enumerate(((-0.36, 0.48), (-0.02, 0.82), (0.32, 1.12))):
            ashlar(s * 0.48, yc, zh * 0.5, 0.20, 0.34, zh, kind="stone", chips=0.92)
        with at((s * 0.48, -0.36, 0.48), 0.0):
            ashlar(0.0, 0.0, 0.04, 0.25, 0.28, 0.08, kind="carved", chips=0.75)


def build_stairs_down():
    """Sunken stepped stone stairwell framed by 3-sided chiseled masonry curb & descending treads into pitch shadow."""
    # 3-sided heavy stone surround parapet
    for s in (-1, 1):
        ashlar(s * 0.48, 0.0, 0.24, 0.18, 1.04, 0.48, kind="stone", chips=0.92)
        ashlar(s * 0.48, 0.0, 0.51, 0.22, 1.08, 0.07, kind="carved", chips=0.78)
    ashlar(0.0, 0.46, 0.26, 0.84, 0.18, 0.52, kind="stone", chips=0.92)
    # Dark pit void + descending chiseled stone steps
    ashlar(0.0, 0.0, 0.01, 0.80, 0.88, 0.02, kind="void", chips=0.0)
    for i in range(4):
        ashlar(0.0, -0.36 + i * 0.18, 0.14 - i * 0.035, 0.78, 0.17, 0.06, kind="stone_dark", chips=0.80)


def build_altar():
    """Carved gothic stone altar on stepped plinth with recessed arch apron, tattered crimson cloth & wax candles!"""
    ashlar(0.0, 0.0, 0.06, 1.36, 0.86, 0.12, kind="stone", tone=-0.10, chips=0.85)
    ashlar(0.0, 0.0, 0.42, 1.10, 0.62, 0.60, kind="carved", tone=0.05, chips=0.75)
    for px in (-0.46, -0.15, 0.15, 0.46):
        vstone(px, -0.31, 0.12, 0.72, 0.09, 0.06, kind="stone", chips=0.70)
    # Thick bevelled stone mensa slab
    ashlar(0.0, 0.0, 0.77, 1.28, 0.76, 0.10, kind="carved", tone=0.14, chips=0.72)
    # Draped tattered dark crimson altar runner hanging down the front!
    plank(V(-0.30, -0.02, 0.825), V(0.30, -0.02, 0.825), 0.76, 0.022, up=(0, 0, 1),
          kind="cloth", chips=0.15, split=0, segs=3, r=0.005, bend=(0, 0))
    plank(V(0.0, -0.39, 0.82), V(0.0, -0.39, 0.34), 0.54, 0.024, up=(0, -1, 0),
          kind="cloth", chips=0.2, split=0, segs=3, r=0.005, bend=(0.015, 0.0))
    # Flanking glowing wax candles on the altar mensa
    for sx in (-0.44, -0.37, 0.40, 0.47):
        h = 0.11 + rnd(0.05)
        lathe([(0.022, 0.82), (0.018, 0.82 + h), (0.0, 0.82 + h - 0.004)], "wax", (rnd(0.2), 0, 0, 0.6), dense=0.005, lo_segs=7, center=(sx, -0.14))
        lathe([(0.0, 0.82 + h), (0.012, 0.82 + h + 0.018), (0.0, 0.82 + h + 0.048)], "glow", (0, 0, 0, 0.5), dense=0.005, lo_segs=6, center=(sx, -0.14))


def build_throne():
    """Monumental gothic stone boss throne on a 2-step coursed ashlar dais with carved gothic tracery ribs & stepped spires!"""
    # 2-step coursed ashlar dais (multiple stone blocks -> zero diagonal crease artifact!)
    for sx in (-0.44, 0.44):
        ashlar(sx, 0.0, 0.08, 0.86, 1.52, 0.16, kind="stone", tone=-0.10, chips=0.90, segs=2)
    for sx in (-0.35, 0.35):
        ashlar(sx, 0.05, 0.22, 0.69, 1.20, 0.14, kind="stone", tone=-0.04, chips=0.88, segs=2)
    # Heavy carved stone seat block with recessed front gothic panels
    ashlar(0.0, 0.14, 0.48, 0.92, 0.72, 0.38, kind="stone", tone=0.02, chips=0.82, segs=2)
    for px in (-0.36, 0.0, 0.36):
        vstone(px, -0.22, 0.29, 0.67, 0.09, 0.06, kind="carved", chips=0.72)
    ashlar(0.0, 0.12, 0.69, 0.98, 0.76, 0.07, kind="carved", tone=0.10, chips=0.72, segs=2)
    # Carved stepped stone armrests with moulded caps (zero plain spheres!)
    for s in (-1, 1):
        ashlar(s * 0.44, 0.12, 0.86, 0.16, 0.72, 0.30, kind="stone", chips=0.82, segs=2)
        ashlar(s * 0.44, 0.10, 1.03, 0.21, 0.78, 0.07, kind="carved", chips=0.72, segs=2)
        vstone(s * 0.44, -0.24, 0.69, 1.06, 0.18, 0.14, kind="carved", chips=0.75)
    # Towering gothic pointed-arch throne backrest with carved tracery mullions & recessed gothic arch!
    for z0, h in ((0.68, 0.34), (1.02, 0.34), (1.36, 0.36)):
        ashlar(0.0, 0.44, z0 + h * 0.5, 0.92, 0.20, h - 0.008, kind="stone", chips=0.85, segs=2)
    # Carved vertical gothic tracery ribs & carved stone cross inset on backrest!
    for rx in (-0.20, 0.0, 0.20):
        vstone(rx, 0.33, 0.72, 1.66, 0.055, 0.055, kind="carved", tone=0.10, chips=0.60)
    ashlar(0.0, 0.33, 1.38, 0.48, 0.055, 0.055, kind="carved", tone=0.12, chips=0.60)
    # Twin tall coursed gothic corner piers & stepped pyramidal finials
    for s in (-1, 1):
        vstone(s * 0.46, 0.42, 0.68, 1.94, 0.20, 0.24, kind="stone", chips=0.82)
        with at((s * 0.46, 0.42, 1.94), 0.0):
            squared([(0.13, 0.0), (0.14, 0.05), (0.10, 0.12), (0.04, 0.24), (0.0, 0.30)], "carved", tone=0.10, chips=0.72, seed=s * 5.0)
    # Pointed gothic arch gable crown
    for s in (-1, 1):
        plank(V(s * 0.44, 0.40, 1.72), V(0.0, 0.40, 2.18), 0.16, 0.22, up=(0, -1, 0),
              kind="carved", tone=0.08, chips=0.78, split=0, segs=2, r=0.018, bend=(0, 0))
    ashlar(0.0, 0.42, 1.86, 0.56, 0.16, 0.24, kind="stone", chips=0.85)


def build_angel_statue():
    """High-poly sculpted hooded weeping stone angel on a stepped gothic plinth with sweeping feathered wings (crypt_ref_1!)."""
    # 2-step carved gothic shrine plinth (z = 0..0.44)
    squared([(0.38, 0.0), (0.38, 0.12), (0.35, 0.15), (0.30, 0.16), (0.30, 0.34), (0.33, 0.38), (0.33, 0.43), (0.0, 0.44)],
            "stone", tone=-0.06, chips=0.85, seed=21.0)

    # Flowing hooded gothic stone robe + draped outstretched arms + bowed veiled head via melt() & robe()!
    fold = lambda a, t: (0.024 * np.sin(a * 9 + 1.1 * np.sin(a * 2)) + 0.011 * np.sin(a * 17 + 2 * t)) * np.clip(1.08 - t * 0.88, 0, 1)
    B = [
        robe([
            (0.00, 0.215, 0.185, 0, 0.01),
            (0.04, 0.220, 0.190, 0, 0.01),
            (0.28, 0.178, 0.152, 0, 0.01),
            (0.54, 0.145, 0.122, 0, 0.005),
            (0.74, 0.152, 0.118, 0, 0.0),
            (0.88, 0.162, 0.112, 0, 0.0),
            (0.96, 0.115, 0.095, 0, 0.0),
        ], fold, n=140, k=48),
        # Head & deep gothic hood curved around face
        ball(0.0, -0.022, 1.045, 0.068, 0.078, 0.088),
        ball(0.0, 0.028, 1.060, 0.096, 0.086, 0.114),
    ]
    # Draped outstretched welcoming arms & hanging wide gothic sleeves (crypt_ref_1!)
    for s in (-1, 1):
        B += [
            ball(s * 0.155, 0.0, 0.885, 0.068, 0.066, 0.062),
            limb((s * 0.162, 0.0, 0.875), (s * 0.235, -0.075, 0.725), 0.056, 0.048),
            limb((s * 0.235, -0.075, 0.725), (s * 0.255, -0.185, 0.680), 0.046, 0.032),
            # Hanging sleeve drape
            limb((s * 0.220, -0.070, 0.720), (s * 0.225, -0.055, 0.560), 0.048, 0.022),
            # Sweeping layered feathered stone wings curving behind shoulders & down to hem!
            limb((s * 0.06, 0.075, 0.86), (s * 0.27, 0.165, 1.04), 0.058, 0.042),
            limb((s * 0.27, 0.165, 1.04), (s * 0.34, 0.175, 0.76), 0.048, 0.036),
            limb((s * 0.34, 0.175, 0.76), (s * 0.26, 0.160, 0.34), 0.040, 0.020),
            limb((s * 0.26, 0.160, 0.34), (s * 0.19, 0.145, 0.14), 0.026, 0.012),
            limb((s * 0.14, 0.115, 0.82), (s * 0.24, 0.148, 0.52), 0.050, 0.032),
        ]

    # Hood rim arch framing face in shadow
    ha = np.linspace(math.radians(-48), math.radians(228), 18)
    hring = [(math.cos(b) * 0.098, -0.068 + 0.02 * math.sin(b), 1.048 + math.sin(b) * 0.112) for b in ha]
    B += [limb(p, q, 0.022) for p, q in zip(hring, hring[1:])]

    def angel_push(v, n, fine):
        d = weathered(v, n, fine)
        if fine:
            # Feathered grooves carved across the wings (y > 0.09)
            x, y, z = v.T
            on_wing = (y > 0.085) * (np.abs(x) > 0.10)
            feather = np.sin(z * 95.0 - np.abs(x) * 45.0) * 0.0055 * on_wing
            d = d + n * feather[:, None]
        return d

    melt("carved", B, voxel=0.0085, tris=900, tone=veins, soft=2, push=angel_push, at_=(0.0, 0.0, 0.435))


# ============================================================================================================
# SHARED ATLAS CYCLES BAKER (Builds multiple pieces side-by-side -> 1 high-res PBR atlas -> splits to GLBs!)
# ============================================================================================================

GROUPS = {
    "walls": {
        "atlas": "cr_walls",
        "tile": 2048,
        "spacing": 2.4,
        "step": 0.014,
        "pieces": [
            ("cr_wall_plain_1", build_wall_plain_1),
            ("cr_wall_plain_2", build_wall_plain_2),
            ("cr_wall_plain_3", build_wall_plain_3),
            ("cr_wall_broken", build_wall_broken),
            ("cr_wall_arch", build_wall_arch),
            ("cr_wall_alcove", build_wall_alcove),
            ("cr_wall_niche_bones", build_wall_niche_bones),
            ("cr_wall_grille", build_wall_grille),
            ("cr_corner_tall", build_corner_tall),
        ],
    },
    "stubs": {
        "atlas": "cr_stubs",
        "tile": 1024,
        "spacing": 2.2,
        "step": 0.013,
        "pieces": [
            ("cr_stub_1", build_stub_1),
            ("cr_stub_2", build_stub_2),
            ("cr_stub_rubble", build_stub_rubble),
            ("cr_corner_stub", build_corner_stub),
            ("cr_rubble", build_rubble),
            ("cr_bones", build_bones),
        ],
    },
    "furnish": {
        "atlas": "cr_furnish",
        "tile": 2048,
        "spacing": 2.6,
        "step": 0.013,
        "pieces": [
            ("cr_pillar_tall", build_pillar_tall),
            ("cr_pillar_broken", build_pillar_broken),
            ("cr_sarcophagus", build_sarcophagus),
            ("cr_sarcophagus_open", build_sarcophagus_open),
            ("cr_floor_medallion", build_floor_medallion),
            ("cr_floor_grate", build_floor_grate),
            ("cr_candle_cluster", build_candle_cluster),
            ("cr_urns", build_urns),
            ("cr_cobweb", build_cobweb),
            ("cr_iron_rail", build_iron_rail_clean),
            ("cr_chandelier_fallen", build_chandelier_fallen),
        ],
    },
    "monuments": {
        "atlas": "cr_monuments",
        "tile": 2048,
        "spacing": 2.8,
        "step": 0.013,
        "pieces": [
            ("cr_stairs_up", build_stairs_up),
            ("cr_stairs_down", build_stairs_down),
            ("cr_altar", build_altar),
            ("cr_throne", build_throne),
            ("cr_angel_statue", build_angel_statue),
        ],
    },
}


def bake_group(gname: str, quick: bool = False) -> dict:
    spec = GROUPS[gname]
    atlas = spec["atlas"]
    tile = spec["tile"] // (2 if quick else 1)
    sp = spec["spacing"]
    say(f"=== Building & baking group '{gname}' ({len(spec['pieces'])} pieces -> {atlas} {tile}px) ===")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    shapes.reset(seed=100 + abs(hash(gname)) % 1000)
    shapes.STEP[0] = spec["step"] * (1.45 if quick else 1.0)

    # Track exact LO face slices per piece so we split cleanly back to origin after shared UV unwrap & Cycles bake!
    piece_lo_ranges = []
    for idx, (pid, fn) in enumerate(spec["pieces"]):
        ox = idx * sp
        lo_start = len(shapes.LO)
        shapes.RNG[0] = np.random.default_rng(700 + idx * 31)
        with at((ox, 0.0, 0.0), 0.0):
            fn()
        lo_end = len(shapes.LO)
        piece_lo_ranges.append((pid, ox, lo_start, lo_end))
        say(f"  built {pid} (LO parts: {lo_end - lo_start})")

    # Build HI objects per material kind
    his = []
    for kind, parts in shapes.HI.items():
        v, f, _ = _join([(p[0], p[1], p[4]) for p in parts])
        o = _mesh_from_arrays("hi_" + kind, v, f, True, np.concatenate([p[2] for p in parts]), np.concatenate([p[3] for p in parts]))
        o.data.materials.append(MAT_FACTORY[kind]())
        his.append(o)
        say(f"  HI {kind}: {len(f)} faces")

    # Build combined LO mesh + store per-polygon piece index as an integer mesh attribute so splitting is 100% exact!
    all_v, all_f, all_s, face_piece = [], [], [], []
    v_off = 0
    for pid_idx, (pid, ox, s0, s1) in enumerate(piece_lo_ranges):
        for v, f, sm in shapes.LO[s0:s1]:
            all_v.append(v)
            all_f += [[i + v_off for i in q] for q in f]
            all_s += [sm] * len(f)
            face_piece += [pid_idx] * len(f)
            v_off += len(v)
    lo = _mesh_from_arrays(atlas + "_all", np.concatenate(all_v), all_f, all_s)
    p_attr = lo.data.attributes.new("piece_id", "INT", "FACE")
    p_attr.data.foreach_set("value", np.asarray(face_piece, np.int32))

    # Ground plane shades every piece's foot realistically in Cycles AO!
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(sp * len(piece_lo_ranges) * 0.5, 0.0, -0.004))
    floor_obj = bpy.context.active_object

    # Smart UV unwrap + pack all pieces into ONE tight shared PBR atlas!
    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    lo.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(52.0), island_margin=0.0, area_weight=0.2)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin_method="ADD", margin=4.0 / tile, rotate=True, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(42.0))

    # Cycles high-to-low PBR baking
    S.render.engine = "CYCLES"
    S.cycles.device = "CPU"
    S.cycles.use_denoising = False
    S.cycles.max_bounces = 2
    if S.world is None:
        S.world = bpy.data.worlds.new("World")
    S.world.use_nodes = True
    S.world.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
    S.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

    b = S.render.bake
    b.use_selected_to_active = True
    b.margin = 10
    b.margin_type = "EXTEND"
    b.cage_extrusion = 0.018
    b.max_ray_distance = 0.065

    mat = bpy.data.materials.new("mat_" + atlas)
    mat.use_nodes = True
    lo.data.materials.append(mat)
    img_node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.nodes.active = img_node

    def _run_bake(kind: str, samples: int, is_col: bool = False):
        im = bpy.data.images.new(f"{atlas}_{kind}", tile, tile, alpha=False, float_buffer=not is_col)
        im.colorspace_settings.name = "sRGB" if is_col else "Non-Color"
        img_node.image = im
        S.cycles.samples = max(2, samples // 3) if quick else samples
        bpy.ops.object.select_all(action="DESELECT")
        for h in his:
            h.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        if is_col:
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
        else:
            bpy.ops.object.bake(type=kind)
        px = np.empty(tile * tile * 4, np.float32)
        im.pixels.foreach_get(px)
        say(f"  baked {atlas} {kind} ({tile}px)")
        return px.reshape(tile, tile, 4)

    col = _run_bake("COLOUR", 8, True)
    nrm = _run_bake("NORMAL", 6, False)
    rough = _run_bake("ROUGHNESS", 4, False)
    ao = _run_bake("AO", 16, False)
    bpy.data.objects.remove(floor_obj, do_unlink=True)

    # Pack calibrated albedo + tangent normal/roughness/AO PNGs
    c = col.copy()
    c[:, :, :3] = np.clip(c[:, :, :3] * 1.02, 0.0, 1.0)
    n_out = nrm.copy()
    n_out[:, :, 2] = np.clip(rough[:, :, 0], 0.18, 0.96)
    n_out[:, :, 3] = 0.16 + 0.84 * ao[:, :, :3].mean(axis=2)

    os.makedirs(OUT_DIR, exist_ok=True)

    def _save_png(arr, path, alpha):
        im = bpy.data.images.new(os.path.basename(path), tile, tile, alpha=alpha)
        im.colorspace_settings.name = "Non-Color" if alpha else "sRGB"
        im.alpha_mode = "CHANNEL_PACKED" if alpha else "NONE"
        im.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
        im.filepath_raw = path
        im.file_format = "PNG"
        im.save()

    _save_png(c, os.path.join(OUT_DIR, f"{atlas}_col.png"), False)
    _save_png(n_out, os.path.join(OUT_DIR, f"{atlas}_nrm.png"), True)
    say(f"Saved {atlas}_{{col,nrm}}.png (tile_used={100.0 * float((col[:, :, :3].max(axis=2) > 0.004).mean()):.0f}%)")

    # Split combined LO mesh back into individual origin-centered GLBs (preserving exact packed atlas UVs!)
    cat = {}
    for pid_idx, (pid, ox, _, _) in enumerate(piece_lo_ranges):
        po = lo.copy()
        po.data = lo.data.copy()
        po.name = po.data.name = pid
        bpy.context.scene.collection.objects.link(po)
        bm = bmesh.new()
        bm.from_mesh(po.data)
        lay_id = bm.faces.layers.int.get("piece_id")
        del_faces = [f for f in bm.faces if f[lay_id] != pid_idx]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        orphan_vs = [v for v in bm.verts if not v.link_faces]
        if orphan_vs:
            bmesh.ops.delete(bm, geom=orphan_vs, context="VERTS")
        for v in bm.verts:
            v.co.x -= ox
        bm.normal_update()
        bm.to_mesh(po.data)
        bm.free()

        bpy.ops.object.select_all(action="DESELECT")
        po.select_set(True)
        bpy.context.view_layer.objects.active = po
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(OUT_DIR, f"{pid}.glb"),
            export_format="GLB",
            use_selection=True,
            export_materials="PLACEHOLDER",
            export_texcoords=True,
            export_normals=True,
            export_yup=True,
            export_apply=True,
            export_animations=False,
        )
        tris = sum(max(0, len(p.vertices) - 2) for p in po.data.polygons)
        vs = [v.co for v in po.data.vertices]
        xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
        cat[pid] = {
            "source": f"crypt_aaa:{atlas}",
            "atlas": atlas,
            "tris": tris,
            "size": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)],
        }
        say(f"  exported {pid}.glb ({tris} tris, size={cat[pid]['size']})")
        bpy.data.objects.remove(po, do_unlink=True)

    return cat


# ============================================================================================================
# SEAMLESS CYCLES-BAKED SCULPTED GOTHIC FLAGSTONE FLOOR (1024x1024 periodic sculpted slabs -> ZERO squiggles!)
# ============================================================================================================

def bake_seamless_floor(quick: bool = False):
    """Physically sculpts a periodic 2.0m x 2.0m bed of 16 uneven weathered dark slate flagstones over
    recessed dusty mortar + subtle damp moss crevices, and bakes orthographic 1024px Diffuse + Normal + Roughness + AO!
    """
    tile = 512 if quick else 1024
    say(f"=== Sculpting & Cycles-baking seamless gothic flagstone floor ({tile}px) ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    shapes.reset(seed=404)
    shapes.STEP[0] = 0.016 if quick else 0.011

    # 4 uneven staggered rows across [0, 2.0] x [0, 2.0], tiled 3x3 (-2, 0, +2) so edge seams & AO wrap seamlessly!
    row_ys = [0.0, 0.52, 0.98, 1.50, 2.0]
    row_xs = [
        [0.0, 0.64, 1.32, 2.0],
        [0.0, 0.44, 1.06, 1.62, 2.0],
        [0.0, 0.72, 1.38, 2.0],
        [0.0, 0.50, 1.18, 1.68, 2.0],
    ]
    slabs = []
    rng = np.random.default_rng(4242)
    for ri in range(4):
        y0, y1 = row_ys[ri], row_ys[ri + 1]
        xs = row_xs[ri]
        for ci in range(len(xs) - 1):
            x0, x1 = xs[ci], xs[ci + 1]
            slabs.append((0.5 * (x0 + x1), 0.5 * (y0 + y1), (x1 - x0) - 0.022, (y1 - y0) - 0.022,
                          float(rng.uniform(-0.28, 0.28)), float(rng.uniform(-0.008, 0.009)), float(rng.uniform(0.75, 1.15))))

    # Tile slabs across periodic offsets (-2, 0, +2) near the central [0,2]x[0,2] tile so AO & bevels wrap 100% seamlessly!
    for ox in (-2.0, 0.0, 2.0):
        for oy in (-2.0, 0.0, 2.0):
            for cx, cy, w, d, tone, dz, chips in slabs:
                px, py = cx + ox, cy + oy
                if px < -0.7 or px > 2.7 or py < -0.7 or py > 2.7:
                    continue
                plank(
                    V(px - w * 0.5, py, 0.018 + dz), V(px + w * 0.5, py, 0.018 + dz),
                    d, 0.044, up=(0, 0, 1),
                    kind="stone", tone=tone, age=0.0, wear=0.92, chips=chips,
                    split=0.0, segs=2, r=0.014, bend=(0.0, 0.0), make_low=False,
                )

    his = []
    for kind, parts in shapes.HI.items():
        v, f, _ = _join([(p[0], p[1], p[4]) for p in parts])
        o = _mesh_from_arrays("hi_floor_" + kind, v, f, True, np.concatenate([p[2] for p in parts]), np.concatenate([p[3] for p in parts]))
        o.data.materials.append(_mat_crypt_stone("floor_slate", ("#2b2d32", "#474a50", "#6a6d73"), moss=0.28, dark_foot=0.0))
        his.append(o)

    # Dark dusty mortar bed underneath the flagstones (z = 0.004)
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(1.0, 1.0, 0.004))
    mortar = bpy.context.active_object
    mortar.name = "hi_mortar"
    m_mat = bpy.data.materials.new("mortar_mat")
    m_mat.use_nodes = True
    nt = m_mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.046, 0.050, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    mortar.data.materials.append(m_mat)
    his.append(mortar)

    # Target baking plane covering EXACT [0, 2] x [0, 2] with UV [0, 1] x [0, 1]
    me = bpy.data.meshes.new("bake_plane")
    me.from_pydata([(0.0, 0.0, 0.048), (2.0, 0.0, 0.048), (2.0, 2.0, 0.048), (0.0, 2.0, 0.048)], [], [(0, 1, 2, 3)])
    uv_lay = me.uv_layers.new(name="UVMap")
    for li, uv in enumerate(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        uv_lay.data[li].uv = uv
    lo = bpy.data.objects.new("bake_plane", me)
    bpy.context.scene.collection.objects.link(lo)

    S.render.engine = "CYCLES"
    S.cycles.device = "CPU"
    S.cycles.use_denoising = False
    S.cycles.max_bounces = 2
    S.world = bpy.data.worlds.new("W"); S.world.use_nodes = True
    S.world.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
    S.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0

    b = S.render.bake
    b.use_selected_to_active = True
    b.margin = 0
    b.cage_extrusion = 0.05
    b.max_ray_distance = 0.12

    mat = bpy.data.materials.new("bake_floor_mat")
    mat.use_nodes = True
    lo.data.materials.append(mat)
    img_node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.nodes.active = img_node

    def _run_bake(kind, samples, is_col=False):
        im = bpy.data.images.new(f"fl_{kind}", tile, tile, alpha=False, float_buffer=not is_col)
        im.colorspace_settings.name = "sRGB" if is_col else "Non-Color"
        img_node.image = im
        S.cycles.samples = max(2, samples // 3) if quick else samples
        bpy.ops.object.select_all(action="DESELECT")
        for h in his:
            h.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        if is_col:
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
        else:
            bpy.ops.object.bake(type=kind)
        px = np.empty(tile * tile * 4, np.float32)
        im.pixels.foreach_get(px)
        say(f"  baked floor {kind} ({tile}px)")
        return px.reshape(tile, tile, 4)

    col = _run_bake("COLOUR", 8, True)
    nrm = _run_bake("NORMAL", 6, False)
    rough = _run_bake("ROUGHNESS", 4, False)
    ao = _run_bake("AO", 16, False)

    n_out = nrm.copy()
    n_out[:, :, 2] = np.clip(rough[:, :, 0], 0.55, 0.96)
    n_out[:, :, 3] = 0.14 + 0.86 * ao[:, :, :3].mean(axis=2)

    for prefix in ("cr_floor", "cr_stone"):
        for arr, suffix, alpha in ((col, "_albedo.png", False), (n_out, "_nrm.png", True)):
            path = os.path.join(OUT_DIR, prefix + suffix)
            im = bpy.data.images.new(os.path.basename(path), tile, tile, alpha=alpha)
            im.colorspace_settings.name = "Non-Color" if alpha else "sRGB"
            im.alpha_mode = "CHANNEL_PACKED" if alpha else "NONE"
            im.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
            im.filepath_raw = path
            im.file_format = "PNG"
            im.save()
    say("Saved seamless Cycles-baked cr_floor_{albedo,nrm}.png & cr_stone_{albedo,nrm}.png!")


# ============================================================================================================
# REWORKED 1024PX PBR GOOGLE COLAB CRYPT PROPS (cr_floor_light, cr_shackles, cr_skull_mounted, cr_lantern_wall)
# ============================================================================================================

def _find_colab_source(rel_subpath: str) -> str:
    candidates = []
    env_dir = os.environ.get("W3_MODELS", "")
    if env_dir:
        candidates.append(os.path.join(env_dir, rel_subpath))
    candidates.append(os.path.join(ROOT, COLAB_REL, rel_subpath))
    parent_dir = os.path.dirname(ROOT)
    for sib in ("IdleRealm", "Idle_realm"):
        candidates.append(os.path.join(parent_dir, sib, COLAB_REL, rel_subpath))
    for p in candidates:
        if os.path.exists(p):
            return p
    git_rel = "3d assets/Google Colab Assets/Outputs/" + rel_subpath.replace("\\", "/")
    tmp = os.path.join(tempfile.mkdtemp(), os.path.basename(rel_subpath))
    with open(tmp, "wb") as f:
        subprocess.run(["git", "-C", ROOT, "show", "HEAD:" + git_rel], stdout=f, check=True)
    return tmp


def bake_colab_crypt_props(quick: bool = False) -> dict:
    """Reworks owner Google Colab crypt props into closed-skin, hole-free, 1024px Cycles-baked PBR GLBs!"""
    specs = [
        ("cr_floor_light", os.path.join("Tavern", "Indoor Floor Light.glb"), 1.65, 1800, 0.008, True),
        ("cr_shackles", os.path.join("Tavern", "Wall Shackles Keys.glb"), 0.56, 900, 0.005, False),
        ("cr_skull_mounted", os.path.join("Tavern", "Mounted Skull.glb"), 0.62, 1100, 0.006, False),
        ("cr_lantern_wall", os.path.join("Tavern", "Wall Lantern.glb"), 0.58, 1200, 0.006, False),
    ]
    tile = 512 if quick else 1024
    cat = {}
    for pid, rel, target_h, target_tris, skin, add_floor in specs:
        say(f"=== Reworking Colab crypt prop {pid} <- {rel} ===")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.import_scene.gltf(filepath=_find_colab_source(rel))
        hi = [x for x in bpy.context.selected_objects if x.type == "MESH"][0]
        hi.data.transform(hi.matrix_world)
        hi.parent = None
        hi.matrix_world = Matrix()
        if hi.data.materials:
            m = hi.data.materials[0]
            if m and m.use_nodes:
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf:
                    for inp in ("Metallic", "Alpha"):
                        for lnk in list(bsdf.inputs[inp].links):
                            m.node_tree.links.remove(lnk)
                    bsdf.inputs["Metallic"].default_value = 0.0
                    bsdf.inputs["Alpha"].default_value = 1.0
                    bsdf.inputs["Roughness"].default_value = 0.34 if "shackles" in pid else 0.52

        vs = np.array([[v.co.x, v.co.y, v.co.z] for v in hi.data.vertices])
        cx = 0.5 * (vs[:, 0].min() + vs[:, 0].max())
        cy = 0.5 * (vs[:, 1].min() + vs[:, 1].max())
        cz = vs[:, 2].min() if add_floor else 0.5 * (vs[:, 2].min() + vs[:, 2].max())
        sc = target_h / max(vs[:, 2].max() - vs[:, 2].min(), 1e-4)
        hi.data.transform(Matrix.Scale(sc, 4) @ Matrix.Translation((-cx, -cy, -cz)))

        lo = hi.copy()
        lo.data = hi.data.copy()
        lo.name = lo.data.name = pid
        lo.data.materials.clear()
        bpy.context.scene.collection.objects.link(lo)
        bpy.ops.object.select_all(action="DESELECT")
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo

        ms = lo.modifiers.new("sol", "SOLIDIFY"); ms.thickness = skin * 1.8; ms.offset = -0.5
        bpy.ops.object.modifier_apply(modifier="sol")
        mr = lo.modifiers.new("rem", "REMESH"); mr.mode = "VOXEL"; mr.voxel_size = skin
        bpy.ops.object.modifier_apply(modifier="rem")
        msm = lo.modifiers.new("sm", "SMOOTH"); msm.factor = 0.45; msm.iterations = 2
        bpy.ops.object.modifier_apply(modifier="sm")
        now = sum(p.loop_total - 2 for p in lo.data.polygons)
        if now > target_tris:
            md = lo.modifiers.new("dec", "DECIMATE"); md.ratio = max(0.01, float(target_tris) / float(now))
            bpy.ops.object.modifier_apply(modifier="dec")

        while lo.data.uv_layers:
            lo.data.uv_layers.remove(lo.data.uv_layers[0])
        lo.data.uv_layers.new(name="UVMap")
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(58.0), island_margin=0.0, area_weight=0.2)
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin_method="ADD", margin=4.0 / tile, rotate=True, shape_method="CONCAVE")
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(46.0))

        S = bpy.context.scene
        S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.use_denoising = False; S.cycles.max_bounces = 2
        S.world = bpy.data.worlds.new("W"); S.world.use_nodes = True
        S.world.node_tree.nodes["Background"].inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        S.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
        b = S.render.bake
        b.use_selected_to_active = True; b.margin = 10; b.margin_type = "EXTEND"
        b.cage_extrusion = 0.014; b.max_ray_distance = 0.045

        mat = bpy.data.materials.new("mat_" + pid); mat.use_nodes = True
        lo.data.materials.append(mat)
        img_node = mat.node_tree.nodes.new("ShaderNodeTexImage"); mat.node_tree.nodes.active = img_node

        def _rb(kind, samples, is_col=False):
            im = bpy.data.images.new(f"{pid}_{kind}", tile, tile, alpha=False, float_buffer=not is_col)
            im.colorspace_settings.name = "sRGB" if is_col else "Non-Color"
            img_node.image = im
            S.cycles.samples = max(2, samples // 3) if quick else samples
            bpy.ops.object.select_all(action="DESELECT")
            hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
            if is_col:
                bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
            else:
                bpy.ops.object.bake(type=kind)
            px = np.empty(tile * tile * 4, np.float32); im.pixels.foreach_get(px)
            return px.reshape(tile, tile, 4)

        col = _rb("COLOUR", 8, True)
        nrm = _rb("NORMAL", 6, False)
        rough = _rb("ROUGHNESS", 4, False)
        ao = _rb("AO", 14, False)
        n_out = nrm.copy()
        n_out[:, :, 2] = np.clip(rough[:, :, 0], 0.22, 0.94)
        n_out[:, :, 3] = 0.16 + 0.84 * ao[:, :, :3].mean(axis=2)

        for arr, suffix, alpha in ((col, "_col.png", False), (n_out, "_nrm.png", True)):
            path = os.path.join(OUT_DIR, pid + suffix)
            im = bpy.data.images.new(os.path.basename(path), tile, tile, alpha=alpha)
            im.colorspace_settings.name = "Non-Color" if alpha else "sRGB"
            im.alpha_mode = "CHANNEL_PACKED" if alpha else "NONE"
            im.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
            im.filepath_raw = path; im.file_format = "PNG"; im.save()

        bpy.ops.object.select_all(action="DESELECT")
        lo.select_set(True); bpy.context.view_layer.objects.active = lo
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(OUT_DIR, f"{pid}.glb"),
            export_format="GLB", use_selection=True, export_materials="PLACEHOLDER",
            export_texcoords=True, export_normals=True, export_yup=True, export_apply=True, export_animations=False,
        )
        tris = sum(max(0, len(p.vertices) - 2) for p in lo.data.polygons)
        vs2 = [v.co for v in lo.data.vertices]
        xs = [v.x for v in vs2]; ys = [v.y for v in vs2]; zs = [v.z for v in vs2]
        cat[pid] = {
            "source": f"colab_rework:{pid}",
            "atlas": pid,
            "tris": tris,
            "size": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)],
        }
        say(f"  exported {pid}.glb ({tris} tris)")
    return cat


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    quick = "--quick" in args
    group = "all"
    for a in args:
        if a.startswith("--group="):
            group = a.split("=", 1)[1]

    cat = {}
    if os.path.exists(CAT_PATH):
        try:
            with open(CAT_PATH, "r", encoding="utf-8") as f:
                cat = json.load(f)
        except Exception:
            cat = {}

    if group in ("all", "floor"):
        bake_seamless_floor(quick=quick)
    for g in ("walls", "stubs", "furnish", "monuments"):
        if group in ("all", g):
            cat.update(bake_group(g, quick=quick))
    if group in ("all", "colab"):
        cat.update(bake_colab_crypt_props(quick=quick))

    # Keep owner-reused world3d & reworked Colab references recorded cleanly in crypt.json
    cat.setdefault("cr_torch_wall", {"source": "colab_rework:mi_torch_wall", "tris": 1599, "size": [0.15, 0.72, 0.16]})
    cat.setdefault("cr_chest", {"source": "world3d:st_chest", "array": "models_fine", "tris": 1400, "size": [0.95, 0.61, 0.67]})
    cat.setdefault("cr_cage", {"source": "world3d:st_cage", "array": "models_out", "tris": 2700, "size": [1.39, 1.96, 1.37]})

    os.makedirs(os.path.dirname(CAT_PATH), exist_ok=True)
    with open(CAT_PATH, "w", encoding="utf-8") as f:
        json.dump(cat, f, indent=2, sort_keys=True)
    say(f"Updated {CAT_PATH} ({len(cat)} entries)")

    # Save reproducible crypt.blend containing all exported AAA pieces arranged cleanly!
    if group == "all":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        idx = 0
        for pid in sorted(cat.keys()):
            gp = os.path.join(OUT_DIR, f"{pid}.glb")
            if not os.path.exists(gp):
                continue
            bpy.ops.object.select_all(action="DESELECT")
            bpy.ops.import_scene.gltf(filepath=gp)
            for o in bpy.context.selected_objects:
                if o.type == "MESH":
                    o.location = ((idx % 8) * 2.5, (idx // 8) * 2.5, 0.0)
            idx += 1
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        say(f"Saved {BLEND_PATH} ({idx} pieces)")


if __name__ == "__main__":
    main()
