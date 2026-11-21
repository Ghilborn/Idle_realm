"""Gate G8 (kit v3 seams): one 2-storey cross-gable manor at density a (voxel 0.015), art scale 2.0, real Cycles
lighting, cut into separate kit pieces (wall edge per cell and facing, plinths, corner posts per storey, upper storeys,
gables, roof slices per span, dormer, chimneys), each rendered as its own sprite with the rest of the house as
context, then assembled the way BuildingKit draws pieces (anchor maths, sheet "scale": 2.0) and compared with a
whole-house render.

    blender -b --python tools/blender/kit3_g8.py -- --stage=render [--samples=32] [--approaches=V,H,C] [--dry]
    blender -b --python tools/blender/kit3_g8.py -- --stage=compose

Context approaches (how the neighbours are present while a piece renders):
  V  neighbours invisible to the camera (cast shadows, AO, bounce); sprite = the complete piece; painter's order.
  H  neighbours as holdouts (cast shadows, cut the piece where they stand in front); painter's order.
  C  neighbours fully visible; the sprite keeps only the pixels the piece owns (first hit, from an object-id
     render of the same context), with the context-lit colour at the shared border pixels.
Light rig is fixed in world space (warm sun from the upper left, sky fill, ground bounce plane invisible to the
camera), the same for every piece. Dusk: base pieces (lamps off) + one additive glow sprite per lit piece
(its lamps and panes only, spilling over its neighbours), stored as an sRGB difference.

Frame: x = screen right-down, y = screen right-up (camera at +x, -y); 1 unit = 1 map cell; cell boundaries at
integers. Outputs: build/mockups/kit3/g8_work/ (renders, pieces.json), g8_seams.png, g8_approaches.png,
g8_report.json.
"""
import ctypes
import json
import math
import os
import sys
import time
import types

import bpy
import mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import common as C  # noqa: E402

# kit2_garden_mockup runs main() on import: load its definitions without the last call.
_G7 = os.path.join(HERE, "kit2_garden_mockup.py")
_src = open(_G7, encoding="utf-8").read()
_src = _src[:_src.rstrip().rindex("main()")]
G = types.ModuleType("g7")
G.__file__ = _G7
exec(compile(_src, _G7, "exec"), G.__dict__)
M = G.M

ROOT = "A:/IdleRealm"
OUT = f"{ROOT}/build/mockups/kit3"
WORK = f"{OUT}/g8_work"
S = 2.0
V = 0.015
PX = 64.0 / math.sqrt(2.0) * S        # sheet px per unit in the camera plane
RX, RY, RZ = 32.0 * S, 16.0 * S, 64.0 / math.sqrt(2.0) * math.cos(C.ELEVATION) * S   # projection (sheet px)
MARGIN = 10
BG = np.array([0.50, 0.48, 0.45], np.float32)   # flat ground colour behind the comparisons (sRGB)

BODY, ROOFM, ROOFW, DORMER, CHIM1, CHIM2, FLOOR, PLINTH = 1, 2, 3, 4, 5, 6, 7, 8
Z1, ZE = 1.45, 2.75      # upper storey base, eaves
STUB = 0.35              # cut-away stub height

MAIN = (0, 4, 0, 3)
WING = (1, 3, -1, 0)
CELLS = [(x, y) for x in range(4) for y in range(3)] + [(1, -1), (2, -1)]
CELLSET = set(CELLS)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return {x.split("=")[0].lstrip("-"): (x.split("=", 1)[1] if "=" in x else "1") for x in a}


# =====================================================================================================
# Labelled voxel field
# =====================================================================================================
class LList(list):
    def __init__(self, F):
        super().__init__()
        self.F = F

    def append(self, t):
        super().append(tuple(t) + (self.F.cur,))


class LField(G.Field):
    def __init__(self, *a):
        super().__init__(*a)
        self.lab = np.zeros(self.n, np.uint8)
        self.cur = 0
        self.lights = LList(self)

    def paint(self, s, mask, mid, tone=None):
        super().paint(s, mask, mid, tone)
        if s is None:
            return
        self.lab[s.sl][np.broadcast_to(mask, s.shape)] = self.cur


def segments():
    """Outline edges (cell, facing) with their wall line: near faces -y ('L') and +x ('R'), far faces +y, -x."""
    out = []
    for (cx, cy) in CELLS:
        for d, (dx, dy) in (("L", (0, -1)), ("R", (1, 0)), ("Lb", (0, 1)), ("Rb", (-1, 0))):
            if (cx + dx, cy + dy) in CELLSET:
                continue
            if d in ("L", "Lb"):
                yl = cy if d == "L" else cy + 1
                out.append({"cell": (cx, cy), "f": d, "a": (cx, yl), "b": (cx + 1, yl)})
            else:
                xl = cx + 1 if d == "R" else cx
                out.append({"cell": (cx, cy), "f": d, "a": (xl, cy), "b": (xl, cy + 1)})
    return out


SEGS = segments()
# corner posts: both ends of every run of near edges (BuildingKit._near_verts)
POSTS = [(0, 0), (1, 0), (1, -1), (3, -1), (3, 0), (4, 0), (4, 3)]


