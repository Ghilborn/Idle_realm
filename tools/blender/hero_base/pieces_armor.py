"""Leather and plate armour pieces for the 146-voxel heroes (see pieces.py for how garments work).

Importing this adds them to pieces.PIECES: armor_ and legs_ pieces (one look each), plus gloves_ and boots_."""
import numpy as np

import build as B
from pieces import (AX, BELT, BOOT_TOP, BROWN, BROWN2, CUFF_TOP, GOLD, IRON, NIGHT, PIECES, PLUM, SK_F, SK_M, TH, X, Y, Z, add, belt,
                    bodice, boots, collar, gloves, near, pt, put, skirt, straps, tone_at, trousers)

(HIDE, TANNED, EDGE, STEEL, PAD) = range(38, 43)
B.RAMPS.update({
    HIDE: ["#1a100b", "#291a12", "#39251a", "#4a3122", "#5d3f2c", "#735038"],
    TANNED: ["#2c180d", "#422514", "#5a341d", "#734527", "#8d5833", "#a86f45"],
    EDGE: ["#6a3c18", "#87501f", "#a5672b", "#c0803a", "#d69a50", "#e8b670"],
    STEEL: ["#282c32", "#3d424b", "#555a64", "#747983", "#9da2ab", "#d4d8de"],
    PAD: ["#121116", "#1c1b21", "#27262d", "#34323a", "#434149", "#54515a"],
})


def jag(n, deep, seed=0.0):
    """A torn hem: an uneven saw tooth round the body."""
    u = TH * n + seed
    return (np.abs(u % 1 - .5) * 2) * deep * (.55 + .45 * np.sin(np.floor(u) * 2.4 + seed)) + deep * .25 * np.sin(u * 2.7)


def rim(m, sel, lo, mat=GOLD, w=1.2, tone=3.6):
    tone_at(m, sel & (Z < lo + w), mat, tone, .15)
    m.tone[sel & (Z >= lo + w) & (Z < lo + w + .8)] -= (.4 if mat == STEEL else .7)


def ring(c, r, th):
    return np.sqrt((np.sqrt((X - c[0]) ** 2 + (Z - c[2]) ** 2) - r) ** 2 + (Y - c[1]) ** 2) <= th


def face(m, lo, hi, w=4):
    """The front of the dressed body between two heights."""
    return m.piece & (Y < 1) & (Z > lo) & (Z < hi) & (AX < w) & pt(m, "torso", "hips")


# --- leather ------------------------------------------------------------------------------------------
def armor_leather(m, f):
    straps(m, HIDE, 2.4)
    s = bodice(m, HIDE, 61.3 if f else 62.2, 90.5, None, 2.7, 1)
    if not f:
        s = s | put(m, pt(m, "torso", "hips") & (Z > 62) & (Z < 76) & (AX < 10), HIDE, 2.7, 1)
    fr = s & (Y < 0)
    for z in (67, 71.4):                                           # belly panels
        m.tone[fr & near(Z, z, .5) & (AX < 5.5)] -= 1.3
        tone_at(m, fr & near(Z, z + .9, .4) & (AX < 5), EDGE, 1.0)
    m.tone[fr & (AX < .5) & (Z < 75)] -= 1.2
    tone_at(m, s & near(AX, 5.9 if f else 7.2, .5) & (Z < 75) & (Y < 1) & (np.round(Z) % 3 < 1.2), EDGE, 1.8)   # stitches
    if f:
        cup = put(m, pt(m, "torso") & (Z > 74.5) & (Z < 85.2 - np.clip(3 - AX, 0, 3) * .9) & (Y < 1), TANNED, 2.8, 1)
        lo = 75.4
    else:
        cup = put(m, pt(m, "torso") & (Z > 75 + (AX - 5) ** 2 * .05) & (Z < 87) & (Y < 1) & (AX > .8), TANNED, 2.6, 1)
        lo = 76 + (AX - 5) ** 2 * .05
    tone_at(m, cup & (Z < lo + .9), EDGE, 2.0)
    m.tone[cup & (AX < 1.2)] -= .8
    put(m, pt(m, "torso") & (Y > 2) & (Z > 76) & (Z < 87) & (AX < 8), TANNED, 2.2, 1)        # back plate
    m.tone[m.piece & (Y > 2) & near(AX, 0, .6)] -= 1.0
    z0 = 78 if f else 79
    for sg in (1, -1):                                             # crossed straps
        on = near(Z, z0 + X * sg * .85, 1.5)
        b = put(m, pt(m, "torso", "hips") & on & (Z > 63) & (Z < 89), BELT, 3.0, 1, .2)
        tone_at(m, b & (np.abs(Z - z0 - X * sg * .85) > 1.2), EDGE, 1.2)
        m.tone[b & near(Z, z0 + X * sg * .85, .6)] += .7
        tone_at(m, b & (np.round(X) % 4 < 1) & near(Z, z0 + X * sg * .85, .5) & (AX > 3), EDGE, 3.4)
    k = face(m, z0 - 3, z0 + 3)
    if k.any():
        y = Y[k].min()
        b = add(m, (X ** 2 + (Z - z0) ** 2 < 4.5) & (Y > y - 1.6) & (Y < 0), BELT, "torso", 2.4)
        add(m, ring((0, y - 1.6, z0), 1.8, .7), IRON, "torso", 2.8)
        tone_at(m, ring((0, y - 1.4, z0), 1.8, .8) & (b | (m.piece & (Y < y))), IRON, 2.8)
    for lo, hi, t in ((76.5, 81, 2.4), (80, 85, 2.8), (84.2, 99, 3.2)):                      # shoulder lames
        p = put(m, pt(m, "uarm") & (Z > lo) & (Z < hi), TANNED, t, 1, .4, hi > 90)
        rim(m, p & (Z < lo + 3), lo + jag(3, .9, lo) * .4, EDGE, .9, 2.2)
        m.tone[p & near((Y + 20) % 3.4, 1, .45) & (Z > lo + 1.4)] -= .5
        tone_at(m, p & near(Z, lo + 2.4, .5) & (np.round(Y) % 4 < 1), EDGE, 3.6)
    collar(m, TANNED, f, 87, 93, 4.4 if f else 5.4, 1.6, 3.2, EDGE, .3)


