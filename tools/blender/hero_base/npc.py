"""Townsfolk: whole outfits (body and clothes in one layer, hair added) on the 146-voxel heroes' bodies.

Not mix and match. The game colours each townsperson by zone (ZONES): main dye, second dye, leather, hair,
skin. Bald: hair and headgear are layers of their own. D1, D2 and D3 are neutral greys here: only their shading matters."""
import numpy as np

import build as B
import pieces as P
import pieces_armor as PA
from pieces import (AX, BELT, BLACK, BLUE, BROWN, BROWN2, GOLD, GREEN, IRON, KHAKI, LINEN, NAVY, NIGHT, SK_F, SK_M, STRAP, TAN, TH, WAIST, WHITE, X, Y,
                    Z, add, belt, bodice, boots, buttons, collar, drape, gloves, lacing, near, pauldron, pt, put, side, skirt, sleeve, straps,
                    tone_at, trousers, vneck)

(D1, D2, D3, STRAW, REDV, GREENV, JEWEL) = range(50, 57)
_grey = ["#262626", "#3c3c3c", "#535353", "#6c6c6c", "#878787", "#a6a6a6"]
B.RAMPS.update({
    D1: _grey, D2: _grey, D3: _grey,
    STRAW: ["#6b5226", "#8a6b33", "#a88543", "#c39f57", "#d8b770", "#e8cd8e"],
    REDV: ["#4a0f14", "#6b161d", "#8d2028", "#ae2f36", "#c9474c", "#de6a6b"],
    GREENV: ["#12361f", "#1b4f2d", "#266a3d", "#358750", "#4ba368", "#6cbd86"],
    JEWEL: ["#3a0b18", "#5c1226", "#841c37", "#ad2c4b", "#cd4a66", "#e67a8d"],
})
ZONES = {D1: 0, D2: 1, D3: 2, B.HAIR: 3, B.SKIN: 4}                 # material -> colour zone (markers: rig.MARKERS)


def remap(m, d, sel=True):
    k = {a: (m.mat == a) & sel & m.piece for a in d}
    for a, b in d.items():
        m.mat[k[a]] = b


def skirt(m, mat, rx, ry, lo, hi, emb=None, hem=0, **kw):
    """P.skirt with a row of small lozenges above the hem in place of the long embroidery."""
    s = P.skirt(m, mat, rx, ry, lo, hi, hem=hem, **kw)
    if emb:
        u = np.abs((TH * emb / np.pi) % 1 - .5) * 2
        tone_at(m, s & (np.abs(Z - lo - hem - 3.4) / 2.2 + u / .5 < 1), GOLD, 3.0)
    return s


# --- shared parts -------------------------------------------------------------------------------------
def footwear(m, f, mat=D3, trim=BELT, lace=True):
    boots(m, f, mat, trim, GOLD, lace)


def wristbands(m, f):
    wz = 54.5 if f else 53.5
    k = put(m, pt(m, "farm") & near(Z, wz + 2.2, 1.5), BELT, 3.0, 1)
    tone_at(m, k & near(Z, wz + 2.2, .5) & (np.round(X + Y) % 3 < 1), GOLD, 3.4)


def bracers(m, f, mat=D3):
    wz = 54.5 if f else 53.5
    c = put(m, pt(m, "farm") & (Z > wz) & (Z < 63), mat, 3.0, 1)
    for z in (wz + 1.2, wz + 4.4, 62):
        tone_at(m, c & near(Z, z, .6), BELT, 2.2)
    tone_at(m, c & near(Y, -1.5, .8) & (AX > (15 if f else 18)) & (np.round(Z) % 3 < 1), GOLD, 3.2)


def rolled_shirt(m, f, mat=LINEN, lo=69.5):
    """An open linen shirt with rolled sleeves (the woman's is a blouse under a bodice)."""
    straps(m, mat, 3.8)
    if f:
        bodice(m, mat, 60, 88.5, AX < np.clip((Z - 80) * .7, 0, 4.6), 3.8)
    else:
        v = vneck(0, 79, .30)
        bodice(m, mat, 58, 89.5, v, 3.5)
        drape(m, f, mat, 58, 85, v, 3.5)
    sleeve(m, mat, lo, 99, 3.6, 1, 2)
    c = put(m, pt(m, "uarm", "farm") & near(Z, lo + .6, 1.5), mat, 4.4, 2 if not f else 1)
    m.tone[c & (Z < lo - .2)] -= 1.6
    if not f:
        collar(m, mat, f, 87.3, 92, 4.8, 2.6, 4.2, flare=.28)
    else:
        collar(m, mat, f, 86.8, 91, 4.0, 2.6, 4.4, flare=.5)


def vest(m, f, mat, lo=60, gap=1.6, strap=STRAP):
    op = np.clip(Z - 72, 0, 99) * .28
    w = put(m, pt(m, "torso", "hips") & (Z > lo) & (Z < 90) & (AX < 12.2) & ~((Y < 0) & (AX < gap + op)), mat, 3.0, 1)
    m.tone[w] += (np.sin(TH * 9 + 1) * .5)[w]
    tone_at(m, w & (Y < 0) & (AX < gap + 1.3 + op), strap, 3.6)
    m.tone[w & (Z < lo + 1.2)] -= .8
    return w


def corset(m, f, mat, hi=84, lo=61, laces=GOLD, cut=None):
    """A laced bodice."""
    top = hi - np.clip(3.4 - AX, 0, 3.4) * 1.0 * (Y < 0) if cut is None else cut
    c = put(m, pt(m, "torso", "hips") & (Z >= lo) & (Z <= top), mat, 3.0, 1)
    m.tone[c & near((AX + 40) % 3.4, 1.7, .45) & (Z < 76)] -= .8
    m.tone[c & (Z < lo + 1)] -= .8
    tone_at(m, c & near(Z, top, .7) & (Y < 2), laces, 2.8)
    fr = c & (Y < 0) & (AX < 2.2) & (Z < top - 2)
    m.tone[fr] -= 1.4
    lacing(m, fr, 4.0, laces)
    return c


def shoulder_straps(m, mat, x=5.2, lo=80):
    s = put(m, pt(m, "torso") & near(AX, x, 1.2) & (Z > lo), mat, 3.2, 1)
    m.tone[s & near(AX, x, .4)] += .6
    tone_at(m, s & (Y < 0) & near(Z, lo + 1.6, .8) & near(AX, x, .8), GOLD, 4.0)