def house(v):
    """House A of G7 re-laid on the cell grid: main body 4x3 cells (ridge along x), a 2-cell cross wing projecting
    one cell at the front with the door and steps, stone ground floor, jettied timber-and-plaster upper floor,
    bay window, dormer, two chimneys, lanterns. Hollow inside (walls 0.16 thick, floor boards) for the cut-away."""
    F = LField(-0.45, 4.45, -1.75, 3.35, 0, 5.3, v)
    R = G.Roof(-0.15, 4.15, -0.27, 3.15, ZE, 1.15, axis="x", seed=11)
    Rw = G.Roof(0.85, 3.15, -1.22, 1.2, ZE, 1.25, axis="y", seed=12)
    st, T = M["stone"], 0.16
    F.cur = BODY
    G.infill(F, R, 0, 4, 0, 3, 0)
    G.infill(F, R, 0, 4, -0.12, 0, Z1)        # jetty
    G.infill(F, Rw, 1, 3, -1, 0, 0)
    F.box(0, 4, 0, 3, 0, Z1, st, 128)
    F.box(1, 3, -1, 0, 0, Z1, st, 128)
    # hollow: rooms on both floors, upper floor boards
    F.erase(T, 4 - T, T, 3 - T, 0, 2.6)
    F.erase(1 + T, 3 - T, -1 + T, T + 0.01, 0, 2.6)
    F.box(T, 4 - T, T, 3 - T, Z1, Z1 + 0.07, M["door"], 100)
    F.box(1 + T, 3 - T, -1 + T, T, Z1, Z1 + 0.07, M["door"], 100)
    F.cur = FLOOR
    F.box(T, 4 - T, T, 3 - T, 0, 0.06, M["door"], 120)
    F.box(1 + T, 3 - T, -1 + T, T, 0, 0.06, M["door"], 120)
    F.cur = BODY
    # stone skins
    G.ashlar(F, "-y", 0, 0, 1, 0, Z1, seed=1)
    G.ashlar(F, "-y", 0, 3, 4, 0, Z1, seed=1)
    G.ashlar(F, "-y", -1, 1, 3, 0, Z1, seed=3)
    G.ashlar(F, "+x", 3, -1, 0, 0, Z1, seed=4)
    G.ashlar(F, "+x", 4, 0, 3, 0, Z1, seed=2)
    # plaster skins above
    G.plaster_skin(F, "-y", -0.12, 0, 1, Z1, 3.2)
    G.plaster_skin(F, "-y", -0.12, 3, 4, Z1, 3.2)
    G.plaster_skin(F, "-y", -1, 1, 3, Z1, 4.2)
    G.plaster_skin(F, "+x", 3, -1, 0, Z1, 3.0)
    G.plaster_skin(F, "+x", 4, -0.12, 3, Z1, 4.8)
    # plinth course
    F.cur = PLINTH
    for (face, plane, u0, u1) in (("-y", 0, 0, 1), ("-y", 0, 3, 4), ("-y", -1, 1, 3), ("+x", 3, -1, 0), ("+x", 4, 0, 3)):
        G.fb(F, face, plane, u0, u1, 0, 0.2, -0.02, 0.045, st,
             tone=lambda U, Z, D: 70 + 45 * G.hsh(np.floor(U / 0.27)))
    F.cur = BODY
    # jetty bressumer and floor beams
    for (u0, u1) in ((0, 1), (3, 4)):
        G.fb(F, "-y", -0.12, u0, u1, 1.38, 1.5, -0.02, 0.05, M["timber"], tone=90)
        G.fb(F, "-y", 0, u0, u1, 1.33, 1.42, 0.0, 0.12, M["timber"], fn=lambda U, Z, D: (U % 0.22) < 0.06, tone=80)
    G.fb(F, "-y", -1, 1, 3, 1.4, 1.5, -0.02, 0.05, M["timber"], tone=90)
    G.fb(F, "+x", 4, -0.12, 3, 1.4, 1.5, -0.02, 0.05, M["timber"], tone=90)
    G.fb(F, "+x", 3, -1, 0, 1.4, 1.5, -0.02, 0.05, M["timber"], tone=90)
    # timber frame, upper floor (rail at 2.7 runs across the cell seams; one post sits ON a seam at y=1)
    G.timber(F, "-y", -0.12, 0, 1, Z1, 2.95, posts=(0.18, 0.82), rails=(2.7,), braces=((0.2, 1.5, 0.4, 2.0),), seed=1)
    G.timber(F, "-y", -0.12, 3, 4, Z1, 2.95, posts=(3.18, 3.82), rails=(2.7,), braces=((3.6, 1.5, 3.8, 2.0),), seed=5)
    G.timber(F, "-y", -1, 1, 3, Z1, 4.2, posts=(1.2, 1.8, 2.2, 2.8), rails=(2.7,),
             braces=((1.25, 2.7, 1.9, 3.5), (2.75, 2.7, 2.1, 3.5)), seed=4)
    G.timber(F, "+x", 4, 0, 3, Z1, 4.8, posts=(0.18, 1.0, 2.0, 2.82), rails=(2.7,),
             braces=((1.0, 1.5, 1.5, 2.65), (2.0, 1.5, 1.5, 2.65), (0.9, 2.7, 1.5, 3.9), (2.1, 2.7, 1.5, 3.9)), seed=2)
    G.timber(F, "+x", 3, -1, 0, Z1, 2.95, posts=(-0.82, -0.18), rails=(2.7,), seed=3)
    # windows
    G.window(F, "-y", -0.12, 0.5, 1.85, 0.36, 0.55, lights=(2, 3), box=True, seed=1)
    G.window(F, "-y", -0.12, 3.5, 1.85, 0.36, 0.55, lights=(2, 3), box=True, seed=2)
    G.window(F, "-y", 0, 3.5, 0.5, 0.42, 0.6, lights=(2, 3), seed=11)
    G.window(F, "-y", -1, 1.5, 0.5, 0.44, 0.6, lights=(3, 3), box=True, seed=3)
    G.window(F, "-y", -1, 1.5, 1.85, 0.36, 0.55, lights=(2, 3), seed=12)
    G.window(F, "-y", -1, 2.5, 1.85, 0.36, 0.55, lights=(2, 3), lit=False, seed=13)
    G.window(F, "-y", -1, 2.0, 3.0, 0.22, 0.32, lights=(1, 2), sill=None, seed=4)
    G.window(F, "+x", 3, -0.5, 0.5, 0.36, 0.6, lights=(2, 3), seed=14)
    G.window(F, "+x", 3, -0.5, 1.85, 0.32, 0.5, lights=(2, 2), seed=15)
    G.window(F, "+x", 4, 0.5, 0.5, 0.42, 0.6, lights=(2, 3), seed=5)
    G.window(F, "+x", 4, 2.5, 0.5, 0.42, 0.6, lights=(2, 3), lit=False, seed=6)
    G.window(F, "+x", 4, 0.5, 1.85, 0.34, 0.55, lights=(2, 3), box=True, seed=7)
    G.window(F, "+x", 4, 2.5, 1.85, 0.34, 0.55, lights=(2, 3), seed=8)
    G.window(F, "+x", 4, 1.5, 3.1, 0.24, 0.36, lights=(1, 2), sill=None, seed=9)
    # bay window, door, lanterns
    G.bay(F, "-y", 0, 0.15, 0.85, 0.45, 1.3, 0.38, seed=21)
    G.door(F, "-y", -1, 2.5, 0.27, seed=5)
    G.lantern(F, "-y", -1, 2.12, 1.05)
    G.lantern(F, "-y", -1, 2.88, 1.05)
    # roofs, dormer, chimneys
    F.cur = ROOFW
    G.roof(F, Rw)
    F.cur = ROOFM
    G.roof(F, R)
    F.cur = DORMER
    G.dormer(F, "-y", 3.2, 3.8, 0.35, 1.2, 3.3, 3.95, seed=31)
    F.cur = CHIM1
    G.chimney(F, 0.4, 2.0, 0.36, 2.5, 5.0, seed=41)
    F.cur = CHIM2
    G.chimney(F, 2.6, 2.3, 0.32, 2.5, 4.9, seed=42)
    return F


