"""Shop signs: brackets, boards, chains and the emblems that go on or under them (docs/art/shop_signs.md).

Emblem functions draw on a face frame `fr` (from sign_parts.board_faces or any F): u to the viewer's right, v up,
relief standing out along fr.N. Sizes in world units. Free-hanging 3D emblems take a centre point instead.
"""
import math

import numpy as np

import sign_parts as S
from sign_parts import F, mat, shape, tube, lathe, sphere, torus, ellipse, rrect, offset, cr, xf, mirror_x

ZA = 2.30            # bracket arm height (the ground storey top is 2.45, a door top 2.06)


# ------------------------------------------------------------------------------------------------------------------
# hardware: wall plates, chains, rings
# ------------------------------------------------------------------------------------------------------------------
def wall_plate(B, z0, z1, w=0.07, m=S.IRON, bolts=2, shape_kind="rect"):
    """An iron plate on the wall (plane y = 0, facing -y) from z0 to z1, with round bolt heads."""
    fr = F((0, 0, (z0 + z1) / 2), (1, 0, 0), (0, 0, 1)).flip()      # U = -x, N = -y (out of the wall)
    h = z1 - z0
    if shape_kind == "rect":
        out = rrect(w, h, 0.012)
    else:  # a plate with pointed ends
        out = cr([(0, -h / 2), (w / 2, -h / 2 + w * 0.6), (w / 2, h / 2 - w * 0.6), (0, h / 2), (-w / 2, h / 2 - w * 0.6),
                  (-w / 2, -h / 2 + w * 0.6)], 6)
    B.add(shape([out], fr, 0.012, 0.004), m)
    for k in range(bolts):
        z = z0 + h * (0.18 + 0.64 * k / max(bolts - 1, 1)) if bolts > 1 else (z0 + z1) / 2
        B.add(sphere((0, -0.012, z), 0.011, 8, 0.6), m)


