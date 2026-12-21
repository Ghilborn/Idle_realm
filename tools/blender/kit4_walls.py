"""Kit v4 wall, floor and stair sheets (docs/art/building_kit_v4.md): the 3D walls of wall3d.py cut into kit pieces with
the kit v3 ids, anchors and facings, so a sheet can stand in for a kit v3 walls_<set> sheet once the owner approves.

    python tools/blender/kit4_walls.py -- <out_dir> --style=stone [--samples=48] [--only=id,id] [--nofx]
    python tools/blender/kit4_walls.py -- <out_dir> --floors          (sheet floors4: one cell of each floor, kit4_floor3d)
    python tools/blender/kit4_walls.py -- <out_dir> --stairs          (sheet stairs4: 3 cells x 4 directions x wood/stone)
    python tools/blender/kit4_walls.py -- <out_dir> --stairs-l        (sheet stairs4_l: L stairs, 3 cells x 4 x 2 turns x 2)
    python tools/blender/kit4_walls.py -- <out_dir> --addons --style=<style>   (sheet addons4_<style>: porches,
                                         balconies, jetties and lean-tos: tools/blender/addon3d.py)

Sheets: walls4_<style>, floors4, stairs4 (+ _shadow and _glow twins), art scale 2.0 like kit v3.

Pieces (per style; L = wall along x facing -y, R = wall along y facing +x; anchor = the edge midpoint at the piece's
base z, which is 0 for ground pieces and the storey base for upper pieces):
    plinth_L/R, plinth_corner           0 .. ground floor level (stone styles: their own stone; others fieldstone)
    wall_plain_L/R, wall_plain2_L/R, wall_window_L/R, wall_door_closed_L/R, wall_door_open_L/R
                                         ground floor level .. ground storey top
    upper_plain_L/R, upper_window_L/R    one storey, anchored at its base
    post_outer                           the outer corner where an L and an R wall meet (vertex piece)
    interior_plain_L/R, interior_window_L/R, interior_door_L/R
                                         the far walls of a room seen from inside (their inner faces)
    stub_plain_L/R, stub_window_L/R, stub_door_L/R
                                         the near walls cut low (cut-away view), 24 sheet px above the floor
Each edge piece is cut out of a three-cell run of the same wall (its neighbours plain), so stones and bricks cross the
cell edges the way a real wall does; patterns repeat every cell, so pieces meet.
"""
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
# owner 2026-12-20 ("Move to 1/168"): the kit is voxelised on a 1/168 unit lattice (kit3_pieces.GV = DV2 / div);
# set KIT3_GV_DIV=3 for the old 1/66
os.environ.setdefault("KIT3_GV_DIV", str(168.0 / 22.0))
import bpy  # noqa: E402
import kit3_render as KR  # noqa: E402
import kit3_pieces as P  # noqa: E402
import kit3_roofset as RS  # noqa: E402
import kit4_solid as KS  # noqa: E402
import wall3d as W  # noqa: E402

STUB = 24 / 78.3837
VOXEL = bool(os.environ.get("K4_VOXEL"))      # render voxelised (kit4_voxel) instead of the smooth 3D solids
WIN = dict(kind="window", s0=-0.26, s1=0.26, z0=0.98, z1=1.76)
DOOR = dict(kind="door", s0=-W.DOOR_W / 2, s1=W.DOOR_W / 2, z0=W.PL, z1=W.PL + W.DOOR_H)


def ground_z0(style):
    return W.PL


def run(style, facing, openings, z0, z1, seed=3.0, inner=False, lit=True, cap=False):
    """A three-cell run of wall centred on the origin edge: L along x (face -y), R along y (face +x).
    inner: the wall turned round (its inner face toward the camera: a room's far wall)."""
    if facing == "L":
        A, U, N = (-1.5, 0, 0), (1, 0, 0), (0, -1, 0)
        if inner:
            A, U, N = (1.5, 0, 0), (-1, 0, 0), (0, 1, 0)
    else:
        A, U, N = (0, -1.5, 0), (0, 1, 0), (1, 0, 0)
        if inner:
            A, U, N = (0, 1.5, 0), (0, -1, 0), (-1, 0, 0)
    ops = [dict(o, s0=o["s0"] + 1.5, s1=o["s1"] + 1.5) for o in openings]
    if inner:
        ops = [dict(o, s0=3.0 - o["s1"], s1=3.0 - o["s0"]) for o in ops]
    part = W.wall(style, A, U, N, 3.0, z0, z1, ops, (0.0, 0.0), seed=seed, lit=lit,
                  log_phase=0.0 if facing == "L" else 0.5, steps=not inner)
    if cap:    # cut-away stub: a dark section on the cut top, as kit v3
        T = W.STYLES[style]["T"]
        wf = W.WF(A, U, N)
        holes = W.holes_of(ops)
        for (p, q) in W.split_interval(0.0, 3.0, z1 - 0.01, z1 + 0.01, holes):
            part.solids.append(wf.blk(p, q, z1, z1 + 0.012, -T / 2 - 0.004, T / 2 + 0.004, W.srgb_lin("#2a2019"),
                                      0, 1.0, bev=0.0))
    return part