# =====================================================================================================
# Pieces: label every voxel with its kit piece
# =====================================================================================================
def _seg_dist(px, py, sg):
    (ax, ay), (bx, by) = sg["a"], sg["b"]
    if ax == bx:
        t = np.clip(py, min(ay, by), max(ay, by))
        return np.hypot(px - ax, py - t)
    t = np.clip(px, min(ax, bx), max(ax, bx))
    return np.hypot(px - t, py - ay)


def label(F):
    """F.pid (uint8 piece index, 0 = empty) and F.names (index -> piece name)."""
    X = (F.o[0] + (np.arange(F.n[0]) + 0.5) * F.v)[:, None] * np.ones((1, F.n[1]))
    Y = (F.o[1] + (np.arange(F.n[1]) + 0.5) * F.v)[None, :] * np.ones((F.n[0], 1))
    # the footprint cell of each column (columns outside: the nearest footprint cell)
    best = np.full(X.shape, 1e9)
    cell = np.zeros(X.shape, np.int32)
    for ci, (cx, cy) in enumerate(CELLS):
        d = np.hypot(X - np.clip(X, cx, cx + 1), Y - np.clip(Y, cy, cy + 1))
        # tie-break: prefer main-body cells (jetty corner)
        d = d + (1e-6 if cy < 0 else 0.0)
        m = d < best
        best[m], cell[m] = d[m], ci
    seg = np.full(X.shape, -1, np.int32)
    sbest = np.full(X.shape, 1e9)
    for si, sg in enumerate(SEGS):
        ci = CELLS.index(sg["cell"])
        d = _seg_dist(X, Y, sg)
        m = (cell == ci) & (d < sbest)
        sbest[m], seg[m] = d[m], si
    post = np.full(X.shape, -1, np.int32)
    for vi, (vx, vy) in enumerate(POSTS):
        post[(np.abs(X - vx) < 0.1) & (np.abs(Y - vy) < 0.1)] = vi
    names = ["empty"]
    idx = {}

    def nid(n):
        if n not in idx:
            idx[n] = len(names)
            names.append(n)
        return idx[n]

    def segname(si, pre):
        sg = SEGS[si]
        return f"{pre}_{sg['cell'][0]}_{sg['cell'][1]}_{sg['f']}"

    # lookup tables per column for BODY at each storey band, PLINTH and FLOOR
    body = {}
    for zb in (0, 1, 2):
        t = np.zeros(X.shape, np.int32)
        for si, sg in enumerate(SEGS):
            m = seg == si
            if zb < 2:
                t[m] = nid(segname(si, f"wall_s{zb}"))
            else:
                if sg["f"] == "R" and sg["a"][0] == 4:
                    t[m] = nid("gable_R")
                elif sg["f"] == "L" and sg["a"][1] == -1:
                    t[m] = nid("gable_wing")
                else:
                    t[m] = nid("attic")
        t[seg < 0] = nid(f"core_s{min(zb, 1)}" if zb < 2 else "attic")
        if zb < 2:
            for vi in range(len(POSTS)):
                t[post == vi] = nid(f"post{vi}_s{zb}")
        body[zb] = t
    plin = np.zeros(X.shape, np.int32)
    for si in range(len(SEGS)):
        plin[seg == si] = nid(segname(si, "plinth"))
    flo = np.zeros(X.shape, np.int32)
    for ci, (cx, cy) in enumerate(CELLS):
        flo[cell == ci] = nid(f"floor_{cx}_{cy}")
    rm = np.zeros(X.shape, np.int32)
    for i in range(4):
        rm[np.clip(np.floor(X), 0, 3) == i] = nid(f"roof_m{i}")
    rw = np.where(Y < 0, nid("roof_w0"), nid("roof_w1"))
    fixed = {DORMER: nid("dormer"), CHIM1: nid("chimney_1"), CHIM2: nid("chimney_2")}
    pid = np.zeros(F.n, np.uint8)
    for k in range(F.n[2]):
        z = F.o[2] + (k + 0.5) * F.v
        g = F.lab[:, :, k]
        occ = F.mat[:, :, k] > 0
        zb = 0 if z < Z1 else (1 if z < ZE else 2)
        out = np.zeros(X.shape, np.int32)
        out = np.where(g == BODY, body[zb], out)
        out = np.where(g == PLINTH, plin, out)
        out = np.where(g == FLOOR, flo, out)
        out = np.where(g == ROOFM, rm, out)
        out = np.where(g == ROOFW, rw, out)
        for gg, n in fixed.items():
            out = np.where(g == gg, n, out)
        out[~occ] = 0
        pid[:, :, k] = out
    assert len(names) < 256
    F.pid, F.names = pid, names
    # lights -> piece (same rules at the light's position)
    F.plights = []
    for (x, y, z, w, grp) in F.lights:
        i = int(np.clip((x - F.o[0]) / F.v, 0, F.n[0] - 1))
        j = int(np.clip((y - F.o[1]) / F.v, 0, F.n[1] - 1))
        if grp == BODY:
            zb = 0 if z < Z1 else (1 if z < ZE else 2)
            p = int(body[zb][i, j])
        else:
            p = fixed.get(grp, 0)
        F.plights.append((x, y, z, w, p))
    return F


