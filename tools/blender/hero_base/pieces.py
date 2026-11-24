"""Separate garments for the 146-voxel heroes, any of which can be worn with any other.

Each piece is dressed on the bare body and only the voxels it marks (`m.piece`) are drawn.
Layers stack in the order boots, gloves, legs, shirt, robe, hair, hat; the legs, shirt and robe
are built with plain boots and gloves in place (`m.ext`) and held out by them, so whichever
gloves and boots are worn show in front of the cloth where they should."""
import numpy as np

import build as B

X, Y, Z, AX = B.X, B.Y, B.Z, B.AX
TH = np.arctan2(X, -(Y - .5))                                     # 0 = front, + = character left
(BELT, LINEN, WAIST, GREEN, KHAKI, TAN, BLACK, BROWN, BROWN2, GOLD, BLUE, WHITE, PURPLE, NIGHT, IRON, STRAP, NAVY,
 PLUM) = range(20, 38)
B.RAMPS.update({
    BELT: ["#2a170c", "#3b2212", "#4f2f1a", "#643d22", "#7b4e2d", "#93623b"],
    LINEN: ["#8d7a5c", "#a8946f", "#c0ab84", "#d3c19b", "#e2d4b3", "#eee4ca"],
    WAIST: ["#1f140e", "#2c1d14", "#3b281c", "#4b3424", "#5d422e", "#71533b"],
    GREEN: ["#141a17", "#1c2520", "#26312a", "#313f35", "#3e4e42", "#4d5f50"],
    KHAKI: ["#4a3219", "#624423", "#7c5830", "#966e40", "#ae8650", "#c39d66"],
    TAN: ["#59452c", "#735b3b", "#8d724b", "#a5895d", "#bb9f72", "#cfb68a"],
    BLACK: ["#0f0e12", "#17161b", "#202027", "#2b2b33", "#383841", "#474751"],
    BROWN: ["#29170d", "#3a2213", "#4d2f1b", "#623d24", "#784c2f", "#91603d"],
    BROWN2: ["#1b120d", "#291b13", "#38261b", "#493325", "#5b4130", "#6f523e"],
    GOLD: ["#6b4418", "#8d5f24", "#ad7b32", "#c99745", "#dfb45f", "#f2d184"],
    BLUE: ["#14264d", "#1b3466", "#244381", "#2f549b", "#3f68b4", "#557ecb"],
    WHITE: ["#8b8579", "#a6a093", "#bfb9ab", "#d3cec1", "#e3dfd4", "#f2efe7"],
    PURPLE: ["#1f1233", "#2d1a48", "#3c245e", "#4c2f74", "#5e3c8a", "#724c9f"],
    NIGHT: ["#100f16", "#191821", "#24222d", "#302e3a", "#3e3b49", "#4d4a59"],
    IRON: ["#33353a", "#4a4d53", "#64676e", "#80848b", "#9da1a8", "#bfc3c9"],
    STRAP: ["#22130b", "#311c11", "#412718", "#523320", "#65412a", "#7a5136"],
    NAVY: ["#0d1730", "#132141", "#1a2c54", "#233967", "#2e477b", "#3b578f"],
    PLUM: ["#180f1f", "#23162e", "#2f1f3d", "#3c294c", "#4a345c", "#59416d"],
})
if "skirt" not in B.PARTS:
    B.PARTS.append("skirt")                                       # hanging cloth (not cut at the joints)


def pt(m, *names):
    k = [i for i, p in enumerate(B.PARTS) if any(p.startswith(n) for n in names)]
    return np.isin(m.part, k) & (m.mat > 0) & ~m.ext


def tone_at(m, sel, mat, tone, noise=.3):
    t = np.broadcast_to(tone + B.noise(mat + 20, 2, 2, 2) * noise, sel.shape)
    m.mat[sel], m.over[sel], m.tone[sel] = mat, -1, t[sel]
    m.piece |= sel
    return sel


def put(m, sel, mat, tone=3.0, grow=0, noise=.3, lids=False):
    """Recolours `sel` and grows it outwards by `grow` voxels; each new voxel takes its neighbour's part."""
    sel = sel & ~m.ext
    if not sel.any():
        return sel
    zz = np.nonzero(sel.any((0, 1)))[0]
    for _ in range(grow):
        new, part = np.zeros_like(sel), np.zeros_like(m.part)
        for a in range(3):
            for s in (1, -1):
                n = np.roll(sel, s, a) & (m.mat == 0)
                part = np.where(n & ~new, np.roll(m.part, s, a), part)
                new |= n
        if not lids:
            new[..., :zz[0]] = False
            new[..., zz[-1] + 1:] = False
        m.part[new] = part[new]
        m.mat[new] = mat
        sel = sel | new
    return tone_at(m, sel, mat, tone, noise)


def add(m, sel, mat, part, tone=3.0, noise=.3):
    """New voxels in empty space."""
    sel = sel & (m.mat == 0) & ~m.ext
    m.part[sel] = B.PARTS.index(part)
    return tone_at(m, sel, mat, tone, noise)


def near(v, c, h=.5):
    return np.abs(v - c) <= h


def folds(n, seed=0.0):
    return np.sin(TH * n + seed + Z * .05)