def apron(m, f, mat, lo=32, hi=80, w=7.0, trim=BELT, wide=1.2):
    """Bib, skirt panel and neck straps. wide: how far round the skirt panel goes (radians)."""
    top = hi
    bib = put(m, pt(m, "torso", "hips", "skirt") & (Y < 1) & (Z > 56) & (Z < top) & (AX < w - np.clip(Z - 70, 0, 99) * .14), mat, 3.1, 1)
    tone_at(m, bib & ((Z > top - 1.2) | (AX > w - 1.2 - np.clip(Z - 70, 0, 99) * .14)), trim, 3.0)
    m.tone[bib] += (np.sin(Z * .6 + X * .5) * .35)[bib]
    pk = bib & near(Z, 72, 2.6) & (AX < 3)                          # chest pocket
    m.tone[pk & ((Z > 73.6) | (AX > 2.3) | (Z < 70))] -= 1.0
    sk = SK_F if f else SK_M
    k = skirt(m, mat, [(a, b + 1.1) for a, b in sk[0]], [(a, b + 1.1) for a, b in sk[1]], lo + np.abs(np.sin(TH * 6)) * .8, 60, only=np.abs(TH) < wide, n=8,
              amp=.03, tone=3.1, th=1.7)
    tone_at(m, k & ((Z < lo + 2) | (np.abs(TH) > wide - .10)), trim, 2.8)
    for sg in (-1, 1):                                              # hip pockets
        q = k & near(X, sg * 5, 2.6) & near(Z, 50, 3)
        m.tone[q & (near(Z, 52.6, .5) | (np.abs(X - sg * 5) > 2.1))] -= 1.0
    shoulder_straps(m, BELT, 5.0, top - 2)
    return k


def mantle(m, mat, f, lo=77, trim=GOLD, gap=1.2, n=9, hi=94, r=1.0, jag=1.2):
    """A shoulder cape."""
    k0 = .86 if f else 1.0
    rx = [(96, 5.0), (93, 6.4 * k0), (90, 11.5 * k0 * r), (87, 16.6 * k0 * r), (82, 18.8 * k0 * r), (70, 20.4 * k0 * r)]
    ry = [(96, 5.4), (93, 6.0), (90, 7.4), (86, 8.6 * r), (80, 9.6 * r), (70, 10.4 * r)]
    fo = np.sin(TH * n)
    a, b = B.prof(Z, rx) * (1 + .03 * fo), B.prof(Z, ry) * (1 + .03 * fo)
    d = (np.sqrt((X / a) ** 2 + ((Y - .8) / b) ** 2) - 1) * np.minimum(a, b)
    edge = lo + np.abs(np.sin(TH * 3)) * jag
    s = (d <= .8) & (d > -2.6) & (Z <= hi) & (Z >= edge) & ~((Y < 0) & (AX < gap + (90 - Z) * .25))
    s = add(m, s, mat, "torso", 3.1)
    s = s | tone_at(m, s, mat, 3.1)
    m.tone[s] += (fo * .5)[s]
    # whatever sticks out of it (sleeves, a long cape) is covered too
    out = put(m, (m.mat > 0) & pt(m, "uarm", "torso", "skirt") & (Z <= hi) & (Z >= np.maximum(edge, 79)) & ((d > -2.6) | pt(m, "uarm"))
              & ~((Y < 0) & (AX < gap + (90 - Z) * .25)), mat, 3.1, 0)
    s = s | out
    if trim:
        tone_at(m, s & ((Z < edge + 1.5) | ((Y < 0) & (AX < gap + 1.4 + (90 - Z) * .25))), trim, 3.2)
    return s


def clasp(m, z, mat=GOLD, y=None, r=2.0, gem=None):
    fr = m.piece & (Y < 0) & (AX < 3) & near(Z, z, 2)
    if not fr.any():
        return
    y = Y[fr].min()
    k = add(m, ((AX ** 2 + (Z - z) ** 2) < r * r) & (Y > y - 1.4) & (Y < 0), mat, "torso", 4.0, .1) | (fr & ((AX ** 2 + (Z - z) ** 2) < r * r))
    tone_at(m, k, mat, 4.0, .1)
    if gem:
        tone_at(m, k & ((AX ** 2 + (Z - z) ** 2) < 1.1), gem, 4.0, .1)


def cape(m, mat, f, lo=12, hi=88, trim=GOLD, wide=1.85, lining=None):
    """A long cape hanging down the back."""
    s = skirt(m, mat, [(90, 11), (80, 13), (60, 15), (40, 18.5), (10, 22)], [(90, 6.6), (80, 9), (60, 11), (40, 13.5), (10, 18)],
              lo + np.abs(np.sin(TH * 2.5)) * 2.5, hi, only=np.abs(TH) > wide, n=9, amp=.05, tone=3.1, trim=trim, hem=2.2)
    return s


def satchel(m, f, sg=1, book=False, mat=D3):
    c = (sg * (12.2 if f else 13.6), -.5, 50)
    k = add(m, B.box(c, (2.0, 4.2, 4.6), r=.8) <= 0, mat, "hips", 3.0)
    m.tone[k & near(Z, 50.5, .5)] -= 1.4
    tone_at(m, k & near(Z, 48.6, .9) & near(Y, -.5, .9), GOLD, 3.8)
    if book:
        b = add(m, B.box((c[0], c[1] - .4, 55.2), (1.4, 3.2, 1.6)) <= 0, LINEN, "hips", 3.8)
        tone_at(m, b & (np.abs(X - c[0]) > .8), BLUE, 2.6)
    t = pt(m, "torso", "hips") & near(Z, 76 - X * sg * 1.15, 1.2) & (Z > 60) & (Z < 89)
    s = put(m, t, BELT, 3.0, 1, .2)
    m.tone[s & near(Z, 76 - X * sg * 1.15, .4)] += .7


def vials(m, f):
    z = 59.5 if f else 61
    for i, (x, mat) in enumerate(((-8.2, REDV), (-5.2, GREENV), (5.6, BLUE), (8.6, GOLD))):
        y = -7.2 if abs(x) < 7 else -5.4
        k = add(m, B.box((x, y, z - 3.6), (.9, .9, 2.1), r=.3) <= 0, mat, "hips", 4.0)
        k2 = add(m, B.box((x, y + 1.2, z - 2.6), (.9, 1.2, .9)) <= 0, BELT, "hips", 2.6)
        tone_at(m, k & (Z > z - 2.2), TAN, 3.0)
        m.tone[k2] -= .4