def plinth_run(style, facing, seed=3.0):
    st = W.STYLES[style]
    A, U, N = ((-1.5, 0, 0), (1, 0, 0), (0, -1, 0)) if facing == "L" else ((0, -1.5, 0), (0, 1, 0), (1, 0, 0))
    part = W.Part()
    if st.get("plinth"):
        W.plinth(W.WF(A, U, N), "fieldstone", 3.0, 0.0, W.PL, st["T"], (0.0, 0.0), part, seed)
    else:
        part.add(W.wall(style, A, U, N, 3.0, 0.0, W.PL, [], (0.0, 0.0), seed=seed + 7))
    return part


def corner(style, z0, z1, seed=3.0, plinth=False):
    """The outer corner at the origin: an L wall coming from -x and an R wall going to +y."""
    st = W.STYLES[style]
    T = st["T"]
    part = W.Part()
    if plinth and st.get("plinth"):
        W.plinth(W.WF((-1.5, 0, 0), (1, 0, 0), (0, -1, 0)), "fieldstone", 1.5, 0.0, W.PL, T, (0.0, T / 2 + 0.03), part, seed)
        W.plinth(W.WF((0, 0, 0), (0, 1, 0), (1, 0, 0)), "fieldstone", 1.5, 0.0, W.PL, T, (-(T / 2 + 0.03), 0.0), part, seed)
        return part
    part.add(W.wall(style, (-1.5, 0, 0), (1, 0, 0), (0, -1, 0), 1.5, z0, z1, [], (0.0, T / 2), seed=seed))
    part.add(W.wall(style, (0, 0, 0), (0, 1, 0), (1, 0, 0), 1.5, z0, z1, [], (-T / 2, 0.0), seed=seed, log_phase=0.5))
    return part


def corner_inner(style, z0, z1, seed=3.0, plinth=False):
    """The inside corner at the origin (an L building's, facing the camera): an L wall going to +x from it (butting
    against the other) and an R wall coming from -y into it (running on over the corner); wall3d bonds their courses."""
    st = W.STYLES[style]
    T = st["T"]
    part = W.Part()
    if plinth:
        if st.get("plinth"):
            e = T / 2 + 0.03
            W.plinth(W.WF((0, 0, 0), (1, 0, 0), (0, -1, 0)), "fieldstone", 1.5, 0.0, W.PL, T, (-e, 0.0), part, seed)
            W.plinth(W.WF((0, -1.0, 0), (0, 1, 0), (1, 0, 0)), "fieldstone", 1.0, 0.0, W.PL, T, (0.0, e), part, seed)
            return part
        seed = seed + 7
    # (both runs keep the edge pieces' phase: a cell edge at a whole number along the run, as in a three-cell run; the
    # R run starting at -1.5 put the vertex half a cell out and its boards and stones did not meet the edge pieces')
    part.add(W.wall(style, (0, 0, 0), (1, 0, 0), (0, -1, 0), 1.5, z0, z1, [], (-T / 2, 0.0), seed=seed))
    part.add(W.wall(style, (0, -1.0, 0), (0, 1, 0), (1, 0, 0), 1.0, z0, z1, [], (0.0, T / 2), seed=seed, log_phase=0.5))
    return part