def chain(B, p0, p1, m=S.IRON, link=0.034, r=0.0045, width=0.6):
    """Links from p0 down to p1 (alternating planes)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    ax = d / L
    step = link * 0.72
    n = max(1, int(round(L / step)))
    step = L / n
    side = S.KS.unit(np.cross(ax, (1, 0, 0))) if abs(ax[0]) < 0.9 else S.KS.unit(np.cross(ax, (0, 1, 0)))
    side2 = np.cross(ax, side)
    for i in range(n):
        c = p0 + ax * (step * (i + 0.5))
        U = side if i % 2 == 0 else side2
        fr = F(c, U, -ax)
        B.add(torus(fr, link * 0.5 * width, r, 16, 6, sx=1.0, sy=1.0 / width), m)


def eye(B, p, axis_u=(0, 1, 0), m=S.IRON, R=0.014, r=0.004):
    """A small ring standing up (an eyelet) at p in the plane of axis_u and z."""
    B.add(torus(F(p, axis_u, (0, 0, 1)), R, r, 16, 6), m)


def s_hook(B, top, bot, m=S.IRON, r=0.004):
    top, bot = np.asarray(top, float), np.asarray(bot, float)
    h = top[2] - bot[2]
    pts = []
    for i in range(25):
        t = i / 24
        z = top[2] - h * t
        y = top[1] + 0.012 * math.sin(2 * math.pi * t)
        pts.append((top[0], y, z))
    B.add(tube(pts, r), m)


# ------------------------------------------------------------------------------------------------------------------
# brackets: each returns nothing; the board hangs from y positions on the arm at height ZA
# ------------------------------------------------------------------------------------------------------------------
def YZ(o):
    """The bracket plane (x = o[0]): U out from the wall (-y), V up."""
    return F(o, (0, -1, 0), (0, 0, 1))


def bracket_scroll(B, L=0.74, m=S.IRON, gilt=None, finial="curl"):
    """Wrought iron: square top arm with a curled end, a curved lower brace, C-scrolls between them."""
    wall_plate(B, ZA - 0.40, ZA + 0.06, 0.06, m, 3, "point")
    r = 0.012
    B.add(tube([(0, -0.01, ZA), (0, -L, ZA)], r, square=True), m)
    fr = YZ((0, 0, 0))
    if finial == "curl":
        # the end rolls down and back into a spiral
        c = np.array((0, -L, ZA - 0.045))
        pts = [tuple(c + (0, 0, 0.045))]
        for i in range(1, 41):
            t = i / 40
            a = math.pi / 2 - 2 * math.pi * 1.15 * t      # clockwise seen from +x: out, down, back
            rr = 0.045 * (1 - 0.7 * t)
            pts.append(tuple(c + (0, -rr * math.cos(a), rr * math.sin(a))))
        B.add(tube(pts, r * 0.85, radii=lambda t: r * (0.85 - 0.45 * t)), m)
    elif finial == "spear":
        B.add(shape([[(0, -0.03), (0.022, 0.0), (0, 0.05), (-0.022, 0.0)]], F((0.006, -L - 0.03, ZA), (0, -1, 0),
                                                                                (0, 0, 1)).rot(-math.pi / 2), 0.012, 0.003),
              gilt or m)
    elif finial == "ball":
        B.add(sphere((0, -L - 0.018, ZA), 0.024, 10), gilt or m)
    # lower brace: from the wall 0.34 below the arm, sweeping up under the arm to 0.65 L
    brace = [(0, -0.01, ZA - 0.34), (0, -0.12 * L, ZA - 0.25), (0, -0.33 * L, ZA - 0.12), (0, -0.58 * L, ZA - 0.035),
             (0, -0.7 * L, ZA - 0.004)]
    B.add(tube(brace, r * 0.8, smooth_path=8, square=True), m)
    # C-scrolls in the triangle
    for (cy, cz, rr, a0) in ((-0.1 * L, ZA - 0.12, 0.05, 0.0), (-0.32 * L, ZA - 0.055, 0.035, math.pi)):
        pts = S.spiral(fr.moved(-cy, cz), 0.006, rr, 1.25, 36, a0)
        B.add(tube(pts, 0.0055), m)
    if gilt is not None:
        B.add(sphere((0, -0.1 * L + 0.0, ZA - 0.12), 0.012, 8), gilt)
        B.add(sphere((0, -0.32 * L, ZA - 0.055), 0.009, 8), gilt)


def bracket_heavy(B, L=0.74, m=S.IRON, finial="spear", gilt=None):
    """A thick plain iron arm with a straight diagonal stay and a big finial (warriors, smiths)."""
    wall_plate(B, ZA - 0.44, ZA + 0.07, 0.085, m, 3)
    B.add(tube([(0, -0.01, ZA), (0, -L, ZA)], 0.017, square=True), m)
    B.add(tube([(0, -0.01, ZA - 0.40), (0, -0.62 * L, ZA - 0.01)], 0.012, square=True), m)
    # collars where the stay meets
    for (y, z) in ((-0.62 * L, ZA), (-0.012, ZA - 0.40)):
        B.add(lathe([(0.024, -0.012), (0.024, 0.012)], (0, y, z), (0, 1, 0), 12), m)
    if finial == "spear":
        sh = [(0, -0.02), (0.03, 0.01), (0.012, 0.05), (0, 0.085), (-0.012, 0.05), (-0.03, 0.01)]
        B.add(shape([cr(sh, 4)], F((0.008, -L + 0.004, ZA), (0, 0, 1), (0, -1, 0)).flip(), 0.016, 0.004), gilt or m)
        B.add(lathe([(0.022, 0), (0.02, 0.02), (0.012, 0.03)], (0, -L, ZA), (0, -1, 0), 12), m)
    else:
        B.add(sphere((0, -L - 0.03, ZA), 0.035, 12), gilt or m)


def bracket_timber(B, L=0.74, wood="#5a3a22", m=S.IRON):
    """An oak arm let into the wall, with a strut and iron straps (rustic trades)."""
    B.add(S.solids([S.KS.box((0, -L / 2 - 0.02, ZA + 0.01), (L + 0.08, 0.06, 0.075), wood_rgb(wood), 1, 4.0,
                             R=np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]]), bev=0.01)]))
    # the strut
    a, b = np.array((0, -0.01, ZA - 0.38)), np.array((0, -0.5 * L, ZA - 0.02))
    B.add(S.solids([S.KS.box((a + b) / 2, (np.linalg.norm(b - a), 0.05, 0.05), wood_rgb(wood), 1, 5.0,
                             R=S.KS.frame_of(b - a, (1, 0, 0)), bev=0.008)]))
    # wall block and straps
    B.add(S.solids([S.KS.box((0, -0.02, ZA - 0.18), (0.5, 0.11, 0.04), wood_rgb(wood, -0.15), 1, 6.0,
                             R=np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]]), bev=0.01)]))
    for y in (-0.08, -0.5 * L - 0.02):
        B.add(lathe([(0.056, -0.012), (0.056, 0.012)], (0, y, ZA + 0.01), (0, 1, 0), 4, ref=(1, 0, 1), smooth=False), m)
    for z in (ZA - 0.38, ZA - 0.18, ZA + 0.03):
        B.add(sphere((0, -0.045, z), 0.012, 8, 0.6), m)


def bracket_branch(B, L=0.78, bark="#4e3b2a"):
    """A crooked, barked branch for an arm, a forked stay and a couple of twig stubs (rangers)."""
    bk = mat(bark, "wood", grain=(0, -1, 0), seed=9.0)
    arm = [(0, 0.0, ZA - 0.02), (0.008, -0.2 * L, ZA + 0.01), (-0.006, -0.45 * L, ZA - 0.004), (0.006, -0.75 * L, ZA + 0.012),
           (0, -L, ZA + 0.03)]
    B.add(tube(arm, 0.026, radii=lambda t: 0.028 - 0.016 * t, smooth_path=8), bk)
    stay = [(0, 0.0, ZA - 0.36), (0.004, -0.14 * L, ZA - 0.24), (-0.004, -0.33 * L, ZA - 0.11), (0, -0.5 * L, ZA - 0.01)]
    B.add(tube(stay, 0.018, radii=lambda t: 0.019 - 0.008 * t, smooth_path=8), bk)
    for (p, q) in (((0, -0.3 * L, ZA + 0.005), (0.01, -0.36 * L, ZA + 0.09)),
                   ((0, -0.62 * L, ZA + 0.01), (-0.012, -0.6 * L, ZA + 0.075)),
                   ((0, -0.2 * L, ZA - 0.18), (0.012, -0.26 * L, ZA - 0.23))):
        B.add(tube([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.006, (p[2] + q[2]) / 2), q], 0.009,
                   radii=lambda t: 0.009 - 0.005 * t, smooth_path=4), bk)
    # leaves on the twigs
    for (c, ang) in (((0.01, -0.36 * L, ZA + 0.095), 0.4), ((-0.012, -0.6 * L, ZA + 0.08), -0.5)):
        lf = cr([(0, 0), (0.014, 0.02), (0, 0.05), (-0.014, 0.02)], 5)
        B.add(shape([lf], F(c, (0, -1, 0), (0, 0, 1)).rot(ang).moved(w=-0.002), 0.004, 0.0015),
              mat("#5d6a2c", "plain", seed=1.0))
    # iron bands holding it to the wall
    wall_plate(B, ZA - 0.42, ZA + 0.06, 0.07, S.IRON_RUST, 3)


def bracket_swan(B, L=0.78, m=S.IRON, gilt=S.GOLD, orb=None):
    """A swan-neck arm rising from the wall in one sweep and ending in a ring and an orb (mages)."""
    wall_plate(B, ZA - 0.44, ZA + 0.04, 0.06, m, 3, "point")
    pts = [(0, -0.01, ZA - 0.40), (0, -0.06, ZA - 0.22), (0, -0.16, ZA - 0.05), (0, -0.30, ZA + 0.01),
           (0, -0.5 * L, ZA), (0, -0.8 * L, ZA), (0, -L, ZA + 0.01)]
    B.add(tube(pts, 0.011, smooth_path=8, radii=lambda t: 0.012 - 0.003 * t), m)
    B.add(tube([(0, -0.01, ZA), (0, -0.3, ZA + 0.008)], 0.008, smooth_path=0), m)
    fr = YZ((0, 0, 0))
    for (cy, cz, rr, a0, s) in ((-0.07, ZA - 0.07, 0.05, 0.3, 1), (-0.2, ZA - 0.055, 0.04, 2.4, -1)):
        B.add(tube(S.spiral(fr.moved(-cy, cz), 0.005, rr, 1.4, 40, a0, s), 0.005), m)
    # end: a ring with an orb in it
    c = np.array((0, -L - 0.05, ZA + 0.02))
    B.add(torus(F(c, (0, -1, 0), (0, 0, 1)), 0.045, 0.006, 28, 8), gilt)
    if orb is not None:
        B.add(sphere(tuple(c), 0.03, 14), orb)


def wood_rgb(hx, tone=0.0):
    return S.lin(hx, tone)


# ------------------------------------------------------------------------------------------------------------------
# boards
# ------------------------------------------------------------------------------------------------------------------
class Board:
    """A board hanging in the plane x = 0: its outline in (u, v) with u to the viewer's right (+y on the +x face)."""

    def __init__(self, B, c, outline, thick=0.032, body=None, rim=None, rim_w=0.022, rim_d=0.014, rim_out=0.0):
        self.B, self.c, self.outline, self.thick = B, np.asarray(c, float), S.ccw(outline), thick
        body = body or mat("#6b4a2e", "wood", grain=(0, 1, 0))
        B.add(shape([self.outline], F(self.c - (thick / 2, 0, 0), (0, 1, 0), (0, 0, 1)), thick, min(0.008, thick * 0.3)),
              body)
        self.face_w = thick / 2
        if rim is not None:
            outer = offset(self.outline, rim_out) if rim_out else self.outline
            inner = offset(self.outline, -rim_w)
            d = thick + 2 * rim_d
            B.add(shape([outer, inner[::-1]], F(self.c - (d / 2, 0, 0), (0, 1, 0), (0, 0, 1)), d, rim_d * 0.8), rim)
        self.faces = S.board_faces(self.c, thick / 2)

    def emb(self, fn, *a, **kw):
        """Draw an emblem function on both faces (the back one mirrored, as a real double-sided sign is)."""
        for fr in self.faces:
            fn(self.B, fr, *a, **kw)

    def top_points(self, du):
        """Board-top points at u = +-du (world)."""
        pts = []
        for u in (-du, du):
            # highest outline point near this u
            cand = [p for p in self.outline if abs(p[0] - u) < 0.03]
            v = max(p[1] for p in cand) if cand else max(p[1] for p in self.outline)
            pts.append(self.c + (0, u, v))
        return pts