def skirt(m, mat, rx, ry, lo, hi, gap=None, only=None, th=1.5, n=11, amp=.05, tone=3.0, trim=None, hem=2.0, emb=None, lining=None):
    """A hanging ring of cloth. rx, ry: profiles over z; lo: hem height (number or array); gap(z): half
    width of the opening in front; trim: border material; emb: embroidered zone above the hem."""
    k = np.clip((hi - Z) / (hi - 20), 0, 1)
    f = folds(n)
    g = 1 + amp * f * k
    a, b = B.prof(Z, rx) * g, B.prof(Z, ry) * g
    d = (np.sqrt((X / a) ** 2 + ((Y - .5) / b) ** 2) - 1) * np.minimum(a, b)
    s = (np.abs(d) <= th / 2 + .25) & (Z <= hi) & (Z >= lo)
    front = np.abs(TH) < 1.35
    if gap is not None:
        w = gap(Z)
        s &= ~(front & (AX < w))
    if only is not None:
        s &= only
    s = add(m, s, mat, "skirt", 0)
    m.tone[s] = (tone + f * k * .9 - k * .25 + B.noise(mat + 20, 2, 2, 3) * .25)[s]
    if lining is not None:
        tone_at(m, s & (d < -.2) & (np.abs(TH) > 1.2) & (Z < hi - 12), lining, 1.6)
    if trim is not None:
        e = s & ((Z - lo) < hem)
        if gap is not None:
            e |= s & front & (AX < w + 1.7)
        tone_at(m, e, trim, 3.2)
        m.tone[e] += (f * .6)[e]
        if emb is not None:
            u = Z - lo
            run = np.abs(TH * 11 / np.pi % 1 - .5)                # 11 motifs a half turn
            wave = np.abs(np.sin(TH * 22 + u * .9))
            e2 = s & (u > hem + .8) & (u < emb) & (((run < .13) & (u < emb * .9)) | ((wave < .22) & (u < emb * .62) & (run < .4)))
            tone_at(m, e2 & ~e, trim, 3.0)
    return s


def belt(m, f, mat=BELT, buckle=GOLD, pouch=0, z=None, grow=2, big=True):
    z = z or (60 if f else 61)
    grow = 1 if f else grow
    bw, bh = (2.1, 1.8) if f else (2.8, 2.3)
    core = pt(m, "hips", "torso", "skirt") & near(Z, z, 1.9 if big else 1.4) & (AX < 13)
    b = put(m, core, mat, 3.0, grow, .25)
    m.tone[b & (np.abs(Z - z) > (1.3 if big else .9))] -= .9
    m.tone[b & near((TH * 9) % 1.4, .7, .18) & near(Z, z, .5)] += 1.2          # studs
    fr = b & (Y < 0)
    if buckle:
        out = add(m, (AX < bw) & near(Z, z, bh) & (Y < 0) & np.roll(fr, -1, 1), buckle, "hips", 4.0, .1)
        k = (fr | out) & (AX < bw) & near(Z, z, bh)
        tone_at(m, k, buckle, 4.0, .1)
        tone_at(m, k & (AX < 1.5) & near(Z, z, 1.0), mat, 1.0, .1)
    for s in ((-1,) if pouch == 1 else (-1, 1) if pouch else ()):
        c = (s * (9.6 if f else 10.6), -4.0, z - 5.2)
        bx = B.box(c, (2.0, 1.8, 3.2) if f else (2.4, 2.2, 3.6), r=.7) <= 0
        k = add(m, bx, mat, "hips", 3.2)
        m.tone[k & near(Z, z - 4.0, .5)] -= 1.6
        m.tone[k & (Z > z - 4)] += .6
        tone_at(m, k & near(X, c[0], .6) & near(Z, z - 4.8, .6), GOLD, 4.0)
    return b


# --- boots and gloves ------------------------------------------------------------------------------
BOOT_TOP, CUFF_TOP = 23, 63


def boots(m, f, mat=BROWN, trim=BELT, metal=GOLD, lace=True):
    b = put(m, pt(m, "shin", "foot") & (Z <= BOOT_TOP), mat, 3.1, 1)
    b = b | put(m, b & (Z < 4.2) & (Y < -3), mat, 3.2, 1)         # a closed toe cap
    fold = put(m, b & (Z >= BOOT_TOP - 4), trim, 3.4, 1)
    m.tone[fold & (Z >= BOOT_TOP - .7)] += 1.2
    m.tone[fold & (Z < BOOT_TOP - 3.2)] -= 1.6
    tone_at(m, fold & near(Z, BOOT_TOP - 2.6, .4) & (np.round(X + Y) % 4 < 1), metal, 3.4)
    b &= ~fold
    m.tone[b & (Z < 1.5)] -= 2.2                                  # sole
    m.tone[b & (Z > 1.5) & (Z < 2.5)] -= .6
    for z in (6.4, 11.6):                                         # straps
        s = b & near(Z, z, .9)
        tone_at(m, s, trim, 1.9)
        cx = np.where(X > 0, 1, -1) * (7.6 if f else 8.8)
        tone_at(m, s & near(X, cx, .55) & (Y < 1), metal, 2.6)
    if lace:
        cx = AX - (7.4 if f else 8.6)
        m.tone[b & (Y < -1) & (Z > 8) & (np.abs(cx) < 1.6) & (np.abs((Z + np.abs(cx) * 1.2) % 2.6 - 1.2) < .5)] += 1.4
    m.tone[b & (Z < 5) & (Y < -8)] += .6                          # worn toe


