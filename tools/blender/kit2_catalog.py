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
HW = 1.95            # roof half span (span 3 + eave overhang 0.35)
OVER = 0.35          # eave / verge overhang beyond the wall face
# --- per-district settings (set_district() copies one into the module globals the builders read) ----------------
THATCH_SLUM = dict(thatch_pal="slums", thatch_slots=("thatch_base", "thatch_dark", "thatch_pale"), warm_slot="thatch_warm",
                   round=0.16, mid=0.07, dips=0.06, ridge_style="wrap")
THATCH_BARN = dict(thatch_pal="village", thatch_slots=("thatch_weathered", "thatch_dark", "thatch_pale"),
                   warm_slot="thatch_warm", round=0.22, mid=0.03, ridge_style="block")
DISTRICTS = {
    "common": dict(pal="common", pl=7, top=54, zeave=2.4, slope=1.4, thick=0.2, style="tile", roof_kw={}, body="frame",
                   win=dict(zc=1.35, w=0.5, h=0.75, panes=(2, 3)), door=dict(w=0.7, h=1.7), stub=0.9,
                   floor=("#a07848", "#86603a", "#6a4a2c")),
    "slum": dict(pal="slums", pl=5, top=36, zeave=1.5, slope=1.1, thick=0.34, style="thatch", roof_kw=THATCH_SLUM,
                 body="plank", win=dict(zc=1.0, w=0.36, h=0.36, panes=(2, 2)), door=dict(w=0.55, h=1.35), stub=0.7,
                 floor=("#7a6446", "#62503a", "#4a3c2c")),
    "wealthy": dict(pal="wealthy", pl=6, top=65, zeave=2.9, slope=1.4, thick=0.2, style="slate", roof_kw={}, body="wealthy",
                    lowh=1.45, win=dict(zc=0.95, w=0.5, h=0.85, panes=(2, 3), arch=True),
                    win2=dict(zc=2.25, w=0.5, h=0.7, panes=(2, 3)), door=dict(w=0.8, h=1.55, arch=True), stub=1.0,
                    floor=("#b49a78", "#9a8262", "#7c684c")),
    "civic": dict(pal="civic", pl=9, top=64, zeave=3.0, slope=1.4, thick=0.22, style="slate", roof_kw={}, body="stone",
                  blockw=0.5, rowh=0.2, win=dict(zc=1.6, w=0.5, h=1.2, panes=(2, 4), arch=True),
                  door=dict(w=0.9, h=1.9, arch=True), stub=1.0, band=True, floor=("#a8a496", "#8c887a", "#716e64")),
    "castle": dict(pal="castle", pl=7, top=66, zeave=3.0, slope=1.4, thick=0.22, style="tile", roof_kw={}, body="stone",
                   blockw=1 / 3, rowh=0.17, crenel=True, win=dict(zc=1.9, w=0.12, h=0.5, panes=(1, 1), dark=True),
                   door=dict(w=0.7, h=1.5, arch=True), stub=1.0, floor=("#8a8a86", "#707070", "#585a5c")),
    "farm": dict(pal="village", pl=7, top=40, zeave=1.9, slope=1.35, thick=0.2, style="tile", body="frame",
                 roof_kw=dict(slots=("tile_light", "roof_mid", "roof_dark")), win=dict(zc=1.05, w=0.5, h=0.7, panes=(2, 3)),
                 door=dict(w=0.65, h=1.5), stub=0.9, floor=("#a07848", "#86603a", "#6a4a2c")),
    "barn": dict(pal="village", pl=7, top=62, zeave=1.9, slope=1.2, thick=0.42, style="thatch", body="barn",
                 roof_kw=dict(THATCH_BARN, **{"sag": 0.0}), win=dict(zc=1.9, w=0.4, h=0.5, panes=(2, 2)),
                 door=dict(w=0.84, h=1.7), stub=0.9, floor=("#a07848", "#86603a", "#6a4a2c")),
}
CFG = DISTRICTS["common"]
PAL, PL, TOP, STUB, ZEAVE, SLOPE, THICK = "common", 7 * V, 54 * V, 20 * V, 2.4, 1.4, 0.2