def jobs(style):
    """(pid, builder, own rect, base z, kind)."""
    st = W.STYLES[style]
    T = st["T"]
    zg = ground_z0(style)
    J = []
    edge = {"L": (-0.5, 0.5, -0.65, 0.65), "R": (-0.65, 0.65, -0.5, 0.5)}
    for f in ("L", "R"):
        r = edge[f]
        J.append((f"plinth_{f}", lambda f=f: plinth_run(style, f), r, 0.0, "edge"))
        J.append((f"wall_plain_{f}", lambda f=f: run(style, f, [], zg, W.TOP, seed=3.0), r, 0.0, "edge"))
        # (one stone or brick pattern for every piece of a style, so any two pieces side by side meet seamlessly)
        J.append((f"wall_plain2_{f}", lambda f=f: run(style, f, [], zg, W.TOP, seed=3.0), r, 0.0, "edge"))
        J.append((f"wall_window_{f}", lambda f=f: run(style, f, [WIN], zg, W.TOP), r, 0.0, "edge"))
        # (the game lays no plinth stones across a doorway: the door pieces bring their own, under the step)
        J.append((f"wall_door_closed_{f}", lambda f=f: run(style, f, [DOOR], zg, W.TOP).add(plinth_run(style, f)), r, 0.0,
                  "edge"))
        J.append((f"wall_door_open_{f}", lambda f=f: run(style, f, [dict(DOOR, kind="door_open")], zg, W.TOP).add(
            plinth_run(style, f)), r, 0.0, "edge"))
        J.append((f"upper_plain_{f}", lambda f=f: run(style, f, [], W.TOP, W.TOP + W.STOREY, seed=5.0), r, W.TOP, "edge"))
        up_win = dict(kind="window", s0=-0.25, s1=0.25, z0=W.TOP + 0.74, z1=W.TOP + 1.46)
        J.append((f"upper_window_{f}", lambda f=f, w=up_win: run(style, f, [w], W.TOP, W.TOP + W.STOREY, seed=5.0), r, W.TOP,
                  "edge"))
        J.append((f"interior_plain_{f}", lambda f=f: run(style, f, [], zg, W.TOP, inner=True), r, 0.0, "edge"))
        J.append((f"interior_window_{f}", lambda f=f: run(style, f, [WIN], zg, W.TOP, inner=True, lit=False), r, 0.0, "edge"))
        J.append((f"interior_door_{f}", lambda f=f: run(style, f, [DOOR], zg, W.TOP, inner=True), r, 0.0, "edge"))
        stub_win = dict(WIN, z0=min(WIN["z0"], zg + STUB))
        J.append((f"stub_plain_{f}", lambda f=f: run(style, f, [], zg, zg + STUB, cap=True), r, 0.0, "edge"))
        J.append((f"stub_window_{f}", lambda f=f: run(style, f, [], zg, zg + STUB, cap=True), r, 0.0, "edge"))
        J.append((f"stub_door_{f}", lambda f=f: run(style, f, [dict(DOOR, kind="door_open", z1=zg + STUB + 0.01)], zg,
                                                     zg + STUB, cap=True), r, 0.0, "edge"))
    c = (-T / 2 - 0.12, T / 2 + 0.12, -T / 2 - 0.12, T / 2 + 0.12)
    J.append(("post_outer", lambda: corner(style, zg, W.TOP), c, 0.0, "vertex"))
    J.append(("post_outer_upper", lambda: corner(style, W.TOP, W.TOP + W.STOREY, seed=5.0), c, W.TOP, "vertex"))
    J.append(("plinth_corner", lambda: corner(style, 0, W.PL, plinth=True), c, 0.0, "vertex"))
    # an L building's inside corner (owner 2026-12-19): drawn after the two edge pieces beside it
    ci = c
    J.append(("post_inner", lambda: corner_inner(style, zg, W.TOP), ci, 0.0, "vertex"))
    J.append(("post_inner_upper", lambda: corner_inner(style, W.TOP, W.TOP + W.STOREY, seed=5.0), ci, W.TOP, "vertex"))
    J.append(("plinth_corner_inner", lambda: corner_inner(style, 0, W.PL, plinth=True), ci, 0.0, "vertex"))
    return J


FLAT_N = 5     # the calibration flat roof is FLAT_N x FLAT_N cells (the plain deck cell two cells from any parapet)