def gloves(m, f, mat=BROWN2, cuff=BROWN, metal=GOLD, fingers=True):
    wz = 54.5 if f else 53.5
    h = put(m, pt(m, "hand"), mat, 2.8, 0)
    if fingers:
        k = h & (Z < wz - 7.2)
        m.mat[k], m.tone[k], m.piece[k] = B.SKIN, 5.0, False
    else:
        m.tone[h & ((np.round(Y * B.S + 64) % 2) < .5) & (Z < wz - 5)] -= .9
    c = put(m, pt(m, "farm") & (Z <= CUFF_TOP) & (Z > wz - .5), cuff, 3.0, 1)
    top = put(m, c & (Z > CUFF_TOP - 2.4), cuff, 3.6, 1)
    tone_at(m, top & (Z >= CUFF_TOP - .8), metal, 3.4)
    tone_at(m, c & near(Z, wz + .6, .7), metal, 2.4)
    for z in (wz + 3.2, wz + 5.8):
        m.tone[c & near(Z, z, .45) & ~top] -= 1.5
    st = c & ~top & near(Y, -1.5, .8) & (AX > (15 if f else 18))
    tone_at(m, st & (np.round(Z) % 3 < 1), metal, 3.6)


# --- shirts -----------------------------------------------------------------------------------------
def straps(m, mat, tone):
    """The female underwear's straps under a closed top take the top's colour."""
    if m.f:
        tone_at(m, (m.mat == B.CLOTH) & (Z > 70), mat, tone)


def bodice(m, mat, lo, hi, v=None, tone=3.0, grow=1):
    s = pt(m, "torso", "hips", "thigh") & (Z >= lo) & (Z <= hi)
    if v is not None:
        s &= ~((Y < 0) & v)
    return put(m, s, mat, tone, grow)


def drape(m, f, mat, lo, hi=85, v=None, tone=3.0, loose=0.0):
    """Cloth hanging off the chest: fills out the waist of a man's shirt, with soft vertical folds."""
    if f:
        return np.zeros_like(m.piece)
    g = 1 + .035 * np.sin(TH * 9 + 1) * np.clip((hi - Z) / 12, 0, 1)
    a = B.prof(Z, [(56, 10.6), (60, 9.9), (64, 10.6), (70, 11.6), (78, 12.2), (86, 11.6)]) * g + loose
    b = B.prof(Z, [(56, 7.6), (60, 7.0), (64, 7.6), (70, 8.0), (78, 7.8), (86, 5.8)]) * g + loose
    k = (np.abs(X / a) ** 2.3 + np.abs((Y - .5) / b) ** 2.3 <= 1) & (Z >= lo) & (Z <= hi)
    if v is not None:
        k &= ~((Y < 0) & v)
    k = add(m, k, mat, "torso", tone)
    k |= m.piece & (m.mat == mat) & pt(m, "torso", "hips") & (Z >= lo) & (Z <= hi)
    m.tone[k] += (np.sin(TH * 9 + 1) * .55 + np.sin(Z * .75 + TH * 3) * .4 * (Z < 70) - .4 * (Z < lo + 1.2))[k]
    return k


def vneck(w0, z0, k):
    return (AX < np.clip((Z - z0) * k + w0, 0, 9)) & (Z > z0)


def sleeve(m, mat, lo, hi=99, tone=3.2, grow=1, puff=0):
    a = put(m, pt(m, "uarm", "farm") & (Z >= lo) & (Z <= hi), mat, tone, grow)
    if puff:
        a = a | put(m, a & (Z > lo + 2) & (Z < lo + 13), mat, tone, puff)
    m.tone[a] += (np.sin(Z * 1.25 + X * .5 + Y * .4) * .55)[a]
    m.tone[a & (Z < lo + 1)] -= 1.2
    return a


def collar(m, mat, f, lo=87.5, hi=92, r=5.2, gap=2.0, tone=3.4, trim=None, flare=.35):
    """A standing collar round the neck, open in front."""
    q = np.sqrt(X ** 2 + ((Y - 1.0) * .95) ** 2)
    top = hi - np.clip(-Y, 0, 5) * .55
    c = (np.abs(q - r + .35 - (Z - lo) * flare) < 1.3) & (Z >= lo) & (Z <= top) & ~((Y < 0) & (AX < gap + (Z - lo) * .12))
    c = add(m, c, mat, "torso", tone, .2)
    if trim is not None:
        tone_at(m, c & ((Z > top - 1) | ((Y < 0) & (AX < gap + 1.4 + (Z - lo) * .12))), trim, 3.6)
    return c


def buttons(m, sel, zs, mat=GOLD):
    for z in zs:
        tone_at(m, sel & near(Z, z, .6) & (AX < .7) & (Y < 0), mat, 4.4, .0)


