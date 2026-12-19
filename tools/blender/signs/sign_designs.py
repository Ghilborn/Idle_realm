"""Shop signs: one design per kept trade building, the bank and each guild (docs/art/shop_signs.md).

Each design is a function f(B) that builds the whole sign (bracket, chains, board or hanging object, emblems) into a
sign_parts.Build, in the sign frame (wall face y = 0, street on -y, board in the plane x = 0). SIGNS maps each sign
name to its design.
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


def enchanter(B):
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


def general_store(B):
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


def inn_tavern(B):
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


# sign name -> design (owner 2026-12-19: these 13 only; the enchanter uses the jeweller's design, the inn-tavern the
# inn's, the general store the provisioner's). Catalogue types (data/settlement/building_types.json): enchanter has no
# building type yet, inn_tavern stands for inn and tavern, healer for hospital.
SIGNS = {
    "bank": bank,
    "warriors_guild": warriors_guild,
    "mages_guild": mages_guild,
    "rangers_guild": rangers_guild,
    "blacksmith": blacksmith,
    "carpenter": carpenter,
    "tailor": tailor,
    "enchanter": enchanter,
    "alchemist": alchemist,
    "inn_tavern": inn_tavern,
    "general_store": general_store,
    "fishmonger": fishmonger,
    "healer": healer,
}