def category(n):
    """Painter's order bucket (BuildingKit-like: back, ground storey, upper storey, gables, roof, add-ons).
    Chimneys stand behind the ridge, so they go before the roof; the dormer sits on the front slope, after it."""
    if n.endswith(("_Lb", "_Rb")) or n.startswith(("floor", "core", "attic")):
        return 0
    if n.startswith("post"):
        return 3 if n.endswith("_s0") else 5
    for p, c in (("plinth", 1), ("wall_s0", 2), ("wall_s1", 4), ("gable", 6), ("chimney", 7), ("roof_m", 8),
                 ("roof_w", 9), ("dormer", 10)):
        if n.startswith(p):
            return c
    return 11


# =====================================================================================================
# Meshing: exposed faces of a view's occupancy, grouped by piece and shader class
# =====================================================================================================
DIRS = [(0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)]


def faces(F, keep):
    """keep: bool array, the view's occupancy. Returns {(pid, cls): (quads, colours)}."""
    occ = keep
    groups = {}
    v = F.v
    for di, (ax, sg) in enumerate(DIRS):
        nb = np.zeros_like(occ)
        src = [slice(None)] * 3
        dst = [slice(None)] * 3
        if sg > 0:
            dst[ax], src[ax] = slice(0, -1), slice(1, None)
        else:
            dst[ax], src[ax] = slice(1, None), slice(0, -1)
        nb[tuple(dst)] = occ[tuple(src)]
        idx = np.argwhere(occ & ~nb).astype(np.int32)
        del nb
        if not len(idx):
            continue
        t = (idx[:, 0], idx[:, 1], idx[:, 2])
        m = F.mat[t]
        tn = F.tone[t].astype(np.float32)
        p = F.pid[t]
        c = (F.o + (idx + 0.5) * v).astype(np.float32)
        o = [0, 1, 2]
        o.remove(ax)
        a, b = o
        q = np.repeat(c[:, None, :], 4, axis=1)
        q[:, :, ax] += sg * v / 2
        base_sign = -1 if ax == 1 else 1   # the base order's normal is +x, -y, +z
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1)) if sg == base_sign else ((-1, -1), (-1, 1), (1, 1), (1, -1))
        for k, (da, db) in enumerate(corners):
            q[:, k, a] += da * v / 2
            q[:, k, b] += db * v / 2
        h = G.hsh(idx[:, 0], idx[:, 1], idx[:, 2], di).astype(np.float32)
        col = G.BASE[m] * (0.75 + 0.5 * tn / 255.0)[:, None] * (1.0 + G.JIT[m] * (h - 0.5))[:, None]
        col = np.power(np.clip(col, 0, 1), 2.2).astype(np.float32)
        cls = G.CLS[m]
        for cl in np.unique(cls):
            sel = cls == cl
            for pp in np.unique(p[sel]):
                s2 = sel & (p == pp)
                groups.setdefault((int(pp), str(cl)), []).append((q[s2], col[s2]))
    return {k: (np.concatenate([x[0] for x in lst]), np.concatenate([x[1] for x in lst])) for k, lst in groups.items()}


SH = {}