def shirt_traveller(m, f):
    if not f:
        bodice(m, LINEN, 59, 89.5, vneck(0, 76, .30), 3.5)
        drape(m, f, LINEN, 59, 85, vneck(0, 76, .30), 3.5)
        sleeve(m, LINEN, 69.5, 99, 3.5, 1, 2)
        c = put(m, pt(m, "uarm", "farm") & near(Z, 70, 1.5), LINEN, 4.4, 2)                # rolled cuff
        m.tone[c & (Z < 69.2)] -= 1.8
        op = np.clip(Z - 72, 0, 99) * .28
        w = put(m, pt(m, "torso", "hips") & (Z > 60) & (Z < 90) & (AX < 12.2) & ~((Y < 0) & (AX < 1.6 + op)), WAIST, 3.0, 1)
        m.tone[w] += (np.sin(TH * 9 + 1) * .55)[w]
        m.tone[w & (np.sin(X * 1.5) > .7)] -= .5
        tone_at(m, w & (Y < 0) & (AX < 2.9 + op), STRAP, 4.2)
        tone_at(m, w & (Y < 0) & near(AX, 6.4, 1.8) & near(Z, 70, .6), STRAP, 4.6)
        tone_at(m, pt(m, "torso", "hips") & m.piece & (AX < 2.3) & (Y < 0) & (Z < 73) & (Z > 60), BLACK, 3.2)
        buttons(m, m.piece, (63.5, 66.5, 69.5))
        collar(m, LINEN, f, 87.3, 92, 4.8, 2.6, 4.2, flare=.28)
    else:
        straps(m, STRAP, 3.4)
        cup = pt(m, "torso") & (Z >= 73.5) & (Z <= 84.5) & ~((Y < 0) & (AX < np.clip((Z - 78) * .5, 0, 2.6))) & ((Y < 2) | (Z < 79))
        s = put(m, cup, LINEN, 4.0, 1)
        m.tone[s & (AX < 1.2) & (Y < 0)] -= 1.0
        m.tone[s & near((AX * .7 + Z) % 3, 1, .45)] -= .6
        m.tone[s & (Z > 83.2 - AX * .1) & (Y < 0)] += .6
        c = put(m, pt(m, "torso") & (Z >= 68) & (Z <= 73.4), STRAP, 3.0, 1)                # under-bust corset
        m.tone[c & (near(Z, 68, .6) | near(Z, 73, .6))] += 1.4
        m.tone[c & near((X + 40) % 3.2, 1.6, .5)] -= 1.1
        buttons(m, c, (69.6, 71.6))
        sleeve(m, LINEN, 64, 80.5, 4.0, 1, 2)                                             # puffed, off the shoulder
        put(m, pt(m, "uarm", "farm") & (near(Z, 64.6, 1.1) | near(Z, 72.4, .8) | near(Z, 80, .8)), LINEN, 2.4, 1)
        put(m, pt(m, "torso") & near(AX, 5.4, 1.1) & (Z > 83), STRAP, 3.4, 1)


def shirt_mage(m, f):
    straps(m, WHITE, 3.6)
    s = bodice(m, WHITE, 57, 89.4, vneck(0, 80 if f else 81, .34), 3.6)
    drape(m, f, WHITE, 57, 85, vneck(0, 81, .34), 3.6, .3)
    sl = sleeve(m, WHITE, 66, 99, 3.7, 1, 2)
    put(m, sl & near(Z, 66.6, 1.1), BLUE, 3.4, 1)
    tone_at(m, sl & near(Z, 68.4, .5), GOLD, 3.6)
    s = s | (m.piece & pt(m, "torso", "hips"))
    tone_at(m, s & (Z > 82 + AX * .12), BLUE, 3.4)
    tone_at(m, s & near(Z, 82 + AX * .12, .6), GOLD, 3.8)
    tone_at(m, s & (Y < 0) & near(AX, np.clip((Z - 80) * .34, 0, 9) + .8, .8) & (Z < 89) & (Z > 80), GOLD, 3.6)
    cap = put(m, pt(m, "uarm") & (Z > 83), BLUE, 3.3, 1)
    tone_at(m, cap & (Z < 84), GOLD, 3.6)
    m.tone[s & near((AX + 60) % 4.4, 2.2, .5) & (Z < 78)] -= .9
    tone_at(m, s & (Y < 0) & (AX < .9) & (Z < 80) & (Z > 60), BLUE, 3.0)
    tone_at(m, s & (Z < 58.4), BLUE, 2.6)
    collar(m, WHITE, f, 87.3, 92, 4.0 if f else 4.9, 2.2, 4.4, BLUE, .28)