def flat_jobs(style):
    """Sheet roofs_flat_<style> (all pieces anchored at the storey top, W.TOP):
        flat_deck, flat_deck_<sides>      one cell of paving; <sides> (ny, px, py, nx, and corners like ny_px) name the
                                          parapets beside it, which only cast their shadows on it
        parapet_L, parapet_R              the front runs (along x facing -y, along y facing +x): outer face, coping,
                                          cornice; anchored at the edge midpoint like the walls
        parapet_back_L, parapet_back_R    the back runs (the far +y and -x edges): their inner face over the deck
        pier_front, pier_left, pier_right, pier_back
                                          the corner piers (vertex pieces) at +x-y, -x-y, +x+y, -x+y"""
    import flat3d as F

    cache = {}
    h = FLAT_N / 2.0
    e = h - 0.5
    # plain, by the back (py) and by the left (nx) parapet; none in a corner cell (the pier, drawn last, would cover
    # the open lid)
    hatch_cells = ((0.0, 0.0), (0.0, e), (-e, 0.0))

    def roof(key=""):
        if key not in cache:
            hs = [(cx, cy, key) for (cx, cy) in hatch_cells] if key else []
            cache[key] = F.flat_roof(style, FLAT_N, hatches=hs)
        return cache[key]

    def pick(vis, key=""):
        r = roof(key)
        a, b = W.Part(), W.Part()
        for k, p in r.items():
            (a if k in vis else b).add(p)
        return a, b

    T = W.STYLES[style]["T"]

    def back_cut(r, nx, py):
        """A cell by a back parapet stops at its inner face: the back parapets are drawn before the deck (so what
        stands on the deck in front of them, a hatch lid, is drawn over them), and the paving under them would
        otherwise be drawn over their foot."""
        x0, x1, y0, y1 = r
        return (x0 + (T / 2 if nx else 0.0), x1, y0, y1 - (T / 2 if py else 0.0))

    J = []
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            sides = ([("ny" if sy < 0 else "py")] if sy else []) + ([("px" if sx > 0 else "nx")] if sx else [])
            pid = "flat_deck" + "".join("_" + s for s in sides)
            cx, cy = sx * (h - 0.5), sy * (h - 0.5)
            own = back_cut((cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5), sx < 0, sy > 0)
            if sx and sy:     # a corner cell: not the paving under the pier (it only showed as a dark rim at its foot)
                p = F.PIER_W / 2 - 0.03
                own = _rects_sub([own], (sx * h - p, sx * h + p, sy * h - p, sy * h + p))
            J.append((pid, lambda: pick({"deck"}), own, W.TOP, "cell", (cx, cy)))
    # roof hatches (an opening with a stair down and the lid open): flat_hatch_<y|x>[_py|_nx], the stair running
    # along y (top at the far +y edge) or x (top at the far -x edge)
    for ax in ("y", "x"):
        for (cx, cy) in hatch_cells:
            sides = (["py"] if cy > 0 else []) + (["nx"] if cx < 0 else [])
            pid = f"flat_hatch_{ax}" + "".join("_" + s_ for s_ in sides)
            own = back_cut((cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5), cx < 0, cy > 0)
            J.append((pid, lambda ax=ax: pick({"deck"}, ax), own, W.TOP, "cell", (cx, cy)))
    band = 0.75
    for pid, key, (cx, cy), facing in (("parapet_L", "par_ny", (0.0, -h), "L"), ("parapet_R", "par_px", (h, 0.0), "R"),
                                       ("parapet_back_L", "par_py", (0.0, h), "L"),
                                       ("parapet_back_R", "par_nx", (-h, 0.0), "R")):
        if facing == "L":
            own = (cx - 0.5, cx + 0.5, cy - band, cy + band)
        else:
            own = (cx - band, cx + band, cy - 0.5, cy + 0.5)
        J.append((pid, lambda key=key: pick({key}), own, W.TOP, "edge", (cx, cy)))
    # an L roof's inside corner: the two front runs meeting (drawn after both), cut from a roof of its own
    def inner_corner():
        a, b = W.Part(), W.Part()
        F.parapet(style, (0, 0, 0), (1, 0, 0), (0, -1, 0), 2.0, W.TOP, a, seed=7.0, inner_start=True)
        F.parapet(style, (0, -2, 0), (0, 1, 0), (1, 0, 0), 2.0, W.TOP, a, seed=8.0)
        F.deck(style, -2.0, 0.0, -2.0, 0.0, W.TOP, b)
        F.deck(style, -2.0, 2.0, 0.0, 2.0, W.TOP, b)
        return a, b
    qi = W.STYLES[style]["T"] / 2 + 0.12
    J.append(("parapet_inner", inner_corner, (-qi, qi, -qi, qi), W.TOP, "vertex", (0.0, 0.0)))
    q = F.PIER_W / 2 + 0.12
    for pid, (cx, cy) in (("pier_front", (h, -h)), ("pier_left", (-h, -h)), ("pier_right", (h, h)), ("pier_back", (-h, h))):
        J.append((pid, lambda: pick({"piers", "par_ny", "par_px", "par_py", "par_nx"}), (cx - q, cx + q, cy - q, cy + q),
                  W.TOP, "vertex", (cx, cy)))
    return J


