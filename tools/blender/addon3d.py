"""Kit v4 add-ons on the walls (owner 2026-12-20: "add the porches and balconies", "rebuild both [lean-tos and jetties]
in the new kit"): porches, porch steps, balconies, jetty beams and joists, lean-tos (no forge one, owner 2026-12-20),
in the 3D wall styles of wall3d.py, with the kit v3 ids the game already lays out (BuildingKit._addons):

    porch_roof_L/R          a hood over the street door on two posts
    porch_long2/3/4_L/R     a veranda roof along 2 to 4 cells of the wall, a post at every cell
    porch_steps_L/R         the paved landing under a porch, in front of the door
    balcony_L/R             a deck at the upper floor on two brackets, with a railing
    jetty_L/R               the band under the upper floor (a timber bressumer, a log, a stone string course)
    jetty_joists_L/R        the joist ends (or stone corbels, or round vigas) under that band
    lean_roof_L/R           a one-cell lean-to (roof on two posts)
    lean_to2/3_L/R          a lean-to along 2 or 3 cells

Frame as kit4_walls: L = a wall along x facing -y, R the same turned a quarter (x, y) -> (-y, x); a span piece's cells
run from the anchor cell along +x for L and along -y for R (game: +u and +v, the way BuildingKit lays the cells out).
The anchor is the first cell's edge midpoint at the ground. The roofs are roof3d coverings in the style's own cover.
"""
import math

import numpy as np

import kit4_mat as KM
import roof3d as R3
import wall3d as W
from kit4_solid import Solid, box, rod, srgb_lin, hsh

COVER = {"timber": "slate", "fieldstone": "thatch", "sandstone": "clay", "log": "log", "adobe": "clay",
         "castlestone": "slate"}
WOODY = ("timber", "log", "fieldstone")        # wooden balconies; the others stone decks with iron rails
EAVE = 1.98                                     # porch eave height (the door head, W.PL + W.DOOR_H = 2.06, is under the higher back; its top stays under a one-storey eave)


def _wood(style):
    st = W.STYLES[style]
    return srgb_lin("#6b4a2e" if style == "log" else st.get("timber", "#4a3220"))


def _stone(style, tone=0.0):
    st = W.STYLES[style]
    return srgb_lin(st.get("stone", "#8e877b"), tone)


def _T(style):
    return W.STYLES[style]["T"]


def _post(x, y, z0, z1, rgb, part, seed, w=0.10, pad=None):
    """A square post standing on a stone pad (pad: its colour) from z0 to z1."""
    part.solids.append(box((x, y, (z0 + z1) / 2), (w, w, z1 - z0), rgb, KM.K_WOOD, seed, bev=0.008))
    if pad is not None:
        part.solids.append(box((x, y, z0 + 0.04), (w + 0.08, w + 0.08, 0.08), pad, KM.K_STONE, seed + 1, bev=0.012))


def _beam(p0, p1, h, w, rgb, part, seed, kind=KM.K_WOOD):
    """A horizontal beam of section h (up) x w between two points at the same height (its axis)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    ln = float(np.linalg.norm(d))
    u = d / ln
    n = np.array([-u[1], u[0], 0.0])
    Rm = np.stack([u, n, np.array([0, 0, 1.0])])
    part.solids.append(Solid((p0 + p1) / 2, Rm, [(-ln / 2, -w / 2), (ln / 2, -w / 2), (ln / 2, w / 2), (-ln / 2, w / 2)],
                             h / 2, rgb, kind, seed, bev=0.008))


def _roof(style, x0, x1, depth, ze, slope, part, seed=4):
    """A pent roof against the wall (L frame): high at the wall face, down to its eave at y = -depth; the covering is
    the style's own (roof3d), verges at both ends."""
    T = _T(style)
    sp = dict(x0=x0, x1=x1, y0=-depth, y1=-T / 2, ridge="x", slope=slope, zeave=ze, hw=depth - T / 2, rc=-T / 2,
              verge=("x0", "x1"))
    # (the board roof3d hangs on every outer edge would stand up out of the wall along the top edge: left out)
    part.solids += [q for q in R3.build([sp], (x0, x1, -depth, -T / 2), COVER[style], seed=seed, tone_seed=seed)
                    if q.o[1] < -T / 2 - 0.04]
    return sp