def shirt_noble(m, f):
    if not f:
        s = bodice(m, NIGHT, 56, 89.4, vneck(0, 82, .4), 3.0)
        drape(m, f, NIGHT, 56, 85, vneck(0, 82, .4), 3.0)
        sl = sleeve(m, PLUM, 65, 99, 3.2, 1, 2)
        c = put(m, sl & near(Z, 66, 1.4), NIGHT, 3, 1)
    else:
        straps(m, PLUM, 3)
        s = bodice(m, NIGHT, 58, 85, (AX < np.clip((Z - 79) * .6, 0, 3)), 3.0)
        sl = sleeve(m, PLUM, 65, 81, 3.2, 1, 1)
        c = put(m, sl & near(Z, 66, 1.3), NIGHT, 3, 1)
        tone_at(m, sl & (Z > 79.8), GOLD, 3.6)
        put(m, pt(m, "torso") & near(AX, 5.4, 1.1) & (Z > 83), NIGHT, 3.4, 1)
        tone_at(m, s & (Z > 83.4), GOLD, 3.4)
    tone_at(m, c & (Z > 66.6), GOLD, 3.6)
    s = s | (m.piece & pt(m, "torso", "hips"))
    m.tone[s & near((AX * .8 + Z * .25 + 60) % 4, 2, .45)] += .7                           # brocade
    tone_at(m, s & (Y < 0) & near(AX, 3.2 + (Z - 60) * .06, .5) & (Z < 81), GOLD, 3.2)
    buttons(m, s, (62, 66, 70, 74, 78))
    tone_at(m, s & (Z < (59.2 if f else 57.2)), GOLD, 2.8)
    tone_at(m, s & (Y < 0) & near(Z, 72 + (AX - 1) ** 2 * .16, .5) & (AX < 7) & (AX > 1), GOLD, 4.2)
    if not f:
        collar(m, NIGHT, f, 87.3, 93, 4.9, 2.2, 3.6, GOLD, .4)


# --- legs -------------------------------------------------------------------------------------------
def trousers(m, f, mat, tone=3.0, lo=BOOT_TOP - 1):
    t = put(m, pt(m, "hips") | pt(m, "thigh", "shin") & (Z > lo), mat, tone, 1)
    t = t | put(m, t & (Z > lo) & (Z < lo + 6), mat, tone, 1)
    if not f:                                                    # cut full: straight, gathered into the boot
        h, k, n = (5.2, .5, 56), (7.6, -.6, 31), (8.4, .2, lo)
        fold = np.sin(Z * .8 + np.arctan2(Y, AX - 7) * 2) * .22
        d = np.minimum(B.cap(h, k, 6.3, 6.1, x=AX, sy=1.12), B.cap(k, n, 6.1, 5.3, x=AX, sy=1.05)) + fold
        c = (d <= 0) & (Z > lo) & (Z < 58) & ((AX > .9) | (Z > 48))
        c = c & (m.mat == 0) & ~m.ext
        for sd, sg in (("l", 1), ("r", -1)):
            add(m, c & (X * sg >= 0) & (Z > 29.5), mat, "thigh_" + sd, tone)
            add(m, c & (X * sg >= 0) & (Z <= 29.5), mat, "shin_" + sd, tone)
        t = t | c
        an = np.arctan2(Y, AX - 7)
        m.tone[t] += (np.sin(an * 5 + Z * .06) * .6 * (Z > 32) + np.sin(Z * 1.5 + an) * .7 * (Z <= 32))[t]
    m.tone[t] += (np.sin(Z * .9 + AX * .8) * .4)[t]
    m.tone[t & near(Z, 30, 1) & (Y < 0)] += .7
    m.tone[t & (AX < .6)] -= 1.2
    return t


def side(w=.1):
    return near(np.abs(TH), np.pi / 2, w)


SK_M = ([(64, 8.8), (58, 10.4), (52, 11.6), (46, 12.6), (36, 15), (24, 17.4), (12, 19.5)], [(64, 6.4), (58, 8.0), (50, 9.2), (36, 11.4), (12, 15)])
SK_F = ([(62, 8.0), (58, 10.2), (52, 11.6), (44, 12.6), (36, 13.8), (24, 16.2), (8, 18.8)], [(62, 6.0), (58, 7.6), (52, 8.6), (36, 10.6), (8, 14.6)])
IN_F = ([(62, 7.8), (58, 9.6), (50, 10.8), (36, 12.6), (14, 15.2)], [(62, 5.8), (58, 7.2), (50, 8), (14, 12.2)])
TAB = ([(64, 8.6), (46, 10)], [(64, 6.2), (54, 8), (26, 11.8)])


def legs_traveller(m, f):
    if not f:
        trousers(m, f, GREEN)
        sk = skirt(m, KHAKI, *SK_M, 30 + np.abs(TH + 1.0) * 14, 60, only=(TH > -1.65) & (TH < -.45), n=14, trim=TAN, hem=1.2)
        tone_at(m, sk & near((Z * .5 + TH * 14) % 5, 1, .5), TAN, 3.8)
        skirt(m, WAIST, *SK_M, 34 + np.abs(np.sin(TH * 5)) * 4, 60, only=np.abs(TH) > 2.0)
        belt(m, f, pouch=1)
    else:
        st = put(m, pt(m, "thigh", "shin") & (Z < 42) & (Z > BOOT_TOP - 1), BLACK, 3.2, 1)
        tone_at(m, st & (Z > 40.4), STRAP, 3.6)
        m.tone[st & near((Z + AX) % 5, 1, .5)] += .6
        put(m, pt(m, "hips", "thigh") & (Z > 48), BROWN2, 2.6, 0)
        hem = 15 + np.abs(np.sin(TH * 4.5)) * 6 + np.clip(1.6 - np.abs(TH), 0, 1.6) * 5
        skirt(m, TAN, [(62, 8.6), (40, 9)], [(62, 6.6), (52, 8.6), (38, 10)], 40 + AX * 1.1, 59.5, only=(AX < 4.4) & (Y < 0), n=20, tone=3.9)
        skirt(m, TAN, *SK_F, hem, 59.5, gap=lambda z: np.clip((60 - z) * .30 + 2.5, 0, 11), n=13, tone=3.6)
        belt(m, f, pouch=2, z=59)