def set_district(name):
    global CFG, PAL, PL, TOP, STUB, ZEAVE, SLOPE, THICK
    CFG = DISTRICTS[name]
    PAL, PL, TOP = CFG["pal"], CFG["pl"] * V, CFG["top"] * V
    STUB, ZEAVE, SLOPE, THICK = CFG["stub"], CFG["zeave"], CFG["slope"], CFG["thick"]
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
    d = dict(wall=M(c, "wall"), wall2=M(c, "wall", -0.06), crack=M(c, "wall", -0.1), tim=M(c, "timber"), trim=M(c, "trim_door"),
             pa=M(c, "plinth_light"), pb=M(c, "plinth_dark"), glass=S.rgb("glass", GLASS), dglass=S.rgb("dglass", DGLASS),
             iron=S.rgb("iron", IRON), iwall=S.rgb("int_plaster", INT_PLASTER),
             icrack=S.rgb("int_plaster_c", ("#c6b48e", "#b29e78", "#8a7a5c")), section=S.rgb("section", SECTION),
             wood=S.rgb("floor_" + CFG["pal"], CFG["floor"]))
    if "fence" in S.pal[c]:
        d["fence"] = M(c, "fence")
        d["plank"] = M(c, "fence", -0.08)
    if "quoin" in S.pal[c]:
        d["quoin"] = M(c, "quoin")
    return d


POST_R = float(os.environ.get("KIT2_POST_R", "2.5"))
EX = V * float(os.environ.get("KIT2_EX", "1"))  # every edge piece / roof slice reaches 1 voxel into its neighbours (hides antialiased seams; same voxels)


def _edge_scene(face, depth=0.2, z1=None):
    e = 0.5 + EX
    z1 = z1 or (TOP + (0.5 if CFG.get("crenel") else 0.3))
    if face == "-y":
        return scene(-e, e, -depth, depth, z1), -W, (-e, e, -W, W)
    return scene(-depth, depth, -e, e, z1), W, (-W, W, -e, e)


def _body(S, face, rect, m, inside, variant):
    x0, x1, y0, y1 = rect
    b = CFG["body"]
    seed = 2 + variant * 5
    if b == "stone":
        K.stone_block(S, x0, x1, y0, y1, PL, TOP, m["wall"], m["wall2"], rowh=CFG["rowh"], blockw=CFG["blockw"], seed=seed)
        return
    if b == "wealthy" and not inside:
        K.stone_block(S, x0, x1, y0, y1, PL, CFG["lowh"], m["pa"], m["pb"], rowh=0.15, blockw=0.25, seed=seed)
        K.plaster(S, x0, x1, y0, y1, CFG["lowh"], TOP, m["wall"], crack=m["crack"], seed=seed)
        return
    K.plaster(S, x0, x1, y0, y1, PL, TOP, m["iwall"] if inside else m["wall"], crack=m["icrack"] if inside else m["crack"],
              seed=seed)


def _crenel_top(S, face, m, inside):
    """Parapet merlons on the outer half of the wall top (castle), 2 per tile."""
    if face == "-y":
        s = S.sub(-0.6, 0.6, (-W if not inside else 0), (0 if not inside else W), TOP, TOP + 7 * V)
        u = s.X
    else:
        s = S.sub((0 if not inside else -W), (W if not inside else 0), -0.6, 0.6, TOP, TOP + 7 * V)
        u = s.Y
    mer = ((u / 0.5) % 1) < 0.6
    S.put(s, mer & np.ones(s.shape, bool), m["pa"], 0.08)