def floor_jobs():
    """The kit v4 floors (owner 2026-12-19: planks and terracotta tiles, "far more 3d"; 2026-12-20: flagstones of many
    sizes too): height fields on the voxel lattice (kit4_floor3d), drawn as voxels whether or not K4_VOXEL is set."""
    import kit4_floor3d as F3D
    J = []
    for k in ("planks", "tiles", "flagstone", "flagstone2", "flagstone3"):
        # (the flagstone's cell edges cross stones: its piece reaches past them, so neighbouring sprites overlap;
        # flagstone2 and 3 are variants that fit flagstone and each other at every edge: mix them by cell)
        q = 0.5 + (1.5 * F3D.GV if k.startswith("flagstone") else 0.0)
        J.append((f"floor_{k}", lambda k=k: F3D.FloorPart(k), (-q, q, -q, q), 0.0, "cell"))
    return J


def stair_jobs():
    """Stairs climbing one storey over 3 cells; piece = one cell (bottom, mid, top) of the flight, anchored at the cell
    centre at the storey base. Directions: the way the stair climbs (+x, -x, +y, -y)."""
    J = []
    for kind in ("wood", "stone"):
        for (dn, d) in (("px", (1, 0)), ("nx", (-1, 0)), ("py", (0, 1)), ("ny", (0, -1))):
          for ncell, names in ((3, ("bottom", "mid", "top")), (2, ("2bottom", "2top"))):   # (a short flight: 2 cells)
            for ci, part in enumerate(names):
                def b(kind=kind, d=d, ncell=ncell):
                    p = W.Part()
                    # the flight runs from the foot edge of cell 0 to the far edge of its last cell; cell 0 at origin
                    foot = (-0.5 * d[0], -0.5 * d[1])
                    W.stair(foot[0], foot[1], d, 0.0, W.STOREY, float(ncell), p, kind=kind, width=0.84)
                    return p
                cx, cy = ci * d[0], ci * d[1]
                # The cell borders fall on risers (4 steps a cell). Cutting there leaves a riser on the cut, where it
                # renders as a black cap; so each piece's cut is moved a little toward the foot, keeping the riser
                # whole in the higher piece. The foot of the bottom piece and the head of the top piece reach out
                # past the flight, so its ends are real faces too.
                sh = 0.02
                x0, x1 = cx - 0.5 - sh * d[0], cx + 0.5 - sh * d[0]
                y0, y1 = cy - 0.5 - sh * d[1], cy + 0.5 - sh * d[1]
                for end, sg in (("bottom", -1), ("top", 1)):
                    if part.lstrip("2") == end:
                        if d[0]:
                            x0, x1 = (x0 + min(0, sg * d[0]) * 0.5, x1 + max(0, sg * d[0]) * 0.5)
                        else:
                            y0, y1 = (y0 + min(0, sg * d[1]) * 0.5, y1 + max(0, sg * d[1]) * 0.5)
                own = (x0, x1, y0, y1)
                J.append((f"stair_{kind}_{dn}_{part}", b, own, 0.0, "cell", (cx, cy)))
    return J


def stair_l_jobs():
    """L stairs (sheet stairs4_l): the foot cell (centred on the origin, climbing d), the turn cell (at d) and the head
    cell (at d + t), for the four directions d, both turns (l: t is d turned left, r: right) and wood / stone. Each cut
    sits a little toward the foot, keeping the riser on the cell border whole in the higher piece (as stairs4); the foot
    and head pieces reach out past the flight's ends."""
    J = []
    sh = 0.02
    for kind in ("wood", "stone"):
        for (dn, d) in (("px", (1, 0)), ("nx", (-1, 0)), ("py", (0, 1)), ("ny", (0, -1))):
            for (tn, t) in (("l", (-d[1], d[0])), ("r", (d[1], -d[0]))):
                def b(kind=kind, d=d, t=t):
                    p = W.Part()
                    W.stair_l(d, t, 0.0, W.STOREY, p, kind=kind)
                    return p
                # (u, v) rects of the three cells in the stair's own frame, then into the world
                parts = (("foot", (0, 0), (-1.0, 0.5 - sh, -0.5, 0.5)),
                         ("turn", (1, 0), (0.5 - sh, 1.5, -0.5, 0.5 - sh)),
                         ("head", (1, 1), (0.5, 1.5, 0.5 - sh, 2.0)))
                for (part, (cu, cv), (u0, u1, v0, v1)) in parts:
                    xs = [u * d[0] + v * t[0] for u in (u0, u1) for v in (v0, v1)]
                    ys = [u * d[1] + v * t[1] for u in (u0, u1) for v in (v0, v1)]
                    own = (min(xs), max(xs), min(ys), max(ys))
                    cx, cy = cu * d[0] + cv * t[0], cu * d[1] + cv * t[1]
                    J.append((f"stairL_{kind}_{dn}_{tn}_{part}", b, own, 0.0, "cell", (cx, cy)))
    return J