def hang(B, board, du, za=ZA, m=S.IRON, kind="chain", eyes=True):
    for p in board.top_points(du):
        top = np.array((0, p[1], za - 0.012))
        if eyes:
            eye(B, p + (0, 0, 0.012), m=m)
            q = p + (0, 0, 0.024)
        else:
            q = p
        if kind == "chain":
            chain(B, top, q, m)
        elif kind == "hook":
            s_hook(B, top, q, m)
        else:
            B.add(tube([top, q], 0.004), m)
        eye(B, top + (0, 0, 0.002), m=m, R=0.012)


# ------------------------------------------------------------------------------------------------------------------
# emblems (flat relief on a face)
# ------------------------------------------------------------------------------------------------------------------
def relief(B, fr, poly, d, m, bev=0.003, holes=(), at=(0, 0), ang=0.0, s=1.0, sx=None, sy=None, z=0.0):
    out = xf(poly, s, at, ang, sx, sy)
    hs = [xf(h, s, at, ang, sx, sy)[::-1] for h in holes]
    B.add(shape([S.ccw(out)] + [S.ccw(h)[::-1] for h in hs], fr.moved(w=z), d, bev), m)


def star_poly(r0, r1, n=5, a0=math.pi / 2):
    return [((r1 if i % 2 == 0 else r0) * math.cos(a0 + math.pi * i / n),
             (r1 if i % 2 == 0 else r0) * math.sin(a0 + math.pi * i / n)) for i in range(2 * n)]