def wall(face, kind, style="ext", variant=0):
    """Wall piece. kind plain/window/door; style ext (outside), int (inside face), stub (cut-away)."""
    S, plane, rect = _edge_scene(face)
    m = mats(S)
    c = CFG
    inside = style == "int"
    b = c["body"]
    _body(S, face, rect, m, inside and b != "stone", variant)
    tim = m["tim"]
    win, door = c["win"], c["door"]
    w_frame = m["pa"] if b == "stone" else tim
    # --- timber frame / planking ---------------------------------------------------------------------
    if b == "stone":
        if c.get("band") and not inside:
            K.frame(S, face, plane, -0.5, 0.5, PL, TOP, [], [TOP - 0.1], m["pb"], th=3, depth=3)
        if c.get("crenel") and style != "stub":
            _crenel_top(S, face, m, inside)
    else:
        z0f = c.get("lowh", PL) if b == "wealthy" else PL
        if inside:
            rails, posts, braces = [0.45, TOP - 0.1], [-0.5, 0.5], []
        elif b in ("plank", "barn"):
            K.frame(S, face, plane, -0.5, 0.5, PL, TOP, [-0.4, -0.2, 0.0, 0.2, 0.4], [], m.get("plank", tim), th=1, depth=1)
            rails, posts, braces = [0.35, TOP - 0.12], [-0.5, 0.0, 0.5], []
            if b == "barn":
                rails, posts = [0.5, 1.3, TOP - 0.12], [-0.5, 0.5]
        elif b == "wealthy":
            posts, rails, braces = [-0.5, 0.5], [CFG["lowh"] + 0.05, TOP - 0.1], []
            if kind == "plain" and variant == 0:
                braces = [(-0.5, CFG["lowh"] + 0.1, -0.1, TOP - 0.2), (0.5, CFG["lowh"] + 0.1, 0.1, TOP - 0.2)]
        else:  # frame: common / farm house
            rails = [0.45, TOP - 0.1] if kind == "window" else ([TOP - 0.1] if kind == "door" else [0.45, TOP * 0.55, TOP - 0.1])
            posts, braces = [-0.5, 0.5], []
            if kind == "plain":
                if variant == 0:
                    braces = [(-0.5, 0.5, -0.12, TOP * 0.55 - 0.05), (0.5, 0.5, 0.12, TOP * 0.55 - 0.05)]
                elif variant == 2:
                    braces = [(0.5, 0.5, -0.1, TOP * 0.55 - 0.05)]
                else:
                    posts = [-0.5, 0.0, 0.5]
            if style == "stub":
                rails = [0.45]
        K.frame(S, face, plane, -0.5, 0.5, z0f, TOP, posts, rails, tim, peg=None if inside else m["trim"], braces=braces)
    # --- openings -------------------------------------------------------------------------------------
    gm = m["dglass"] if win.get("dark") else m["glass"]
    if kind == "window":
        K.window(S, face, plane, 0.0, win["zc"], win["w"], win["h"], w_frame, gm,
                 sill_mat=None if (inside or b == "barn") else m["pa"], panes=win.get("panes", (2, 3)),
                 arch=win.get("arch", False), glow=not win.get("dark"))
        if "win2" in c and not inside:
            w2 = c["win2"]
            K.window(S, face, plane, 0.0, w2["zc"], w2["w"], w2["h"], w_frame, m["glass"], sill_mat=m["pa"], panes=w2["panes"])
    elif kind == "door":
        arch = door.get("arch", False)
        if b == "stone":
            K.door(S, face, plane, 0.0, door["w"], door["h"], m["trim"], m["pa"], m["iron"], z0=PL, arch=arch)
        elif b == "barn":
            K.door(S, face, plane, 0.0, door["w"], door["h"], m["plank"], tim, m["iron"], z0=PL)
        else:
            K.door(S, face, plane, 0.0, door["w"], door["h"], m["trim"], m["pb"] if b == "wealthy" else tim, m["iron"], z0=PL,
                   arch=arch)
        if style == "ext":  # a lit pane in the upper door plank (the door's glow overlay)
            zp = PL + door["h"] * 0.78
            s, U, D, Z = K.fsub(S, face, plane, -2 * V, 2 * V, zp, zp + 3 * V, -2 * V, 0.5 * V)
            S.put(s, (np.abs(U) <= 1.5 * V) & (D <= 0.5 * V), m["glass"], 0.05, glow=True)
    if style == "stub":
        _cut(S, face, plane, m, kind)
    elif style == "ext":
        S.notop = int(round(TOP / V)) - 1
    return S


def _cut(S, face, plane, m, kind):
    """Cut-away stub: everything above STUB removed, door gap opened, 1 voxel dark section on top."""
    s = S.sub(-3, 3, -3, 3, STUB, 4.0)
    S.erase(s, np.ones(s.shape, bool))
    if kind == "door":
        dw = CFG["door"]["w"] / 2 + 0.01
        s, U, D, Z = K.fsub(S, face, plane, -dw, dw, PL, STUB, -0.3, 0.3)
        S.erase(s, np.ones(s.shape, bool))
        K.frame(S, face, plane, -dw, dw, PL, STUB, [-dw, dw], [], m["tim"])
    top = S.sub(-3, 3, -3, 3, STUB - V, STUB)
    sel = S.occ[top.sl]
    S.mat[top.sl][sel] = m["section"]
    S.glow[top.sl] = False


