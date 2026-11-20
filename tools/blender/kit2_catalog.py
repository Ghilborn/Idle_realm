"""Kit v2 catalogue (gate G4, common district subset): piece builders on the voxel library of kit2_pieces.

Every builder returns a kit2_pieces.Scene in the piece's own frame (anchor = world origin):
  edge pieces   anchor on the edge midpoint, base z 0. L = wall along X facing -Y (lit), R = along Y facing +X.
  vertex pieces anchor on the grid vertex; cell pieces on the cell centre (roofs: centre cell of the span).
Voxel = 1/22 unit, so a tile edge is exactly 22 voxels and neighbouring pieces share one lattice (seams).
Heights: plinth 0.3 (7 voxels), storey top 54 voxels (2.45 u; 47 voxels = 2.14 u = 84 px above the plinth).
Roofs are 1 tile long slices; the tile pattern repeats every tile (tw 0.25, period 4) so mid slices join.
View rotation: the light stays upper left in every view, so pieces are NOT mirrored or re-lit. The assembler
rotates the plan; near walls are L (-Y edges) and R (+X edges), far walls only appear as interior faces.
Only the roof valley block depends on the view (4 orientations); everything else is shared by all views.
"""
import math
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import kit2_pieces as K  # noqa: E402

V = 1.0 / 22.0
W = 2 * V            # half wall thickness (wall = 4 voxels)
PL = 7 * V           # plinth height
TOP = 54 * V         # top of the ground storey (frame top plate)
STUB = 20 * V        # cut-away stub top
HW = 1.95            # roof half span (span 3 + eave overhang 0.35)
OVER = 0.35          # eave / verge overhang beyond the wall face
ZEAVE, SLOPE, THICK = 2.4, 1.4, 0.2
PAL = "common"
GLASS = ("#4a5a6e", "#384758", "#2a3644")
DGLASS = ("#2c3340", "#222833", "#1b2029")
IRON = ("#4a4545", "#2e2b2b", "#242224")
INT_PLASTER = ("#d8c6a0", "#c4b08a", "#9a8868")
SECTION = ("#3a2c22", "#2c2018", "#241a14")
WOOD = ("#a07848", "#86603a", "#6a4a2c")

TONES = [np.zeros((3, 3), np.float32)]  # shared by every Scene so material ids agree across pieces
CACHE = {}


def scene(x0, x1, y0, y1, z1):
    S = K.Scene(x0, x1 - 1e-3, y0, y1 - 1e-3, z1, v=V)
    S.tones, S.cache = TONES, CACHE
    return S


def mats(S):
    M = S.m
    c = PAL
    return dict(wall=M(c, "wall"), crack=M(c, "wall", -0.1), tim=M(c, "timber"), trim=M(c, "trim_door"),
                pa=M(c, "plinth_light"), pb=M(c, "plinth_dark"), glass=S.rgb("glass", GLASS), iron=S.rgb("iron", IRON),
                iwall=S.rgb("int_plaster", INT_PLASTER), icrack=S.rgb("int_plaster_c", ("#c6b48e", "#b29e78", "#8a7a5c")),
                section=S.rgb("section", SECTION), wood=S.rgb("floor_wood", WOOD))


def _edge_scene(face, depth=0.2):
    if face == "-y":
        return scene(-0.5, 0.5, -depth, depth, 2.7), -W, (-0.5, 0.5, -W, W)
    return scene(-depth, depth, -0.5, 0.5, 2.7), W, (-W, W, -0.5, 0.5)