def legs_leather(m, f):
    if f:
        t = put(m, pt(m, "hips", "thigh", "shin") & (Z > BOOT_TOP - 1), PAD, 2.9, 1)
        m.tone[t] += (np.sin(Z * .9 + AX * .8) * .4)[t]
        m.tone[t & (AX < .6)] -= 1
    else:
        t = trousers(m, f, PAD, 3.0)
    tone_at(m, t & near(np.abs(TH), np.pi / 2, .06) & (Z < 56) & (np.round(Z) % 3 < 1.2), EDGE, 1.4)
    th = put(m, pt(m, "thigh") & (Z > 41) & (Z < 47) & (Y < 3), BELT, 2.6, 1, .2)           # thigh strap
    tone_at(m, th & near(Z, 44, .6) & (np.round(X + Y) % 4 < 1), EDGE, 3.4)
    kn = put(m, pt(m, "thigh", "shin") & near(Z, 30.5, 4.2 - np.clip(Y + 1, 0, 9) * .5) & (Y < 2), TANNED, 2.9, 2, .4)
    tone_at(m, kn & (near(Z, 27, .6) | near(Z, 34.2, .6)), EDGE, 2.4)
    m.tone[kn & near(Z, 30.5, 1.4)] += .7
    sk = SK_F if f else SK_M
    gh = 45 + np.abs(np.abs(TH) - 1.45) * 5                        # hip guards, two layers
    for d, a, b in ((.8, gh, 54), (1.6, gh + 6, 60)):
        g = skirt(m, TANNED, [(u, v + d) for u, v in sk[0]], [(u, v + d) for u, v in sk[1]], a, b, only=near(np.abs(TH), 1.45, .62), n=3, amp=.0,
                  tone=2.4 + d * .4, th=1.8)
        tone_at(m, g & (Z < a + 1.1), EDGE, 2.2)
        m.tone[g & near((np.abs(TH) * 6) % 1.4, .7, .12)] -= .8
    belt(m, f, pouch=1, z=59.5 if f else 61)


def gloves_leather(m, f):
    gloves(m, f, HIDE, TANNED, EDGE)
    wz = 54.5 if f else 53.5
    for z in (wz + 2.2, wz + 6.2):                                 # bracer straps
        s = put(m, pt(m, "farm") & near(Z, z, .9), BELT, 2.4, 1, .2)
        tone_at(m, s & near(Y, -1.5, .9) & (AX > (15 if f else 18)), IRON, 4.0)