def legs_mage(m, f):
    if not f:
        t = trousers(m, f, NAVY, 3.4)
        tone_at(m, t & side(.12) & (Z < 56), GOLD, 2.8)
        sk = skirt(m, WHITE, *TAB, 32 + AX * 1.3, 60, only=(AX < 4.6) & (Y < 0), n=18, tone=3.6)
        tone_at(m, sk & ((AX > 3.6) | (Z < 34.2 + AX * 1.3)), GOLD, 3.2)
        skirt(m, BLUE, *SK_M, 40 + np.abs(np.sin(TH * 4)) * 3, 60, only=np.abs(TH) > 1.0, n=12, tone=3.2, trim=GOLD, hem=1.4)
        belt(m, f, pouch=1)
    else:
        put(m, pt(m, "hips", "thigh") & (Z > 47), WHITE, 2.6, 0)
        skirt(m, WHITE, *IN_F, 15, 59.5, n=17, tone=3.5, trim=GOLD, hem=1.2, only=np.abs(TH) < 1.2)
        skirt(m, BLUE, *SK_F, 10, 59.5, gap=lambda z: np.clip((60 - z) * .16 + 1.6, 0, 8), n=12, tone=3.1, trim=GOLD, hem=1.6, emb=11, lining=NAVY)
        belt(m, f, pouch=1, z=59.5)


def legs_noble(m, f):
    if not f:
        t = trousers(m, f, NIGHT, 3.0)
        tone_at(m, t & (side(.1) & (Z < 56) | near(Z, BOOT_TOP + 4.6, .45)), GOLD, 2.6)
        belt(m, f)
    else:
        put(m, pt(m, "hips", "thigh") & (Z > 48), NIGHT, 2.6, 0)
        hem = 17 + np.clip(1.4 - np.abs(TH), 0, 1.4) * 12
        skirt(m, PURPLE, *SK_F, hem, 59.5, gap=lambda z: np.clip((60 - z) * .34 + 1.4, 0, 12), n=12, tone=3.1, trim=GOLD, hem=1.6, emb=8, lining=PLUM)
        belt(m, f, NIGHT, GOLD, 0, 59, 2, False)


# --- robes: one piece, worn over everything but gloves, boots and hat ----------------------------------
def pauldron(m, mat, trim, z0, grow=2):
    p = put(m, pt(m, "uarm") & (Z > z0), mat, 3.4, grow)
    tone_at(m, p & (Z < z0 + 1.2), trim, 3.6)
    q = put(m, pt(m, "uarm") & (Z > z0 + 4.4), mat, 3.8, 1)
    tone_at(m, q & (Z < z0 + 5.4), trim, 3.8)
    tone_at(m, p & near((Z * 1.3 + Y * .9) % 4.6, 1.6, .5) & (np.abs(Y - .5) < 3.4) & (Z < z0 + 5), trim, 2.8)
    return p


def lacing(m, sel, step=6.0, mat=GOLD):
    tone_at(m, sel & near(np.abs((Z + 40) % step - step / 2) - AX * .8, 0, .5), mat, 3.7)