SIGN_FACE = -0.10    # the signs are rendered on the thinnest wall's face (timber, T 0.20); the game moves them out by the
#                     rest of a thicker wall's half thickness (kit4 "sign_out" in data/building_kit.json)
SKIP_SIGNS = ("enchanter",)    # (owner 2026-12-19: no enchanter building)


class _Pts:
    def __init__(self, points):
        self.points, self.solids, self.sheets, self.glow, self.clip_z = points, [], [], [], None


def sign_part(name, facing):
    """A shop sign (tools/blender/signs) as surface points for kit4_voxel, its bracket's back on the wall face at
    SIGN_FACE; L on a wall along x facing -y, R turned onto a wall along y facing +x. The wall itself is context."""
    sys.path.append(os.path.join(HERE, "signs"))
    import sign_designs as SD
    import sign_parts as SP
    B = SP.Build()
    SD.SIGNS[name](B)
    bm = B.bm
    col = bm.faces.layers.float_color["Col"]
    step = P.GV / 2.5
    pts, cols = [], []
    for tri in bm.calc_loop_triangles():
        a, b, c = (np.array(l.vert.co[:]) for l in tri)
        n = max(1, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / step)))
        rgb = tuple(tri[0].face[col][:3])
        for i in range(n + 1):
            for j in range(n + 1 - i):
                pts.append(a + (b - a) * (i / n) + (c - a) * (j / n))
                cols.append(rgb)
    ob = B.object("_sign_tmp")      # (frees the bmesh)
    if ob is not None:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    pts = np.array(pts)
    cols = np.array(cols)
    pts[:, 1] += SIGN_FACE
    k = pts[:, 1] <= SIGN_FACE + 0.002          # (the bracket's plate set into the wall is not drawn)
    pts, cols = pts[k], cols[k]
    if facing == "R":
        pts = np.stack([-pts[:, 1], pts[:, 0], pts[:, 2]], 1)
    return _Pts([(pts, cols)])


def sign_jobs():
    sys.path.append(os.path.join(HERE, "signs"))
    import sign_designs as SD
    own = {"L": (-0.5, 0.5, -1.3, 0.3), "R": (-0.3, 1.3, -0.5, 0.5)}
    J = []
    for name in SD.SIGNS:
        if name in SKIP_SIGNS:
            continue
        for f in ("L", "R"):
            J.append((f"sign_{name}_{f}", lambda n=name, f=f: (sign_part(n, f), run("timber", f, [], ground_z0("timber"), W.TOP)),
                      own[f], 0.0, "edge", (0.0, 0.0)))
    return J