def crescent_poly(R, off, r2, n=40, a0=0.0):
    """A crescent: the circle R minus a circle r2 shifted by off along the angle a0."""
    out = []
    # outer arc: angles where point is outside the cut circle
    pts = ellipse(R, R, 160)
    inside = lambda p: (p[0] - off * math.cos(a0)) ** 2 + (p[1] - off * math.sin(a0)) ** 2 < r2 * r2
    keep = [p for p in pts if not inside(p)]
    # inner arc: points of the cut circle that are inside R
    cut = ellipse(r2, r2, 160, (off * math.cos(a0), off * math.sin(a0)))
    inner = [p for p in cut if p[0] ** 2 + p[1] ** 2 < R * R]
    # order: walk the outer arc then the inner arc back
    ang = lambda p: math.atan2(p[1], p[0]) - (a0 + math.pi)
    keep.sort(key=lambda p: (math.atan2(math.sin(ang(p)), math.cos(ang(p)))))
    cang = lambda p: math.atan2(p[1] - off * math.sin(a0), p[0] - off * math.cos(a0)) - (a0 + math.pi)
    inner.sort(key=lambda p: -(math.atan2(math.sin(cang(p)), math.cos(cang(p)))))
    out = keep + inner
    return out[::max(1, len(out) // n)]


def sword(B, fr, at, ang, length=0.36, m_blade=S.SILVER, m_hilt=S.GOLD, grip="#3b2416", d=0.008, z=0.0):
    bl = length * 0.72
    w = length * 0.085
    blade = [(-w / 2, 0), (w / 2, 0), (w * 0.42, bl * 0.82), (0, bl), (-w * 0.42, bl * 0.82)]
    relief(B, fr, blade, d, m_blade, 0.002, at=at, ang=ang - math.pi / 2, z=z)
    # a fuller down the middle of the blade
    relief(B, fr, [(-w * 0.12, bl * 0.05), (w * 0.12, bl * 0.05), (w * 0.06, bl * 0.7), (-w * 0.06, bl * 0.7)], d * 0.3,
           mat("#8d9197", "metal", seed=6.0), 0.0008, at=at, ang=ang - math.pi / 2, z=z + d * 0.85)
    ca, sa = math.cos(ang), math.sin(ang)
    P = lambda t, s=0.0: (at[0] + ca * t - sa * s, at[1] + sa * t + ca * s)
    gw = length * 0.26
    relief(B, fr, rrect(length * 0.045, gw, 0.006), d * 1.4, m_hilt, 0.003, at=P(-0.01), ang=ang, z=z)
    relief(B, fr, rrect(length * 0.16, length * 0.035, 0.006), d * 1.2, mat(grip, "wood", grain=(1, 0, 0)), 0.003,
           at=P(-0.01 - length * 0.09), ang=ang, z=z)
    relief(B, fr, ellipse(length * 0.035, length * 0.035, 16), d * 1.5, m_hilt, 0.004, at=P(-length * 0.19), z=z)


def hammer(B, fr, at, ang, length=0.26, m_head=S.IRON, wood="#7a5531", d=0.01, z=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    P = lambda t: (at[0] + ca * t, at[1] + sa * t)
    relief(B, fr, rrect(length, length * 0.085, 0.006), d, mat(wood, "wood", grain=(1, 0, 0)), 0.003, at=P(0), ang=ang,
           z=z)
    head = [(-0.055, -0.03), (0.045, -0.03), (0.07, -0.022), (0.07, 0.022), (0.045, 0.03), (-0.055, 0.03),
            (-0.07, 0.012), (-0.07, -0.012)]
    relief(B, fr, head, d * 1.6, m_head, 0.004, at=P(length * 0.46), ang=ang + math.pi / 2, s=length / 0.26, z=z)


# ------------------------------------------------------------------------------------------------------------------
# free 3D emblems
# ------------------------------------------------------------------------------------------------------------------
def coin(B, c, axis, r, t, m=S.GOLD):
    B.add(lathe([(0, -t / 2), (r * 0.92, -t / 2), (r, -t / 2 + t * 0.2), (r, t / 2 - t * 0.2), (r * 0.92, t / 2),
                 (r * 0.8, t / 2), (r * 0.78, t / 2 - t * 0.25), (0.0, t / 2 - t * 0.25)], c, axis, 40), m)


def barrel(B, c, r=0.07, h=0.18, wood="#7b5532", hoop=S.IRON, axis=(0, 0, 1), staves=14):
    prof = [(0, -h / 2)] + [(r * (0.8 + 0.2 * math.sin(math.pi * i / 10)), -h / 2 + h * i / 10) for i in range(11)] + \
           [(0, h / 2)]
    B.add(lathe(prof, c, axis, staves * 2, ref=(1, 0, 0)), mat(wood, "wood", grain=axis, seed=3.0))
    for f in (0.12, 0.3, 0.7, 0.88):
        z = -h / 2 + h * f
        rr = r * (0.8 + 0.2 * math.sin(math.pi * f)) + 0.003
        B.add(lathe([(rr - 0.001, z - 0.006), (rr + 0.002, z - 0.006), (rr + 0.002, z + 0.006), (rr - 0.001, z + 0.006)],
                    c, axis, 32, cap0=False, cap1=False), hoop)