def lace_hem(m, f, lo, hi=24, n=24, back=0.0):
    """White petticoat showing under a skirt."""
    sk = SK_F
    skirt(m, WHITE, [(a, b - 1.2) for a, b in sk[0]], [(a, b - 1.2) for a, b in sk[1]], lo + np.abs(np.sin(TH * n / 2)) * 1.3, hi, n=n, amp=.04, tone=3.9, th=1.8)


def stockings(m, mat=BLACK):
    s = put(m, pt(m, "thigh", "shin") & (Z < 44) & (Z > 22), mat, 3.0, 0)
    m.tone[s] += (np.sin(Z * .9) * .3)[s]


def crossbelt(m, f, sg=1, mat=D3, z0=78):
    t = pt(m, "torso", "hips") & near(Z, z0 + X * sg * .85, 1.4) & (Z > 62) & (Z < 89)
    b = put(m, t, mat, 3.0, 1, .2)
    tone_at(m, b & (np.abs(Z - z0 - X * sg * .85) > 1.2), BELT, 2.0)
    tone_at(m, b & (Y < 0) & near(X, 0, 1.4) & near(Z, z0, 1.5), GOLD, 3.8)


# --- outfits ------------------------------------------------------------------------------------------
def general_m(m):
    f = False
    footwear(m, f)
    wristbands(m, f)
    trousers(m, f, D1, 3.0, 27)
    rolled_shirt(m, f)
    vest(m, f, D2)
    crossbelt(m, f, -1)
    skirt(m, LINEN, *SK_M, 50 + np.abs(np.sin(TH * 5)) * 3, 60, n=12, only=np.abs(TH) < 1.0, tone=3.6)   # shirt tail
    skirt(m, D3, *SK_M, 34 + np.abs(TH - 1.0) * 10, 60, n=14, only=near(TH, 1.0, .28), tone=3.0)
    belt(m, f, pouch=2)


def blacksmith(m, f):
    footwear(m, f)
    if f:
        t = put(m, pt(m, "hips", "thigh", "shin") & (Z > 22), D1, 2.8, 1)
        m.tone[t] += (np.sin(Z * .9 + AX * .8) * .5)[t]
        straps(m, LINEN, 3.6)
        bodice(m, LINEN, 60, 87.5, AX < np.clip((Z - 80) * .6, 0, 4), 3.6)
        c = put(m, pt(m, "uarm") & near(Z, 74, 3), LINEN, 4.0, 2)      # pushed-up sleeve
        m.tone[c] += (np.sin(Z * 2.2) * .7)[c]
        collar(m, LINEN, f, 86.8, 91, 4.0, 2.4, 4.4, flare=.5)
        corset(m, f, D3, 84, 61, GOLD)
        skirt(m, D1, *SK_F, 30 + np.abs(np.sin(TH * 4)) * 8, 60, only=np.abs(TH) > 1.0, n=11, tone=2.8)
    else:
        trousers(m, f, D1, 2.8)
        bodice(m, LINEN, 58, 89.5, vneck(0, 81, .3), 3.5)
        drape(m, f, LINEN, 58, 85, vneck(0, 81, .3), 3.5)
        put(m, pt(m, "uarm") & (Z > 89), LINEN, 3.6, 1)
        collar(m, LINEN, f, 87.3, 92, 4.8, 2.4, 4.2, flare=.28)
    gl = gloves(m, f, D3, BELT, GOLD)
    apron(m, f, D3, 31, 79 if f else 82, 6.2 if f else 7.4, BELT, 1.15)
    belt(m, f, pouch=0, z=59.5 if f else 61)
    # a hammer at the belt
    sg = -1
    x = sg * (12.0 if f else 13.6)
    h = add(m, B.box((x, 1.5, 48), (.7, .7, 8)) <= 0, BROWN, "hips", 3.4)
    add(m, B.box((x, 1.5, 57), (1.5, 2.8, 1.5)) <= 0, IRON, "hips", 3.4)


def carpenter(m):
    f = False
    footwear(m, f, D3, BELT)
    trousers(m, f, D1, 2.8, 25)
    rolled_shirt(m, f)
    apron(m, f, D2, 30, 80, 7.8, STRAP, 1.7)
    bracers(m, f)
    belt(m, f, pouch=2)
    k = add(m, B.box((12.6, -2, 47), (1.0, 1.4, 8)) <= 0, BROWN2, "hips", 3.0)   # chisels
    tone_at(m, k & (Z > 52), TAN, 3.0)


def traveller_m(m):
    f = False
    footwear(m, f, BROWN2, BELT)
    trousers(m, f, BLACK, 2.8)
    skirt(m, D2, *SK_M, 20 + np.abs(np.sin(TH * 4.5)) * 8, 60, gap=lambda z: np.clip((60 - z) * .14 + 1.8, 0, 8), n=10, tone=3.2, trim=KHAKI, hem=1.2)
    skirt(m, D1, [(a, b + 1.6) for a, b in SK_M[0]], [(a, b + 1.6) for a, b in SK_M[1]], 18 + np.abs(np.sin(TH * 3.5)) * 10, 60, only=np.abs(TH) > 1.15,
          n=9, tone=2.9, trim=STRAP, hem=1.2)
    bodice(m, D1, 58, 89.5, vneck(0, 84, .4), 2.7)
    drape(m, f, D1, 58, 85, vneck(0, 84, .4), 2.7)
    sleeve(m, D1, 62, 99, 2.8, 1, 1)
    bracers(m, f)
    buttons(m, m.piece, (64, 68, 72))
    crossbelt(m, f, 1)
    mantle(m, D3, f, 77, STRAP, 2.0, 11, 93, .98, 5)
    collar(m, D1, f, 88, 96, 5.8, 2.6, 2.8, STRAP, .34)
    belt(m, f, pouch=1)
    satchel(m, f, 1, True)