def _ground(style, x0, x1, y0, y1, part, kind="paving"):
    """The ground under an add-on: flagstones (porch) or packed earth with a scatter of chips (lean-to)."""
    if kind == "earth":
        part.solids.append(box(((x0 + x1) / 2, (y0 + y1) / 2, 0.01), (x1 - x0, y1 - y0, 0.02), srgb_lin("#6b5a44"),
                               KM.K_PLAIN, 3.0, bev=0.004))
        for i in range(int((x1 - x0) * 14)):
            x = x0 + 0.04 + hsh(i, 1) * (x1 - x0 - 0.08)
            y = y0 + 0.04 + hsh(i, 2) * (y1 - y0 - 0.08)
            part.solids.append(box((x, y, 0.025), (0.03 + 0.03 * hsh(i, 3), 0.03 + 0.02 * hsh(i, 4), 0.02),
                                   srgb_lin("#8a7a62", (hsh(i, 5) - 0.5) * 0.3), KM.K_STONE, i, bev=0.005))
        return
    # flagstones in rows, a hairline joint between them
    ny = max(1, int(round((y1 - y0) / 0.3)))
    for j in range(ny):
        ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
        x = x0
        k = 0
        while x < x1 - 1e-6:
            w = min(x1 - x, 0.22 + 0.2 * hsh(j, k, 11))
            if x1 - (x + w) < 0.1:
                w = x1 - x
            part.solids.append(box((x + w / 2, (ya + yb) / 2, 0.022), (w - 0.012, yb - ya - 0.012, 0.044),
                                   _stone(style, -0.05 + (hsh(j, k, 13) - 0.5) * 0.16) if style != "log"
                                   else srgb_lin("#8e877b", (hsh(j, k, 13) - 0.5) * 0.16), KM.K_STONE, j * 7 + k, bev=0.01))
            x += w
            k += 1


def _posts_along(xs, y, ztop, style, part, seed=1.0):
    wood = _wood(style)
    for i, x in enumerate(xs):
        _post(x, y, 0.0, ztop, wood * (0.95 + 0.1 * hsh(i, seed)), part, seed + i, pad=_stone(style, -0.1))


def porch(style, n=1, sgn=1.0):
    """porch_roof (n = 1) or porch_long<n>: a pent roof over the door or along n cells, on posts."""
    p = W.Part()
    T = _T(style)
    depth = 0.95
    x0, x1 = -0.62, 0.62
    if n > 1:
        x0, x1 = -0.56, n - 0.44
    slope = 0.30
    _roof(style, x0, x1, depth, EAVE, slope, p, seed=4 + n)
    wood = _wood(style)
    yp = -depth + 0.1
    zp = EAVE - 0.07
    xs = [x0 + 0.08, x1 - 0.08] + [k + 0.5 for k in range(n - 1)]
    _posts_along(xs, yp, zp, style, p)
    _beam((x0 + 0.02, yp, zp), (x1 - 0.02, yp, zp), 0.11, 0.11, wood, p, 3.0)           # the front plate
    for x in (x0 + 0.08, x1 - 0.08):
        _brace((x, yp, zp + 0.02), (x, -T / 2, zp + 0.02 + (depth - 0.1 - T / 2) * slope), 0.08, wood, p, 4.0)
        # a knee brace from the post to the plate
    for i, x in enumerate(xs):
        for sg in (-1, 1):
            if (x + sg * 0.3 < x0) or (x + sg * 0.3 > x1):
                continue
            a = np.array([x, yp, zp - 0.32])
            b = np.array([x + sg * 0.3, yp, zp - 0.02])
            _brace(a, b, 0.06, wood, p, 6.0 + i)
    if sgn < 0:
        p = mirror_x(p)
    return p