def wall(face, kind, style="ext", variant=0):
    """Wall piece. kind plain/window/door; style ext (timber frame + plaster), int (inside face), stub (cut-away)."""
    S, plane, (x0, x1, y0, y1) = _edge_scene(face)
    m = mats(S)
    inside = style == "int"
    pl = m["iwall"] if inside else m["wall"]
    cr = m["icrack"] if inside else m["crack"]
    K.plaster(S, x0, x1, y0, y1, PL, TOP, pl, crack=cr, seed=2 + variant * 5)
    rails = [0.45, 1.35, 2.35]
    posts = [-0.5, 0.5]
    braces = []
    if kind == "window":
        rails = [0.45, 2.35]
    elif kind == "door":
        rails = [2.35]
    elif inside or style == "stub":
        rails = [0.45, 2.35]
    elif variant == 0:
        braces = [(-0.5, 0.5, -0.12, 1.3), (0.5, 0.5, 0.12, 1.3)]
    else:
        posts = [-0.5, 0.0, 0.5]
        rails = [0.45, 1.35, 2.35]
    if kind == "plain" and style == "stub":
        rails = [0.45]
    K.frame(S, face, plane, -0.5, 0.5, PL, TOP, posts, rails, m["tim"], peg=None if inside else m["trim"], braces=braces)
    if kind == "window":
        K.window(S, face, plane, 0.0, 1.35, 0.5, 0.75, m["tim"], m["glass"], sill_mat=None if inside else m["pa"])
    elif kind == "door":
        K.door(S, face, plane, 0.0, 0.7, 1.7, m["trim"], m["tim"], m["iron"], z0=PL)
        if style == "ext":  # a lit pane in the upper door plank (the door's glow overlay)
            s, U, D, Z = K.fsub(S, face, plane, -2 * V, 2 * V, PL + 1.35, PL + 1.35 + 3 * V, -2 * V, 0.5 * V)
            S.put(s, (np.abs(U) <= 1.5 * V) & (D <= 0.5 * V), m["glass"], 0.05, glow=True)
    if style == "stub":
        _cut(S, face, plane, m, kind)
    return S


def _cut(S, face, plane, m, kind):
    """Cut-away stub: everything above STUB removed, door gap opened, 1 voxel dark section on top."""
    s = S.sub(-3, 3, -3, 3, STUB, 3.0)
    S.erase(s, np.ones(s.shape, bool))
    if kind == "door":
        s, U, D, Z = K.fsub(S, face, plane, -0.36, 0.36, PL, STUB, -0.3, 0.3)
        S.erase(s, np.ones(s.shape, bool))
        K.frame(S, face, plane, -0.36, 0.36, PL, STUB, [-0.36, 0.36], [], m["tim"])
    top = S.sub(-3, 3, -3, 3, STUB - V, STUB)
    sel = S.occ[top.sl]
    S.mat[top.sl][sel] = m["section"]
    S.glow[top.sl] = False


def post(kind):
    """Corner post on a vertex (outer or inner: the square post is the same; the walls differ)."""
    S = scene(-0.2, 0.2, -0.2, 0.2, 2.7)
    m = mats(S)
    r = 2.5 * V
    s = S.sub(-r, r, -r, r, PL, TOP)
    S.put(s, np.ones(s.shape, bool), m["tim"], 0.12)
    s = S.sub(-r - V, r + V, -r - V, r + V, TOP - 2 * V, TOP)
    S.put(s, np.ones(s.shape, bool), m["tim"], 0.1)
    return S


def plinth_edge(face):
    S, plane, (x0, x1, y0, y1) = _edge_scene(face, 0.2)
    m = mats(S)
    if face == "-y":
        K.plinth(S, -0.5, 0.5, -3 * V, 3 * V, PL, m["pa"], m["pb"], m["pb"], seed=3)
    else:
        K.plinth(S, -3 * V, 3 * V, -0.5, 0.5, PL, m["pa"], m["pb"], m["pb"], seed=3)
    return S


def plinth_corner():
    S = scene(-0.2, 0.2, -0.2, 0.2, 0.5)
    m = mats(S)
    K.plinth(S, -3 * V, 3 * V, -3 * V, 3 * V, PL, m["pa"], m["pb"], m["pb"], seed=5)
    return S