def post(kind):
    """Corner post on a vertex: timber (frame districts) or ashlar quoins (stone districts)."""
    S = scene(-0.2, 0.2, -0.2, 0.2, TOP + 0.3)
    m = mats(S)
    r = POST_R * V
    pm = m["pa"] if CFG["body"] == "stone" else m["tim"]
    s = S.sub(-r, r, -r, r, PL, TOP)
    S.put(s, np.ones(s.shape, bool), pm, 0.12)
    s = S.sub(-r - V, r + V, -r - V, r + V, TOP - 2 * V, TOP)
    S.put(s, np.ones(s.shape, bool), pm, 0.1)
    return S


def plinth_edge(face):
    S, plane, (x0, x1, y0, y1) = _edge_scene(face, 0.2, PL + 0.2)
    m = mats(S)
    if face == "-y":
        K.plinth(S, -0.5 - EX, 0.5 + EX, -3 * V, 3 * V, PL, m["pa"], m["pb"], m["pb"], seed=3, bw=0.25)
    else:
        K.plinth(S, -3 * V, 3 * V, -0.5 - EX, 0.5 + EX, PL, m["pa"], m["pb"], m["pb"], seed=3, bw=0.25)
    return S


def plinth_corner():
    S = scene(-0.2, 0.2, -0.2, 0.2, PL + 0.2)
    m = mats(S)
    K.plinth(S, -3 * V, 3 * V, -3 * V, 3 * V, PL, m["pa"], m["pb"], m["pb"], seed=5)
    return S


def floor_cell():
    S = scene(-0.5, 0.5, -0.5, 0.5, PL + 0.2)
    m = mats(S)
    s = S.sub(-0.5, 0.5, -0.5, 0.5, PL - 2 * V, PL)
    plank = np.floor((s.X + s.Y) / 0.2)
    S.put(s, np.ones(s.shape, bool), m["wood"], 0.06, jit=(K.hsh(plank * 1.7) - 0.5) * 0.14 + (K.hsh(s.key) - 0.5) * 0.04
          - (((s.X + s.Y) / 0.2 % 1) < 0.1) * 0.08)
    return S


def roof_flat():
    """Flat stone roof slab of one cell (castle hall)."""
    S = scene(-0.5 - EX, 0.5 + EX, -0.5 - EX, 0.5 + EX, TOP + 0.3)
    m = mats(S)
    s = S.sub(-0.5 - EX, 0.5 + EX, -0.5 - EX, 0.5 + EX, TOP - 3 * V, TOP)
    pat = np.floor(s.X / 0.25) + np.floor(s.Y / 0.25) * 7
    S.put(s, np.ones(s.shape, bool), np.where(K.hsh(pat) > 0.5, m["pa"], m["pb"]), 0.08)
    return S


def buttress(face):
    """Stone pier against the wall (civic): two tiers and a cap, centred on the edge."""
    S, plane, rect = _edge_scene(face, 0.5, 2.8)
    m = mats(S)
    for (u0, u1, z0, z1, d1, sd) in ((-0.2, 0.2, 0.0, 1.6, 0.36, 4), (-0.2, 0.2, 1.6, 2.5, 0.2, 5)):
        s, U, D, Z = K.fsub(S, face, plane, u0, u1, z0, z1, -0.02, d1)
        row = np.floor(Z / 0.2)
        h = K.hsh(np.floor((U + (row % 2) * 0.2) / 0.4) + row * 5, sd)
        S.put(s, np.ones(s.shape, bool), np.where(h > 0.5, m["pa"], m["pb"]), 0.08, jit=(h - 0.5) * 0.14)
    s, U, D, Z = K.fsub(S, face, plane, -0.22, 0.22, 1.58, 1.66, -0.02, 0.38)
    S.put(s, np.ones(s.shape, bool), m["pb"], 0.06)
    return S