def _brace(a, b, w, rgb, part, seed):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    ln = float(np.linalg.norm(d))
    u = d / ln
    side = np.cross(u, np.array([0.0, 1.0, 0.0]))
    if np.linalg.norm(side) < 1e-6:
        side = np.cross(u, np.array([1.0, 0.0, 0.0]))
    side = side / np.linalg.norm(side)
    nrm = np.cross(u, side)
    Rm = np.stack([u, side, nrm])
    part.solids.append(Solid((a + b) / 2, Rm, [(-ln / 2, -w / 2), (ln / 2, -w / 2), (ln / 2, w / 2), (-ln / 2, w / 2)],
                             w / 2, rgb, KM.K_WOOD, seed, bev=0.006))


def porch_steps(style):
    p = W.Part()
    T = _T(style)
    _ground(style, -0.62, 0.62, -0.95, -T / 2 + 0.01, p, "paving")
    return p


def balcony(style):
    """A deck at the upper floor, out 0.72 from the wall, on two brackets, with a railing."""
    p = W.Part()
    T = _T(style)
    zf = W.TOP
    yo = -0.74
    x0, x1 = -0.46, 0.46
    woody = style in WOODY
    wood = _wood(style)
    if woody:
        # deck boards on two cantilevered joists, curved brackets under them
        for k in range(7):
            x = x0 + (x1 - x0) * (k + 0.5) / 7
            p.solids.append(box((x, (yo - T / 2) / 2, zf - 0.025), ((x1 - x0) / 7 - 0.008, -T / 2 - yo, 0.05),
                                wood * (0.9 + 0.2 * hsh(k, 3)), KM.K_WOOD, k, bev=0.004))
        for xj in (x0 + 0.08, x1 - 0.08):
            _beam((xj, -T / 2 + 0.02, zf - 0.1), (xj, yo + 0.02, zf - 0.1), 0.1, 0.09, wood * 0.9, p, 2.0)
            _brace((xj, -T / 2, zf - 0.62), (xj, yo + 0.18, zf - 0.12), 0.08, wood * 0.9, p, 3.0)
        rail = wood
    else:
        stone = _stone(style, 0.06) if style != "adobe" else srgb_lin("#d9cfbe")
        p.solids.append(box((0.0, (yo - T / 2) / 2, zf - 0.05), (x1 - x0 + 0.06, -T / 2 - yo, 0.1), stone, KM.K_STONE, 1.0,
                            bev=0.015))
        for xj in (x0 + 0.1, x1 - 0.1):          # stepped stone corbels
            for i in range(3):
                d = 0.42 - 0.12 * i
                z = zf - 0.1 - 0.11 * (i + 1)
                p.solids.append(box((xj, -T / 2 - d / 2, z + 0.055), (0.13, d, 0.11), stone * (0.96 - 0.03 * i),
                                    KM.K_STONE, 3.0 + i, bev=0.012))
        rail = srgb_lin(W.IRON)
    # railing: posts, a top rail, balusters; the iron one finer
    hr = 0.82
    pw = 0.07 if woody else 0.035
    bw = 0.035 if woody else 0.016
    corners = [(x0, yo + 0.03), (x1, yo + 0.03), (x0, -T / 2 - 0.02), (x1, -T / 2 - 0.02)]
    for (x, y) in corners[:2]:
        p.solids.append(box((x, y, zf + hr / 2), (pw, pw, hr), rail, KM.K_WOOD if woody else KM.K_METAL, 5.0, bev=0.005))
    zt = zf + hr
    for (a, b) in (((x0, yo + 0.03), (x1, yo + 0.03)), ((x0, yo + 0.03), (x0, -T / 2)), ((x1, yo + 0.03), (x1, -T / 2))):
        _beam((a[0], a[1], zt), (b[0], b[1], zt), 0.06 if woody else 0.03, 0.08 if woody else 0.04, rail, p, 6.0,
              KM.K_WOOD if woody else KM.K_METAL)
        if not woody:
            _beam((a[0], a[1], zf + 0.12), (b[0], b[1], zf + 0.12), 0.025, 0.03, rail, p, 7.0, KM.K_METAL)
    for (a, b) in (((x0, yo + 0.03), (x1, yo + 0.03)), ((x0, yo + 0.03), (x0, -T / 2)), ((x1, yo + 0.03), (x1, -T / 2))):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(ln / (0.12 if woody else 0.1)))
        for i in range(1, k):
            x = a[0] + (b[0] - a[0]) * i / k
            y = a[1] + (b[1] - a[1]) * i / k
            p.solids.append(box((x, y, zf + hr / 2), (bw, bw, hr - 0.02), rail, KM.K_WOOD if woody else KM.K_METAL, 8.0 + i,
                                bev=0.003))
    return p