def robe_mage(m, f):
    if not f:
        trousers(m, f, NAVY, 2.6)
        ws = skirt(m, WHITE, *TAB, 27 + AX * 1.5, 60, only=(AX < 5.2) & (Y < 0), n=20, tone=3.7)
        tone_at(m, ws & ((Z < 28.6 + AX * 1.5) | near(AX, 4.6, .5)), GOLD, 3.2)
        tone_at(m, ws & (AX < .7) & (Z < 36), BLUE, 3.4)
        skirt(m, BLUE, *SK_M, 14 + np.abs(np.sin(TH * 3)) * 2.2, 60, gap=lambda z: np.clip((60 - z) * .10 + 4.4, 0, 9), n=11, tone=3.2,
              trim=GOLD, hem=2.2, emb=14, lining=NAVY)
    else:
        put(m, pt(m, "hips", "thigh") & (Z > 47), WHITE, 2.6, 0)
        ws = skirt(m, WHITE, *IN_F, 17 + AX * .5, 60, n=19, tone=3.8, only=np.abs(TH) < 1.2)
        tone_at(m, ws & (Z < 19 + AX * .5), GOLD, 3.2)
        skirt(m, BLUE, *SK_F, 6, 60, gap=lambda z: np.clip((61 - z) * .15 + 1.4, 0, 8), n=12, tone=3.1, trim=GOLD, hem=2.2, emb=17, lining=NAVY)
    put(m, pt(m, "farm", "uarm") & (Z < 73) & (Z > CUFF_TOP - 1), NAVY, 2.6, 1)             # dark under-sleeve
    sl = sleeve(m, WHITE, 68.5, 84, 3.6, 2)
    tone_at(m, sl & (Z < 69.8), GOLD, 3.2)
    ex, ey = (14.6, 3.6) if f else (17.6, 3.8)
    for s in (-1, 1):                                                                        # the hanging half sleeve
        u = np.abs(X - s * ex)
        k = add(m, (np.abs(X - s * (ex + (72 - Z) * .03)) < 1.9) & near(Y, ey + (72 - Z) * .06, 1.0) & (Z < 72) & (Z > 49 + u * 1.5), WHITE,
                "farm_l" if s > 0 else "farm_r", 3.4)
        tone_at(m, k & (Z < 51.5 + u * 1.5), BLUE, 3.2)
    if not f:
        bodice(m, BROWN2, 60, 86, None, 2.8)                                                 # the dark laced vest
        fr = m.piece & (Y < 0) & (AX < 4.6) & (Z > 62) & (Z < 84)
        lacing(m, fr)
        tone_at(m, fr & (AX < .6), BLACK, 1.5)
        op = np.clip(Z - 76, 0, 99) * .10
        j = put(m, pt(m, "torso") & (Z > 63) & (Z < 90.5) & ~((Y < 0) & (AX < 4.2 + op)), BLUE, 3.3, 1)
        tone_at(m, j & (Y < 0) & (AX < 5.7 + op), GOLD, 3.6)
        tone_at(m, j & (Z < 64.6), GOLD, 3.4)
        tone_at(m, j & near((AX - 8) ** 2 * .5 + (Z - 80) ** 2 * .3, 3, .9) & (Y < 0), GOLD, 3.0)
        pauldron(m, BLUE, GOLD, 80)
        collar(m, BLUE, f, 87, 96, 5.4, 3.0, 3.6, GOLD, .34)
    else:
        straps(m, BLUE, 3.2)
        cut = np.clip((Z - 79.5) * .75, 0, 5.2)
        j = bodice(m, BLUE, 60, 89, AX < cut, 3.1)
        tone_at(m, j & (Y < 0) & near(AX, cut + .7, .8) & (Z > 79), GOLD, 3.6)
        c = j & (Y < 0) & (AX < 3.6 + (Z - 60) * .06) & (Z < 79.5) & (Z > 62)
        tone_at(m, c, NAVY, 2.4)
        lacing(m, c, 5.0)
        tone_at(m, j & (Y < 0) & near(AX, 3.9 + (Z - 60) * .06, .5) & (Z < 80), GOLD, 3.2)
        pauldron(m, BLUE, GOLD, 80)
    belt(m, f, pouch=1, z=60.5 if f else 61)


def robe_noble(m, f):
    if not f:
        trousers(m, f, NIGHT, 2.8)
        skirt(m, PURPLE, *SK_M, 19 + np.abs(np.sin(TH * 2)) * 2 - np.clip(np.abs(TH) - 2.2, 0, 1) * 4, 60,
              gap=lambda z: np.clip((60 - z) * .12 + 5.0, 0, 10.5), n=10, tone=3.1, trim=GOLD, hem=1.8, emb=10, lining=PLUM)
        sl = sleeve(m, PURPLE, 66, 99, 3.2, 1)
        c = put(m, sl & (Z < 70.5), PURPLE, 3.6, 1)
        tone_at(m, c & ((Z < 67) | near(Z, 70, .6)), GOLD, 3.6)
        bodice(m, NIGHT, 58, 88, vneck(0, 82, .4), 3.0)
        fr = m.piece & (Y < 0) & (AX < 6) & (Z > 62) & (Z < 84) & pt(m, "torso", "hips")
        m.tone[fr & near((AX * .8 + Z * .25 + 60) % 4, 2, .45)] += .8
        buttons(m, fr, (64, 67.5, 71, 78))
        for z0 in (73.5, 76.5):
            tone_at(m, fr & near(Z, z0 + AX ** 2 * .10, .45), GOLD, 4.2)
        tone_at(m, fr & near(AX, 3.8, .4), GOLD, 2.6)
        op = np.clip(Z - 70, 0, 99) * .06
        j = put(m, pt(m, "torso", "hips") & (Z > 58) & (Z < 90.5) & ~((Y < 0) & (AX < 4.8 + op)), PURPLE, 3.2, 1)
        lap = j & (Y < 0) & (AX < 6.4 + np.clip(Z - 70, 0, 18) * .16)
        lp = put(m, lap & (Z > 70), PURPLE, 4.2, 1)
        tone_at(m, (lap | lp) & (AX < 6.1 + op), GOLD, 3.6)
        pauldron(m, PURPLE, GOLD, 78.5)
        u = np.abs(AX - 10.5)
        tone_at(m, m.piece & pt(m, "skirt") & (Y < 2) & (u < 3) & near(Z, 52 + u * .4, .6), GOLD, 3.4)   # pocket flaps
        collar(m, PURPLE, f, 86.5, 98, 5.6, 3.4, 3.6, GOLD, .40)
        belt(m, f)
    else:
        straps(m, NIGHT, 3)
        put(m, pt(m, "hips", "thigh") & (Z > 48), NIGHT, 2.6, 0)
        fl = skirt(m, PLUM, [(62, 8.4), (36, 9)], [(62, 6.4), (52, 8.2), (36, 10)], 35 + AX * 2.0, 60, only=(AX < 4.0) & (Y < 0), n=20, tone=3.4)
        tone_at(m, fl & (Z < 36.6 + AX * 2.0), GOLD, 3.2)
        hem = 9 + np.clip(1.5 - np.abs(TH), 0, 1.5) * 9
        skirt(m, PURPLE, *SK_F, hem, 60, gap=lambda z: np.clip((60 - z) * .32 + 1.6, 0, 12.5), n=12, tone=3.1, trim=GOLD, hem=1.8, emb=10, lining=PLUM)
        cut = np.clip((Z - 79) * .8, 0, 4)
        j = bodice(m, PLUM, 59, 84.6, AX < cut, 3.4)
        tone_at(m, j & ((Z > 83.6) | (Y < 0) & near(AX, cut + .6, .7) & (Z > 79)), GOLD, 3.4)
        fr = j & (Y < 0) & (AX < 7)
        tone_at(m, fr & near(np.abs((Z - 60) % 8 - 4) + AX, 4, .5) & (AX < 4.2) & (Z < 78), GOLD, 3.6)
        for z0 in (64, 72):
            tone_at(m, fr & ((AX + np.abs(Z - z0)) < 1.3), GOLD, 4.6)
        tone_at(m, j & near(AX, 5.0 + (Z - 60) * .06, .45) & (Z < 78) & (Y < 1), PURPLE, 4.4)
        put(m, pt(m, "torso") & near(AX, 5.6, 1.4) & (Z > 83), PLUM, 3.6, 1)
        b = sleeve(m, PLUM, 73, 81, 3.2, 1)                                                  # arm bands, off the shoulder
        tone_at(m, b & (near(Z, 73.4, .6) | near(Z, 80.6, .6)), GOLD, 3.6)
        dip = 60 - np.clip(6 - AX, 0, 6) * .55 * (Y < 0)
        bl = put(m, pt(m, "hips", "torso", "skirt") & near(Z, dip, 1.1) & (AX < 12), NIGHT, 3.2, 1)
        tone_at(m, bl & (Z > dip + .7), GOLD, 3.2)