def tower_body():
    """Round coursed-stone tower (castle), anchored on its axis, r 1.2 stepping out to 1.38."""
    S = scene(-1.5, 1.5, -1.5, 1.5, 5.0)
    m = mats(S)
    s = S.sub(-1.5, 1.5, -1.5, 1.5, 0, 4.9)
    rad = np.hypot(s.X, s.Y)
    rr = np.where(s.Z < 3.5, 1.2, np.where(s.Z < 3.75, 1.3, 1.38))
    row = np.floor(s.Z / 0.17)
    ang = np.arctan2(s.Y, s.X)
    n = np.round(2 * math.pi * rad / 0.34)
    bid = np.floor((ang + math.pi) / (2 * math.pi) * n + (row % 2) * 0.5) + row * 7
    mm = np.where(K.hsh(bid, 3) > 0.45, m["wall"], m["wall2"])
    mort = (((s.Z / 0.17) % 1) < 0.2) | ((((ang + math.pi) / (2 * math.pi) * n + (row % 2) * 0.5) % 1) < 0.1)
    mm = np.where(mort, m["wall2"], mm)
    S.put(s, rad <= rr, mm, 0.07, jit=(K.hsh(bid, 4) - 0.5) * 0.16 - mort * 0.07)
    S.put(s, (rad <= 1.32) & (s.Z < 0.4), np.where(K.hsh(bid, 8) > 0.5, m["pa"], m["pb"]), 0.1)
    for ang0 in (-0.9, 0.9):
        xc = 1.25 * math.cos(-math.pi / 2 + ang0)
        sl = (np.abs(s.X - xc) < 0.045) & (s.Y < 0) & (rad > 1.1) & (s.Z > 2.1) & (s.Z < 2.9)
        S.put(s, sl & S.occ[s.sl], m["dglass"], 0.0)
    gl = (np.abs(s.X) < 0.2) & (s.Y < 0) & (rad > 1.12) & (s.Z > 3.0) & (s.Z < 3.5) & (rad <= 1.2)
    S.put(s, gl & S.occ[s.sl], m["glass"], 0.05, glow=True)
    return S


def tower_cap():
    S = scene(-1.9, 1.9, -1.9, 1.9, 7.2)
    K.roofs(S, [K.cone(0, 0, 1.7, 4.0, 2.8, T=0.22, style="tile", pal="castle", seed=3)])
    K.paint_roofs(S)
    m = mats(S)
    K.box(S, -0.03, 0.03, -0.03, 0.03, 6.75, 7.1, m["iron"])
    K.box(S, 0.03, 0.55, -0.015, 0.015, 7.0, 7.1, S.m("castle", "accent"))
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
    if CFG["body"] != "stone":
        s, U, D, Z = K.fsub(S, face, plane, -1.7, 1.7, TOP, 6.5, -v, 2 * v)
        hh = S.roofh[s.sl[0], s.sl[1]][:, :, None]
        ok = Z <= hh - THICK - v
        mk = ((np.abs(U) <= 1.5 * v) | (np.abs(Z - (TOP + 0.06)) <= 1.5 * v)) & (D > 0) & ok
        S.put(s, mk, m["tim"], 0.12)
    if window:
        K.window(S, face, plane, 0.0, TOP + 0.55, 0.4, 0.55, m["pa"] if CFG["body"] == "stone" else m["tim"], m["glass"],
                 arch=CFG["body"] == "stone")