def boots_leather(m, f):
    boots(m, f, TANNED, HIDE, EDGE, False)
    cf = put(m, pt(m, "shin") & (Z > BOOT_TOP - 5) & (Z <= BOOT_TOP), TANNED, 3.0, 1)        # flared cuff
    rim(m, cf, BOOT_TOP - 5, EDGE, .9, 2.0)
    tone_at(m, cf & (Z > BOOT_TOP - .9), EDGE, 3.0)
    m.tone[cf & near((np.arctan2(Y, AX - 8) * 4) % 1.6, .8, .2)] -= .9
    for z in (6.4, 11.6):
        cx = np.where(X > 0, 1, -1) * (7.6 if f else 8.8)
        tone_at(m, m.piece & near(Z, z, 1.1) & near(X, cx, 1.3) & (Y < 0), IRON, 3.8)
        tone_at(m, m.piece & near(Z, z, .5) & near(X, cx, .5) & (Y < 0), HIDE, 1.5)


# --- plate --------------------------------------------------------------------------------------------
def facet(m, sel, t=.5):
    """Worn metal: soft streaks and a few nicks."""
    m.tone[sel & (B.noise(91, 1, 1, 1) > .93)] += t
    m.tone[sel & (B.noise(77, 2, 2, 4) > .6)] += t * .4


def gloss(m, sel, a, b, up=1.3):
    """Polished metal: a bright spot falling off from a (inside b = 1) to a darker edge."""
    m.tone[sel] += (np.clip(1 - a / b, -.5, 1) * up)[sel]


def mail(m, sel):
    """What shows between the plates: a darker shade of the same metal, so it takes the ore's colour too."""
    k = put(m, sel, STEEL, 1.7, 1, .15)
    m.tone[k & ((np.round(Z * B.S) + np.round((X + Y) * B.S)) % 2 < 1)] += .35
    return k


def limb(m, sel, ax, w=2.4, lines=()):
    """A plate on a limb: lit along its middle, with soft lame lines."""
    k = put(m, sel, STEEL, 3.0, 1, .15)
    m.tone[k & (np.abs(AX - ax) < w * .35) & (Y < 1)] += 1.1
    m.tone[k & (Y > 2)] -= .4
    for z in lines:
        m.tone[k & near(Z, z, .45)] -= .9
        m.tone[k & near(Z, z - .9, .4)] += .6
    facet(m, k)
    return k