def _band(xa, xb, face, d, zc, h, rgb, kind, seed, part, bev, mit_a=True, mit_b=True):
    """A straight band along x from xa to xb (at the wall face), d proud of the face and h tall, centred at height zc;
    a mitred end grows by its depth (so an outer corner closes on the diagonal and an inner corner fills its nook
    without poking out past the other band)."""
    xa2 = xa - d if mit_a else xa
    xb2 = xb + d if mit_b else xb
    part.solids.append(Solid((0.0, 0.0, zc), np.eye(3), [(xa, face), (xb, face), (xb2, face - d), (xa2, face - d)],
                             h / 2, rgb, kind, seed, bev=bev))


def jetty(style, joists=False, trim_x0=False, trim_x1=False):
    """The band under the upper floor along one cell, to the grid vertex at both ends (a corner block, jetty_corner,
    closes an outer corner); trim_x0 / trim_x1: that end stops at the face of the other wall of an inside corner."""
    p = W.Part()
    T = _T(style)
    zf = W.TOP
    x0, x1 = -0.5 + (T / 2 if trim_x0 else 0.0), 0.5 - (T / 2 if trim_x1 else 0.0)
    face = -T / 2
    wood = _wood(style)
    if not joists:
        if style == "timber":
            # an oak bressumer proud of the wall, a moulded lower edge
            _band(x0, x1, face, 0.12, zf - 0.02, 0.16, wood, KM.K_WOOD, 1.0, p, 0.012, False, False)
            _band(x0, x1, face, 0.13, zf - 0.11, 0.04, wood * 0.85, KM.K_WOOD, 2.0, p, 0.008, False, False)
        elif style == "log":
            p.solids.append(rod((x0, face - 0.08, zf - 0.04), (x1, face - 0.08, zf - 0.04), 0.1, wood, KM.K_WOOD, 1.0, n=12))
        elif style == "adobe":
            # a whitewashed band with a timber lintel course
            _band(x0, x1, face, 0.06, zf - 0.02, 0.14, srgb_lin(W.STYLES["adobe"]["timber"]), KM.K_WOOD, 1.0, p, 0.01,
                  False, False)
        else:
            # a projecting stone string course: a chamfered band of long stones
            stone = _stone(style, 0.08)
            x = x0
            k = 0
            while x < x1 - 1e-6:
                w = min(x1 - x, 0.42 + 0.2 * hsh(k, 21))
                if x1 - (x + w) < 0.12:
                    w = x1 - x
                first, last = x <= x0 + 1e-6, x + w >= x1 - 1e-6
                _band(x + (0.0 if first else 0.006), x + w - (0.0 if last else 0.006), face, 0.14, zf - 0.01, 0.14,
                      stone * (0.95 + 0.1 * hsh(k, 5)), KM.K_STONE, k, p, 0.02, mit_a=False, mit_b=False)
                x += w
                k += 1
        return p
    # joist ends / vigas / corbels under the band, three to a cell
    for i, x in enumerate((-0.33, 0.0, 0.33)):
        if style == "adobe":
            p.solids.append(rod((x, face + 0.02, zf - 0.17), (x, face - 0.26, zf - 0.17), 0.055,
                                srgb_lin("#6b4a2e", (hsh(i, 3) - 0.5) * 0.2), KM.K_WOOD, i, n=10, up=(0, 0, 1.0)))
        elif style in ("timber", "log"):
            p.solids.append(box((x, face - 0.07, zf - 0.13), (0.08, 0.14, 0.08), wood * (0.9 + 0.15 * hsh(i, 3)), KM.K_WOOD,
                                i, bev=0.01))
        else:
            stone = _stone(style, 0.04)
            for j in range(2):
                d = 0.16 - 0.06 * j
                p.solids.append(box((x, face - d / 2, zf - 0.13 - 0.09 * j), (0.12, d, 0.09), stone * (0.97 - 0.04 * j),
                                    KM.K_STONE, i * 3 + j, bev=0.012))
    return p