def roof_piece(part, ridge="y", rot=0, near_faces=("-y", "+x"), var=0, dormer=0, span=3):
    """part: mid / near / far (ridge-Y frame) or valley (rot = view orientation of the L join block).
    dormer = +1 / -1 puts a dormer on the +x / -x slope of a mid slice (turned with the ridge)."""
    HW = span / 2 + 0.45 if part not in ("valley", "inner") else globals()["HW"]
    wl = span / 2 if part not in ("valley", "inner") else 1.5
    zr = ZEAVE + HW * SLOPE + 1.0
    hip = None
    if part in ("hipnear", "hipfar"):  # hip end, anchored on the ridge at the cut line; covers span/2 cells to the end
        sg = -1 if part == "hipnear" else 1
        e = sg * (wl + W + OVER)
        lo_, hi_ = (e, EX) if sg < 0 else (-EX, e)
        specs = [(-HW, HW, lo_, hi_, "y")]
        ew = sg * wl
        ya, yb = (ew - W, EX) if sg < 0 else (-EX, ew + W)   # side fills stop at the cut line (no columns past the roof)
        fills = [(-wl - W, -wl + W, ya, yb), (wl - W, wl + W, ya, yb), (-wl - W, wl + W, ew - W, ew + W)]
        gables = []
        bounds = (-HW - 0.05, HW + 0.05, lo_ - 0.05, hi_ + 0.05)
        hip = (sg * HW, -sg)
    elif part == "mid":
        a, b = -0.5 - EX, 0.5 + EX
        specs = [(-HW, HW, a, b, "y")]
        fills = [(-wl - W, -wl + W, a, b), (wl - W, wl + W, a, b)]
        gables = []
        bounds = (-HW - 0.05, HW + 0.05, a, b)
    elif part == "near":
        e = -0.5 - W - OVER
        b = 0.5 + EX
        specs = [(-HW, HW, e, b, "y")]
        fills = [(-wl - W, -wl + W, -0.5 - W, b), (wl - W, wl + W, -0.5 - W, b),
                 (-wl - W, wl + W, -0.5 - W, -0.5 + W)]
        gables = [("-y", (0.0, -0.5 - W), True)]
        bounds = (-HW - 0.05, HW + 0.05, e - 0.05, b)
    elif part == "far":
        e = 0.5 + W + OVER
        a = -0.5 - EX
        specs = [(-HW, HW, a, e, "y")]
        fills = [(-wl - W, -wl + W, a, 0.5 + W), (wl - W, wl + W, a, 0.5 + W),
                 (-wl - W, wl + W, 0.5 - W, 0.5 + W)]
        gables = [("+y", (0.0, 0.5 + W), False)]
        bounds = (-HW - 0.05, HW + 0.05, a, e + 0.05)
    elif part == "inner":  # inner-corner eave: A (ridge Y at x=-1) and B (ridge X at y=2) union over one corner of the L,
        # anchored on the cell centre of A's near-end cell; drawn after the other roof pieces, no walls
        specs = [(0.3, 1.0, 0.0, 0.5 + EX, "y", -1.0), (0.3, 1.0, 0.05, 0.5 + EX, "x", 2.0)]
        fills = []
        gables = []
        bounds = (0.3, 1.0, 0.0, 0.5 + EX)
        ridge = "y"
    else:  # valley: 3x3 block, A (ridge Y) ends at +Y, B (ridge X) enters from +X; both clipped to the block
        e = 1.5 + W + OVER
        specs = [(-HW, 1.5 + EX, -1.5 - EX, e, "y", 0.0), (0.0, 1.5 + EX, -1.5 - EX, HW, "x", 0.0)]
        fills = [(-1.5 - W, -1.5 + W, -1.5 - EX, 1.5 + W), (-1.5 - W, 1.5 + W, 1.5 - W, 1.5 + W)]
        gables = [("+y", (0.0, 1.5 + W), False)]
        bounds = (-HW - 0.05, 1.5 + EX, -1.5 - EX, e + 0.05)
        ridge = "y"
    r = rot if part in ("valley", "inner") else (1 if ridge == "x" else 0)
    bnd = bounds
    if dormer > 0:
        bnd = (bounds[0], bounds[1] + 0.3, bounds[2], bounds[3])
    elif dormer < 0:
        bnd = (bounds[0] - 0.3, bounds[1], bounds[2], bounds[3])
    S = scene(*_rr(bnd, r), zr + (1.5 if dormer else 0.0))
    m = mats(S)
    out = []
    kw = dict(CFG["roof_kw"])
    kw.pop("sag", None)
    tw = {"tile": 0.25, "slate": 0.25}.get(CFG["style"])
    if tw:
        kw["tw"] = tw
    for sp_ in specs:
        x0, x1, y0, y1, rd = sp_[:5]
        a, b, c, d = rot_rect((x0, x1, y0, y1), r)
        rr = {"y": "x", "x": "y"}[rd] if r % 2 else rd
        rcw = {}
        if len(sp_) > 5:  # clipped footprint: keep the true ridge line and half span (not the clip centre)
            pt = rot_pt((sp_[5], 0.0) if rd == "y" else (0.0, sp_[5]), r)
            rcw = dict(rc=pt[0] if rr == "y" else pt[1], hwid=HW)
        if hip is not None:
            hp = rot_pt((0.0, hip[0]), r)
            hd = rot_pt((0.0, float(hip[1])), r)
            rcw = dict(rcw, hip=((hp[1], hd[1]) if rr == "y" else (hp[0], hd[0])))
        out.append(K.gable(a, b, c, d, ZEAVE, SLOPE, rr, T=THICK, style=CFG["style"], pal=CFG.get("roof_pal", PAL),
                           seed=(4 if rr == "y" else 8) + 10 * var, sag=0.0, period=4, **rcw, **kw))
    hmain = ZEAVE + (HW - 1.45) * SLOPE
    if dormer:  # dormer gable (ridge along x in the base frame, front toward +x / -x), turned with the roof
        dx0, dx1 = (0.45, 1.5) if dormer > 0 else (-1.5, -0.45)
        a, b, c, d = rot_rect((dx0, dx1, -0.5, 0.5), r)
        out.append(K.gable(a, b, c, d, hmain + 0.9, 1.3, "x" if r % 2 == 0 else "y", T=0.18, style=CFG["style"], pal=CFG.get("roof_pal", PAL),
                           seed=9, sag=0.0, period=4, **kw))
    K.roofs(S, out)
    stone = CFG["body"] == "stone"
    for fl in fills:
        a, b, c, d = rot_rect(fl, r)
        if stone:
            K.stone_block(S, a, b, c, d, TOP, 6.5, m["wall"], m["wall2"], rowh=CFG["rowh"], blockw=CFG["blockw"], seed=2,
                          under=True, T=THICK)
        else:
            K.fill_under(S, a, b, c, d, TOP, 6.5, m["wall"], T=THICK, crack=m["crack"])
    if dormer:
        sgn = 1 if dormer > 0 else -1
        fr = (0.5, 1.4, -0.4, 0.4) if sgn > 0 else (-1.4, -0.5, -0.4, 0.4)
        a, b, c, d = rot_rect(fr, r)
        K.plaster(S, a, b, c, d, TOP, hmain + 2.3, m["wall"], under=S.roofh, T=0.18)
        f2 = rot_face("+x" if sgn > 0 else "-x", r)
        p2 = rot_pt((1.4 * sgn, 0), r)
        plane = p2[1] if f2 in ("-y", "+y") else p2[0]
        K.window(S, f2, plane, 0.0, hmain + 0.45, 0.4, 0.55, m["tim"], m["glass"], sill_mat=m["pa"])
    for (face, pt, timber) in gables:
        f2 = rot_face(face, r)
        p2 = rot_pt(pt, r)
        plane = p2[1] if f2 in ("-y", "+y") else p2[0]
        if f2 in near_faces:
            _gable_timber(S, m, f2, plane, window=True)
    K.paint_roofs(S)
    if part == "inner":
        _drop_slivers(S)
        iz = int(round((ZEAVE + float(os.environ.get("KIT2_INNER_CUT", "0.3"))) / V))  # eave tip: the slopes meet cleanly
        S.occ[:, :, :iz] = False                                                       # there without the overlay
        S.glow[:, :, :iz] = False
    return S


