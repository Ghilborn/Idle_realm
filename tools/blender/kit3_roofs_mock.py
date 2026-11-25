"""Tier-1 mock-up of new roof families (owner: "no two long parallel roof sections"), whole buildings built from the
kit v3 wall pieces and kit v3 slate roof builders, lit by the kit v3 Cycles rig, rendered at 1:1 phone pixels.

    blender -b --python tools/blender/kit3_roofs_mock.py -- render <work_dir> [--only=today_rect,A_L] [--samples=12]
                                                               [--gv=33] [--scale=1]
    blender -b --python tools/blender/kit3_roofs_mock.py -- montage <work_dir> <out.png>

Families (all: exactly one dominant ridge, everything else shorter, lower and perpendicular or a lean-to):
  today  the current kit: parallel gable rows (kit span split), one slab per part
  A      one steep full-width gable + dormers; wings are lower cross gables dying into the main slope
  B      single ridge with half-hipped (jerkinhead) ends; lower fully hipped wings
  C      tall gable block (two storeys) + lean-to (catslide) + smaller cross gable
  D      one ridge + gabled bay over the door, porch roof, octagonal corner turret
Footprints: rect (9x7) and L (10x9: bar 10x5 + front arm 5x4).

Density: --gv=33 (default 44; 33 does not put half cells on the lattice) is 1/44 unit voxels at art scale 1.0 = under 1 screen px per voxel at 1:1, the same pixel
density as A 2.0 (1/66 at scale 2.0 shown at half size) without the memory of a 10x9 building at 1/66.  --gv=66
--scale=2 gives the real thing (needs several GB).
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OPT = {a.split("=")[0].lstrip("-"): (a.split("=")[1] if "=" in a else "1") for a in ARGV if a.startswith("--")}
POS = [a for a in ARGV if not a.startswith("--")]
GVN = int(OPT.get("gv", 44))
ART = float(OPT.get("scale", 1.0))

import numpy as np  # noqa: E402
import kit3_pieces as P  # noqa: E402

# lattice and art scale, before kit3_style / kit3_render read them
P.GV = 1.0 / GVN
P.S2 = ART
P.RZ = 64.0 / math.sqrt(2.0) * math.cos(math.radians(30.0)) * ART
P.RX, P.RY = 32.0 * ART, 16.0 * ART
P.VZ = 1.0 / P.RZ

import kit3_style as ST  # noqa: E402
import kit3_render as KR  # noqa: E402
import common as C  # noqa: E402

D = "common"
M = ST.M
W = ST.W
GV = P.GV
DIM = ST.dims(D)
TOP, PL = DIM["top"], DIM["pl"]
T2 = TOP + (TOP - PL)                  # top of a two-storey wall
EAVE, OVER = 0.45, 0.35                # eave overhang, verge overhang
CAP = 3.0                              # roof rise cap above the eave (units): wide spans get a flatter pitch
TH = 0.16                              # roof slab thickness


# ==============================================================================================================
# Roof heightfield with several hip ends (jerkinhead = hip that starts part way up the gable)
# ==============================================================================================================
_orig_fields = ST._spec_fields


def _fields(sp, X, Y):
    if sp["kind"] != "gable" or not sp.get("hips"):
        return _orig_fields(sp, X, Y)
    valid = (X >= sp["x0"] - 1e-6) & (X <= sp["x1"] + 1e-6) & (Y >= sp["y0"] - 1e-6) & (Y <= sp["y1"] + 1e-6)
    sl = sp["slope"]
    k = math.sqrt(1 + sl * sl)
    if sp["ridge"] == "y":
        a, along, across = np.abs(X - sp["rc"]) + 0 * Y, Y + 0 * X, X + 0 * Y
    else:
        a, along, across = np.abs(Y - sp["rc"]) + 0 * X, X + 0 * Y, Y + 0 * X
    hw = sp["hw"]
    zr = sp["zeave"] + hw * sl
    h = sp["zeave"] + (hw - a) * sl
    s, ed = a * k, hw - a
    line = np.zeros(h.shape, bool)
    al = along
    for (e0, sg, hz, hs) in sp["hips"]:
        dend = (al - e0) * sg
        he = hz + dend * hs
        facet = he < h
        line |= (np.abs(he - h) < 0.05 * sl) & (dend > -0.05)
        h = np.minimum(h, he)
        s = np.where(facet, np.maximum(zr - he, 0) / hs * math.sqrt(1 + hs * hs), s)
        along = np.where(facet, across + 50.0, along)
        ed = np.where(facet, dend, ed)
    return np.where(valid, h, -np.inf), s, along, ed, line, valid


ST._spec_fields = _fields


def rspec(x0, x1, y0, y1, ridge, ze, sl, ends=("g", "g"), ext=(0.0, 0.0), seed=4, T=TH):
    """Roof over the wall rectangle. ends: g gable, h hip, j jerkinhead (half hip), x runs into another roof/wall
    (stops `ext` beyond the wall line)."""
    al0, al1, ac0, ac1 = (x0, x1, y0, y1) if ridge == "x" else (y0, y1, x0, x1)
    rc = (ac0 + ac1) / 2
    hw = (ac1 - ac0) / 2 + EAVE
    zr = ze + hw * sl
    pos, hips, verge = [], [], []
    for idx, e in enumerate(ends):
        sgn = -1 if idx == 0 else 1
        base = al0 if idx == 0 else al1
        name = ("x0" if idx == 0 else "x1") if ridge == "x" else ("y0" if idx == 0 else "y1")
        if e == "g":
            p = base + sgn * OVER
            verge.append(name)
        elif e == "h":
            p = base + sgn * EAVE
            hips.append((p, -sgn, ze, sl))
        elif e == "j":
            p = base + sgn * OVER
            hz = ze + 0.58 * (zr - ze)
            hips.append((p, -sgn, hz, (zr - hz) / 1.0))
            verge.append(name)
        else:
            p = base + sgn * ext[idx]
        pos.append(p)
    if ridge == "x":
        sp = ST.gable_spec(D, pos[0], pos[1], rc - hw, rc + hw, ze, sl, "x", rc, hw, T, verge=tuple(verge), seed=seed)
    else:
        sp = ST.gable_spec(D, rc - hw, rc + hw, pos[0], pos[1], ze, sl, "y", rc, hw, T, verge=tuple(verge), seed=seed)
    sp["hips"] = hips
    sp["zr"] = zr
    return sp


def slope_for(span, smax):
    return min(smax, CAP / (span / 2 + EAVE))


def height_at(specs, x, y):
    best = -9.0
    for sp in specs:
        h = ST._spec_fields(sp, np.array([[x]], np.float64), np.array([[y]], np.float64))[0][0, 0]
        best = max(best, h)
    return best


# ==============================================================================================================
# Building assembly
# ==============================================================================================================
class Bld:
    def __init__(self, cells, door):
        self.cells = cells                  # {(i, j): storeys}
        self.door = door                    # (i, j, k) wall edge of the door (k 0 = -y face, 1 = +x face)
        self.specs = []
        self.extra = []                     # (Vox, dx, dy, dz) parts stamped after the roof
        self.fills = []                     # (x0, x1, y0, y1, z0) wall strips under the roof (dormers)
        self.dormers = []
        self.gwins = []                     # (face, plane, uc, z0)
        self.hero = (0.0, 0.0)
        self.label = ""

    def bounds(self):
        xs = [i for i, j in self.cells]
        ys = [j for i, j in self.cells]
        return min(xs) - 0.5, max(xs) + 2.0, min(ys) - 1.5, max(ys) + 1.5     # ground lot (x0, x1, y0, y1)

    def roof_box(self):
        xs = [i for i, j in self.cells]
        ys = [j for i, j in self.cells]
        return min(xs) - 0.5, max(xs) + 1.5, min(ys) - 0.8, max(ys) + 1.5


_PC = {}


def wall_piece(kind, k, upper=False, variant=0):
    key = (kind, k, upper, variant)
    if key not in _PC:
        S = ST.wall(D, kind, "ext", variant=variant, upper=upper)
        _PC[key] = ST.rot(S, k)
    return _PC[key]


def plinth_piece(k):
    key = ("pl", k)
    if key not in _PC:
        _PC[key] = ST.rot(ST.plinth_edge(D), k)
    return _PC[key]


def edge_list(b):
    """Visible wall edges (-y and +x faces): (i, j, k, storey)."""
    out = []
    for (i, j), n in b.cells.items():
        for s in range(1, n + 1):
            if b.cells.get((i, j - 1), 0) < s:
                out.append((i, j, 0, s))
            if b.cells.get((i + 1, j), 0) < s:
                out.append((i, j, 1, s))
    return out


def edge_xy(i, j, k):
    return (i + 0.5, float(j)) if k == 0 else (i + 1.0, j + 0.5)


def wall_parts(b):
    parts = []
    for (i, j, k, s) in edge_list(b):
        dx, dy = edge_xy(i, j, k)
        if s == 1:
            if (i, j, k) == b.door:
                kind = "door"
            else:
                kind = "window" if (2 * i + j + k + s) % 3 != 2 else "plain"
            parts.append((1, wall_piece(kind, k, False, (i + j) % 3), dx, dy, 0.0))
            parts.append((1, plinth_piece(k), dx, dy, 0.0))
        else:
            kind = "window" if (i + 2 * j + k) % 3 != 1 else "plain"
            parts.append((1, wall_piece(kind, k, True, (i + j) % 3), dx, dy, TOP + (s - 2) * (TOP - PL)))
    return parts


def top_of(n):
    return TOP + (n - 1) * (TOP - PL)


def gable_window(R, face, plane, uc, z0, zr, sl, w=0.42, h=0.58):
    if (zr - (z0 + h)) / sl < w / 2 + 0.08:
        return
    ST.window(R, D, face, plane, uc, z0, w, h, (2, 3), lit=True, seed=31)


def fill_wall(R, b, specs):
    m = M(D, "plaster")
    tone = lambda s: ST.mottle(2)(s.X + s.Y, s.Z, None)  # noqa: E731
    for (i, j, k, s) in edge_list(b):
        z0 = top_of(s)
        if k == 0:
            r = (i, i + 1, j - W, j + W)
        else:
            r = (i + 1 - W, i + 1 + W, j, j + 1)
        ST.fill_under(R, r[0], r[1], r[2], r[3], z0, m, tone)
    for (x0, x1, y0, y1, z0) in b.fills:
        ST.fill_under(R, x0, x1, y0, y1, z0, m, tone)


def add_dormer(b, main, dc, axis, ze_off=0.62):
    """Gabled dormer on the main roof's visible slope. axis 'x': main ridge along x, slope faces -y; 'y': ridge along
    y, slope faces +x."""
    hw = 0.5
    sl = 1.15
    if axis == "x":
        fy = main["y0"] + EAVE + 0.5
        hm = height_at([main], dc, fy)
        ze = hm + ze_off
        spec = ST.gable_spec(D, dc - hw - 0.08, dc + hw + 0.08, fy - W, fy + 2.4, ze, sl, "y", dc, hw + 0.08, 0.14,
                             verge=("y0",), seed=21)
        b.fills += [(dc - hw, dc + hw, fy - W, fy + W, hm - 0.45),
                    (dc - hw - W, dc - hw + W, fy, fy + 1.2, hm - 0.45), (dc + hw - W, dc + hw + W, fy, fy + 1.2, hm - 0.45)]
        b.gwins.append(("-y", fy - W, dc, hm + 0.04, ze + hw * sl, sl, 0.4, 0.46))
    else:
        fx = main["x1"] - EAVE - 0.5
        hm = height_at([main], fx, dc)
        ze = hm + ze_off
        spec = ST.gable_spec(D, fx - 2.4, fx + W, dc - hw - 0.08, dc + hw + 0.08, ze, sl, "x", dc, hw + 0.08, 0.14,
                             verge=("x1",), seed=21)
        b.fills += [(fx - W, fx + W, dc - hw, dc + hw, hm - 0.45),
                    (fx - 1.2, fx, dc - hw - W, dc - hw + W, hm - 0.45), (fx - 1.2, fx, dc + hw - W, dc + hw + W, hm - 0.45)]
        b.gwins.append(("+x", fx + W, dc, hm + 0.04, ze + hw * sl, sl, 0.4, 0.46))
    spec["hips"] = []
    b.specs.append(spec)


def chimney_part(b, x, y, extra=0.6):
    h = height_at(b.specs, x, y)
    c = DIM
    hgt = c["zeave"] + 1.9 * c["slope"] * 0.6
    return (1, ST.chimney(D, 0), x, y, h + extra - hgt)


def turret(cx, cy, r, zt, cap_h):
    """Octagonal corner turret: plaster, stone plinth, timber band, two windows, slate cone cap."""
    m = ST.Mats(D)
    z1 = zt + cap_h + 0.7
    S = ST.Vox(cx - r - 0.4, cx + r + 0.4, cy - r - 0.4, cy + r + 0.4, z1, z0=0.0)
    s = ST.sub(S, cx - r - 0.05, cx + r + 0.05, cy - r - 0.05, cy + r + 0.05, 0.0, zt)
    rad = ST.oct_rad(s.X - cx, s.Y - cy)
    body = rad <= r
    ST.put(S, s, body & (s.Z >= PL * 0.5), m.plaster, tone=ST.mottle(5)(s.X + s.Y, s.Z, None))
    ST.put(S, s, (rad <= r + 0.04) & (s.Z < PL), m.stone, tone=(ST.hsh(np.floor(s.Z / 0.16), np.floor((s.X + s.Y) / 0.3)) - 0.5) * 0.2)
    band = (s.Z > 1.55) & (s.Z < 1.63) | (s.Z > zt - 0.09)
    ST.put(S, s, (rad <= r + 0.025) & band, m.timber, tone=-0.02)
    for (face, plane, uc) in (("-y", cy - r, cx), ("+x", cx + r, cy)):
        ST.window(S, D, face, plane, uc, 0.85, 0.34, 0.62, (2, 3), lit=True, seed=41)
        ST.window(S, D, face, plane, uc, TOP + 0.2, 0.34, 0.5, (2, 2), lit=True, seed=42)
    cone = ST.cone_spec(D, cx, cy, r + 0.3, zt - 0.05, cap_h, T=0.18, seed=7, octagon=True)
    ST.paint_roofs(S, [cone])
    ST.box(S, cx - 0.025, cx + 0.025, cy - 0.025, cy + 0.025, zt + cap_h - 0.1, zt + cap_h + 0.55, m.iron, tone=0.0)
    return S


# ==============================================================================================================
# The families
# ==============================================================================================================
def cells_rect(x0, x1, y0, y1, n=1):
    return {(i, j): n for i in range(x0, x1) for j in range(y0, y1)}


def foot(fp):
    if fp == "rect":
        return cells_rect(0, 9, 0, 7), (4, 0, 0), (4.5, -1.7)
    c = cells_rect(0, 5, 0, 4)
    c.update(cells_rect(0, 10, 4, 9))
    return c, (7, 4, 0), (7.5, 2.4)


def gwin_front(b, spec, face="-y", uc=None, plane=None):
    pass


def build(fam, fp):
    cells, door, hero = foot(fp)
    ZE, ZE2 = TOP - 0.05, T2 - 0.05
    b = Bld(cells, door)
    b.hero = hero
    L = fp == "L"
    b.label = f"{fam} {fp}"
    sp = b.specs
    gw = b.gwins                           # (face, plane, uc, z0, zr, sl, w, h)

    def gw_end(spec, face):
        """Gable window on the visible end of a gable (face -y for ridge y, +x for ridge x)."""
        zr = spec["zr"]
        sl = spec["slope"]
        if face == "-y":
            gw.append((face, spec["y0"] + OVER - W if False else spec["y0"] + OVER - W, spec["rc"], TOP + 0.3, zr, sl, 0.42, 0.58))
        else:
            gw.append((face, spec["x1"] - OVER + W, spec["rc"], TOP + 0.3, zr, sl, 0.42, 0.58))

    if fam == "today":
        if not L:
            for (y0, y1) in ((0, 4), (4, 7)):
                sl_ = DIM["slope"]
                sp.append(rspec(0, 9, y0, y1, "x", DIM["zeave"], sl_, ("g", "g"), seed=4 + y0))
        else:
            sp.append(rspec(0, 5, 0, 4, "x", DIM["zeave"], DIM["slope"], ("g", "g"), seed=4))
            for (y0, y1) in ((4, 7), (7, 9)):
                sp.append(rspec(0, 10, y0, y1, "x", DIM["zeave"], DIM["slope"], ("g", "g"), seed=5 + y0))
        for s_ in sp:
            gw_end(s_, "+x")
        hx, hy = (7.6, 2.3) if not L else (8.5, 5.2)
        b.chim = (hx, hy)
    elif fam == "A":
        if not L:
            main = rspec(0, 9, 0, 7, "x", ZE, slope_for(7, 1.0), ("g", "g"))
            sp.append(main)
            add_dormer(b, main, 2.2, "x")
            add_dormer(b, main, 6.8, "x")
            gw_end(main, "+x")
            b.chim = (7.8, 3.0)
        else:
            main = rspec(0, 10, 4, 9, "x", ZE, slope_for(5, 1.0), ("g", "g"))
            wing = rspec(0, 5, 0, 4, "y", ZE, 0.6, ("g", "x"), ext=(0, 3.0), seed=9)
            sp += [main, wing]
            add_dormer(b, main, 6.4, "x")
            add_dormer(b, main, 8.7, "x")
            gw_end(main, "+x")
            gw_end(wing, "-y")
            b.chim = (8.6, 6.4)
    elif fam == "B":
        if not L:
            main = rspec(0, 9, 0, 7, "x", ZE, slope_for(7, 0.8), ("j", "j"))
            sp.append(main)
            b.chim = (6.5, 3.0)
        else:
            main = rspec(0, 10, 4, 9, "x", ZE, slope_for(5, 0.85), ("j", "j"))
            wing = rspec(0, 5, 0, 4, "y", ZE, 0.6, ("h", "x"), ext=(0, 3.0), seed=9)
            sp += [main, wing]
            b.chim = (7.0, 6.2)
    elif fam == "C":
        if not L:
            cells.clear()
            cells.update(cells_rect(0, 6, 0, 7, 2))
            cells.update(cells_rect(6, 9, 0, 7, 1))
            main = rspec(0, 6, 0, 7, "y", ZE2, slope_for(6, 1.0), ("g", "g"))
            lean = ST.shed_spec(D, 6.0, 9.45, 3.0, 7.05, TOP + 0.1, T2 - 0.2, high="-x", T=0.12, verge=(), seed=13)
            lean["zr"] = 0
            gab = rspec(6, 9, 0, 3, "x", ZE, 0.85, ("x", "g"), ext=(0.0, 0.0), seed=15)
            sp += [main, lean, gab]
            b.fills.append((6.0, 9.45, 3.0 - W, 3.0 + W, TOP))
            gw_end(main, "-y")
            gw_end(gab, "+x")
            b.chim = (3.0, 4.6)
            door = (7, 0, 0)
            b.door = door
            b.hero = (7.5, -1.7)
        else:
            cells.clear()
            cells.update(cells_rect(0, 5, 0, 4, 1))
            cells.update(cells_rect(0, 6, 4, 9, 2))
            cells.update(cells_rect(6, 10, 4, 9, 1))
            main = rspec(0, 6, 4, 9, "y", ZE2, slope_for(6, 1.0), ("g", "g"))
            lean = ST.shed_spec(D, 6.0, 10.45, 4.0, 9.05, TOP + 0.1, T2 - 0.2, high="-x", T=0.12, verge=(), seed=13)
            gab = rspec(0, 5, 0, 4, "x", ZE, 0.8, ("g", "x"), ext=(0, 0.0), seed=15)
            sp += [main, lean, gab]
            gw_end(gab, "+x")
            b.chim = (3.0, 6.5)
            b.door = (2, 0, 0)
            b.hero = (2.5, -1.7)
    elif fam == "D":
        if not L:
            main = rspec(0, 9, 0, 7, "x", ZE, slope_for(7, 0.8), ("g", "g"))
            bay = rspec(3, 6, 0, 3.6, "y", ZE, 1.0, ("g", "x"), ext=(0, 1.0), seed=9)
            sp += [main, bay]
            gw_end(main, "+x")
            gw_end(bay, "-y")
            b.chim = (7.5, 3.0)
            tx, ty = -0.1, -0.1
        else:
            main = rspec(0, 10, 4, 9, "x", ZE, slope_for(5, 0.9), ("g", "g"))
            wing = rspec(0, 5, 0, 4, "y", ZE, 0.6, ("g", "x"), ext=(0, 3.0), seed=9)
            bay = rspec(6, 9, 4, 6.6, "y", ZE, 0.95, ("g", "x"), ext=(0, 1.0), seed=11)
            sp += [main, wing, bay]
            gw_end(main, "+x")
            gw_end(wing, "-y")
            gw_end(bay, "-y")
            b.chim = (8.8, 6.5)
            tx, ty = -0.1, -0.1
        dx, dy = edge_xy(*b.door)
        b.extra.append((1, ST.porch_roof(D), dx, dy, 0.0))
        b.extra.append((1, turret(tx + 0.5, ty + 0.5, 1.0, TOP + 1.7, 2.3), 0.0, 0.0, 0.0))
    return b


# ==============================================================================================================
# Render
# ==============================================================================================================
def make_field(b):
    x0, x1, y0, y1 = b.roof_box()
    zt = max(sp.get("zr", 0) for sp in b.specs) + 0.8
    if max(b.cells.values()) > 1:
        zt = max(zt, T2 + 3.6)
    zlow = TOP - 0.5
    R = ST.Vox(x0, x1, y0, y1, zt + 0.3, z0=zlow)
    ST.paint_roofs(R, b.specs)
    fill_wall(R, b, b.specs)
    for (face, plane, uc, z0, zr, sl, w, h) in b.gwins:
        if (zr - (z0 + h)) / sl >= w / 2 + 0.06:
            ST.window(R, D, face, plane, uc, z0, w, h, (2, 3) if h > 0.5 else (2, 2), lit=True, seed=31)
    parts = wall_parts(b) + [(1, R, 0.0, 0.0, 0.0)]
    parts += b.extra
    parts.append(chimney_part(b, *b.chim))
    return P.Field(parts)


def render_one(scene, name, fam, fp, work, samples):
    t0 = time.time()
    b = build(fam, fp)
    F = make_field(b)
    lo, hi = F.bounds([1])
    t1 = time.time()
    objs, nf = KR.make_objects(F)
    KR.RIG["bounce"].location.z = 0.0
    KR.RIG["ground"].location.z = 0.0
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = False, True
    gx0, gx1, gy0, gy1 = b.bounds()
    g = KR.RIG["ground"]
    g.scale = ((gx1 - gx0) / 60.0, (gy1 - gy0) / 60.0, 1.0)
    g.location = ((gx0 + gx1) / 2, (gy0 + gy1) / 2, 0.0)
    pts = KR.corners((gx0, gy0, 0.0), (gx1, gy1, 0.0)) + KR.corners(lo, hi)
    win = KR.win_of(pts)
    KR.window(scene, win)
    scene.cycles.samples = samples
    out = os.path.join(work, name + ".png")
    img, dt = KR.rnd(scene, out, seed=3, tag=name)
    KR.clear(objs, [])
    json.dump({"win": win, "hero": b.hero, "label": b.label, "faces": int(nf), "gen_s": round(t1 - t0, 1),
               "render_s": round(dt, 1), "ridge_z": round(float(hi[2]), 2)}, open(os.path.join(work, name + ".json"), "w"))
    print(f"{name}: faces {nf}, gen {t1 - t0:.1f}s render {dt:.1f}s window {win[2]}x{win[3]} top z {hi[2]:.2f}", flush=True)


def do_render():
    work = POS[1]
    os.makedirs(work, exist_ok=True)
    only = OPT.get("only")
    names = []
    for fp in ("rect", "L"):
        for fam in ("today", "A", "B", "C", "D"):
            names.append((f"{fam}_{fp}", fam, fp))
    if only:
        want = only.split(",")
        names = [n for n in names if n[0] in want]
    scene = KR.setup(int(OPT.get("samples", 12)))
    KR.set_mode(scene, "day", [], [])
    for (name, fam, fp) in names:
        render_one(scene, name, fam, fp, work, int(OPT.get("samples", 12)))


def main():
    if POS and POS[0] == "render":
        do_render()
    elif POS and POS[0] == "montage":
        import kit3_roofs_montage as MO
        MO.run(POS[1], POS[2])


main()