def noble1_m(m):
    f = False
    footwear(m, f, NIGHT, BROWN2, False)
    trousers(m, f, BLACK, 2.8)
    t = skirt(m, D2, *P.TAB, 30 + AX * 1.3, 60, only=(AX < 5.0) & (Y < 0), n=18, tone=2.6)
    tone_at(m, t & ((AX > 4.0) | (Z < 32 + AX * 1.3)), GOLD, 3.2)
    skirt(m, D1, *SK_M, 13 + np.abs(np.sin(TH * 2)) * 2, 60, gap=lambda z: np.clip((60 - z) * .10 + 5, 0, 10), n=10, tone=2.9, trim=GOLD, hem=1.6, emb=9,
          lining=NAVY)
    bodice(m, D2, 58, 88, vneck(0, 83, .4), 2.8)
    sl = sleeve(m, D1, 62, 99, 3.0, 1, 1)
    c = put(m, pt(m, "farm") & (Z < 68) & (Z > 61), D3, 3.4, 2)
    tone_at(m, c & ((Z > 66.8) | (Z < 62)), GOLD, 3.2)
    gloves(m, f, BLACK, D3, GOLD)
    op = np.clip(Z - 70, 0, 99) * .10
    j = put(m, pt(m, "torso", "hips") & (Z > 58) & (Z < 90.5) & ~((Y < 0) & (AX < 3.0 + op)), D1, 3.0, 1)
    lap = put(m, j & (Y < 0) & (Z > 74) & (AX < 4.6 + op + np.clip(Z - 74, 0, 10) * .25), D1, 4.0, 1)
    tone_at(m, (lap | j) & (Y < 0) & (AX < 4.3 + op), GOLD, 3.2)
    buttons(m, m.piece, (64, 67.5, 71))
    p = put(m, pt(m, "uarm") & (Z > 84), D1, 3.5, 1)
    tone_at(m, p & (Z < 85.2), GOLD, 3.4)
    collar(m, D1, f, 87, 97, 5.6, 3.2, 3.2, GOLD, .38)
    crossbelt(m, f, -1)
    belt(m, f, pouch=1)


def noble2_m(m):
    f = False
    footwear(m, f, BROWN2, BELT)
    trousers(m, f, BLACK, 2.8)
    sh = skirt(m, WHITE, *P.TAB, 42 + AX, 60, only=(AX < 3.2) & (Y < 0), n=16, tone=3.4)
    skirt(m, D1, *SK_M, 14, 60, gap=lambda z: np.clip((60 - z) * .10 + 2.8, 0, 8), n=10, tone=3.0, trim=GOLD, hem=2.4, emb=13)
    bodice(m, WHITE, 60, 89, vneck(0, 85, .4), 3.2)
    j = put(m, pt(m, "torso", "hips") & (Z > 59) & (Z < 90) & ~((Y < 0) & (AX < 2.2)), D1, 3.1, 1)
    tone_at(m, j & (Y < 0) & (AX < 3.4), GOLD, 3.2)
    buttons(m, m.piece, (65, 69, 73, 77), GOLD)
    sleeve(m, D2, 62, 99, 2.6, 1, 1)
    bracers(m, f, NIGHT)
    gloves(m, f, BROWN2, NIGHT, GOLD)
    cape(m, D1, f, 12, 88)
    mantle(m, D1, f, 76, GOLD, 1.0, 8, 94, 1.0, 2)
    collar(m, D1, f, 88, 97, 6.4, 3.0, 3.0, GOLD, .45)                # the hood, down
    hood = B.ell((0, 8.6, 90), (9.5, 4.2, 5.2))
    k = add(m, (hood <= 0) & (Y > 2), D1, "torso", 3.2)
    m.tone[k] += (np.sin(Z * 1.4 + AX * .4) * .5)[k]
    clasp(m, 85, GOLD, r=2.6, gem=BLUE)
    belt(m, f, pouch=1)


def priest_m(m):
    f = False
    footwear(m, f, D3, BELT)
    trousers(m, f, BLACK, 2.6)
    t = skirt(m, BLACK, *P.TAB, 24, 60, only=(AX < 4) & (Y < 0), n=14, tone=2.6)
    skirt(m, D1, *SK_M, 11, 60, gap=lambda z: np.clip((60 - z) * .05 + 1.6, 0, 5), n=12, tone=3.4, trim=GOLD, hem=1.4, emb=9)
    bodice(m, D1, 58, 89, vneck(0, 85, .4), 3.4)
    drape(m, f, D1, 58, 85, vneck(0, 85, .4), 3.4)
    tone_at(m, m.piece & pt(m, "torso", "hips") & (Y < 0) & (AX < 1.6) & (Z > 60), BLACK, 2.6)
    sl = sleeve(m, D1, 56, 99, 3.4, 1, 1)
    for z in (63, 72):
        tone_at(m, sl & near(Z, z, .6), GOLD, 3.2)
    for sg in (1, -1):
        crossbelt(m, f, sg, BROWN2, 78)
    mantle(m, D1, f, 80, GOLD, 2.4, 9, 93.5, .97, 2.5)
    collar(m, BLACK, f, 88, 95, 5.0, 2.0, 2.6, None, .25)
    clasp(m, 78, GOLD, r=2.4)
    belt(m, f, pouch=1)
    relic(m, f)


def relic(m, f):
    """The emblem hanging from the belt: a small sunburst disc (an original sign)."""
    x, z, y = (6.5, 44, -11.6) if not f else (5.6, 43, -10.6)
    fr = (np.abs(X - x) < 1) & (Z < 60) & (Z > z)
    s = m.piece & (Y < 0) & near(X, x, .6) & near(Z, z + 8, 7)
    tone_at(m, s, BELT, 2.0)
    ys = Y[m.piece & (Y < 0) & near(X, x, 2) & near(Z, z, 2)]
    if ys.size:
        yy = ys.min()
        r = (X - x) ** 2 + (Z - z) ** 2
        k = add(m, (r < 7) & (Y > yy - 1.5) & (Y < yy + .5), BROWN2, "skirt", 2.6)
        tone_at(m, k & ((r < 1.4) | near(r, 4.6, .9)), GOLD, 4.0)