def _drop_slivers(S, k=1):
    """G5 fix (dark specks in the L valley crease): the clipped inner-corner slab left 1-2 voxel slivers of tile at its
    eave tip; drawn over the neighbouring slopes they showed dark side faces. Morphological opening of the column
    mask (k voxels) removes them; the neighbouring pieces cover that ground anyway."""
    col = S.occ.any(2)

    def shift_all(a, op):
        out = a.copy()
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                b = np.zeros_like(a)
                xs = slice(max(dx, 0), a.shape[0] + min(dx, 0))
                xd = slice(max(-dx, 0), a.shape[0] + min(-dx, 0))
                ys = slice(max(dy, 0), a.shape[1] + min(dy, 0))
                yd = slice(max(-dy, 0), a.shape[1] + min(-dy, 0))
                b[xd, yd] = a[xs, ys]
                out = op(out, b)
        return out
    keep = shift_all(shift_all(col, np.logical_and), np.logical_or) & col
    drop = col & ~keep
    S.occ[drop] = False
    S.glow[drop] = False


def _rr(b, r):
    x0, x1, y0, y1 = rot_rect(b, r)
    return x0, x1, y0, y1


# ---------------------------------------------------------------------------------------------------
# Catalogue: (id, builder, meta)
# ---------------------------------------------------------------------------------------------------
_CUR = ["common"]


def _use(name):
    set_district(name)
    _CUR[0] = name


def _with(name, fn, *a, **k):
    set_district(name)
    try:
        return fn(*a, **k)
    finally:
        set_district(_CUR[0])


