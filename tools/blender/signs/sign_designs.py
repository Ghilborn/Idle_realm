"""Shop signs: one design per trade building, the bank and each guild (docs/art/shop_signs.md).

Each design is a function f(B) that builds the whole sign (bracket, chains, board or hanging object, emblems) into a
sign_parts.Build, in the sign frame (wall face y = 0, street on -y, board in the plane x = 0). SIGNS maps the catalogue
building type (data/settlement/building_types.json) to its design.
"""
import math

import numpy as np

import sign_parts as S
import sign_emblems as E
from sign_parts import F, mat, shape, tube, lathe, sphere, torus, ellipse, rrect, offset, cr, cr3, xf, mirror_x
from sign_emblems import ZA, Board, hang, relief, chain, eye

C0 = (0.0, -0.42, 2.0)        # default board centre (0.42 out from the wall, its middle 2.0 up)


def paint(hx, seed=0.0):
    return mat(hx, "plain", seed=seed)


def wood(hx, grain=(0, 1, 0), seed=0.0):
    return mat(hx, "wood", grain=grain, seed=seed)


# ------------------------------------------------------------------------------------------------------------------
# outlines
# ------------------------------------------------------------------------------------------------------------------
def cartouche(w, h, r, crest=0.0):
    pts = []
    for (cx, cy, a0) in ((w / 2, -h / 2, 180), (w / 2, h / 2, 270), (-w / 2, h / 2, 0), (-w / 2, -h / 2, 90)):
        for k in range(9):
            a = math.radians(a0 - 90 * k / 8)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        if cy > 0 and cx > 0 and crest:
            pass
    if crest:
        # a round crest on the top edge (between the 2nd and 3rd corner)
        top = [(crest * math.cos(math.radians(a)), h / 2 + crest * 0.75 * math.sin(math.radians(a))) for a in
               range(0, 181, 12)]
        pts = pts[:18] + top + pts[18:]
    return pts


def heater(w, h):
    half = [(0, -h / 2), (w * 0.2, -h * 0.4), (w * 0.38, -h * 0.18), (w / 2, h * 0.12), (w / 2, h / 2 - 0.01),
            (w * 0.25, h / 2), (0, h / 2 - 0.02)]
    return cr(mirror_x(half), 5)


def pointed_arch(w, h):
    ys = h / 2 - 0.866 * w
    out = [(-w / 2, -h / 2 + 0.03), (-w / 2 + 0.03, -h / 2), (w / 2 - 0.03, -h / 2), (w / 2, -h / 2 + 0.03)]
    for k in range(13):
        a = math.radians(60 * k / 12)
        out.append((-w / 2 + w * math.cos(a), ys + w * math.sin(a)))
    for k in range(1, 13):
        a = math.radians(120 + 60 * k / 12)
        out.append((w / 2 + w * math.cos(a), ys + w * math.sin(a)))
    return out


def arch_top(w, h):
    r = w / 2
    out = [(-w / 2, -h / 2), (w / 2, -h / 2)]
    for k in range(21):
        a = math.radians(180 * k / 20)
        out.append((r * math.cos(a), h / 2 - r + r * math.sin(a)))
    return out


def hexagon(w, h):
    return [(w / 2, 0), (w / 4, h / 2), (-w / 4, h / 2), (-w / 2, 0), (-w / 4, -h / 2), (w / 4, -h / 2)]


def leaf(w, h):
    pts = [(0, -h / 2)]
    for k in range(1, 6):
        t = k / 6
        y = -h / 2 + h * t
        x = w / 2 * math.sin(math.pi * t) ** 0.8
        pts.append((x * (1.0 if k % 2 else 0.86), y))
    pts.append((0, h / 2))
    return cr(mirror_x(pts), 4)


def chamfered(w, h, c):
    return [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2),
            (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]


# ------------------------------------------------------------------------------------------------------------------
# emblem pieces
# ------------------------------------------------------------------------------------------------------------------
def key(B, fr, at, ang, s=1.0, m=S.SILVER, d=0.007, z=0.0):
    bow = cr([(0.0, -0.034), (0.03, -0.02), (0.034, 0.012), (0.012, 0.036), (-0.012, 0.036), (-0.034, 0.012),
              (-0.03, -0.02)], 4)
    relief(B, fr, xf(bow, 1.0, (0, 0), -math.pi / 2), d, m, 0.002, holes=[ellipse(0.015, 0.015, 20)], at=at, ang=ang,
           s=s, z=z)
    ca, sa = math.cos(ang), math.sin(ang)
    P = lambda t, q=0.0: (at[0] + s * (ca * t - sa * q), at[1] + s * (sa * t + ca * q))
    relief(B, fr, rrect(0.17, 0.014, 0.004), d, m, 0.002, at=P(0.115), ang=ang, s=s, z=z)
    for (t, ln) in ((0.17, 0.035), (0.19, 0.028)):
        relief(B, fr, rrect(0.012, ln, 0.002), d, m, 0.002, at=P(t, -ln / 2), ang=ang, s=s, z=z)
    relief(B, fr, rrect(0.012, 0.03, 0.003), d * 1.3, m, 0.002, at=P(0.045), ang=ang, s=s, z=z)


def wheat_sheaf(B, fr, at, h=0.3, m_stalk=None, m_ear=None, m_tie=None, n=9, d=0.006):
    m_stalk = m_stalk or paint("#c8a04a")
    m_ear = m_ear or mat("#d9ae4f", "straw", grain=(0, 0, 1))
    m_tie = m_tie or paint("#7a2a1e")
    x0, y0 = at
    for i in range(n):
        t = (i - (n - 1) / 2) / ((n - 1) / 2)
        top = (x0 + t * h * 0.32, y0 + h * 0.36 - abs(t) * h * 0.06)
        mid = (x0 + t * 0.012, y0 - h * 0.02)
        bot = (x0 + t * h * 0.16, y0 - h * 0.5)
        pts = [tuple(fr.p(u, v, 0.004 + 0.003 * (i % 3))) for (u, v) in cr([bot, mid, top], 6, False)]
        B.add(tube(pts, 0.0035), m_stalk)
        # the ear: grains in pairs along the last part, leaning up and out
        ang = math.atan2(top[1] - mid[1], top[0] - mid[0])
        for k in range(5):
            tt = 0.74 + 0.05 * k
            c = (mid[0] + (top[0] - mid[0]) * tt, mid[1] + (top[1] - mid[1]) * tt)
            for side in (-1, 1):
                relief(B, fr, ellipse(0.011, 0.0055, 10), d, m_ear, 0.002, at=(c[0] + side * 0.005 * math.sin(ang),
                                                                                  c[1] - side * 0.005 * math.cos(ang)),
                       ang=ang + side * 0.5, z=0.004 + 0.003 * (i % 3))
        relief(B, fr, ellipse(0.009, 0.006, 10), d, m_ear, 0.002, at=top, ang=ang, z=0.004 + 0.003 * (i % 3))
    relief(B, fr, rrect(0.07, 0.022, 0.006), d * 1.6, m_tie, 0.003, at=(x0, y0 - h * 0.05), z=0.008)


def bow_and_string(B, c, span=0.56, rise=0.09, m_wood=None, axis_u=(0, 1, 0)):
    """A longbow lying in the plane of axis_u and z, its back up; returns the limb tip points."""
    m_wood = m_wood or wood("#6e4422", grain=(0, 1, 0), seed=2.0)
    c = np.asarray(c, float)
    U = np.asarray(axis_u, float)
    pts = []
    for i in range(33):
        t = -1 + 2 * i / 32
        z = rise * (1 - t * t) - 0.012 * (abs(t) ** 6)
        pts.append(tuple(c + U * (t * span / 2) + (0, 0, z)))
    B.add(tube(pts, 0.012, radii=lambda t: 0.0045 + 0.009 * math.sin(math.pi * t) ** 0.6), m_wood)
    # leather grip
    B.add(lathe([(0.0135, -0.03), (0.0135, 0.03)], tuple(c + (0, 0, rise)), U, 12), mat("#3a2414", "cloth"))
    tips = [c + U * (-span / 2) + (0, 0, -0.012), c + U * (span / 2) + (0, 0, -0.012)]
    B.add(tube([tuple(tips[0]), tuple(tips[1])], 0.0022), paint("#d8cfb4"))
    return tips