def floor_cell():
    S = scene(-0.5, 0.5, -0.5, 0.5, 0.5)
    m = mats(S)
    s = S.sub(-0.5, 0.5, -0.5, 0.5, PL - 2 * V, PL)
    plank = np.floor((s.X + s.Y) / 0.2)
    S.put(s, np.ones(s.shape, bool), m["wood"], 0.06, jit=(K.hsh(plank * 1.7) - 0.5) * 0.14 + (K.hsh(s.key) - 0.5) * 0.04
          - (((s.X + s.Y) / 0.2 % 1) < 0.1) * 0.08)
    return S


# ---------------------------------------------------------------------------------------------------
# Roofs. Defined in the ridge-Y frame (near end = -Y, far = +Y), turned for ridge X (CCW: -Y end -> +X end).
# ---------------------------------------------------------------------------------------------------
FACE_ROT = {"-y": "+x", "+x": "+y", "+y": "-x", "-x": "-y"}


def rot_pt(p, r):
    x, y = p
    for _ in range(r % 4):
        x, y = -y, x
    return x, y


def rot_rect(rc, r):
    pts = [rot_pt((rc[a], rc[b]), r) for a in (0, 1) for b in (2, 3)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def rot_face(f, r):
    for _ in range(r % 4):
        f = FACE_ROT[f]
    return f


def _gable_timber(S, m, face, plane, window=True):
    """Timber centre post, tie rail and a lit attic window on the visible gable wall."""
    v = S.v
    z0 = TOP
    s, U, D, Z = K.fsub(S, face, plane, -1.7, 1.7, z0, 5.2, -v, 2 * v)
    hh = S.roofh[s.sl[0], s.sl[1]][:, :, None]
    ok = Z <= hh - THICK - v
    mk = ((np.abs(U) <= 1.5 * v) | (np.abs(Z - (TOP + 0.06)) <= 1.5 * v)) & (D > 0) & ok
    S.put(s, mk, m["tim"], 0.12)
    if window:
        K.window(S, face, plane, 0.0, 3.0, 0.4, 0.55, m["tim"], m["glass"])


def roof_piece(part, ridge="y", rot=0, near_faces=("-y", "+x")):
    """part: mid / near / far (ridge-Y frame) or valley (rot = view orientation of the L join block)."""
    base = {}
    zr = 5.5
    if part == "mid":
        specs = [(-HW, HW, -0.5, 0.5, "y")]
        fills = [(-1.5 - W, -1.5 + W, -0.5, 0.5), (1.5 - W, 1.5 + W, -0.5, 0.5)]
        gables = []
        bounds = (-HW - 0.05, HW + 0.05, -0.5, 0.5)
    elif part == "near":
        e = -0.5 - W - OVER
        specs = [(-HW, HW, e, 0.5, "y")]
        fills = [(-1.5 - W, -1.5 + W, -0.5 - W, 0.5), (1.5 - W, 1.5 + W, -0.5 - W, 0.5),
                 (-1.5 - W, 1.5 + W, -0.5 - W, -0.5 + W)]
        gables = [("-y", (0.0, -0.5 - W), True)]
        bounds = (-HW - 0.05, HW + 0.05, e - 0.05, 0.5)
    elif part == "far":
        e = 0.5 + W + OVER
        specs = [(-HW, HW, -0.5, e, "y")]
        fills = [(-1.5 - W, -1.5 + W, -0.5, 0.5 + W), (1.5 - W, 1.5 + W, -0.5, 0.5 + W),
                 (-1.5 - W, 1.5 + W, 0.5 - W, 0.5 + W)]
        gables = [("+y", (0.0, 0.5 + W), False)]
        bounds = (-HW - 0.05, HW + 0.05, -0.5, e + 0.05)
    else:  # valley: 3x3 block, A (ridge Y) ends at +Y, B (ridge X) enters from +X; both clipped to the block
        e = 1.5 + W + OVER
        specs = [(-HW, 1.5, -1.5, e, "y"), (0.0, 1.5, -1.5, HW, "x")]
        fills = [(-1.5 - W, -1.5 + W, -1.5, 1.5 + W), (-1.5 - W, 1.5 + W, 1.5 - W, 1.5 + W)]
        gables = [("+y", (0.0, 1.5 + W), False)]
        bounds = (-HW - 0.05, 1.5, -1.5, e + 0.05)
        ridge = "y"
    r = rot if part == "valley" else (1 if ridge == "x" else 0)
    S = scene(*_rr(bounds, r), zr)
    m = mats(S)
    out = []
    for (x0, x1, y0, y1, rd) in specs:
        a, b, c, d = rot_rect((x0, x1, y0, y1), r)
        rr = {"y": "x", "x": "y"}[rd] if r % 2 else rd
        out.append(K.gable(a, b, c, d, ZEAVE, SLOPE, rr, T=THICK, style="tile", pal=PAL, seed=4 if rr == "y" else 8,
                           sag=0.0, tw=0.25, period=4))
    K.roofs(S, out)
    for fl in fills:
        a, b, c, d = rot_rect(fl, r)
        K.fill_under(S, a, b, c, d, TOP, 3.4, m["wall"], T=THICK, crack=m["crack"])
    for (face, pt, timber) in gables:
        f2 = rot_face(face, r)
        p2 = rot_pt(pt, r)
        plane = p2[1] if f2 in ("-y", "+y") else p2[0]
        _gable_face_plaster = timber or f2 in near_faces
        if f2 in near_faces:
            _gable_timber(S, m, f2, plane, window=True)
    K.paint_roofs(S)
    return S


def _rr(b, r):
    x0, x1, y0, y1 = rot_rect(b, r)
    return x0, x1, y0, y1


# ---------------------------------------------------------------------------------------------------
# Catalogue: (id, builder, meta)
# ---------------------------------------------------------------------------------------------------
def common_subset():
    P = []
    for f, face in (("L", "-y"), ("R", "+x")):
        meta = {"kind": "edge", "facing": f}
        P += [(f"wall_plain_{f}", lambda face=face: wall(face, "plain"), meta),
              (f"wall_plain2_{f}", lambda face=face: wall(face, "plain", variant=1), meta),
              (f"wall_window_{f}", lambda face=face: wall(face, "window"), meta),
              (f"wall_door_closed_{f}", lambda face=face: wall(face, "door"), meta),
              (f"interior_plain_{f}", lambda face=face: wall(face, "plain", "int"), meta),
              (f"interior_window_{f}", lambda face=face: wall(face, "window", "int"), meta),
              (f"interior_door_{f}", lambda face=face: wall(face, "door", "int"), meta),
              (f"stub_plain_{f}", lambda face=face: wall(face, "plain", "stub"), dict(meta, cutaway=True)),
              (f"stub_window_{f}", lambda face=face: wall(face, "window", "stub"), dict(meta, cutaway=True)),
              (f"stub_door_{f}", lambda face=face: wall(face, "door", "stub"), dict(meta, cutaway=True)),
              (f"plinth_{f}", lambda face=face: plinth_edge(face), meta)]
    P += [("post_outer", lambda: post("outer"), {"kind": "vertex"}),
          ("post_inner", lambda: post("inner"), {"kind": "vertex"}),
          ("plinth_corner", plinth_corner, {"kind": "vertex"}),
          ("floor_planks", floor_cell, {"kind": "cell"})]
    for ridge, nm in (("y", "y3"), ("x", "x3")):
        for part in ("mid", "near", "far"):
            P.append((f"roof_{nm}_{part}", lambda p=part, r=ridge: roof_piece(p, r),
                      {"kind": "roof_slice", "ridge": ridge, "span": 3, "part": part, "eave_z": 0}))
    for r in range(4):
        P.append((f"roof_valley_{r}", lambda r=r: roof_piece("valley", rot=r),
                  {"kind": "roof_valley", "cells": [3, 3], "view": r,
                   "note": "L join: ridge-Y wing ends at +Y, ridge-X wing enters from +X, turned by view*90deg CCW"}))
    return P


SHEETS = {"common": common_subset}