def jetty_corner(style):
    """The block at a run end of the jetty band (vertex piece, centred on the grid vertex): it fills the outer corner
    where the L and R bands stop at the vertex, or rounds the band off at a run end."""
    p = W.Part()
    T = _T(style)
    zf = W.TOP
    wood = _wood(style)
    if style == "timber":
        s0 = T + 0.24
        p.solids.append(box((0.0, 0.0, zf - 0.02), (s0, s0, 0.16), wood * 0.95, KM.K_WOOD, 1.5, bev=0.012))
        p.solids.append(box((0.0, 0.0, zf - 0.11), (s0 + 0.02, s0 + 0.02, 0.04), wood * 0.8, KM.K_WOOD, 2.5, bev=0.008))
    elif style == "log":
        # the two band logs crossing past the corner, as a log cabin's corner
        r = T / 2 + 0.08
        p.solids.append(rod((-r - 0.14, -r, zf - 0.04), (r + 0.14, -r, zf - 0.04), 0.1, wood, KM.K_WOOD, 2.5, n=12))
        p.solids.append(rod((r, -r - 0.14, zf + 0.02), (r, r + 0.14, zf + 0.02), 0.1, wood * 0.95, KM.K_WOOD, 3.5, n=12))
    elif style == "adobe":
        s0 = T + 0.12
        p.solids.append(box((0.0, 0.0, zf - 0.02), (s0, s0, 0.14), srgb_lin(W.STYLES["adobe"]["timber"]) * 0.95, KM.K_WOOD,
                            1.5, bev=0.01))
    else:
        s0 = T + 0.28
        p.solids.append(box((0.0, 0.0, zf - 0.01), (s0, s0, 0.14), _stone(style, 0.06), KM.K_STONE, 1.5, bev=0.02))
    return p


def lean_to(style, n=1, sgn=1.0):
    """A lean-to over the yard cell(s) beside the wall: a pent roof on posts, packed earth under it, firewood in the
    last cell. (No forge lean-to: owner 2026-12-20, "Forge doesn't need its own lean to".)"""
    p = W.Part()
    T = _T(style)
    depth = 1.12
    x0, x1 = -0.52, n - 0.48
    ze = 1.72
    slope = 0.45
    _roof(style, x0, x1, depth, ze, slope, p, seed=7 + n)
    wood = _wood(style)
    yp = -depth + 0.12
    zp = ze - 0.06
    xs = [x0 + 0.07, x1 - 0.07] + [k + 0.5 for k in range(n - 1)]
    _posts_along(xs, yp, zp, style, p, seed=2.0)
    _beam((x0 + 0.02, yp, zp), (x1 - 0.02, yp, zp), 0.12, 0.11, wood, p, 3.0)
    for x in xs:
        _brace((x, yp, zp + 0.02), (x, -T / 2, zp + 0.02 + (depth - 0.12 - T / 2) * slope), 0.08, wood, p, 4.0)
    _ground(style, x0 + 0.02, x1 - 0.02, -depth + 0.02, -T / 2, p, "earth")
    if n > 1:
        # a stack of split firewood along the wall in the last cell
        for r in range(4):
            for k in range(5):
                x = n - 1 - 0.3 + 0.15 * k + (0.07 if r % 2 else 0.0)
                if x > n - 0.62:
                    continue
                p.solids.append(rod((x, -T / 2 - 0.02, 0.06 + 0.12 * r), (x, -T / 2 - 0.5, 0.06 + 0.12 * r), 0.06,
                                    srgb_lin("#7a5636", (hsh(r, k, 3) - 0.5) * 0.3), KM.K_WOOD, r * 5 + k, n=7))
    if sgn < 0:
        p = mirror_x(p)
    return p