def armor_plate(m, f):
    straps(m, STEEL, 2.0)
    sh, el = (10.6, 13.4) if f else (13.2, 16.2)
    mail(m, pt(m, "uarm", "farm") & (Z > CUFF_TOP - 1))
    limb(m, pt(m, "uarm") & (Z > 70.5) & (Z < 78), el - .3, 3, (74.2,))                      # upper arm
    limb(m, pt(m, "farm") & (Z > CUFF_TOP - .5) & (Z < 67.5), el + .6, 3)                    # below the elbow
    s = bodice(m, STEEL, 61.3 if f else 62.2, 92, None, 2.9, 2)
    if not f:
        s = s | put(m, pt(m, "torso", "hips") & (Z > 62.6) & (Z < 74) & (AX < 10), STEEL, 2.9, 1)
    facet(m, s)
    for z in (66, 69.6, 73):                                       # waist lames
        m.tone[s & near(Z, z + AX * .08, .5)] -= .9
        m.tone[s & near(Z, z - .9 + AX * .08, .4)] += .7
    lo = 73.5 - np.clip(3 - AX, 0, 3) * 1.2 + (AX > 4) * (AX - 4) * .25                      # breastplate, pointed at the waist
    br = put(m, pt(m, "torso") & (Z > lo) & (Z < 88) & (Y < 1) & (AX < 10.5), STEEL, 3.0, 1, .15)
    cx, cz = (4.0, 81) if f else (5.0, 83)
    gloss(m, br, np.sqrt((AX - cx) ** 2 + ((Z - cz) * .8) ** 2), 6.0, 2.2)
    facet(m, br)
    m.tone[br & (AX < .7)] += .9                                   # the ridge
    m.tone[br & near(AX, 1.4, .5)] -= .5
    rim(m, br, lo, STEEL, 1.0, 4.0)
    fr = br & (Y < 0)
    tone_at(m, fr & near(np.sqrt((AX - 3.2) ** 2 + (Z - 88) ** 2), 4.6, .5) & (Z > 83), STEEL, 4.0)   # a little engraving
    tone_at(m, fr & (AX + np.abs(Z - 81.5) * .55 < 1.8), STEEL, 4.0)
    bk = put(m, pt(m, "torso") & (Y > 2) & (Z > 74) & (Z < 88) & (AX < 8.5), STEEL, 2.8, 1, .15)
    gloss(m, bk, np.sqrt((AX - 4) ** 2 + ((Z - 84) * .7) ** 2), 6.0, 1.0)
    m.tone[bk & near(AX, 0, .5)] -= .8
    tone_at(m, m.piece & pt(m, "torso") & (Z > 90.6), STEEL, 4.0)
    g = collar(m, STEEL, f, 87, 94.5, 4.6 if f else 5.6, .8, 3.4, None, .34)                 # gorget
    tone_at(m, g & (Z > 93.7 - np.clip(-Y, 0, 5) * .55), STEEL, 4.0)
    r = .78 if f else 1.0                                          # pauldrons: three flared lames
    for sg in (-1, 1):
        pa = "uarm_l" if sg > 0 else "uarm_r"
        for lo, hi, w, out, t in ((76.0, 80.4, 5.6, 1.6, 2.7), (79.4, 84.8, 6.2, 1.5, 3.0), (83.2, 99, 6.8, 1.0, 3.2)):
            c = (sg * (sh + out * r), .8, 84.5 if lo > 83 else lo + 4)
            fl = (1 + np.clip(lo + 4 - Z, 0, 4) * .045)            # flares at the bottom edge
            d = B.ell((0, 0, 0), (w * r, (w + .4) * r, (7.4 if lo > 83 else 9) * (r * .25 + .75)), x=(X - c[0]) / fl, y=(Y - c[1]) / fl, z=Z - c[2])
            sel = (d <= 0) & (d > -2.4 * r) & (Z >= lo) & (Z < hi) & ((X * sg > sh - 4.2 * r) | (Z > 86))
            k = add(m, sel, STEEL, pa, t, .15)
            facet(m, k)
            gloss(m, k, np.sqrt((AX - sh - 3.4 * r) ** 2 + (Y + 3.4) ** 2 + (Z - (88 if lo > 83 else hi - 1)) ** 2), 6.5, 1.5)
            rim(m, k, lo, STEEL, 1.0, 4.0)
        q = np.sqrt(((X - sg * sh) / (4.4 * r + .8)) ** 2 + ((Y - .8) / (5.8 * r)) ** 2)     # the raised edge by the neck
        k = add(m, near(q, 1, .2) & (X * sg < sh - .5) & (Z > 86) & (Z < (92 if f else 93.4)), STEEL, pa, 3.8)
        tone_at(m, k & (Z > (91 if f else 92.4)), STEEL, 4.0)
    e = put(m, pt(m, "uarm", "farm") & near(Z, 69, 2.2), STEEL, 3.4, 1, .15)                 # elbow cop
    e = e | put(m, pt(m, "uarm", "farm") & near(Z, 69, 1.4) & (AX > el - .5), STEEL, 3.8, 1, .15)
    m.tone[e & near(Z, 69, .8) & (AX > el)] += .9
    tone_at(m, e & near(Z, 70.9, .45), STEEL, 4.0)


def legs_plate(m, f):
    if f:
        mail(m, pt(m, "hips", "thigh", "shin") & (Z > BOOT_TOP - 1))
    else:
        t = trousers(m, f, STEEL, 2.0)
        m.tone[t] = (1.7 + ((np.round(Z * B.S) + np.round((X + Y) * B.S)) % 2 < 1) * .35)[t]
    kx = 6.2 if f else 7.0
    hi = 48 + np.clip(AX - 5, -5, 5) * .5
    limb(m, pt(m, "thigh") & (Z > 33) & (Z < hi), kx, 4, (37.5, 42.5))                       # cuisses, right round
    kn = put(m, pt(m, "thigh", "shin") & near(Z, 30.4, 4.4) & (Y < 2.4), STEEL, 3.1, 2, .15)
    kn = kn | put(m, kn & near(Z, 30.6, 2.6) & (Y < -1), STEEL, 3.4, 1, .15)                      # knees
    gloss(m, kn, np.sqrt((AX - kx) ** 2 + ((Z - 31) * .9) ** 2), 4.0, 1.4)
    tone_at(m, kn & (near(Z, 26.6, .5) | near(Z, 34.3, .5)), STEEL, 4.0)
    sk = SK_F if f else SK_M
    for lo, hi in ((51.5, 56), (55, 60)):                          # the fauld: two lames right round
        lo = lo + np.clip(1 - AX / 3, 0, 1) * 2.5
        fa = skirt(m, STEEL, *sk, lo, hi, n=3, amp=.0, tone=2.8 + (hi > 58) * .3, th=1.8)
        facet(m, fa)
        rim(m, fa, lo, STEEL, .9, 3.9)
    out = [[(a, b + 1.6) for a, b in q] for q in sk]
    for lo, hi in ((43, 51), (49.5, 60)):                          # hanging side plates, rounded to a point
        c = np.abs(np.abs(TH) - 1.15)
        lo = lo + c ** 2 * 11
        ts = skirt(m, STEEL, *out, lo, hi, only=c < .64, n=3, amp=.0, tone=3.4, th=2.0)
        m.tone[ts & (c < .1)] += 1.1
        m.tone[ts & (c > .5)] -= .8
        facet(m, ts)
        rim(m, ts, lo, STEEL, 1.0, 4.0)
    b = belt(m, f, z=59.5 if f else 61, buckle=None)
    z = 59.5 if f else 61
    fr = b & (Y < 0)
    pl = add(m, (AX + np.abs(Z - z) * .8 < 3.2) & (Y < 0) & (np.roll(fr, -1, 1) | np.roll(fr, -2, 1)), STEEL, "hips", 3.8, .1) | (fr & (AX + np.abs(Z - z) * .8 < 3.2))
    tone_at(m, pl, STEEL, 3.8, .1)
    tone_at(m, pl & (AX + np.abs(Z - z) * .8 > 2.2), STEEL, 4.0)