def shaders():
    def principled(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Col"
        nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.85
        b.inputs["Specular IOR Level"].default_value = 0.25
        return m, nt, b, at

    m, nt, b, at = principled("solid")
    SH["solid"] = (m, None)
    for name, base, rough in (("glass", (0.012, 0.015, 0.022, 1), 0.15), ("lamp", (0.05, 0.04, 0.03, 1), 0.5),
                              ("water", (0.1, 0.2, 0.3, 1), 0.1)):
        m, nt, b, at = principled(name)
        b.inputs["Base Color"].default_value = base
        b.inputs["Roughness"].default_value = rough
        nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
        # on/off per piece by swapping to the "_off" copy (an object-attribute switch proved stale between renders)
        SH[name] = (m, b.inputs["Emission Strength"])
        off = m.copy()
        off.name = name + "_off"
        for n in off.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                for l in list(n.inputs["Emission Strength"].links):
                    off.node_tree.links.remove(l)
                n.inputs["Emission Strength"].default_value = 0.0
        SH[name + "_off"] = off
    # object-id material (view layer override): emission = the object's id colour
    m = bpy.data.materials.new("idmat")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    dv = nt.nodes.new("ShaderNodeMath")
    dv.operation = "DIVIDE"
    dv.inputs[1].default_value = 255.0
    nt.links.new(oi.outputs["Object Index"], dv.inputs[0])
    cc = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(dv.outputs[0], cc.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(cc.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    SH["id"] = m


def _lin(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(l):
    l = np.clip(np.asarray(l, np.float64), 0, None)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(l, 1 / 2.4) - 0.055)


def id_colour(pid):
    return [float(_lin(pid % 16 / 15.0)), float(_lin(pid // 16 / 15.0)), 0.0]


def make_objects(groups, view):
    obs = {}
    nf = 0
    for (pp, cl), (q, col) in groups.items():
        n = len(q)
        nf += n
        name = f"{view}_{pp}_{cl}"
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(4 * n)
        mesh.vertices.foreach_set("co", q.reshape(-1))
        mesh.loops.add(4 * n)
        mesh.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
        mesh.polygons.add(n)
        mesh.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * 4)
        mesh.update()
        at = mesh.attributes.new("Col", "FLOAT_COLOR", "FACE")
        at.data.foreach_set("color", np.concatenate([col, np.ones((n, 1), np.float32)], 1).reshape(-1))
        mesh.materials.append(SH[cl][0])
        ob = bpy.data.objects.new(name, mesh)
        ob["emit"] = 1.0
        ob["idc"] = id_colour(pp)
        ob.pass_index = pp
        bpy.context.scene.collection.objects.link(ob)
        obs.setdefault(pp, []).append(ob)
    return obs, nf


# =====================================================================================================
# Camera, lights, frame
# =====================================================================================================
ROT = mathutils.Euler((math.pi / 2.0 - C.ELEVATION, 0.0, math.radians(45.0)), "XYZ")


def proj(x, y, z):
    """World -> sheet px offset from the house origin (right, down)."""
    return RX * (x + y), -(RY * (y - x) + RZ * z)


class Frame:
    def __init__(self, F):
        ix = [np.where((F.mat > 0).any(a))[0] for a in ((1, 2), (0, 2), (0, 1))]
        lo = np.array([i[0] for i in ix]) * F.v + F.o
        hi = (np.array([i[-1] for i in ix]) + 1) * F.v + F.o
        xs, ys = [], []
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    a, b = proj(x, y, z)
                    xs.append(a)
                    ys.append(b)
        self.ox = int(math.ceil(-min(xs))) + MARGIN
        self.oy = int(math.ceil(-min(ys))) + MARGIN
        self.W = self.ox + int(math.ceil(max(xs))) + MARGIN
        self.H = self.oy + int(math.ceil(max(ys))) + MARGIN

    def px(self, x, y, z):
        a, b = proj(x, y, z)
        return self.ox + a, self.oy + b

    def box(self, F, sel):
        """Screen window (x0, y0, w, h) of the voxels where sel."""
        ix = [np.where(sel.any(a))[0] for a in ((1, 2), (0, 2), (0, 1))]
        lo = np.array([i[0] for i in ix]) * F.v + F.o
        hi = (np.array([i[-1] for i in ix]) + 1) * F.v + F.o
        xs, ys = [], []
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    a, b = self.px(x, y, z)
                    xs.append(a)
                    ys.append(b)
        x0 = max(0, int(math.floor(min(xs))) - 3)
        y0 = max(0, int(math.floor(min(ys))) - 3)
        x1 = min(self.W, int(math.ceil(max(xs))) + 3)
        y1 = min(self.H, int(math.ceil(max(ys))) + 3)
        return [x0, y0, x1 - x0, y1 - y0], ((lo + hi) / 2).tolist()


def setup_camera(scene):
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.clip_start, cd.clip_end = 0.1, 300.0
    cam = bpy.data.objects.new("Cam", cd)
    cam.rotation_euler = ROT
    cam.location = ROT.to_matrix() @ mathutils.Vector((0.0, 0.0, 100.0))
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def window(scene, fr, win):
    x0, y0, w, h = win
    big = max(w, h)
    scene.render.resolution_x, scene.render.resolution_y = w, h
    cd = scene.camera.data
    cd.ortho_scale = big / PX
    cd.shift_x = ((x0 + w / 2.0) - fr.ox) / big
    cd.shift_y = (fr.oy - (y0 + h / 2.0)) / big


def rig(scene):
    sun = bpy.data.lights.new("Sun", "SUN")
    so = bpy.data.objects.new("Sun", sun)
    to_light = (ROT.to_matrix() @ mathutils.Vector((-0.75, 0.55, 0.55))).normalized()
    so.rotation_euler = (-to_light).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(so)
    # ground: bounce and sky occlusion from below, never seen by the camera
    bpy.ops.mesh.primitive_plane_add(size=40, location=(2, 1, 0))
    gp = bpy.context.active_object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.21, 0.19, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    gp.data.materials.append(gm)
    gp.visible_camera = False
    gp["idc"] = [0.0, 0.0, 0.0]
    return sun, gp


def set_mode(scene, sun, lamps, mode, emit_on=None, lamp_on=None):
    """day | dusk (all lamps) | dusk_base (no lamps, no emission) | glow (only emit_on / lamp_on pieces; no sun, no sky)."""
    bg = scene.world.node_tree.nodes["Background"]
    if mode == "day":
        sun.energy, sun.color, sun.angle = 2.4, (1.0, 0.92, 0.78), math.radians(5)
        bg.inputs["Color"].default_value = (0.56, 0.64, 0.80, 1)
        bg.inputs["Strength"].default_value = 0.75
        em, lw = {"glass": 0.10, "lamp": 0.25, "water": 0.0}, 0.0
    else:
        sun.energy, sun.color, sun.angle = 0.7, (1.0, 0.55, 0.32), math.radians(8)
        bg.inputs["Color"].default_value = (0.19, 0.26, 0.47, 1)
        bg.inputs["Strength"].default_value = 1.15
        em, lw = {"glass": 1.05, "lamp": 1.6, "water": 0.12}, 1.0
        if mode == "dusk_base":
            em, lw = {"glass": 0.0, "lamp": 0.0, "water": 0.0}, 0.0
        if mode == "glow":
            sun.energy = 0.0
            bg.inputs["Strength"].default_value = 0.0
    for k, val in em.items():
        SH[k][1].default_value = val
    for (lo, watts, p) in lamps:
        on = lw > 0 and (lamp_on is None or p in lamp_on)
        lo.data.energy = watts * lw if on else 0.0
        lo.hide_render = not on
    for ob in bpy.data.objects:
        if "emit" in ob.keys():
            pp = ob.pass_index
            on = emit_on is None or pp in emit_on
            ob["emit"] = 1.0 if on else 0.0
            cl = ob.name.rsplit("_", 1)[1]
            if cl in ("glass", "lamp", "water"):   # swap the material: object attributes alone proved unreliable
                ob.data.materials[0] = SH[cl][0] if on else SH[cl + "_off"]


# =====================================================================================================
# Render stage
# =====================================================================================================
TIMES = []


def rnd(scene, path, seed=0):
    scene.cycles.seed = seed
    t = time.time()
    C.render(path)
    dt = time.time() - t
    TIMES.append((os.path.basename(os.path.dirname(path)), os.path.basename(path), round(dt, 2),
                  scene.render.resolution_x * scene.render.resolution_y))
    return dt


def vis(obs_all, mode, piece=None, order=None):
    """Visibility of the piece objects for one render. mode: all | only | V | H | C | none."""
    for pp, lst in obs_all.items():
        for ob in lst:
            ob.hide_render = False
            ob.is_holdout = False
            ob.visible_camera = True
            if mode in ("all", "C"):
                continue
            if pp == piece:
                continue
            if mode == "V":
                ob.visible_camera = False
            elif mode == "H":
                ob.is_holdout = True


def peak_rss_mb():
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t),
                    ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t)]
    try:
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
        return round(pmc.PeakWorkingSetSize / 2 ** 20, 1)
    except Exception:
        return None


def render_stage(opt):
    samples = int(opt.get("samples", "32"))
    approaches = opt.get("approaches", "V,H,C").split(",")
    dry = "dry" in opt
    os.makedirs(WORK, exist_ok=True)
    rep = {"voxel": V, "scale": S, "samples": samples}
    t0 = time.time()
    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 3
    scene.render.filter_size = 0.6
    scene.render.use_persistent_data = True
    shaders()
    F = house(V)
    rep["build_house_s"] = round(time.time() - t0, 1)
    t1 = time.time()
    label(F)
    rep["label_s"] = round(time.time() - t1, 1)
    occ = F.mat > 0
    rep["voxels"] = int(occ.sum())
    rep["field"] = list(F.n)
    fr = Frame(F)
    rep["frame"] = [fr.W, fr.H, fr.ox, fr.oy]
    print(f"house: {rep['voxels']} voxels, field {F.n}, build {rep['build_house_s']}s label {rep['label_s']}s, "
          f"frame {fr.W}x{fr.H}, {len(F.names)} labels", flush=True)
    # views: full, and the cut-away (ground storey only; near walls and posts cut to stubs; no roof, upper, gables)
    names = F.names
    zz = F.o[2] + (np.arange(F.n[2]) + 0.5) * F.v
    keep_cut = np.zeros(len(names), bool)
    stub_ids = np.zeros(len(names), bool)
    for i, n in enumerate(names):
        if n.startswith(("floor", "plinth", "core_s0")) or (n.startswith("wall_s0") and n.endswith(("_Lb", "_Rb"))):
            keep_cut[i] = True
        elif (n.startswith("wall_s0") or (n.startswith("post") and n.endswith("_s0"))):
            keep_cut[i] = stub_ids[i] = True
    occ_cut = keep_cut[F.pid] & occ
    occ_cut &= ~(stub_ids[F.pid] & (zz[None, None, :] >= STUB))
    t1 = time.time()
    gfull = faces(F, occ)
    rep["mesh_full_s"] = round(time.time() - t1, 1)
    t1 = time.time()
    obs_full, nf_full = make_objects(gfull, "full")
    del gfull
    rep["objects_full_s"] = round(time.time() - t1, 1)
    gcut = faces(F, occ_cut)
    obs_cut, nf_cut = make_objects(gcut, "cut")
    del gcut
    rep["faces_full"], rep["faces_cut"] = nf_full, nf_cut
    print(f"faces full {nf_full} cut {nf_cut}; mesh {rep['mesh_full_s']}s objects {rep['objects_full_s']}s", flush=True)
    # piece metadata: window, centroid, anchors, order
    pieces = {}
    for pp in sorted(obs_full.keys() | obs_cut.keys()):
        sel = F.pid == pp
        if not sel.any():
            continue
        n = names[pp]
        win, cen = fr.box(F, sel)
        pieces[n] = {"pid": pp, "win": win, "centroid": [round(c, 3) for c in cen],
                     "cat": category(n), "depth": round(cen[0] - cen[1], 3)}
        if n.startswith(("wall", "plinth")):
            sg = next(s for s in SEGS if n.endswith(f"_{s['cell'][0]}_{s['cell'][1]}_{s['f']}"))
            u, v_ = (sg["a"][0] + sg["b"][0]) / 2, (sg["a"][1] + sg["b"][1]) / 2
        elif n.startswith("post"):
            u, v_ = POSTS[int(n[4:n.index("_")])]
        elif n.startswith("floor"):
            cx, cy = map(int, n.split("_")[1:])
            u, v_ = cx + 0.5, cy + 0.5
        else:
            u, v_ = round(cen[0] * 2) / 2, round(cen[1] * 2) / 2
        pieces[n]["uv"] = [u, v_]
    # lights
    lamps = []
    for (x, y, z, w, p) in F.plights:
        ld = bpy.data.lights.new("L", "POINT")
        ld.color = (1.0, 0.66, 0.34)
        ld.shadow_soft_size = 0.06
        lo = bpy.data.objects.new("L", ld)
        lo.location = (x, y, z)
        scene.collection.objects.link(lo)
        lamps.append((lo, w, p))
    lit = sorted({p for (_x, _y, _z, _w, p) in F.plights} |
                 {pp for (pp, lst) in obs_full.items() if any(o.name.endswith(("_glass", "_lamp")) for o in lst)})
    rep["lit_pieces"] = [names[p] for p in lit]
    setup_camera(scene)
    sun, gp = rig(scene)
    vl = scene.view_layers[0]
    meta = {"names": names, "pieces": pieces, "frame": rep["frame"], "lights": [list(map(float, l[:4])) + [names[l[4]]]
                                                                              for l in F.plights]}
    json.dump(meta, open(f"{WORK}/pieces.json", "w"), indent=1)
    del F, occ, occ_cut
    rep["peak_rss_after_build_mb"] = peak_rss_mb()

    def view_on(which):
        for lst in obs_full.values():
            for ob in lst:
                ob.hide_render = which != "full"
        for lst in obs_cut.values():
            for ob in lst:
                ob.hide_render = which != "cut"

    def whole(view, mode, tag):
        os.makedirs(f"{WORK}/{view}", exist_ok=True)
        obs = obs_full if view == "full" else obs_cut
        vis(obs, "all")
        view_on(view)
        set_mode(scene, sun, lamps, mode)
        window(scene, fr, [0, 0, fr.W, fr.H])
        return rnd(scene, f"{WORK}/{view}/whole_{tag}.png")

    def idmap(view):
        obs = obs_full if view == "full" else obs_cut
        vis(obs, "all")
        view_on(view)
        window(scene, fr, [0, 0, fr.W, fr.H])
        vl.material_override = SH["id"]
        s0, d0, f0, b0 = scene.cycles.samples, scene.cycles.use_denoising, scene.render.filter_size, scene.cycles.max_bounces
        scene.cycles.samples, scene.cycles.use_denoising, scene.render.filter_size, scene.cycles.max_bounces = 1, False, 0.01, 0
        scene.render.dither_intensity = 0.0
        scene.view_settings.view_transform = "Raw"
        rnd(scene, f"{WORK}/{view}/id.png")
        scene.view_settings.view_transform = "Standard"
        vl.material_override = None
        scene.cycles.samples, scene.cycles.use_denoising, scene.render.filter_size, scene.cycles.max_bounces = s0, d0, f0, b0
        img = C.load_rgba(f"{WORK}/{view}/id.png")
        own = np.round(img[..., 0] * 255).astype(int)
        own[img[..., 3] < 0.5] = 0
        np.save(f"{WORK}/{view}/id.npy", own.astype(np.uint8))
        return own

    def pieces_pass(view, approach, mode, plist, tag):
        d = f"{WORK}/{view}/{tag}"
        os.makedirs(d, exist_ok=True)
        obs = obs_full if view == "full" else obs_cut
        view_on(view)
        set_mode(scene, sun, lamps, mode)
        tt = []
        for n in plist:
            pp = pieces[n]["pid"]
            vis(obs, approach, piece=pp)
            window(scene, fr, pieces[n]["win"])
            tt.append(rnd(scene, f"{d}/{n}.png", seed=pp))
        return tt

    if dry:
        own = idmap("full")
        u = np.unique(own)
        print("ID owners", len(u), [names[i] if i < len(names) else f"?{i}" for i in u][:80], flush=True)
        n = "wall_s1_3_1_R"
        for ap in ("C", "V"):
            pieces_pass("full", ap, "day", [n, n], f"dry_{ap}")
        print("TIMES", TIMES, flush=True)
        print(f"Time total {time.time() - t0:.1f}s peak_rss {peak_rss_mb()} MB", flush=True)
        return

    scene.render.dither_intensity = 1.0
    passes = opt.get("passes", "all").split(",")
    want = lambda k: "all" in passes or k in passes
    # whole-house truths and id maps
    for tag, mode in (("day", "day"), ("dusk_base", "dusk_base"), ("dusk", "dusk")):
        if want("day") or tag != "day":
            whole("full", mode, tag)
    if want("cut"):
        whole("cut", "day", "day")
    own_full = idmap("full")
    own_cut = idmap("cut")
    scene.render.dither_intensity = 1.0
    full_list = [n for n, m in pieces.items() if (own_full == m["pid"]).any()]
    cut_list = [n for n, m in pieces.items() if (own_cut == m["pid"]).any()]
    rep["pieces_full"], rep["pieces_cut"] = full_list, cut_list
    print(f"pieces: full {len(full_list)} cut {len(cut_list)} lit {len(lit)}", flush=True)
    tm = {}
    for ap in (approaches if want("day") else []):
        tm[f"full_{ap}_day"] = pieces_pass("full", ap, "day", full_list, f"{ap}_day")
        print(f"saved full {ap} day Time {sum(tm[f'full_{ap}_day']):.1f}s", flush=True)
    if want("dusk_base"):
        tm["full_C_dusk_base"] = pieces_pass("full", "C", "dusk_base", full_list, "C_dusk_base")
        print(f"saved full C dusk_base Time {sum(tm['full_C_dusk_base']):.1f}s", flush=True)
    # glow: each lit piece's own lamps and panes, everything visible, sun and sky off; window grown by the spill
    d = f"{WORK}/full/glow"
    os.makedirs(d, exist_ok=True)
    view_on("full")
    vis(obs_full, "all")
    gl = []
    for p in lit:
        n = names[p]
        if n not in pieces:
            continue
        set_mode(scene, sun, lamps, "glow", emit_on={p}, lamp_on={p})
        if "dbgglow" in opt:
            print("DBG", n, p, [(o.name, o.pass_index, o.data.materials[0].name, len(o.data.polygons)) for o in bpy.data.objects
                               if o.name.startswith("full_") and o.name.endswith(("_glass", "_lamp")) and
                               o.data.materials[0].name.endswith(("glass", "lamp"))], flush=True)
            continue
        x0, y0, w, h = pieces[n]["win"]
        g = 170
        X0, Y0 = max(0, x0 - g), max(0, y0 - g)
        win = [X0, Y0, min(fr.W, x0 + w + g) - X0, min(fr.H, y0 + h + g) - Y0]
        pieces[n]["glow_win"] = win
        window(scene, fr, win)
        gl.append(rnd(scene, f"{d}/{n}.png", seed=p))
    tm["full_glow"] = gl
    print(f"saved glow Time {sum(gl):.1f}s", flush=True)
    # cut-away pieces
    for ap in (("C", "V") if want("cut") else ()):
        tm[f"cut_{ap}_day"] = pieces_pass("cut", ap, "day", cut_list, f"{ap}_day")
        print(f"saved cut {ap} Time {sum(tm[f'cut_{ap}_day']):.1f}s", flush=True)
    # context sensitivity: a piece rendered with a standard neighbourhood only (C approach)
    d = f"{WORK}/full/ctx"
    os.makedirs(d, exist_ok=True)
    set_mode(scene, sun, lamps, "day")
    stdctx = {"wall_s1_3_1_R": ["wall_s1_3_0_R", "wall_s1_3_2_R", "wall_s0_3_1_R", "roof_m3", "gable_R",
                                "plinth_3_1_R", "wall_s1_3_1_Rb"],
              "wall_s0_3_0_L": ["wall_s0_3_0_R", "plinth_3_0_L", "wall_s1_3_0_L", "post5_s0", "post4_s0",
                                "wall_s0_3_0_Rb"]}
    for n, ctx in stdctx.items():
        keep = {pieces[c]["pid"] for c in ctx if c in pieces} | {pieces[n]["pid"]}
        for pp, lst in obs_full.items():
            for ob in lst:
                ob.hide_render = pp not in keep
                ob.visible_camera, ob.is_holdout = True, False
        window(scene, fr, pieces[n]["win"])
        rnd(scene, f"{d}/{n}.png", seed=pieces[n]["pid"])
    meta["pieces"] = pieces
    json.dump(meta, open(f"{WORK}/pieces.json", "w"), indent=1)
    old = json.load(open(f"{WORK}/render_report.json")) if os.path.exists(f"{WORK}/render_report.json") else {}
    rep["times"] = {**old.get("times", {}), **{k: {"n": len(v), "sum_s": round(sum(v), 1), "mean_s": round(sum(v) / max(1, len(v)), 2)}
                    for k, v in tm.items()}}
    rep["all_renders"] = TIMES if "all" in passes else old.get("all_renders", []) + TIMES
    rep["total_s"] = round(time.time() - t0, 1)
    rep["peak_rss_mb"] = peak_rss_mb()
    json.dump(rep, open(f"{WORK}/render_report.json", "w"), indent=1)
    print(f"Time total {rep['total_s']}s peak_rss {rep['peak_rss_mb']} MB", flush=True)


def main():
    opt = args()
    if opt.get("stage", "render") == "compose":
        import kit3_g8_compose
        kit3_g8_compose.compose(opt, G)
    else:
        render_stage(opt)


main()