def king(m):
    f = False
    footwear(m, f, NIGHT, BROWN2, False)
    trousers(m, f, BLACK, 2.8)
    t = skirt(m, GOLD, *P.TAB, 36 + AX * 1.5, 60, only=(AX < 2.6) & (Y < 0), n=18, tone=2.9)
    skirt(m, D2, *SK_M, 28 + np.abs(np.sin(TH * 2.5)) * 5, 60, gap=lambda z: np.clip((60 - z) * .06 + 3.2, 0, 7), n=10, tone=2.6, trim=GOLD, hem=2.2, emb=10)
    skirt(m, WHITE, [(a, b - 1.4) for a, b in SK_M[0]], [(a, b - 1.4) for a, b in SK_M[1]], 20 + np.abs(np.sin(TH * 6)) * 4, 58, n=16, tone=3.4, gap=lambda z: 6 + (60 - z) * .06)
    bodice(m, D2, 58, 89, None, 2.8)
    drape(m, f, D2, 58, 85, None, 2.8)
    s = m.piece & pt(m, "torso", "hips") & (Y < 0)
    tone_at(m, s & (AX < 2.0) & (Z > 60), GOLD, 3.0)
    tone_at(m, s & near(AX, 4.6, .5), GOLD, 3.2)
    m.tone[s & near((AX * .8 + Z * .25 + 60) % 4, 2, .45)] += .7
    sl = sleeve(m, WHITE, 62, 99, 3.4, 1, 1)
    gloves(m, f, WHITE, NIGHT, GOLD, False)
    bracers(m, f, GOLD)
    cape(m, D1, f, 8, 90, WHITE, 1.65)
    sh = put(m, pt(m, "uarm") & (Z > 76), D1, 3.1, 1)
    tone_at(m, sh & (Z < 77.4), GOLD, 3.2)
    fur = mantle(m, WHITE, f, 82, None, 3.0, 13, 95.5, 1.04, 3)
    m.tone[fur] += (B.noise(31, 1, 1, 1) * 1.1 - .2)[fur]
    k = put(m, fur & (B.noise(33, 1, 1, 2) > .35), WHITE, 4.0, 1)
    collar(m, WHITE, f, 88, 94, 5.0, 2.4, 4.0, None, .3)
    clasp(m, 82, GOLD, r=2.8, gem=JEWEL)
    belt(m, f, pouch=1)


def general_f(m):
    f = True
    footwear(m, f)
    wristbands(m, f)
    stockings(m, LINEN)
    rolled_shirt(m, f, LINEN, 68)
    sleeve(m, LINEN, 68, 82, 3.8, 1, 2)
    put(m, pt(m, "hips", "thigh") & (Z > 47), D1, 2.6, 0)
    ap = skirt(m, WHITE, [(a, b + 1.4) for a, b in SK_F[0]], [(a, b + 1.4) for a, b in SK_F[1]], 30 + np.abs(np.sin(TH * 12)) * .8, 59, only=(AX < 5.6) & (Y < 0),
               n=12, tone=3.8)
    tone_at(m, ap & near(Z, 33.6, .6), GOLD, 3.0)
    skirt(m, D1, *SK_F, 15, 60, n=12, tone=3.0, trim=D1, hem=1, emb=None)
    s = m.piece & (m.mat == D1)
    u = np.abs(TH * 9 / np.pi % 1 - .5)
    tone_at(m, s & (near(Z, 17.4, .5) | ((Z > 18.6) & (Z < 23) & (u < .12)) | (near(Z, 20.6, .6) & (u < .3))), GOLD, 3.0)
    lace_hem(m, f, 12.5, 20)
    corset(m, f, D1, 84, 60, GOLD)
    shoulder_straps(m, D1, 5.4, 82)
    sa = put(m, pt(m, "hips", "torso", "skirt") & near(Z, 59.6, 1.6) & (AX < 12), WHITE, 3.6, 1)
    m.tone[sa] += (np.sin(Z * 2.4 + X * .4) * .5)[sa]
    kn = add(m, B.ell((0, -9.2, 59.6), (2.6, 1.8, 1.9)) <= 0, WHITE, "hips", 4.2)


def general2_f(m):
    f = True
    footwear(m, f, D3, BELT)
    stockings(m, BLACK)
    wristbands(m, f)
    rolled_shirt(m, f, LINEN, 67)
    put(m, pt(m, "hips", "thigh") & (Z > 47), D1, 2.6, 0)
    for sg in (-1, 1):                                              # the yellow sash ends
        k = skirt(m, GOLD, [(a, b + 1.6) for a, b in SK_F[0]], [(a, b + 1.6) for a, b in SK_F[1]], 26 + (sg > 0) * 4, 60, only=near(X, sg * 2.6 + .4, 1.5) & (Y < 0), n=8, tone=3.0)
        m.tone[k & near(Z % 5, 2.5, .6) & near(X, sg * 2.6 + .4, .6)] -= 2.0
    skirt(m, D1, *SK_F, 15, 60, n=12, tone=3.0, only=np.abs(TH) < 1.15, trim=GOLD, hem=1.4, emb=9)
    skirt(m, D2, [(a, b + .8) for a, b in SK_F[0]], [(a, b + .8) for a, b in SK_F[1]], 11 + np.abs(np.sin(TH * 1.5)) * 2, 60, n=11, tone=3.0, only=np.abs(TH) > .95,
          trim=GOLD, hem=1.4, emb=8)
    corset(m, f, D1, 84.5, 60, GOLD)
    shoulder_straps(m, D3, 5.4, 82)
    sa = put(m, pt(m, "hips", "torso", "skirt") & near(Z, 60, 2.0) & (AX < 12), GOLD, 2.8, 1)
    m.tone[sa] += (np.sin(Z * 2.4 + X * .3) * .5)[sa]
    clasp(m, 66, GOLD, r=1.6)


def tailor_f(m):
    f = True
    footwear(m, f, BROWN2, BELT)
    stockings(m, BLACK)
    straps(m, WHITE, 3.8)
    bodice(m, WHITE, 70, 86, AX < np.clip((Z - 80) * .7, 0, 4.4), 4.0)
    sleeve(m, WHITE, 64, 77, 3.7, 1, 2)
    up = sleeve(m, D1, 76, 99, 3.2, 2, 0)
    tone_at(m, up & near(Z, 76.6, .7), GOLD, 3.2)
    gloves(m, f, BROWN2, D3, GOLD)
    j = put(m, pt(m, "torso") & (Z > 72) & (Z < 89) & ~((Y < 0) & (AX < 1.2 + np.clip(Z - 72, 0, 99) * .30)), D1, 3.2, 1)
    tone_at(m, j & (Y < 0) & (AX < 2.4 + np.clip(Z - 72, 0, 99) * .30), GOLD, 2.8)
    corset(m, f, D3, 76, 60, GOLD, np.full(Z.shape, 76.0))
    put(m, pt(m, "hips", "thigh") & (Z > 47), D2, 2.6, 0)
    skirt(m, TAN, [(a, b + 1.6) for a, b in SK_F[0]], [(a, b + 1.6) for a, b in SK_F[1]], 24 + np.abs(np.sin(TH * 8)) * 2, 59, only=near(TH, .95, .32), n=14, tone=3.4)
    skirt(m, D2, *SK_F, 19 + np.abs(np.sin(TH * 3)) * 1.5, 60, n=12, tone=3.0, trim=GOLD, hem=1.2, emb=6)
    skirt(m, D1, [(a, b + 1.4) for a, b in SK_F[0]], [(a, b + 1.4) for a, b in SK_F[1]], 13 + np.abs(np.sin(TH * 4)) * 4, 60, n=10, tone=2.8, only=np.abs(TH) > 1.75)
    lace_hem(m, f, 16, 24)
    belt(m, f, pouch=1, z=59.5)
    satchel(m, f, -1)