def district_subset(dname, prefix="", cfgname=None, roofs=True, interiors=True, ridges=("y", "x"), valley=False):
    """The piece subset of one district; `prefix` + `cfgname` give a second building style on the same sheet (barn)."""
    cfgname = cfgname or dname
    P = []
    for f, face in (("L", "-y"), ("R", "+x")):
        meta = {"kind": "edge", "facing": f}
        for nm, args, kw in (("wall_plain", ("plain",), {}), ("wall_plain2", ("plain",), {"variant": 1}),
                             ("wall_plain3", ("plain",), {"variant": 2}), ("wall_window", ("window",), {}),
                             ("wall_door_closed", ("door",), {})):
            P.append((f"{prefix}{nm}_{f}", (lambda a=args, k=kw, face=face: _with(cfgname, wall, face, *a, **k)), meta))
        if interiors:
            for nm, kind, st in (("interior_plain", "plain", "int"), ("interior_window", "window", "int"),
                                 ("interior_door", "door", "int"), ("stub_plain", "plain", "stub"),
                                 ("stub_window", "window", "stub"), ("stub_door", "door", "stub")):
                P.append((f"{nm}_{f}", (lambda kind=kind, st=st, face=face: _with(cfgname, wall, face, kind, st)),
                          dict(meta, cutaway=st == "stub")))
        P.append((f"{prefix}plinth_{f}", (lambda face=face: _with(cfgname, plinth_edge, face)), meta))
    for dn, (dx, dy) in {"pp": (1, 1), "np": (-1, 1), "pn": (1, -1), "nn": (-1, -1)}.items():
        P.append((f"{prefix}post_{dn}", lambda: _with(cfgname, post, "v"),
                  {"kind": "vertex", "walls": [dx, dy],
                   "note": "walls run +/-x by dx and +/-y by dy from the vertex; serves outer and inner corners"}))
    P.append((f"{prefix}plinth_corner", lambda: _with(cfgname, plinth_corner), {"kind": "vertex"}))
    if interiors:
        P.append(("floor_planks", lambda: _with(cfgname, floor_cell), {"kind": "cell"}))
    if roofs:
        for ridge in ridges:
            nm = f"{ridge}3"
            for part in ("mid", "near", "far"):
                P.append((f"{prefix}roof_{nm}_{part}", (lambda p=part, r=ridge: _with(cfgname, roof_piece, p, r)),
                          {"kind": "roof_slice", "ridge": ridge, "span": 3, "part": part, "eave_z": 0}))
            for var in (1, 2):
                P.append((f"{prefix}roof_{nm}_mid{var + 1}",
                          (lambda r=ridge, var=var: _with(cfgname, roof_piece, "mid", r, var=var)),
                          {"kind": "roof_slice", "ridge": ridge, "span": 3, "part": "mid", "eave_z": 0, "variant": var}))
        if valley:
            for r in range(4):
                P.append((f"roof_valley_{r}", (lambda r=r: _with(cfgname, roof_piece, "valley", rot=r)),
                          {"kind": "roof_valley", "cells": [3, 3], "view": r,
                           "note": "L join: ridge-Y wing ends at +Y, ridge-X wing enters from +X, turned by view*90deg CCW"}))
                P.append((f"roof_inner_{r}", (lambda r=r: _with(cfgname, roof_piece, "inner", rot=r)),
                          {"kind": "roof_inner_corner", "view": r,
                           "note": "L inner-corner eave: union of both wings' slopes over one corner, anchored on the near-end cell"}))
    return P


def common_subset():
    _use("common")
    return district_subset("common", valley=True)


def slum_subset():
    _use("slum")
    return district_subset("slum", ridges=("y",))


def wealthy_subset():
    _use("wealthy")
    P = district_subset("wealthy", ridges=("y", "x"))
    P.append(("roof_y3_dormer", lambda: _with("wealthy", roof_piece, "mid", "y", dormer=1), {"kind": "roof_slice", "dormer": True}))
    P.append(("roof_x3_dormer", lambda: _with("wealthy", roof_piece, "mid", "x", dormer=-1), {"kind": "roof_slice", "dormer": True}))
    return P


def civic_subset():
    _use("civic")
    P = district_subset("civic", ridges=("y",))
    for f, face in (("L", "-y"), ("R", "+x")):
        P.append((f"buttress_{f}", (lambda face=face: _with("civic", buttress, face)), {"kind": "edge", "facing": f}))
    return P


def castle_subset():
    _use("castle")
    P = district_subset("castle", roofs=False)
    P += [("roof_flat", lambda: _with("castle", roof_flat), {"kind": "cell"}),
          ("tower_body", lambda: _with("castle", tower_body), {"kind": "cell", "cells": [3, 3]}),
          ("tower_cap", lambda: _with("castle", tower_cap), {"kind": "cell", "cells": [4, 4]})]
    return P


def farm_subset():
    _use("farm")
    P = district_subset("farm", ridges=("y",))
    seen = {q[0] for q in P}
    for p in district_subset("farm", prefix="barn_", cfgname="barn", interiors=False, ridges=("y",)):
        if p[0] not in seen:
            P.append(p)
    return P


SHEETS = {"common": common_subset, "slum": slum_subset, "wealthy": wealthy_subset, "civic": civic_subset,
          "castle": castle_subset, "farm": farm_subset}