def render_piece(scene, pid, builder, own, base_z, kind, centre=(0.0, 0.0), samples=48, tmp="", fx=True):
    t0 = time.time()
    part = builder()
    ctx_part = None
    if isinstance(part, tuple):        # (the piece's part, a part that is only context: unseen, casting shadows)
        part, ctx_part = part
    cx, cy = centre
    off = (-cx, -cy, -base_z)
    big = (-6.0, 6.0, -6.0, 6.0)
    own_r = list(own) if isinstance(own, list) else [own]      # (a list: the union of several rects)
    ctx_r = [big]
    for r in own_r:
        ctx_r = _rects_sub(ctx_r, r)
    objs, lo_hi = [], []
    if VOXEL or hasattr(part, "field"):
        # voxelised (kit4_voxel): the piece and its context on the kit v3 lattice, drawn as kit3 voxels
        import kit4_voxel as KV
        rects = [(r[0] - cx, r[1] - cx, r[2] - cy, r[3] - cy) for r in own_r]
        if hasattr(part, "field"):      # (a part that is its own voxel field: the kit4_floor3d floors)
            F = part.field(rects, off)
        else:
            F = KV.to_field([part], [ctx_part] if ctx_part is not None else [], rects, offset=off, seed=abs(hash(pid)) % 97)
        if F is not None:
            objs, _nf = KR.make_objects(F)
            for ob in objs:
                if ob.pass_index != 1:
                    ob.visible_camera = False
            cut = KV.cut_object(F)
            if cut is not None:
                objs.append(cut)
            ho = KV.hold_object([part], own_r, off)
            if ho is not None:
                objs.append(ho)
            b = F.bounds([1])
            if b is not None:
                lo_hi.append(b)
    smooth = () if (VOXEL or hasattr(part, "field")) else ((part.solids, part.sheets, False), (part.glow, [], True))
    for (solids, sheets, glow) in smooth:
        if not solids and not sheets:
            continue
        bm = KS.to_bmesh(solids, sheets)
        for rects, lab, vis in ((own_r, 1, True), (ctx_r, 2, False)):
            c = KS.clip(bm, rects)
            import bmesh
            bmesh.ops.translate(c, verts=list(c.verts), vec=off)
            if lab == 1 and len(c.verts):
                co = np.array([v.co[:] for v in c.verts])
                lo_hi.append((co.min(0), co.max(0)))
            ob = KS.to_object(c, f"{pid}_{lab}_{int(glow)}", lab, vis, glow=glow)
            c.free()
            if ob is not None:
                objs.append(ob)
        bm.free()
    if ctx_part is not None and (ctx_part.solids or ctx_part.sheets):
        import bmesh
        bm = KS.to_bmesh(ctx_part.solids, ctx_part.sheets)
        bmesh.ops.translate(bm, verts=list(bm.verts), vec=off)
        ob = KS.to_object(bm, f"{pid}_ctx", 2, False)
        bm.free()
        if ob is not None:
            objs.append(ob)
    if not lo_hi:
        KR.clear(objs, [])
        return None
    lo = np.min([b[0] for b in lo_hi], 0)
    hi = np.max([b[1] for b in lo_hi], 0)
    shift = -base_z
    # cell pieces (floors, stairs) sit on the ground plane itself: keep the bounce and catcher planes just below
    low = 0.06 if kind == "cell" else 0.0
    if hasattr(part, "field"):
        low = 0.11         # (the kit4_floor3d floors' gaps and joints go 7 px down)
    if pid.startswith(("flat_", "parapet_", "pier_")):
        low = 0.14         # a flat roof's pieces reach below the deck (slabs, cornice, pier foot): keep the planes under them
    if pid.startswith("flat_hatch"):
        low = 1.7          # (and a hatch's shaft goes a storey's worth down)
    KR.RIG["bounce"].location.z = shift - low
    KR.RIG["ground"].location.z = shift - low
    win = KR.win_of(KR.corners(lo, hi))
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = True, False
    KR.window(scene, win)
    scene.cycles.samples = samples
    img, dt = KR.rnd(scene, tmp, seed=abs(hash(pid)) % 1000, tag=pid)
    out_fx = {}
    if fx:
        try:
            out_fx = RS._fx(scene, objs, (lo, hi), shift, win, tmp, pid, glow=any(o.get("glow") for o in objs))
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"FX ERROR {pid}: {e}", flush=True)
    KR.clear(objs, [])
    r = KR.trim(img, win)
    print(f"  {pid}: build+render {time.time() - t0:.1f}s (render {dt:.1f})", flush=True)
    if r is None:
        return None
    return r[0], r[1], out_fx