def tailor_m(m):
    f = False
    footwear(m, f, D3, BELT)
    trousers(m, f, D2, 2.9)
    t = m.piece & pt(m, "thigh", "shin", "hips")
    tone_at(m, t & (m.mat == D2) & side(.08) & (Z < 56), STRAP, 3.2)
    rolled_shirt(m, f, WHITE, 64)
    w = vest(m, f, D1, 58, .4, GOLD)
    m.tone[w & near((AX * .8 + Z * .25 + 60) % 4, 2, .45)] += .6
    buttons(m, m.piece, (62, 65, 68, 71))
    for sg in (-1, 1):                                              # the measuring tape round the neck
        x = sg * (4.2 + np.clip(Z - 80, 0, 9) * .1)
        k = put(m, pt(m, "torso", "hips") & (Y < 0) & near(X, x, 1.0) & (Z > (66 if sg > 0 else 71)) & (Z < 91), STRAW, 4.0, 1, .1)
        m.tone[k & (np.round(Z) % 2 < 1)] -= 1.0
    put(m, pt(m, "torso") & (Y > 0) & near(Z, 89.5, .9) & (AX < 5.5), STRAW, 3.8, 1)
    skirt(m, D3, *SK_M, 42 + np.abs(TH) * 3, 60, n=9, only=np.abs(TH) < .95, tone=3.0, trim=BELT, hem=1.4)
    k = put(m, pt(m, "uarm") & near(Z, 75, 1.6), D1, 2.6, 1)           # sleeve garters and a pin cushion
    pc = add(m, B.ell((-18.6, 0, 60), (2.2, 2.4, 2.0)) <= 0, REDV, "farm_r", 3.4)
    wristbands(m, f)
    n = collar(m, WHITE, f, 87.3, 93, 4.8, 1.6, 4.2, flare=.28)
    add(m, B.box((0, -5.6, 88.2), (2.6, .9, 1.1)) <= 0, D1, "torso", 3.6)   # bow
    belt(m, f, pouch=2)


def noble1_f(m):
    f = True
    footwear(m, f, BROWN2, BELT)
    stockings(m, BLACK)
    straps(m, WHITE, 3.8)
    bodice(m, WHITE, 70, 88.5, AX < np.clip((Z - 82) * .7, 0, 3.6), 4.0)
    sleeve(m, WHITE, 56, 78, 3.8, 1, 0)
    c = put(m, pt(m, "farm") & near(Z, 57, 1.6), WHITE, 4.2, 1)
    up = sleeve(m, D1, 76, 99, 3.2, 1, 2)
    tone_at(m, up & near(Z, 76.8, .7), GOLD, 3.2)
    j = put(m, pt(m, "torso", "hips") & (Z > 60) & (Z < 89.5) & ~((Y < 0) & (AX < .8 + np.clip(Z - 76, 0, 99) * .32)), D1, 3.1, 1)
    tone_at(m, j & (Y < 0) & (AX < 2.0 + np.clip(Z - 76, 0, 99) * .32), GOLD, 3.0)
    buttons(m, m.piece, (64, 67, 70, 73))
    collar(m, D1, f, 86.6, 92, 4.2, 2.8, 3.6, GOLD, .5)
    put(m, pt(m, "hips", "thigh") & (Z > 47), D2, 2.4, 0)
    t = skirt(m, D2, [(62, 8.4), (36, 10.4), (20, 13)], [(62, 6.6), (52, 9.0), (36, 11.4), (20, 14)], 21 + AX * 1.2, 60, only=(AX < 5.0) & (Y < 0), n=20, tone=2.7)
    tone_at(m, t & ((AX > 4.0) | (Z < 23 + AX * 1.2)), GOLD, 3.2)
    skirt(m, D1, *SK_F, 7, 60, gap=lambda z: np.clip((60 - z) * .16 + 2.8, 0, 9), n=12, tone=3.0, trim=GOLD, hem=1.8, emb=12, lining=NAVY)
    belt(m, f, pouch=2, z=59.5)


def priest_f(m):
    f = True
    footwear(m, f, D3, BELT)
    stockings(m, BLACK)
    straps(m, WHITE, 3.8)
    bodice(m, D1, 62, 89, None, 3.6)
    sl = sleeve(m, D1, 57, 99, 3.5, 1, 1)
    wristbands(m, f)
    corset(m, f, D3, 83, 61, GOLD)
    put(m, pt(m, "hips", "thigh") & (Z > 47), D1, 2.8, 0)
    skirt(m, D1, *P.IN_F, 17, 60, n=17, tone=3.7, trim=GOLD, hem=1.0, only=np.abs(TH) < 1.2)
    skirt(m, D1, *SK_F, 7 + np.abs(np.sin(TH * 2)) * 2, 60, gap=lambda z: np.clip((60 - z) * .15 + 1.6, 0, 8), n=12, tone=3.3, trim=GOLD, hem=1.8, emb=13)
    belt(m, f, pouch=1, z=59.5)
    mantle(m, D1, f, 77, GOLD, 1.0, 9, 95, 1.06, 2)
    d = B.ell((0, 1.6, 104.6), (10.8, 11.8, 14.4)) - np.clip((Z - 112) * .06, 0, 1)
    face = (Y < -1.5) & (np.sqrt((X / 8.2) ** 2 + ((Z - 102.5) / 10.5) ** 2) < 1)
    hd = add(m, (d <= 0) & (d > -1.7) & (Z > 91) & ~face, D1, "head", 3.5)
    m.tone[hd] += (np.sin(AX * .9 + Z * .25) * .4)[hd]
    rimz = hd & (Y < -1) & (np.sqrt((X / 8.2) ** 2 + ((Z - 102.5) / 10.5) ** 2) < 1.14)
    tone_at(m, rimz, GOLD, 3.0)
    back = add(m, (B.ell((0, 8.0, 93), (8.5, 4.6, 6.5)) <= 0), D1, "head", 3.2)
    ring = np.sqrt(X ** 2 + (Y - .8) ** 2)
    add(m, (ring < 6.6) & (ring > 3.4) & (Z > 88) & (Z < 95), D1, "torso", 3.0)
    clasp(m, 78, GOLD, r=1.8)
    m.hair_keep = (d < -1.2) & (Y < 6)