def gloves_plate(m, f):
    gloves(m, f, STEEL, STEEL, STEEL, False)
    wz = 54.5 if f else 53.5
    k = put(m, pt(m, "hand") & (Z > wz - 5.6) & (AX > (14.6 if f else 17.6)), STEEL, 3.2, 1, .15)                 # hand plates
    for z in (wz - 1.6, wz - 3.8):
        m.tone[k & near(Z, z, .4)] -= .8
    m.tone[pt(m, "hand") & m.piece & ~k] -= .5
    c = put(m, pt(m, "farm") & (Z > CUFF_TOP - 4.5) & (Z <= CUFF_TOP), STEEL, 3.3, 1, .15)
    c = put(m, c & (Z > CUFF_TOP - 2.4), STEEL, 3.6, 1, .15)
    m.tone[pt(m, "farm") & m.piece & (AX > (14.5 if f else 17.2)) & (Y < 1)] += .6
    tone_at(m, c & (Z > CUFF_TOP - .9), STEEL, 4.0)
    tone_at(m, m.piece & pt(m, "farm") & near(Z, wz + .6, .5), STEEL, 4.0)
    facet(m, m.piece & (m.mat == STEEL))


def boots_plate(m, f):
    boots(m, f, STEEL, STEEL, STEEL, False)
    b = m.piece & (m.mat == STEEL)
    m.tone[b] = np.clip(m.tone[b], 2.2, 3.6)                       # the plain boot's straps and sole, softened
    m.tone[b & (Z < 1.5)] -= .8
    facet(m, b)
    cx = np.where(X > 0, 1, -1) * (7.4 if f else 8.4)
    m.tone[b & near(X, cx, .7) & (Y < 0) & (Z > 6)] += 1.2         # shin ridge
    m.tone[b & near(Z, 13.6, .5)] -= .6
    for y in (-3.4, -5.6, -7.8):                                   # foot lames
        m.tone[b & near(Y, y, .4) & (Z < 6)] -= .9
        m.tone[b & near(Y, y - .9, .4) & (Z < 6)] += .6
    an = put(m, pt(m, "shin", "foot") & near(Z, 6.8, .9) & m.piece, STEEL, 3.3, 1, .15)      # ankle
    tone_at(m, an & (Z < 6.3), STEEL, 4.0)
    top = put(m, pt(m, "shin") & (Z > BOOT_TOP - 3) & (Z <= BOOT_TOP) & (Y < 2), STEEL, 3.3, 1, .15)
    tone_at(m, top & (Z > BOOT_TOP - .9), STEEL, 4.0)


PIECES.update({"armor_leather": armor_leather, "legs_leather": legs_leather, "gloves_leather": gloves_leather, "boots_leather": boots_leather,
               "armor_plate": armor_plate, "legs_plate": legs_plate, "gloves_plate": gloves_plate, "boots_plate": boots_plate})

# What the game recolours to the ore or leather a piece is made of, and the alpha that marks it: one
# value per slot, so a copper breastplate and iron leg plates keep their own colours.
TINTED = {p: (STEEL,) if "_plate" in p else (HIDE, TANNED) for p in PIECES if "_plate" in p or "_leather" in p}
TINTED.update({"boots_traveller": (BROWN, BELT), "gloves_traveller": (BROWN, BROWN2), "boots_noble": (NIGHT, BROWN2), "gloves_noble": (NIGHT, PLUM)})
MARKER = {"armor": 254, "legs": 252, "gloves": 251, "boots": 250, "hat": 249}