def _rects_sub(rs, e):
    out = []
    for r in rs:
        x0, x1, y0, y1 = r
        ex0, ex1, ey0, ey1 = max(e[0], x0), min(e[1], x1), max(e[2], y0), min(e[3], y1)
        if ex0 >= ex1 or ey0 >= ey1:
            out.append(r)
            continue
        if ey0 > y0:
            out.append((x0, x1, y0, ey0))
        if ey1 < y1:
            out.append((x0, x1, ey1, y1))
        if ex0 > x0:
            out.append((x0, ex0, ey0, ey1))
        if ex1 < x1:
            out.append((ex1, x1, ey0, ey1))
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples = int(o.get("samples", 48))
    only = set(o["only"].split(",")) if "only" in o else None
    os.makedirs(out_dir, exist_ok=True)
    work = os.path.join(os.path.normpath(os.path.join(HERE, "..", "..")), "build", "kit4_work")
    os.makedirs(work, exist_ok=True)
    if "signs" in o:
        sheet, J = "signs4", sign_jobs()
    elif "fort" in o:
        import fort3d as FT
        sheet, J = "fort4", [(pid, lambda pid=pid: FT.build(pid), (-3.5, 3.5, -3.5, 3.5), 0.0, FT.kind_of(pid), (0.0, 0.0))
                             for pid in FT.PIECES]
    elif "chimneys" in o:
        import chimney3d as CH
        sheet, J = "chimneys4", [(cid, lambda v=v: CH.chimney(v), (-0.7, 0.7, -0.7, 0.7), 0.0, "cell", (0.0, 0.0))
                                 for v, cid in enumerate(("chimney", "chimney2", "chimney3"))]
    elif "addons" in o:
        import addon3d as AD
        style = o.get("style", "timber")
        zg = ground_z0(style)

        def add_b(pid, style=style, zg=zg):
            f = pid[-1]
            part, _own = AD.piece(style, pid)
            ctx = run(style, f, [], zg, W.TOP).add(run(style, f, [], W.TOP, W.TOP + W.STOREY, seed=5.0))
            return part, ctx
        def add_c(style=style, zg=zg):
            return AD.jetty_corner(style), corner(style, zg, W.TOP).add(corner(style, W.TOP, W.TOP + W.STOREY, seed=5.0))
        T4 = W.STYLES[style]["T"]
        cq = T4 / 2 + 0.3
        sheet, J = f"addons4_{style}", ([(pid, lambda pid=pid: add_b(pid), AD.own_of(pid), 0.0, "edge", (0.0, 0.0))
                                         for pid in AD.IDS]
                                        + [("jetty_corner", add_c, (-cq, cq, -cq, cq), 0.0, "vertex", (0.0, 0.0))])
    elif "floors" in o:
        sheet, J = "floors4", [j + ((0.0, 0.0),) for j in floor_jobs()]
    elif "stairs-l" in o:
        sheet, J = "stairs4_l", stair_l_jobs()
    elif "flat" in o:
        style = o.get("style", "stone")
        sheet, J = f"roofs_flat_{style}", flat_jobs(style)
    elif "stairs" in o:
        sheet, J = "stairs4", stair_jobs()
    else:
        style = o.get("style", "timber")
        sheet, J = f"walls4_{style}", [j + ((0.0, 0.0),) for j in jobs(style)]
    scene = KR.setup(samples)
    tmp = os.path.join(work, f"_{sheet}_tmp.png")
    crops, glows, shadows = [], [], []
    t0 = time.time()
    for (pid, builder, own, base_z, kind, centre) in J:
        if only and pid not in only:
            continue
        try:
            r = render_piece(scene, pid, builder, own, base_z, kind, centre, samples, tmp, fx="nofx" not in o)
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"PIECE ERROR {pid}: {e}", flush=True)
            continue
        if r is None:
            print(f"EMPTY {pid}", flush=True)
            continue
        img, anc, fx = r
        meta = {"kind": kind}
        if kind == "edge":
            meta["facing"] = pid.rsplit("_", 1)[-1]
        if fx.get("shadow"):
            sh = fx["shadow"]
            shadows.append((pid + "_ground", sh[0], sh[1], {"kind": kind, "of": pid, "blend": "multiply", "ground": True,
                                                            "ground_z": fx["ground_z"]}))
            meta["shadow"] = True
        if fx.get("glow"):
            glows.append((pid + "_glow", fx["glow"][0], fx["glow"][1], {"kind": kind, "overlay": True, "of": pid}))
            meta["lit"] = True
        crops.append((pid, img, anc, meta))
    if os.path.exists(tmp):
        os.remove(tmp)
    if "merge" in o:
        done = {c[0] for c in crops}
        crops += KR.load_sheet(out_dir, sheet, skip=done)
        glows += KR.load_sheet(out_dir, sheet + "_glow", skip={d + "_glow" for d in done})
        shadows += KR.load_sheet(out_dir, sheet + "_shadow", half=True, skip={d + "_ground" for d in done})
    index, total = KR.pack(crops, sheet, out_dir, [], extra={"kit": 4, "storey_px": round(W.STOREY * 78.3837, 2),
                                                             "plinth_px": round(W.PL * 78.3837, 2)})
    msg = f"saved {sheet}: {len(crops)} pieces, pages {index['pages']}, {total} sheet px"
    if glows:
        KR.pack(glows, sheet + "_glow", out_dir, extra={"overlay": "additive, night and interiors", "of_sheet": sheet,
                                                        "encoding": "dst += rgb * a"})
    if shadows:
        KR.pack(shadows, sheet + "_shadow", out_dir, extra={"of_sheet": sheet, "blend": "multiply",
                                                            "encoding": "factor = mix(vec3(1), rgb, a)",
                                                            "ground_shift": KR.ground_shift(), "scale": 1.0})
    print(msg + f", Time {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