def gown_f(m):
    f = True
    footwear(m, f, BROWN2, BELT, False)
    straps(m, D1, 3.2)
    put(m, pt(m, "hips", "thigh") & (Z > 47), WHITE, 2.8, 0)
    u = skirt(m, WHITE, *P.IN_F, 11, 60, n=19, tone=3.8, only=np.abs(TH) < 1.2)
    tone_at(m, u & (near(Z, 14, .6) | (Z < 12)), GOLD, 3.0)
    skirt(m, D1, [(a, b + .6) for a, b in SK_F[0]], [(a, b + .6) for a, b in SK_F[1]], 4, 60, gap=lambda z: np.clip((61 - z) * .22 + 1.0, 0, 11), n=13, tone=3.1, trim=GOLD,
          hem=2.2, emb=17, lining=NAVY)
    cut = np.clip((Z - 79.5) * .9, 0, 7)
    j = bodice(m, D1, 59, 85.5, AX < cut, 3.2)
    tone_at(m, j & (Y < 0) & near(AX, cut + .7, .7) & (Z > 79), GOLD, 3.4)
    fr = j & (Y < 0) & (AX < 5)
    tone_at(m, fr & near(AX, 3.2 + (Z - 60) * .06, .5) & (Z < 80), GOLD, 3.2)
    lacing(m, fr & (AX < 2.4) & (Z < 78), 5)
    dip = 60 - np.clip(6 - AX, 0, 6) * .8 * (Y < 0)
    bl = put(m, pt(m, "hips", "torso", "skirt") & near(Z, dip, 1.0) & (AX < 12), GOLD, 3.0, 1)
    sl = sleeve(m, D1, 64, 79, 3.2, 1, 0)
    pf = sleeve(m, D1, 76, 84, 3.6, 2, 0)
    tone_at(m, pf & (near(Z, 76.6, .7) | near(Z, 83.6, .6)), GOLD, 3.2)
    lo = put(m, pt(m, "farm") & (Z > 56) & (Z < 65), WHITE, 3.8, 1)
    for s in (-1, 1):                                               # hanging cuffs
        ux = np.abs(X - s * 15.0)
        k = add(m, (ux < 2.2) & near(Y, 1.6 + (62 - Z) * .12, 1.0) & (Z < 62) & (Z > 48 + ux * 1.2), WHITE, "farm_l" if s > 0 else "farm_r", 3.8)
    q = np.sqrt(X ** 2 + ((Y - .6) * .95) ** 2)
    n = tone_at(m, pt(m, "torso", "head") & near(Z, 90.6 - np.clip(-Y, 0, 4) * .4, .5), GOLD, 3.8)


def farmer(m, f):
    footwear(m, f)
    rolled_shirt(m, f, LINEN, 69)
    if f:
        stockings(m, TAN)
        put(m, pt(m, "hips", "thigh") & (Z > 47), D1, 2.6, 0)
        ap = skirt(m, TAN, [(a, b + 1.4) for a, b in SK_F[0]], [(a, b + 1.4) for a, b in SK_F[1]], 28 + np.abs(np.sin(TH * 7)) * 1.2, 59, only=np.abs(TH) < .85, n=10, tone=3.6)
        for sg in (-1, 1):
            m.tone[ap & near(X, sg * 4.6, 2.4) & near(Z, 46, .6)] -= 1.4
        skirt(m, D1, *SK_F, 19 + np.abs(np.sin(TH * 4)) * 1.2, 60, n=12, tone=3.0)
        s = m.piece & (m.mat == D1) & pt(m, "skirt")
        m.tone[s & near(Z, 21.5, .6)] -= 1.2
        patch = s & near(TH, -1.5, .22) & near(Z, 32, 3.4)
        tone_at(m, patch, D2, 3.4)
        corset(m, f, D2, 80, 60, STRAP)
        shoulder_straps(m, D2, 5.4, 78)
    else:
        trousers(m, f, D1, 2.9, 25)
        t = m.piece & pt(m, "thigh_l") & near(Z, 34, 3) & (Y < 0) & (AX > 4) & (AX < 10)
        tone_at(m, t, D2, 3.2)                                        # a knee patch
        for sg in (-1, 1):                                           # braces
            x = sg * 5.4 * np.where(Y > 0, np.clip((Z - 60) / 28, 0, 1), 1)
            k = put(m, pt(m, "torso", "hips") & near(X, x, 1.2) & (Z > 60), D3, 3.0, 1)
            tone_at(m, k & (Y < 0) & near(Z, 64, .8), GOLD, 3.2)
    # a neckerchief
    q = np.sqrt(X ** 2 + ((Y - .8) * .95) ** 2)
    r = 4.4 if f else 5.6
    sc = add(m, (q < r + 1.4) & (q > r - 2) & near(Z, 89.8 - np.clip(-Y, 0, 6) * .3, 1.5), D2, "torso", 3.4)
    fr = put(m, pt(m, "torso") & (Y < 0) & (AX < (Z - 82) * .55) & (Z > 82) & (Z < 89), D2, 3.0, 1)
    belt(m, f, pouch=1, z=59.5 if f else 61)