def arrow(B, p0, p1, m_shaft=None, m_head=S.IRON, m_fl=None, r=0.0045):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    m_shaft = m_shaft or wood("#b08a5a", grain=tuple(p1 - p0))
    m_fl = m_fl or paint("#e9e3d3")
    ax = S.KS.unit(p1 - p0)
    B.add(tube([tuple(p0), tuple(p1 - ax * 0.03)], r), m_shaft)
    B.add(lathe([(r * 2.6, 0), (0.0, 0.045)], tuple(p1 - ax * 0.03), ax, 4, smooth=False), m_head)
    side = S.KS.unit(np.cross(ax, (1, 0, 0))) if abs(ax[0]) < 0.9 else S.KS.unit(np.cross(ax, (0, 0, 1)))
    for sgn in (-1, 1):
        fr = F(p0 + ax * 0.01, ax, side * sgn)
        B.add(shape([[(0, 0), (0.07, 0), (0.055, 0.02), (0.0, 0.022)]], fr.moved(w=-0.001), 0.002, 0.0008), m_fl)


def scissors(B, fr, at, s=1.0, m=S.SILVER, d=0.008):
    for (sgn, z) in ((1, 0.0), (-1, d * 0.9)):
        ang = math.pi / 2 + sgn * 0.32
        blade = [(0, -0.013), (0.13, -0.006), (0.2, 0.0), (0.14, 0.009), (0, 0.016)]
        relief(B, fr, blade, d, m, 0.0025, at=at, ang=ang, s=s, z=z)
        ca, sa = math.cos(ang + math.pi), math.sin(ang + math.pi)
        ring_c = (at[0] + s * (ca * 0.085 - sa * sgn * 0.012), at[1] + s * (sa * 0.085 + ca * sgn * 0.012))
        relief(B, fr, rrect(0.07, 0.012, 0.004), d, m, 0.002, at=((at[0] + ring_c[0]) / 2, (at[1] + ring_c[1]) / 2),
               ang=ang + math.pi, s=s, z=z)
        relief(B, fr, ellipse(0.033, 0.026, 26), d, m, 0.0025, holes=[ellipse(0.022, 0.016, 22)], at=ring_c, ang=ang,
               s=s, z=z)
    B.add(sphere(tuple(fr.p(at[0], at[1], 2 * d + 0.002)), 0.008 * s, 8, 0.5), S.BRASS)


def horseshoe(B, fr, at, R=0.1, m=S.IRON, w=0.022, z=0.0):
    pts = []
    for i in range(41):
        a = math.radians(112 + (428 - 112) * i / 40)
        pts.append(tuple(fr.p(at[0] + R * 0.92 * math.cos(a), at[1] + R * math.sin(a), z + w * 0.45)))
    B.add(tube(pts, w * 0.5, square=True, tilt=0.0), m)
    for i in range(8):
        a = math.radians(140 + i * (260 / 7)) if i < 8 else 0
        p = fr.p(at[0] + R * 0.92 * math.cos(a), at[1] + R * math.sin(a), z + w * 0.95)
        B.add(sphere(tuple(p), 0.0042, 6, 0.4), S.IRON_RUST)