def _turn(o, R, M):
    return M @ np.asarray(o, float), np.asarray(R, float) @ M.T


def transform(part, M, flip=False):
    """Every solid of a part through matrix M (a mirror needs flip: its outlines are turned back counter-clockwise)."""
    out = W.Part()
    for lst, dst in ((part.solids, out.solids), (part.glow, out.glow)):
        for s in lst:
            o, Rm = _turn(s.o, s.R, M)
            poly = s.poly
            if flip:
                Rm = Rm.copy()
                Rm[1] = -Rm[1]
                poly = [(a, -b) for (a, b) in poly]
            if isinstance(s, R3.Prism):
                dst.append(R3.Prism(o, Rm, poly, s.ht, s.rgb, s.tag))
            else:
                ns = Solid(o, Rm, poly, s.ht, s.rgb, s.kind, s.seed, s.em, s.bev, s.hold)
                dst.append(ns)
    out.sheets = part.sheets
    return out


def mirror_x(part):
    return transform(part, np.diag([-1.0, 1.0, 1.0]), flip=True)


def rot(part):
    """L -> R: a quarter turn counter-clockwise about z, (x, y) -> (-y, x)."""
    return transform(part, np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]))


def piece(style, pid):
    """The part of piece pid (L or R) and its own rect in the L/R frame."""
    f = pid[-1]
    base = pid[:-2]
    sgn = 1.0 if f == "L" else -1.0       # R pieces: built along -x, turned to run along -y (game +v)
    n = 1
    if base.startswith("porch_long"):
        n = int(base[len("porch_long"):])
        part = porch(style, n, sgn)
    elif base == "porch_roof":
        part = porch(style, 1)
    elif base == "porch_steps":
        part = porch_steps(style)
    elif base == "balcony":
        part = balcony(style)
    elif base.startswith("jetty") and not base.startswith("jetty_joists"):
        trim = base[len("jetty_"):] if base != "jetty" else ""
        lo, hi = "lo" in trim, "hi" in trim
        # (game ends: lo / hi along u for L, along v for R; an R piece is the L frame turned, its +x end at low v)
        part = jetty(style, trim_x0=lo if f == "L" else hi, trim_x1=hi if f == "L" else lo)
    elif base == "jetty_joists":
        part = jetty(style, joists=True)
    elif base == "lean_roof":
        part = lean_to(style, 1)
    elif base.startswith("lean_to"):
        n = int(base[len("lean_to")])
        part = lean_to(style, n, sgn=sgn)
    else:
        raise KeyError(pid)
    if f == "R":
        part = rot(part)
    return part, own_of(pid)


def own_of(pid):
    """The piece's own rect (x0, x1, y0, y1) in its L/R frame: its cells out to the eave, and a little behind the
    wall face (the band and the brackets stand on it)."""
    f = pid[-1]
    base = pid[:-2]
    n = 1
    if base.startswith("porch_long"):
        n = int(base[len("porch_long"):])
    elif base.startswith("lean_to"):
        n = int(base[len("lean_to")])
    x0, x1 = (-0.75, n - 0.25) if f == "L" else (-(n - 0.25), 0.75)
    own = (x0, x1, -1.35, 0.06)
    if f == "R":
        own = (-own[3], -own[2], own[0], own[1])
    return own


IDS = ([f"porch_roof_{f}" for f in "LR"] + [f"porch_long{n}_{f}" for n in (2, 3, 4) for f in "LR"]
       + [f"porch_steps_{f}" for f in "LR"] + [f"balcony_{f}" for f in "LR"] + [f"jetty_{f}" for f in "LR"]
       + [f"jetty_{t}_{f}" for t in ("lo", "hi", "lohi") for f in "LR"]
       + [f"jetty_joists_{f}" for f in "LR"] + [f"lean_roof_{f}" for f in "LR"]
       + [f"lean_to{n}_{f}" for n in (2, 3) for f in "LR"])