def alchemist(m, f):
    footwear(m, f, BROWN2, BELT)
    sk = SK_F if f else SK_M
    if f:
        stockings(m, BLACK)
        put(m, pt(m, "hips", "thigh") & (Z > 47), D1, 2.6, 0)
        straps(m, D1, 3.2)
        bodice(m, D1, 60, 89, vneck(0, 84, .5), 3.1)
    else:
        trousers(m, f, D1, 1.6)
        bodice(m, D1, 58, 89.4, vneck(0, 84, .4), 3.1)
        drape(m, f, D1, 58, 85, vneck(0, 84, .4), 3.1)
    skirt(m, D1, *sk, 11, 60, gap=lambda z: np.clip((60 - z) * .05 + 1.2, 0, 4), n=11, tone=3.0, trim=D2, hem=3.0, lining=NIGHT)
    sl = sleeve(m, D1, 62, 99, 3.1, 1, 1)
    c = put(m, pt(m, "farm") & (Z > 60) & (Z < 68), D1, 3.4, 2)        # wide cuffs
    tone_at(m, c & (Z < 62.4), D2, 3.4)
    gloves(m, f, D3, BELT, GOLD, False)
    apron(m, f, D3, 33, 78 if f else 80, 6.0 if f else 7.0, BELT, .95)
    ap = m.piece & (m.mat == D3) & pt(m, "skirt")
    for x, z, mat in ((-3, 40, GREENV), (5, 44, REDV), (1, 36, BLUE)):  # old stains
        k = ap & ((X - x) ** 2 + (Z - z) ** 2 < 3.2)
        m.tone[k] -= 1.0
    mantle(m, D2, f, 80, GOLD, 1.6, 9, 93.5, .97, 2.5)
    collar(m, D1, f, 87.5, 95, 4.6 if f else 5.4, 2.4, 3.2, GOLD, .34)
    clasp(m, 84, GOLD, r=2.0, gem=GREENV)
    belt(m, f, pouch=0, z=59.5 if f else 61)
    vials(m, f)


def guard(m, f):
    for k in ("boots", "gloves"):
        P.PIECES[k + "_plate"](m, f)
    m.ext = m.piece | pt(m, "hand")
    for k in ("legs", "armor"):
        P.PIECES[k + "_plate"](m, f)


OUTFITS = {                                                          # name -> (sex, dress(m), hat?)
    "general_m": ("m", general_m), "blacksmith_m": ("m", lambda m: blacksmith(m, False)), "carpenter_m": ("m", carpenter),
    "traveller_m": ("m", traveller_m), "noble1_m": ("m", noble1_m), "priest_m": ("m", priest_m), "noble2_m": ("m", noble2_m), "king_m": ("m", king),
    "tailor_m": ("m", tailor_m), "farmer_m": ("m", lambda m: farmer(m, False)), "alchemist_m": ("m", lambda m: alchemist(m, False)),
    "guard_m": ("m", lambda m: guard(m, False)),
    "general_f": ("f", general_f), "blacksmith_f": ("f", lambda m: blacksmith(m, True)), "general2_f": ("f", general2_f), "tailor_f": ("f", tailor_f),
    "noble1_f": ("f", noble1_f), "priest_f": ("f", priest_f), "gown_f": ("f", gown_f), "farmer_f": ("f", lambda m: farmer(m, True)),
    "alchemist_f": ("f", lambda m: alchemist(m, True)), "guard_f": ("f", lambda m: guard(m, True)),
}


def crown(m, f):
    a = np.arctan2(X, -(Y - .6))
    q = np.sqrt((X / 9.4) ** 2 + ((Y - .6) / 10.2) ** 2)
    pts = np.abs((a * 8 / (2 * np.pi)) % 1 - .5) * 2
    cr = add(m, (q < 1.0) & (Z > 109) & (Z < 110.6), GOLD, "head", 2.6)                            # a disc inside holds the ring
    cr = add(m, (q > .86) & (q < 1.06) & (Z > 108.4) & (Z < 113 + pts ** 2 * 5), GOLD, "head", 3.6, .2)
    tone_at(m, cr & (near(Z, 109, .5) | near(Z, 112.4, .5)), GOLD, 4.6)
    tone_at(m, cr & near(Z, 110.8, .8) & (pts > .8), JEWEL, 4.0)
    tone_at(m, cr & near(Z, 110.8, .6) & (pts < .18), BLUE, 4.6)


def goggles(m, f):
    # goggles pushed up on the brow
    z0 = 108.5
    bx = m.part == B.PARTS.index("head")
    q = np.sqrt((X / 9.0) ** 2 + ((Y - .8) / 9.8) ** 2)
    g = add(m, (q < 1.02) & near(Z, z0 + np.clip(-Y, -9, 9) * .08, 1.0), BELT, "head", 2.6)
    for sg in (-1, 1):
        rr = (X - sg * 3.1) ** 2 + (Z - z0 - .6) ** 2
        e = add(m, (rr < 7.0) & (Y < -7.6) & (Y > -11.0), GOLD, "head", 3.4)
        tone_at(m, e & (rr < 2.6), GREENV, 4.6, .1)


def straw(m, f):
    P.hat_traveller(m, f)
    remap(m, {WAIST: STRAW, STRAP: D2}, Z > 100)
    k = m.piece & (Z > 100) & (m.mat == STRAW)
    m.tone[k & ((np.round(np.sqrt(X ** 2 + Y ** 2) * 1.3) % 2) < 1)] -= .9


def felt(m, f):
    P.hat_traveller(m, f)
    if f:
        remap(m, {WAIST: D1}, Z > 100)


# Headgear is a small sheet of its own, drawn over the hair: name -> (sex, put on)
HEADGEAR = {"felt_m": ("m", felt), "felt_f": ("f", felt), "straw_m": ("m", straw), "straw_f": ("f", straw), "crown_m": ("m", crown), "goggles_m": ("m", goggles),
            "goggles_f": ("f", goggles)}
WEARS = {"traveller_m": "felt_m", "tailor_f": "felt_f", "farmer_m": "straw_m", "farmer_f": "straw_f", "king_m": "crown_m", "alchemist_m": "goggles_m",
         "alchemist_f": "goggles_f"}


def dresser(name):
    def dress(m, f):
        m.piece = np.zeros(m.mat.shape, bool)
        m.ext = np.zeros(m.mat.shape, bool)
        if name.startswith("head_"):
            HEADGEAR[name[5:]][1](m, f)
            m.only = m.piece.copy()                                  # the rest is held out
        else:
            OUTFITS[name][1](m)
        m.loose, m.npc = m.piece & (m.mat != B.SKIN), True
        del m.piece
    return dress


def zones(m):
    """Colour zone of every voxel (-1: not recoloured). Eyes, brows and lips keep their own colours."""
    z = np.full(m.mat.shape, -1, np.int8)
    for mat, k in ZONES.items():
        z[m.mat == mat] = k
    z[(m.mat == B.SKIN) & (m.over[..., 0] >= 0)] = -1
    return z