def lantern(B, top, h=0.17, w=0.1, glow=(1.0, 0.62, 0.28), m=S.IRON):
    """A four-sided iron lantern hanging from `top` (its ring), panes of warm glass (emission for the glow pass)."""
    top = np.asarray(top, float)
    c = top - (0, 0, 0.035 + h / 2)
    hw = w / 2
    B.add(torus(F(top, (0, 1, 0), (0, 0, 1)), 0.014, 0.0035, 16, 6), m)
    B.add(lathe([(0.0, h / 2 + 0.05), (0.012, h / 2 + 0.035), (hw * 1.25, h / 2 + 0.005), (hw * 1.15, h / 2 - 0.005),
                 (0.0, h / 2 - 0.005)], tuple(c), (0, 0, 1), 4, ref=(1, 1, 0), smooth=False), m)
    B.add(lathe([(0.0, -h / 2 - 0.02), (hw * 1.15, -h / 2 - 0.012), (hw * 1.2, -h / 2), (0.0, -h / 2 + 0.006)],
                tuple(c), (0, 0, 1), 4, ref=(1, 1, 0), smooth=False), m)
    B.add(sphere(tuple(c - (0, 0, h / 2 + 0.03)), 0.01, 6), m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.add(tube([tuple(c + (sx * hw, sy * hw, -h / 2)), tuple(c + (sx * hw, sy * hw, h / 2))], 0.0045,
                       square=True), m)
    glass = mat("#e8b060", "glass", em=glow)
    B.add(S.solids([S.KS.box(tuple(c), (w * 0.96, w * 0.96, h * 0.98), S.lin("#e8b060"), S.K["glass"], 1.0,
                             em=glow, bev=0.002)]))
    # a candle flame inside reads through the panes only as a warmer middle
    _ = glass


# ------------------------------------------------------------------------------------------------------------------
# the signs
# ------------------------------------------------------------------------------------------------------------------
def bank(B):
    E.bracket_scroll(B, 0.76, S.IRON, gilt=S.GOLD, finial="ball")
    bd = Board(B, (0.0, -0.42, 1.96), cartouche(0.54, 0.38, 0.05, crest=0.075), 0.034, paint("#1c2a48"), rim=S.GOLD,
               rim_w=0.02)

    def emb(B, fr):
        key(B, fr, (-0.17, -0.12), math.radians(36), 1.35, S.SILVER)
        key(B, fr, (0.17, -0.12), math.radians(144), 1.35, S.SILVER, z=0.006)
        # the coin: a raised disc with a rim and a crown on it
        relief(B, fr, ellipse(0.088, 0.088, 48), 0.014, S.GOLD, 0.004, at=(0, -0.005), z=0.012)
        relief(B, fr, ellipse(0.088, 0.088, 48), 0.006, S.GOLD, 0.002, holes=[ellipse(0.074, 0.074, 48)],
               at=(0, -0.005), z=0.026)
        crown = [(-0.05, -0.03), (0.05, -0.03), (0.055, 0.025), (0.03, 0.0), (0.0, 0.04), (-0.03, 0.0), (-0.055, 0.025)]
        relief(B, fr, crown, 0.007, mat("#e0b04a", "metal", seed=3.5), 0.002, at=(0, -0.0), s=0.85, z=0.026)
        for x in (-0.047, 0, 0.047):
            B.add(sphere(tuple(fr.p(x, 0.026 if x else 0.04, 0.034)), 0.006, 6), S.GOLD)
        B.add(sphere(tuple(fr.p(0, 0.2, 0.002)), 0.022, 12, 0.5), S.GOLD)   # a boss in the crest

    bd.emb(emb)
    hang(B, bd, 0.17, m=S.IRON)


def warriors_guild(B):
    E.bracket_heavy(B, 0.78, S.IRON, finial="spear")
    c = (0.0, -0.44, 1.98)
    bd = Board(B, c, heater(0.44, 0.52), 0.036, paint("#7e1d18"), rim=S.IRON, rim_w=0.024, rim_d=0.012)

    def emb(B, fr):
        # a gold chevron band, crossed swords, a round boss where they cross
        E.sword(B, fr, (-0.105, 0.115), math.radians(-58), 0.46, z=0.0)
        E.sword(B, fr, (0.105, 0.115), math.radians(-122), 0.46, z=0.013)
        relief(B, fr, ellipse(0.04, 0.04, 32), 0.016, S.IRON, 0.006, at=(0, -0.025), z=0.0)
        B.add(sphere(tuple(fr.p(0, -0.025, 0.017)), 0.02, 12, 0.45), S.GOLD)
        for (x, y) in ((-0.17, 0.215), (0.17, 0.215), (0, -0.215)):
            B.add(sphere(tuple(fr.p(x, y, 0.0)), 0.009, 8, 0.6), S.IRON)

    bd.emb(emb)
    hang(B, bd, 0.15, m=S.IRON, kind="hook")


def mages_guild(B):
    orb = mat("#7a4fd0", "glass", seed=2.0, em=(0.55, 0.3, 1.0))
    E.bracket_swan(B, 0.78, S.IRON, S.SILVER, orb=orb)
    c = (0.0, -0.44, 1.97)
    bd = Board(B, c, pointed_arch(0.38, 0.54), 0.032, paint("#33204f"), rim=S.SILVER, rim_w=0.02)

    def emb(B, fr):
        cres = E.crescent_poly(0.11, 0.05, 0.095, 64, a0=math.radians(25))
        relief(B, fr, cres, 0.012, S.SILVER, 0.004, at=(-0.02, -0.04))
        relief(B, fr, E.star_poly(0.022, 0.055, 5), 0.012, S.GOLD, 0.003, at=(0.06, 0.0))
        for (x, y, r) in ((-0.07, 0.15, 0.022), (0.08, 0.14, 0.016), (0.0, 0.2, 0.014), (-0.1, -0.18, 0.014),
                          (0.11, -0.16, 0.018)):
            relief(B, fr, E.star_poly(r * 0.4, r, 5), 0.006, S.GOLD, 0.002, at=(x, y))

    bd.emb(emb)
    hang(B, bd, 0.12, m=S.IRON)


def rangers_guild(B):
    E.bracket_branch(B, 0.8)
    c = (0.0, -0.46, 1.98)
    bd = Board(B, c, leaf(0.4, 0.56), 0.034, paint("#3d5a2c"), rim=wood("#6a4a2a", grain=(0, 0, 1)), rim_w=0.018)

    def emb(B, fr):
        cream = paint("#e6dcc0")
        head = [(0, -0.14), (0.028, -0.125), (0.042, -0.06), (0.05, -0.0), (0.065, 0.03), (0.1, 0.05), (0.07, 0.065),
                (0.035, 0.075), (0, 0.07)]
        relief(B, fr, cr(mirror_x(head), 3), 0.01, cream, 0.003, at=(0, -0.04))
        for sgn in (-1, 1):
            base = (sgn * 0.03, 0.03)
            main = [base, (sgn * 0.06, 0.08), (sgn * 0.08, 0.15), (sgn * 0.075, 0.22), (sgn * 0.05, 0.26)]
            pts = [tuple(fr.p(u, v, 0.008)) for (u, v) in cr(main, 5, False)]
            B.add(tube(pts, 0.008, radii=lambda t: 0.009 - 0.005 * t), cream)
            for (a, b) in (((sgn * 0.065, 0.1), (sgn * 0.12, 0.13)), ((sgn * 0.078, 0.16), (sgn * 0.13, 0.21)),
                           ((sgn * 0.07, 0.2), (sgn * 0.035, 0.25))):
                B.add(tube([tuple(fr.p(*a, 0.008)), tuple(fr.p(*b, 0.008))], 0.006,
                           radii=lambda t: 0.006 - 0.003 * t), cream)
        B.add(sphere(tuple(fr.p(-0.022, -0.005, 0.01)), 0.006, 6, 0.5), paint("#1d1a16"))
        B.add(sphere(tuple(fr.p(0.022, -0.005, 0.01)), 0.006, 6, 0.5), paint("#1d1a16"))

    bd.emb(emb)
    hang(B, bd, 0.08, m=S.IRON_RUST, kind="rod")


def blacksmith(B):
    E.bracket_heavy(B, 0.78, S.IRON, finial="ball")
    c = np.array((0.0, -0.44, 1.98))
    anvil = [(-0.25, 0.045), (-0.16, 0.06), (0.2, 0.06), (0.2, 0.025), (0.15, 0.0), (0.085, -0.02), (0.075, -0.075),
             (0.14, -0.1), (0.15, -0.13), (-0.12, -0.13), (-0.11, -0.1), (-0.05, -0.075), (-0.06, -0.02),
             (-0.12, 0.005), (-0.2, 0.02)]
    m = mat("#4a4542", "metal", seed=4.0)
    th = 0.06
    B.add(shape([anvil], F(c - (th / 2, 0, 0), (0, 1, 0), (0, 0, 1)).moved(v=0.03), th, 0.01), m)
    # a bright worn top face
    B.add(shape([[(-0.155, 0.054), (0.195, 0.054), (0.195, 0.062), (-0.155, 0.062)]],
                F(c - (th / 2 - 0.004, 0, 0), (0, 1, 0), (0, 0, 1)).moved(v=0.03), th - 0.008, 0.002),
          mat("#8c8680", "metal", seed=5.0))
    top = c + (0, 0, 0.03 + 0.062)
    h0 = top + (0.0, 0.03, 0.028)
    B.add(S.solids([S.KS.box(tuple(h0), (0.1, 0.045, 0.05), S.lin("#6d6863"), S.K["metal"], 2.0,
                             R=S.KS.frame_of((0, 1, 0), (1, 0, 0)), bev=0.008)]))
    B.add(tube([tuple(h0 + (0.0, -0.02, 0.0)), tuple(h0 + (0.0, -0.24, -0.02))], 0.011, radii=lambda t: 0.011 - 0.003 * t),
          wood("#7a5531", grain=(0, 1, 0)))
    for fr in S.board_faces(c + (0, 0, 0.03), th / 2):
        relief(B, fr, cr([(-0.03, -0.035), (0.0, 0.0), (0.03, -0.035), (0.0, 0.02)], 3), 0.004, S.IRON_RUST, 0.0015,
               at=(0.0, -0.06))
    for y in (-0.16, 0.12):
        p = c + (0, y, 0.03 + 0.06)
        eye(B, p + (0, 0, 0.012))
        chain(B, (0, p[1], ZA - 0.012), p + (0, 0, 0.024), S.IRON)
        eye(B, (0, p[1], ZA - 0.01), R=0.012)


def carpenter(B):
    E.bracket_timber(B, 0.76, "#5a3a22")
    c = (0.0, -0.42, 2.0)
    bd = Board(B, c, chamfered(0.54, 0.32, 0.04), 0.036, wood("#a57a48", grain=(0, 1, 0), seed=3.0),
               rim=wood("#5d3d22", grain=(0, 1, 0), seed=4.0), rim_w=0.024)

    def emb(B, fr):
        # a hand saw
        blade = [(-0.17, -0.035), (0.08, 0.0), (0.08, 0.06), (-0.17, 0.03)]
        teeth = []
        for k in range(17):
            t = k / 16
            teeth.append((-0.17 + 0.25 * t, -0.035 + 0.035 * t - (0.008 if k % 2 else 0.0)))
        poly = [teeth[0]] + teeth[1:] + [(0.08, 0.06), (-0.17, 0.03)]
        relief(B, fr, poly, 0.006, S.SILVER, 0.0015, at=(-0.02, 0.02))
        handle = cr([(0.07, -0.01), (0.15, -0.02), (0.17, 0.05), (0.12, 0.09), (0.07, 0.07)], 4)
        relief(B, fr, handle, 0.012, wood("#6e3f1e", grain=(1, 0, 0)), 0.004, holes=[ellipse(0.022, 0.014, 14,
                                                                                             (0.125, 0.035))],
               at=(-0.02, 0.02))
        for p in ((0.085, 0.04), (0.085, 0.015)):
            B.add(sphere(tuple(fr.p(p[0] - 0.02, p[1] + 0.02, 0.012)), 0.005, 6, 0.5), S.BRASS)
        # a try square below
        sq = [(-0.2, -0.12), (0.02, -0.12), (0.02, -0.095), (-0.175, -0.095), (-0.175, 0.0), (-0.2, 0.0)]
        relief(B, fr, sq, 0.007, S.IRON, 0.002)
        relief(B, fr, rrect(0.03, 0.11, 0.004), 0.011, wood("#3d2614", grain=(0, 1, 0)), 0.003, at=(-0.187, -0.055))

    bd.emb(emb)
    hang(B, bd, 0.2, m=S.IRON, kind="hook")


def bowyer(B):
    E.bracket_scroll(B, 0.8, S.IRON, finial="spear")
    c = np.array((0.0, -0.43, 2.03))
    tips = bow_and_string(B, c, 0.62, 0.1)
    for t in tips:
        top = np.array((0, t[1] + (0.04 if t[1] < c[1] else -0.04), ZA - 0.012))
        q = t + (0, 0.0, 0.01)
        chain(B, top, q, S.IRON)
        eye(B, top + (0, 0, 0.002), R=0.012)
    # three arrows hung point down through the string, fanned
    for (sgn, dx) in ((-1, -0.012), (1, 0.012)):
        top = c + (dx, sgn * 0.2, 0.2)
        bot = c + (dx, -sgn * 0.2, -0.2)
        arrow(B, top, bot, m_fl=paint("#b5352a"))


def tailor(B):
    E.bracket_scroll(B, 0.74, S.IRON, finial="curl")
    bd = Board(B, C0, rrect(0.42, 0.42, 0.06), 0.03, paint("#e3d5b6"), rim=wood("#4c2f1c", grain=(0, 1, 0)), rim_w=0.02)

    def emb(B, fr):
        scissors(B, fr, (-0.03, -0.02), 1.15)
        # a needle with red thread swinging round it
        relief(B, fr, [(0, -0.003), (0.2, -0.0012), (0.215, 0), (0.2, 0.0012), (0, 0.003)], 0.004, S.SILVER, 0.001,
               at=(0.06, -0.16), ang=math.radians(70))
        pts = []
        for i in range(40):
            t = i / 39
            a = 2.4 * math.pi * t
            pts.append(tuple(fr.p(0.075 + 0.07 * math.cos(a) * (1 - 0.3 * t) + 0.03 * t,
                                  -0.15 + 0.2 * t + 0.03 * math.sin(a), 0.006 + 0.002 * math.sin(a))))
        B.add(tube(pts, 0.0035), paint("#a8241f"))

    bd.emb(emb)
    hang(B, bd, 0.14, m=S.IRON)


def weaver(B):
    E.bracket_timber(B, 0.76, "#4b3020")
    # a pole hung under the arm, a woven banner on it
    y0, y1, z = -0.2, -0.64, ZA - 0.09
    B.add(tube([(0, y0 - 0.03, z), (0, y1 + 0.03, z)], 0.012), wood("#7a5532"))
    for y in (y0 - 0.03, y1 + 0.03):
        B.add(sphere((0, y, z), 0.018, 10), wood("#5a3a22"))
    for y in (y0 + 0.02, y1 - 0.02):
        B.add(tube([(0, y, ZA - 0.03), (0, y, z + 0.012)], 0.0035), paint("#a68a5c"))
    w = abs(y1 - y0) - 0.06
    h = 0.5
    cy = (y0 + y1) / 2
    ban = [(-w / 2, 0), (w / 2, 0), (w / 2, -h), (0, -h + 0.09), (-w / 2, -h)]
    cloth = mat("#e7dcc2", "cloth", seed=1.0)
    th = 0.012
    # gentle folds: the banner as a few vertical strips set at slightly different depths
    fr = F((-th / 2, cy, z - 0.01), (0, 1, 0), (0, 0, 1))
    B.add(shape([ban], fr, th, 0.004), cloth)
    # woven bands (weft stripes) and a chequer band
    for (v0, v1, col) in ((-0.06, -0.1, "#8a2d2a"), (-0.13, -0.15, "#2f4c6b"), (-0.33, -0.37, "#8a2d2a"),
                          (-0.39, -0.41, "#2f4c6b")):
        band = [(-w / 2 + 0.001, v1), (w / 2 - 0.001, v1), (w / 2 - 0.001, v0), (-w / 2 + 0.001, v0)]
        for frf in S.board_faces((0, cy, z - 0.01), th / 2):
            B.add(shape([band], frf.moved(w=-0.001), 0.003, 0.001), mat(col, "cloth"))
    for k in range(8):
        u0 = -w / 2 + w * k / 8
        sq = [(u0, -0.25), (u0 + w / 8, -0.25), (u0 + w / 8, -0.21), (u0, -0.21)]
        if k % 2 == 0:
            for frf in S.board_faces((0, cy, z - 0.01), th / 2):
                B.add(shape([sq], frf.moved(w=-0.001), 0.003, 0.001), mat("#6b5a2a", "cloth"))
    # a shuttle tied on the face
    for frf in S.board_faces((0, cy, z - 0.01), th / 2):
        sh = cr([(-0.11, 0), (-0.05, 0.022), (0.05, 0.022), (0.11, 0), (0.05, -0.022), (-0.05, -0.022)], 4)
        relief(B, frf, sh, 0.016, wood("#8c5f33", grain=(1, 0, 0)), 0.006, at=(0, -0.3), ang=0.25)
        relief(B, frf, ellipse(0.035, 0.009, 14), 0.008, paint("#c9b892"), 0.002, at=(0, -0.3), ang=0.25, z=0.014)
    # tassels on the tails
    for u in (-w / 2 + 0.01, w / 2 - 0.01):
        p = np.array((0, cy + u, z - 0.01 - h))
        B.add(tube([tuple(p), tuple(p - (0, 0, 0.05))], 0.006, radii=lambda t: 0.004 + 0.006 * t), paint("#8a2d2a"))


def jeweler(B):
    E.bracket_scroll(B, 0.72, S.GOLD, gilt=S.GOLD, finial="ball")
    c = (0.0, -0.4, 1.98)
    rh = [(0, -0.2), (0.2, 0), (0, 0.2), (-0.2, 0)]
    bd = Board(B, c, cr(rh, 3), 0.03, paint("#141618"), rim=S.GOLD, rim_w=0.018)

    def emb(B, fr):
        ruby = mat("#b0101e", "glass", seed=3.0)
        # gold ring under the gem
        B.add(torus(fr.moved(0, -0.055, 0.012), 0.06, 0.009, 36, 10), S.GOLD)
        # brilliant-cut gem: crown facets (8 sided), table on top
        B.add(lathe([(0.0, 0.0), (0.062, 0.0), (0.066, 0.006), (0.044, 0.028), (0.0, 0.03)], tuple(fr.p(0, 0.035, 0.0)),
                    fr.N, 8, smooth=False, ref=fr.U), ruby)
        for a in range(4):
            ang = math.pi / 4 + a * math.pi / 2
            p = fr.p(0.064 * math.cos(ang), 0.035 + 0.064 * math.sin(ang), 0.008)
            B.add(sphere(tuple(p), 0.008, 6, 0.8), S.GOLD)
        for (x, y) in ((-0.12, 0.0), (0.12, 0.0), (0.0, 0.14)):
            B.add(lathe([(0.0, 0.0), (0.016, 0.0), (0.011, 0.01), (0.0, 0.011)], tuple(fr.p(x, y)), fr.N, 6, smooth=False,
                        ref=fr.U), mat("#dfe8f0", "glass"))

    bd.emb(emb)
    hang(B, bd, 0.06, m=S.GOLD)


def alchemist(B):
    E.bracket_scroll(B, 0.74, S.IRON, finial="curl", gilt=S.BRASS)
    bd = Board(B, C0, hexagon(0.5, 0.4), 0.032, paint("#1d3a38"), rim=S.BRASS, rim_w=0.02)

    def emb(B, fr):
        glassm = mat("#c9dcd6", "glass", seed=1.0)
        body = ellipse(0.1, 0.1, 40, (0, -0.06))
        neck = [(-0.025, 0.02), (0.025, 0.02), (0.025, 0.11), (0.035, 0.12), (-0.035, 0.12), (-0.025, 0.11)]
        relief(B, fr, body, 0.014, glassm, 0.005)
        relief(B, fr, neck, 0.012, glassm, 0.004)
        liquid = [p for p in ellipse(0.088, 0.088, 40, (0, -0.06)) if p[1] < -0.05] + [(-0.087, -0.05)]
        liq = [(x, max(y, -0.148)) for (x, y) in liquid]
        liq = [(0.087, -0.05)] + sorted(liq, key=lambda p: math.atan2(p[1] + 0.06, p[0]))
        relief(B, fr, S.ccw(liquid), 0.008, mat("#4fb04a", "glass", em=(0.3, 0.9, 0.3)), 0.003, z=0.012)
        relief(B, fr, rrect(0.04, 0.03, 0.006), 0.016, wood("#8a6a44", grain=(1, 0, 0)), 0.005, at=(0, 0.13))
        for (x, y, r) in ((0.0, 0.04, 0.009), (0.015, 0.075, 0.006), (-0.012, 0.1, 0.005)):
            B.add(sphere(tuple(fr.p(x, y, 0.012)), r, 8, 0.6), glassm)
        # little stars of brass either side
        for (x, y) in ((-0.17, 0.08), (0.17, -0.08)):
            relief(B, fr, E.star_poly(0.008, 0.022, 4), 0.005, S.BRASS, 0.0015, at=(x, y))

    bd.emb(emb)
    hang(B, bd, 0.12, m=S.IRON)


def scribe(B):
    E.bracket_scroll(B, 0.74, S.IRON, finial="ball")
    c = np.array(C0)
    w, h = 0.44, 0.3
    paper = paint("#e9dcbf")
    th = 0.012
    B.add(shape([rrect(w, h, 0.004)], F(c - (th / 2, 0, 0), (0, 1, 0), (0, 0, 1)), th, 0.003), paper)
    # rolled ends top and bottom (rolls with a spiral end each)
    for (sz, rr) in ((h / 2 + 0.018, 0.022), (-h / 2 - 0.018, 0.026)):
        B.add(lathe([(0.0, -w / 2 - 0.012), (rr, -w / 2 - 0.012), (rr, w / 2 + 0.012), (0.0, w / 2 + 0.012)],
                    tuple(c + (0, 0, sz)), (0, 1, 0), 24), paper)
        for sy in (-1, 1):
            fr = F(c + (0, sy * (w / 2 + 0.0125), sz), (1, 0, 0), (0, 0, 1))
            if sy < 0:
                fr = fr.flip()
            B.add(tube(S.spiral(fr, 0.003, rr * 0.9, 2.2, 40), 0.0018), paint("#b8a47c"))
    for fr in S.board_faces(c, th / 2):
        # writing lines (no letters), a quill and an ink pot
        for k in range(6):
            v = 0.1 - k * 0.035
            ln = 0.26 if k % 3 != 2 else 0.17
            relief(B, fr, rrect(ln, 0.006, 0.002), 0.0015, paint("#5b4a36"), 0.0005, at=(-0.07 + ln / 2 - 0.13, v))
        pot = cr([(-0.04, -0.13), (0.04, -0.13), (0.045, -0.09), (0.022, -0.065), (0.025, -0.05), (-0.025, -0.05),
                  (-0.022, -0.065), (-0.045, -0.09)], 3)
        relief(B, fr, pot, 0.014, mat("#1c1f24", "glass"), 0.005, at=(0.13, 0.0))
        quill = cr([(0.0, 0.0), (0.03, 0.06), (0.045, 0.16), (0.03, 0.24), (0.012, 0.2), (0.004, 0.1)], 4)
        relief(B, fr, quill, 0.006, paint("#f2efe8"), 0.002, at=(0.12, -0.08), ang=-0.35, z=0.012)
        pts = [tuple(fr.p(*xf([(0.006, -0.02), (0.02, 0.12), (0.03, 0.24)], 1.0, (0.12, -0.08), -0.35)[i], 0.02))
               for i in range(3)]
        B.add(tube(cr3(pts, 6), 0.0025), paint("#cfc6b2"))
    hang(B, type("bd", (), {"top_points": lambda self, du: [c + (0, -du, h / 2 + 0.04), c + (0, du, h / 2 + 0.04)]})(),
         0.16, m=S.IRON, eyes=False)


def baker(B):
    E.bracket_scroll(B, 0.76, S.IRON, gilt=S.GOLD, finial="curl")
    c = np.array((0.0, -0.43, 1.98))
    P = [(-0.06, -0.1), (0.0, -0.025), (0.07, 0.06), (0.15, 0.11), (0.22, 0.06), (0.23, -0.04), (0.16, -0.12),
         (0.05, -0.14), (-0.05, -0.14), (-0.16, -0.12), (-0.23, -0.04), (-0.22, 0.06), (-0.15, 0.11), (-0.07, 0.06),
         (0.0, -0.025), (0.06, -0.1)]
    dense = cr(P, 6, False)
    pts = []
    n = len(dense)
    for i, (u, v) in enumerate(dense):
        t = i / (n - 1)
        # over / under at the twist
        w = 0.022 * math.exp(-((t - 0.12) / 0.05) ** 2) - 0.022 * math.exp(-((t - 0.88) / 0.05) ** 2)
        pts.append(tuple(c + (w, u, v)))
    crust = mat("#a4622a", "plain", seed=2.0)
    B.add(tube(pts, 0.028, radii=lambda t: 0.02 + 0.012 * math.sin(math.pi * t) ** 0.4), crust)
    # gilded glaze: a thinner gold line along the top of the dough
    salt = mat("#f4efe2", "plain")
    rng = np.random.RandomState(4)
    for i in range(0, n, 5):
        u, v = dense[i]
        for side in (1, -1):
            B.add(sphere(tuple(c + (side * 0.025 + rng.uniform(-0.004, 0.004), u + rng.uniform(-0.01, 0.01),
                                    v + rng.uniform(-0.008, 0.008))), 0.0035, 5), salt)
    for y in (-0.15, 0.15):
        top = np.array((0, c[1] + y, ZA - 0.012))
        q = c + (0, y, 0.11 if abs(y) > 0 else 0.0) + (0, 0, 0.03)
        chain(B, top, q, S.IRON)
        eye(B, top + (0, 0, 0.002), R=0.012)


def butcher(B):
    E.bracket_heavy(B, 0.76, S.IRON, finial="ball")
    pig = [(0.23, 0.0), (0.225, 0.04), (0.16, 0.07), (0.13, 0.13), (0.1, 0.08), (0.0, 0.095), (-0.12, 0.09),
           (-0.2, 0.05), (-0.215, -0.005), (-0.19, -0.045), (-0.18, -0.12), (-0.14, -0.12), (-0.125, -0.065),
           (0.06, -0.065), (0.07, -0.12), (0.11, -0.12), (0.115, -0.05), (0.17, -0.035), (0.215, -0.03)]
    bd = Board(B, C0, cr(pig, 3), 0.036, paint("#d79a8c"), rim=paint("#7c3a33"), rim_w=0.012, rim_d=0.006)

    def emb(B, fr):
        relief(B, fr, ellipse(0.022, 0.028, 16), 0.008, paint("#c58072"), 0.003, at=(0.222, 0.015))
        for y in (0.005, 0.025):
            B.add(sphere(tuple(fr.p(0.236, y, 0.008)), 0.004, 6, 0.6), paint("#5c2a24"))
        B.add(sphere(tuple(fr.p(0.155, 0.04, 0.002)), 0.008, 8, 0.6), paint("#1b1614"))
        relief(B, fr, [(0, 0), (0.05, 0.0), (0.03, 0.06)], 0.008, paint("#c47c70"), 0.003, at=(0.1, 0.07))
        # a cleaver on the flank
        cl = [(-0.12, -0.03), (0.0, -0.03), (0.0, 0.05), (-0.11, 0.05), (-0.125, 0.035)]
        relief(B, fr, cl, 0.007, S.SILVER, 0.002, at=(-0.02, -0.01), s=0.7)
        relief(B, fr, ellipse(0.006, 0.006, 10), 0.002, paint("#1b1614"), 0.001, at=(-0.0865, 0.0145), z=0.007)
        relief(B, fr, rrect(0.07, 0.017, 0.006), 0.012, wood("#5b3418", grain=(1, 0, 0)), 0.004, at=(0.015, -0.0))
        for x in (0.0, 0.03):
            B.add(sphere(tuple(fr.p(x, 0.0, 0.012)), 0.0035, 6, 0.5), S.BRASS)
    bd.emb(emb)
    # a curly tail
    p = []
    for i in range(30):
        a = 2 * math.pi * 1.4 * i / 29
        p.append((0.0, C0[1] - 0.215 - 0.02 - 0.012 * math.cos(a) + 0.0, C0[2] + 0.01 + 0.015 * math.sin(a) + 0.0005 * i))
    B.add(tube(p, 0.005), paint("#d79a8c"))
    hang(B, bd, 0.12, m=S.IRON, kind="hook")


def fishmonger(B):
    E.bracket_scroll(B, 0.76, S.IRON, finial="curl")
    fish = [(0.25, 0.0), (0.2, 0.06), (0.08, 0.09), (-0.06, 0.07), (-0.16, 0.02), (-0.26, 0.09), (-0.23, 0.0),
            (-0.26, -0.09), (-0.16, -0.02), (-0.06, -0.06), (0.1, -0.075), (0.2, -0.05)]
    bd = Board(B, (0.0, -0.43, 1.99), cr(fish, 4), 0.04, paint("#6d8ea6"),
               rim=paint("#2f4658"), rim_w=0.01, rim_d=0.005)

    def emb(B, fr):
        belly = [(0.2, -0.045), (0.1, -0.068), (-0.06, -0.052), (-0.15, -0.018), (-0.05, -0.01), (0.12, -0.015)]
        relief(B, fr, cr(belly, 4), 0.004, paint("#c9d3d6"), 0.002)
        # scales: rows of small arcs
        for row in range(3):
            for k in range(7):
                x = -0.12 + k * 0.04 + (0.02 if row % 2 else 0)
                y = 0.035 - row * 0.025
                relief(B, fr, E.crescent_poly(0.014, 0.008, 0.013, 20, a0=math.pi), 0.003, paint("#4e7088"), 0.001,
                       at=(x, y))
        relief(B, fr, cr([(0.0, 0.0), (0.06, 0.03), (0.13, 0.0)], 4) + [(0.13, -0.01), (0.0, -0.01)], 0.006,
               paint("#3b5a70"), 0.002, at=(-0.07, 0.085))
        relief(B, fr, ellipse(0.04, 0.05, 20, (0.0, 0.0)), 0.003, paint("#55778f"), 0.0015, holes=[ellipse(0.034, 0.044,
                                                                                                         20)],
               at=(0.13, 0.0))
        B.add(sphere(tuple(fr.p(0.19, 0.02, 0.002)), 0.014, 10, 0.5), paint("#e8e2cf"))
        B.add(sphere(tuple(fr.p(0.192, 0.021, 0.006)), 0.008, 8, 0.5), paint("#14110f"))
    bd.emb(emb)
    hang(B, bd, 0.12, m=S.IRON)


def tanner(B):
    E.bracket_timber(B, 0.76, "#53361f")
    c = np.array((0.0, -0.42, 1.99))
    w, h = 0.46, 0.42
    pole = wood("#6b4a2b", grain=(0, 1, 0))
    poleV = wood("#6b4a2b", grain=(0, 0, 1))
    for z in (h / 2, -h / 2):
        B.add(tube([tuple(c + (0, -w / 2 - 0.03, z)), tuple(c + (0, w / 2 + 0.03, z))], 0.013), pole)
    for y in (-w / 2, w / 2):
        B.add(tube([tuple(c + (0, y, -h / 2 - 0.03)), tuple(c + (0, y, h / 2 + 0.03))], 0.013), poleV)
    hide = [(0.0, -0.17), (0.07, -0.16), (0.1, -0.12), (0.17, -0.13), (0.16, -0.07), (0.12, -0.03), (0.13, 0.05),
            (0.18, 0.1), (0.15, 0.15), (0.09, 0.12), (0.03, 0.16), (-0.03, 0.16), (-0.09, 0.12), (-0.15, 0.15),
            (-0.18, 0.1), (-0.13, 0.05), (-0.12, -0.03), (-0.16, -0.07), (-0.17, -0.13), (-0.1, -0.12), (-0.07, -0.16)]
    out = cr(hide, 3)
    th = 0.01
    B.add(shape([out], F(c - (th / 2, 0, 0), (0, 1, 0), (0, 0, 1)), th, 0.004), mat("#b4895a", "cloth", seed=2.0))
    for fr in S.board_faces(c, th / 2):
        relief(B, fr, offset(out, -0.03), 0.002, paint("#c49c6c"), 0.001)
    # lacing from the hide's points to the poles
    for (u, v) in hide[::2]:
        p = c + (0, u, v)
        # nearest pole point
        cand = [c + (0, u, h / 2), c + (0, u, -h / 2), c + (0, -w / 2, v), c + (0, w / 2, v)]
        q = min(cand, key=lambda x: np.linalg.norm(x - p))
        B.add(tube([tuple(p), tuple(q)], 0.0025), paint("#d8c49c"))
    for y in (-0.16, 0.16):
        top = np.array((0, c[1] + y, ZA - 0.012))
        chain(B, top, c + (0, y, h / 2 + 0.013), S.IRON)
        eye(B, top + (0, 0, 0.002), R=0.012)


def cooper(B):
    E.bracket_timber(B, 0.72, "#5a3a22")
    c = np.array((0.0, -0.42, 1.98))
    r, h = 0.11, 0.26
    E.barrel(B, c, r, h, "#8b5d33", S.IRON, axis=(0, 1, 0))
    # end staves seen at the near end: a head with a bung, and a bail over it
    for sy in (-1, 1):
        B.add(lathe([(0.0, 0.0), (r * 0.78, 0.0), (r * 0.78, 0.004)], tuple(c + (0, sy * (h / 2 - 0.012), 0)),
                    (0, sy, 0), 28), wood("#7b4f2b", grain=(0, 0, 1)))
    B.add(lathe([(0.012, -0.012), (0.014, 0.0), (0.0, 0.006)], tuple(c + (0, 0, r * 0.99)), (0, 0, 1), 12),
          wood("#4a2e18", grain=(0, 0, 1)))
    for y in (-0.13, 0.13):
        top = np.array((0, c[1] + y * 0.9, ZA - 0.012))
        q = c + (0, y * 0.75, r * 0.98)
        B.add(torus(F(q, (0, 1, 0), (0, 0, 1)), 0.014, 0.004, 14, 6), S.IRON)
        chain(B, top, q + (0, 0, 0.014), S.IRON)
        eye(B, top + (0, 0, 0.002), R=0.012)


def general_store(B):
    E.bracket_scroll(B, 0.78, S.IRON, finial="curl", gilt=S.BRASS)
    c = np.array((0.0, -0.44, 2.0))
    # a hanging balance: a post from the arm, a beam in the sign plane, two pans on fine chains
    pv = c + (0, 0, 0.15)
    B.add(tube([(0, c[1], ZA - 0.01), tuple(pv + (0, 0, 0.02))], 0.006), S.BRASS)
    B.add(lathe([(0.0, -0.02), (0.016, -0.015), (0.016, 0.015), (0.0, 0.02)], tuple(pv), (1, 0, 0), 16), S.BRASS)
    beam = [tuple(c + (0, -0.22, 0.13)), tuple(pv), tuple(c + (0, 0.22, 0.13))]
    B.add(tube(cr3(beam, 6), 0.007, radii=lambda t: 0.005 + 0.004 * math.sin(math.pi * t)), S.BRASS)
    for y in (-0.22, 0.22):
        B.add(sphere(tuple(c + (0, y, 0.13)), 0.011, 8), S.BRASS)
    B.add(tube([tuple(pv + (0, 0, 0.0)), tuple(pv + (0, 0, -0.08))], 0.0035), S.BRASS)
    B.add(lathe([(0.0, 0.0), (0.008, 0.01), (0.0, 0.03)], tuple(pv + (0, 0, -0.1)), (0, 0, 1), 8, smooth=False), S.BRASS)
    for y in (-0.22, 0.22):
        top = c + (0, y, 0.12)
        pan_c = c + (0, y, -0.12)
        B.add(lathe([(0.0, -0.022), (0.06, -0.018), (0.085, 0.0), (0.082, 0.004), (0.058, -0.012), (0.0, -0.016)],
                    tuple(pan_c), (0, 0, 1), 32), S.BRASS)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.4
            q = pan_c + (0.08 * math.cos(a), 0.08 * math.sin(a), 0.002)
            B.add(tube([tuple(top), tuple(q)], 0.0018), S.BRASS)
    # goods on the pans: a little sack and coins
    B.add(sphere(tuple(c + (0, -0.22, -0.085)), 0.04, 12, 0.85), mat("#b8a07a", "cloth"))
    B.add(lathe([(0.012, 0.0), (0.018, 0.02)], tuple(c + (0, -0.22, -0.05)), (0, 0, 1), 12), mat("#b8a07a", "cloth"))
    for k in range(4):
        E.coin(B, tuple(c + (0, 0.22 + 0.004 * k, -0.12 + 0.006 + 0.007 * k)), (0, 0, 1), 0.028, 0.006, S.GOLD)


def provisioner(B):
    E.bracket_timber(B, 0.76, "#4f3420")
    bd = Board(B, C0, arch_top(0.42, 0.44), 0.034, paint("#6a2c26"), rim=wood("#3f2716", grain=(0, 0, 1)), rim_w=0.022)

    def emb(B, fr):
        wheat_sheaf(B, fr, (-0.06, 0.0), 0.34)
        # a coil of rope and a small lantern beside the sheaf
        pts = []
        for i in range(80):
            t = i / 79
            a = 2 * math.pi * 3.2 * t
            r = 0.05 - 0.02 * t
            pts.append(tuple(fr.p(0.1 + r * math.cos(a), -0.1 + r * 0.8 * math.sin(a), 0.006 + 0.004 * t)))
        B.add(tube(pts, 0.0065), mat("#c2a273", "straw", grain=(1, 0, 0)))
        relief(B, fr, rrect(0.045, 0.06, 0.006), 0.012, S.IRON, 0.003, at=(0.11, 0.05))
        relief(B, fr, rrect(0.03, 0.042, 0.004), 0.006, mat("#e6a85a", "glass", em=(1.0, 0.6, 0.25)), 0.002,
               at=(0.11, 0.05), z=0.008)
        relief(B, fr, [(-0.03, 0), (0.03, 0), (0, 0.025)], 0.01, S.IRON, 0.002, at=(0.11, 0.08))

    bd.emb(emb)
    hang(B, bd, 0.15, m=S.IRON)


def healer(B):
    E.bracket_scroll(B, 0.74, S.IRON, finial="ball", gilt=S.BRASS)
    bd = Board(B, C0, ellipse(0.2, 0.22, 64), 0.032, paint("#ece6d6"), rim=paint("#2e5e45"), rim_w=0.022)

    def emb(B, fr):
        relief(B, fr, rrect(0.024, 0.34, 0.01), 0.012, wood("#6a4426", grain=(0, 1, 0)), 0.005, at=(0, -0.005))
        relief(B, fr, ellipse(0.022, 0.016, 14), 0.014, wood("#5a381f"), 0.005, at=(0, 0.16))
        pts = []
        for i in range(70):
            t = i / 69
            v = -0.14 + 0.27 * t
            u = 0.045 * math.sin(2 * math.pi * 2.2 * t) * (1 - 0.3 * t)
            w = 0.012 + 0.011 * math.cos(2 * math.pi * 2.2 * t)
            pts.append(tuple(fr.p(u, v, w)))
        B.add(tube(pts, 0.009, radii=lambda t: 0.003 + 0.008 * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.5),
              mat("#3f7a3a", "plain", seed=1.0))
        hd = pts[-1]
        B.add(sphere(tuple(np.array(hd) + fr.U * 0.008 + fr.V * 0.006), 0.012, 10, 0.75), mat("#3f7a3a", "plain"))

    bd.emb(emb)
    hang(B, bd, 0.1, m=S.IRON)


def inn(B):
    E.bracket_scroll(B, 0.82, S.IRON, finial="curl", gilt=S.GOLD)
    c = (0.0, -0.38, 1.99)
    bd = Board(B, c, arch_top(0.38, 0.44), 0.032, paint("#7a2b20"), rim=S.GOLD, rim_w=0.018)

    def emb(B, fr):
        key(B, fr, (-0.11, -0.08), math.radians(60), 1.6, S.BRASS, d=0.009)
        # a candle in a holder
        relief(B, fr, ellipse(0.05, 0.012, 20), 0.01, S.BRASS, 0.003, at=(0.08, -0.12))
        relief(B, fr, rrect(0.028, 0.13, 0.004), 0.012, paint("#efe7d2"), 0.004, at=(0.08, -0.05))
        relief(B, fr, cr([(0, 0), (0.012, 0.025), (0, 0.06), (-0.012, 0.025)], 4), 0.008,
               mat("#ffcf6a", "glass", em=(1.0, 0.7, 0.3)), 0.003, at=(0.08, 0.02))
        for (x, y) in ((0.0, 0.15), (-0.12, 0.1), (0.13, 0.11)):
            relief(B, fr, E.star_poly(0.007, 0.018, 4), 0.004, S.GOLD, 0.0015, at=(x, y))

    bd.emb(emb)
    hang(B, bd, 0.12, m=S.IRON)
    # a lantern from the curled end
    lantern(B, (0, -0.86, ZA - 0.06), 0.15, 0.085)
    B.add(tube([(0, -0.82, ZA - 0.01), (0, -0.86, ZA - 0.045)], 0.0035), S.IRON)


def tavern(B):
    E.bracket_scroll(B, 0.76, S.IRON, finial="curl", gilt=S.GOLD)
    c = np.array((0.0, -0.44, 1.96))
    r, h = 0.085, 0.2
    prof = [(0.0, -h / 2), (r * 1.02, -h / 2)] + [(r * (1.0 - 0.1 * i / 8), -h / 2 + h * i / 8) for i in range(9)] + \
           [(r * 0.86, h / 2), (r * 0.8, h / 2 - 0.01), (0.0, h / 2 - 0.01)]
    B.add(lathe(prof, tuple(c), (0, 0, 1), 28, ref=(0, 1, 0)), wood("#86592f", grain=(0, 0, 1), seed=2.0))
    for f in (0.12, 0.88):
        z = -h / 2 + h * f
        rr = r * (1.0 - 0.1 * f) + 0.004
        B.add(lathe([(rr, z - 0.008), (rr + 0.002, z - 0.008), (rr + 0.002, z + 0.008), (rr, z + 0.008)], tuple(c),
                    (0, 0, 1), 28, cap0=False, cap1=False), S.BRASS)
    # handle on the wall side
    hp = [tuple(c + (0, r * 0.98, h * 0.3)), tuple(c + (0, r + 0.065, h * 0.28)), tuple(c + (0, r + 0.07, -h * 0.1)),
          tuple(c + (0, r * 0.97, -h * 0.3))]
    B.add(tube(cr3(hp, 6), 0.011, square=True, tilt=0.0), wood("#6e4626", grain=(0, 0, 1)))
    # foam heaped over the rim and running down one side
    foam = mat("#f3ead8", "plain", seed=3.0)
    rng = np.random.RandomState(7)
    for k in range(16):
        a = 2 * math.pi * k / 16
        B.add(sphere(tuple(c + (r * 0.78 * math.cos(a), r * 0.78 * math.sin(a), h / 2 + rng.uniform(0.0, 0.015))),
                     0.03 + rng.uniform(0, 0.008), 10), foam)
    for (x, y, z, s) in ((0.0, 0.0, h / 2 + 0.035, 0.045), (0.02, -0.02, h / 2 + 0.055, 0.03)):
        B.add(sphere(tuple(c + (x, y, z)), s, 12), foam)
    B.add(tube([tuple(c + (r * 0.95, -0.03, h / 2)), tuple(c + (r * 1.03, -0.03, h / 2 - 0.05)),
                tuple(c + (r * 1.04, -0.028, h / 2 - 0.08))], 0.012, radii=lambda t: 0.013 - 0.006 * t, smooth_path=5),
          foam)
    # hung by a ring at the handle's top and one at the far rim
    for (q, y) in ((c + (0, r + 0.045, h * 0.32), r + 0.045), (c + (0, -r * 0.6, h / 2 + 0.02), -r * 0.6)):
        top = np.array((0, c[1] + y, ZA - 0.012))
        chain(B, top, q, S.IRON)
        eye(B, top + (0, 0, 0.002), R=0.012)


HORSE = [(-0.1722, -0.21), (-0.1768, -0.2079), (-0.1781, -0.203), (-0.1402, -0.0607), (-0.0998, 0.0302),
         (-0.0707, 0.0737), (-0.0308, 0.1032), (-0.0172, 0.1636), (-0.0088, 0.1636), (0.0008, 0.1428), (0.0059, 0.139),
         (0.0152, 0.1393), (0.0242, 0.1505), (0.0308, 0.1508), (0.0438, 0.0944), (0.0649, 0.0751), (0.0765, 0.0501),
         (0.1272, 0.0067), (0.1474, -0.0175), (0.1656, -0.0467), (0.183, -0.0587), (0.193, -0.0707), (0.2003, -0.0937),
         (0.1954, -0.1155), (0.1866, -0.126), (0.1745, -0.1326), (0.1603, -0.1348), (0.1457, -0.1322), (0.1268, -0.1212),
         (0.1105, -0.0998), (0.058, -0.069), (0.0519, -0.0682), (0.0193, -0.0859), (-0.0307, -0.209)]
# (a union of ellipses for the skull, face, muzzle and cheek, a neck and two ears, rounded; made once with shapely)


def stables(B):
    E.bracket_scroll(B, 0.76, S.IRON, finial="spear")
    sc = 1.15
    c = (0.0, -0.42, 2.03)
    out = [(x * sc, y * sc) for (x, y) in HORSE]
    bd = Board(B, c, out, 0.036, paint("#6e4529"), rim=paint("#2b1a10"), rim_w=0.01, rim_d=0.005)

    def emb(B, fr):
        dark = paint("#22150d")
        mane = [(-0.026, 0.112), (-0.07, 0.08), (-0.104, 0.035), (-0.146, -0.06), (-0.18, -0.2), (-0.15, -0.2),
                (-0.115, -0.06), (-0.078, 0.022), (-0.042, 0.065), (-0.012, 0.095)]
        relief(B, fr, cr(mane, 3), 0.005, dark, 0.002, s=sc)
        relief(B, fr, ellipse(0.035, 0.05, 16), 0.004, paint("#7d5233"), 0.0015, at=(0.0, -0.01), s=sc)
        B.add(sphere(tuple(fr.p(0.036 * sc, 0.048 * sc, 0.001)), 0.009, 8, 0.6), paint("#efe7d6"))
        B.add(sphere(tuple(fr.p(0.038 * sc, 0.049 * sc, 0.004)), 0.0055, 6, 0.6), dark)
        B.add(sphere(tuple(fr.p(0.178 * sc, -0.09 * sc, 0.001)), 0.007, 6, 0.5), dark)
        relief(B, fr, [(0.0, 0.0), (0.025, 0.012), (0.05, 0.0)], 0.002, dark, 0.0008, at=(0.145 * sc, -0.128 * sc),
               ang=0.5)
        red = paint("#9a2a20")
        for (p, q) in (((-0.012, 0.108), (0.05, 0.088)), ((0.105, -0.095), (0.155, -0.02)),
                       ((0.0, 0.1), (0.105, -0.07))):
            pts = [tuple(fr.p(p[0] * sc, p[1] * sc, 0.004)), tuple(fr.p(q[0] * sc, q[1] * sc, 0.004))]
            B.add(tube(pts, 0.004), red)
        B.add(torus(fr.moved(0.105 * sc, -0.075 * sc, 0.006), 0.011, 0.003, 14, 6), S.BRASS)

    bd.emb(emb)
    hang(B, bd, 0.07, m=S.IRON, kind="hook")
    # a horseshoe hung under the neck on a ring, open end up
    cb = np.array(c) + (0, -0.1 * sc, -0.21 * sc)
    eye(B, cb + (0, 0, -0.012))
    hs = F(cb + (0.0, 0.0, -0.024 - 0.095), (0, 1, 0), (0, 0, 1)).moved(w=-0.01)
    horseshoe(B, hs, (0.0, 0.0), 0.075, S.IRON, 0.018)


# building type (data/settlement/building_types.json) -> design
SIGNS = {
    "bank": bank,
    "warriors_guild": warriors_guild,
    "mages_guild": mages_guild,
    "rangers_guild": rangers_guild,
    "blacksmith": blacksmith,
    "carpenter": carpenter,
    "bowyer": bowyer,
    "tailor": tailor,
    "weaver": weaver,
    "jeweler": jeweler,
    "alchemist": alchemist,
    "scribe": scribe,
    "baker": baker,
    "butcher": butcher,
    "fishmonger": fishmonger,
    "tanner": tanner,
    "cooper": cooper,
    "general_store": general_store,
    "provisioner": provisioner,
    "hospital": healer,
    "inn": inn,
    "tavern": tavern,
    "stables": stables,
}