# --- hat ---------------------------------------------------------------------------------------------
HAT_BRIM = 108.2


def hat_vol():
    return B.ell((0, .8, 108.6), (9.6, 10.4, 8.6))


def hat_traveller(m, f):
    d = hat_vol()
    tilt = (X / 14) ** 2 * 1.1 - (Y / 14) ** 2 * .8
    put(m, (d <= 0) & (m.mat > 0) & (Z >= HAT_BRIM + 1), WAIST, 3.0)
    crown = add(m, (d <= 0) & (Z >= HAT_BRIM), WAIST, "head", 3.6)
    m.tone[crown] += (np.sin(X * .9 + Z * .5) * .4)[crown]
    band = crown & (Z < HAT_BRIM + 3.6)
    tone_at(m, band, STRAP, 2.2)
    tone_at(m, band & near(Z, HAT_BRIM + 3.2, .5) & (np.round(X + Y) % 3 < 1), GOLD, 3.4)
    r = np.sqrt((X / 13.6) ** 2 + ((Y - .4) / 14.4) ** 2)
    brim = add(m, (r <= 1) & near(Z, HAT_BRIM + tilt, .9), WAIST, "head", 3.4)
    tone_at(m, brim & (r > .93), STRAP, 4.4)


def hat_hair(tail):
    """The hair a hat leaves showing: what hangs below the brim, and a tail behind."""
    k = Z < HAT_BRIM - .6
    return k | ((hat_vol() > 0) & (Y > 8.5) & (Z < 120)) if tail else k


PIECES = {
    "boots_traveller": lambda m, f: boots(m, f),
    "boots_mage": lambda m, f: boots(m, f, BROWN2, BROWN),
    "boots_noble": lambda m, f: boots(m, f, NIGHT, BROWN2, GOLD, False),
    "gloves_traveller": lambda m, f: gloves(m, f),
    "gloves_mage": lambda m, f: gloves(m, f, NAVY, BROWN2, GOLD, False),
    "gloves_noble": lambda m, f: gloves(m, f, NIGHT, PLUM, GOLD, False),
    "legs_traveller": legs_traveller, "legs_mage": legs_mage, "legs_noble": legs_noble,
    "shirt_traveller": shirt_traveller, "shirt_mage": shirt_mage, "shirt_noble": shirt_noble,
    "robe_mage": robe_mage, "robe_noble": robe_noble, "hat_traveller": hat_traveller,
}
ORDER = ["boots", "gloves", "legs", "shirt", "armor", "robe", "hair", "hat"]


def dresser(name):
    """dress(m, f) for B.build: leaves m.piece (what the layer draws)."""
    def dress(m, f):
        m.piece = np.zeros(m.mat.shape, bool)
        m.ext = np.zeros(m.mat.shape, bool)
        if name.split("_")[0] in ("legs", "shirt", "robe", "armor"):
            boots(m, f)
            gloves(m, f)
            m.ext = m.piece | (pt(m, "hand"))
            m.piece = np.zeros(m.mat.shape, bool)
        PIECES[name](m, f)
    return dress
