"""Voxel base bodies (male / female), about 112 voxels to the crown (hair above), built
straight onto a coarse occupancy grid: 1 unit = 1 voxel. +x = character left, -y = front,
z = 0 floor. Every voxel has a palette colour, a material and a body part (for the rig)."""
import math
import os
import numpy as np

S = float(os.environ.get("HERO_S", "1"))      # voxels per unit
NX, NY, NZ = int(37 * S), int(30 * S), int(128 * S)           # half x, half y, height, in voxels
X, Y, Z = (v / np.float32(S) for v in np.meshgrid(np.arange(-NX, NX + 1, dtype=np.float32), np.arange(-NY, NY + 1, dtype=np.float32),
                                                  np.arange(0, NZ, dtype=np.float32), indexing="ij"))
AX = np.abs(X)
SKIN, HAIR, CLOTH, EYE, TIE = 1, 2, 3, 4, 5
PARTS = ["none", "head", "torso", "hips", "uarm_l", "farm_l", "hand_l", "uarm_r", "farm_r", "hand_r",
         "thigh_l", "shin_l", "foot_l", "thigh_r", "shin_r", "foot_r"]
ARMS = [i for i, p in enumerate(PARTS) if "arm" in p or "hand" in p]

# Ramps dark -> light, read off the reference.
SKIN_R = ["#6b3924", "#86482d", "#a25d3d", "#bb744c", "#cd865b", "#da9668", "#e5a677", "#eeb587"]
HAIR_R = ["#2b1710", "#3b2116", "#472919", "#593421", "#6b412a", "#7f5035", "#956344"]
CLOTH_R = ["#77706a", "#918a83", "#aaa39b", "#bfb8b0", "#d0cac2", "#e0dbd4"]
RAMPS = {SKIN: SKIN_R, HAIR: HAIR_R, CLOTH: CLOTH_R}            # outfits.py adds its own


def ell(c, r, x=X, y=Y, z=Z):
    a, b, d = (x - c[0]) / r[0], (y - c[1]) / r[1], (z - c[2]) / r[2]
    return (np.sqrt(a * a + b * b + d * d) - 1) * min(r)


def cap(a, b, ra, rb, x=X, y=Y, z=Z, sy=1.0):
    """Tapered capsule; sy stretches its depth."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    px, py, pz = x - a[0], y - a[1], z - a[2]
    t = np.clip((px * d[0] + py * d[1] + pz * d[2]) / (d @ d), 0, 1)
    return np.sqrt((px - t * d[0]) ** 2 + ((py - t * d[1]) / sy) ** 2 + (pz - t * d[2]) ** 2) - (ra + (rb - ra) * t)


def box(c, h, x=X, y=Y, z=Z, r=0.0):
    q = [np.abs(v - m) - k + r for v, m, k in zip((x, y, z), c, h)]
    return np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum.reduce(q), 0) - r


def smin(a, b, k=1.5):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def prof(z, pts):
    """Interpolated profile."""
    zs, vs = zip(*sorted(pts))
    return np.interp(z, zs, vs).astype(np.float32)


def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def noise(seed, sx, sy, sz):
    """Blocky noise in [-1,1]: one value for each sx*sy*sz brick."""
    ix, iy, iz = (((X * S + 128.01) // sx).astype(np.float64), ((Y * S + 128.01) // sy).astype(np.float64), ((Z * S + .01) // sz).astype(np.float64))
    n = np.sin(ix * 127.1 + iy * 311.7 + iz * 74.7 + seed * 19.3) * 43758.5453
    return ((n - np.floor(n)) * 2 - 1).astype(np.float32)


class Model:
    def __init__(self, female):
        self.f = female
        self.mat = np.zeros(X.shape, np.uint8)
        self.part = np.zeros(X.shape, np.uint8)
        self.tone = np.zeros(X.shape, np.float32)     # ramp position
        self.over = np.full(X.shape + (3,), -1.0)     # exact colours (eyes, mouth, tie)

    def put(self, mask, mat, part, tone):
        self.mat[mask] = mat
        self.part[mask] = PARTS.index(part)
        self.tone[mask] = tone[mask] if isinstance(tone, np.ndarray) else tone

    def front(self, x, z):
        """Front-most skin voxel of a column (skipping nothing but air)."""
        j = np.nonzero(self.mat[x + NX, :, z])[0]
        if len(j) and self.mat[x + NX, j[0], z] == SKIN:
            return (x + NX, j[0], z)

    def back(self, x, z):
        j = np.nonzero(self.mat[x + NX, :, z] == SKIN)[0]
        return (x + NX, j[-1], z) if len(j) else None


def build(female=False, hair=True, dress=None):
    m = Model(female)
    f = female
    # --- stance: the right leg a little forward, the left a little back
    k = np.clip((54 - Z) / 54, 0, 1) * float(os.environ.get("HERO_STAGGER", "1"))
    LY = Y + np.round(np.where(X < 0, 3.8, -2.4) * k * S) / S
    # --- torso: rounded-box slices
    if f:
        w = prof(Z, [(50, 7.6), (54, 8.9), (58, 8.7), (62, 6.9), (66, 5.9), (70, 6.2), (76, 7.4), (82, 8.4), (86, 8.6), (89, 6.2), (92, 3.0)])
        dfr = prof(Z, [(50, 4.0), (56, 4.6), (62, 4.2), (66, 3.8), (72, 4.4), (79, 5.0), (85, 4.2), (89, 2.8), (92, 2.2)])
        dbk = prof(Z, [(50, 4.4), (54, 5.4), (60, 4.0), (66, 3.0), (74, 4.0), (82, 4.8), (88, 3.6), (92, 2.6)])
    else:
        w = prof(Z, [(50, 7.4), (54, 8.0), (58, 7.8), (62, 7.1), (66, 7.1), (70, 8.0), (76, 9.6), (82, 11.0), (86, 11.0), (89, 8.0), (91, 5.0), (93, 3.6)])
        dfr = prof(Z, [(50, 4.2), (56, 4.6), (64, 4.4), (70, 5.0), (77, 5.8), (84, 5.2), (88, 3.6), (92, 2.6)])
        dbk = prof(Z, [(50, 4.2), (54, 5.0), (60, 4.0), (66, 3.6), (74, 5.0), (82, 5.8), (88, 4.4), (92, 3.0)])
    d = np.where(Y < 0.5, dfr, dbk)
    q = (AX / w) ** 2.6 + (np.abs(Y - 0.5) / d) ** 2.6
    torso = np.where((Z > 50) & (Z < 92), (q ** (1 / 2.6) - 1) * np.minimum(w, d), 9)
    torso = smin(torso, ell((4.2, 3.0, 54), (4.6, 4.4, 5.2) if f else (4.2, 3.8, 4.6), x=AX), 1.5)      # glutes
    if f:
        torso = smin(torso, np.maximum(ell((4.2, -4.4, 80), (3.7, 4.0, 3.8), x=AX), -7.4 - Y), 0.8)
        trap = cap((0, 1.6, 94), (8.5, 1.2, 88.6), 2.6, 1.6, x=AX)
    else:
        torso = np.minimum(torso, np.maximum(box((5.0, -4.6, 82.2), (4.6, 2.0, 4.4), x=AX, r=1.8), 77.2 + np.abs(AX - 4.5) ** 2 * .16 - Z))                   # pecs
        torso = np.minimum(torso, ell((8.4, 2.2, 78), (3.0, 4.2, 6.0), x=AX))                             # lats
        trap = cap((0, 1.8, 95), (9.5, 1.2, 89.4), 3.6, 2.0, x=AX)
    torso = smin(torso, trap, 1.5)
    # collar bones
    torso = np.minimum(torso, cap((1.4, -3.2, 88.3), (9 if f else 11, -1.4, 89.3), 1.0, 1.0, x=AX))
    # abs: six blocks standing a voxel proud
    for zc in (75, 71, 67):
        wi = 2.4 if f else 2.9
        front = dfr + (0.2 if f else 0.8)
        torso = np.minimum(torso, np.maximum.reduce([np.abs(AX - 2.0) - wi / 2, np.abs(Z - zc) - 1.2, -(Y + front), Y]))
    m.put(torso <= 0, SKIN, "torso", 5.0)
    m.put((torso <= 0) & (Z < 61), SKIN, "hips", 5.0)
    neck = np.maximum(cap((0, 1.0, 89), (0, 0.2, 99), 2.7 if f else 3.5, 2.5 if f else 3.2), Z - 99)
    m.put(neck <= 0, SKIN, "head", 5.0)

    # --- arms
    if f:
        sh, el_, wr = np.array((10.6, 0.8, 86.4)), np.array((13.4, 1.8, 69.5)), np.array((15.4, -0.6, 54.5))
        R = dict(delt=(3.3, 3.5, 4.4), u=(2.4, 2.1), bi=(2.3, 2.7, 5.0), fo=(2.2, 1.5), fm=(2.4, 2.6, 6.0), hs=0.88)
    else:
        sh, el_, wr = np.array((13.2, 0.8, 86.0)), np.array((16.2, 1.8, 69.0)), np.array((18.4, -0.8, 53.5))
        R = dict(delt=(4.6, 4.7, 5.6), u=(3.1, 2.6), bi=(3.4, 3.9, 5.6), fo=(2.9, 1.9), fm=(3.6, 3.8, 6.2), hs=1.0)
    uarm = smin(ell(sh, R["delt"], x=AX), cap(sh, el_, *R["u"], x=AX, sy=1.12), 1.2)
    mid = sh * 0.46 + el_ * 0.54
    uarm = smin(uarm, ell(mid + (0, -0.7, 0), R["bi"], x=AX), 1.0)
    uarm = smin(uarm, ell(mid + (0, 1.0, 1.5), R["bi"], x=AX), 1.0)
    farm = smin(cap(el_, wr, *R["fo"], x=AX), ell(el_ * 0.7 + wr * 0.3 + (0.2, 0, 0), R["fm"], x=AX), 1.4)
    h = R["hs"]
    wx, wy, wz = wr
    hand = box((wx + .2, wy - .4, wz - 3.2), (1.7 * h, 2.5 * h, 2.8 * h), x=AX, r=0.6)
    fingers = np.minimum(box((wx + .2, wy + .4, wz - 7.8), (1.5 * h, 2.3 * h, 2.2 * h), x=AX, r=.8),
                         box((wx - 1.2, wy + .4, wz - 9.4), (1.9 * h, 2.2 * h, 1.1 * h), x=AX, r=.3))    # curled tips
    thumb = np.minimum(cap((wx - .6, wy - 2.6, wz - 3), (wx - 1.2, wy - 4.6, wz - 5.6), 1.15, 1.0, x=AX),
                       cap((wx - 1.2, wy - 4.6, wz - 5.6), (wx - 1.6, wy - 4.4, wz - 8.2), 1.0, 0.85, x=AX))
    hand = np.minimum.reduce([hand, fingers, thumb])
    for side, s in (("l", X > 0), ("r", X < 0)):
        m.put((uarm <= 0) & s, SKIN, "uarm_" + side, 5.0)
        m.put((farm <= 0) & s, SKIN, "farm_" + side, 5.0)
        m.put((hand <= 0) & s, SKIN, "hand_" + side, 5.0)
    # finger gaps
    g = (fingers <= 0) & (m.mat == SKIN) & (Z < wz - 5) & ((np.round((Y - wy) * S + 64) % 2) < 0.5)
    m.tone[g] -= 1.3

    # --- legs
    if f:
        hp, kn, an = np.array((4.9, 0.3, 55)), np.array((6.2, -0.8, 31)), np.array((7.8, 1.0, 6))
        L = dict(t=(5.3, 3.1), q=(4.8, 5.6, 14), c=(3.0, 1.9), cm=(3.4, 4.0, 8.0))
    else:
        hp, kn, an = np.array((4.9, 0.3, 55)), np.array((7.0, -0.8, 31)), np.array((9.0, 1.0, 6))
        L = dict(t=(5.2, 3.5), q=(5.0, 6.0, 14), c=(3.3, 2.1), cm=(3.9, 4.7, 8.4))
    thigh = smin(cap(hp, kn, *L["t"], x=AX, y=LY), ell(hp * .62 + kn * .38 + (-.1, -.4, 0), L["q"], x=AX, y=LY), 2.0)
    thigh = np.minimum(thigh, box(kn + (0, -1.8, 0.2), (2.3, 1.9, 2.4), x=AX, y=LY, r=.8))                # kneecap
    shin = smin(cap(kn, an, *L["c"], x=AX, y=LY), ell(kn * .64 + an * .36 + (.3, 1.3, 0), L["cm"], x=AX, y=LY), 2.0)
    shin = np.minimum(shin, ell(an + (0, 0, 0.2), (2.4, 2.4, 1.6), x=AX, y=LY))                           # ankle bones
    # foot: a rising wedge turned outwards
    fx = AX - an[0] + (LY - an[1]) * 0.24
    fy = LY - an[1]
    fw = prof(fy, [(-12, 2.3), (-8, 3.1), (-4, 2.7), (1, 2.2), (4, 2.0)]) * (0.9 if f else 1)
    ft = prof(fy, [(-12, 1.6), (-9, 2.2), (-6, 3.2), (-2, 5.0), (2, 5.0), (4, 3.4)])
    outer = np.clip(fx, 0, 3) * 0.9                                                                       # small toes shorter
    fl = 10.2 if f else 11.4
    foot = (np.abs(fx) <= fw) & (Z <= ft) & (fy >= -fl + outer) & (fy <= 3.6)
    for side, s in (("l", X > 0), ("r", X < 0)):
        m.put((thigh <= 0) & s & (Z < 55) & (Z > 29), SKIN, "thigh_" + side, 5.0)
        m.put((shin <= 0) & s & ((Z <= 29) | (m.mat == 0)), SKIN, "shin_" + side, 5.0)
        m.put(foot & s, SKIN, "foot_" + side, 5.0)
    toes = foot & (fy < -fl + 3.4 + outer) & (np.round(fx * S + 20) % 2 < .5)
    m.tone[toes] -= 1.8
    m.mat[toes & (fy < -fl + 1.0 + outer)] = 0

    occ = (m.mat > 0).astype(np.float32)
    for a in range(3):
        occ = (occ + np.roll(occ, 1, a) + np.roll(occ, -1, a)) / 3
    soft = ~np.isin(m.part, [PARTS.index(q) for q in ("hand_l", "hand_r", "foot_l", "foot_r", "head", "torso", "hips")])
    m.mat[(m.mat > 0) & soft & (occ < .46)] = 0
    near = np.zeros_like(m.part)
    for a in range(3):
        for sg in (1, -1):
            near = np.maximum(near, np.roll(np.where(m.mat > 0, m.part, 0), sg, a))
    fill = np.isin(near, [i for i, q in enumerate(PARTS) if "arm" in q or "thigh" in q or "shin" in q]) & (m.mat == 0) & (occ > .54) & (near > 1) & (Z > 8) & ~((Z < 59) & (Z > 41) & (AX > 10))
    m.mat[fill], m.part[fill], m.tone[fill] = SKIN, near[fill], 5.0
    m.part[m.mat == 0] = 0

    # --- head: z 96 chin .. 112 crown
    hw = prof(Z, [(95, 1.9), (96, 3.2), (97, 4.2), (99, 5.4), (101, 6.1), (104, 6.5), (108, 6.6), (110, 5.8), (112, 3.5)]) - (0.35 if f else 0)
    yf = prof(Z, [(95, -5.6), (96, -6.2), (98, -6.4), (101, -6.4), (104, -6.2), (108, -6.0), (110, -4.6), (112, -2.0)])
    yb = prof(Z, [(95, -2.0), (97, 0.0), (99, 3.6), (102, 6.4), (106, 7.6), (109, 6.6), (112, 3.0)])
    yc, yh = (yf + yb) / 2, (yb - yf) / 2
    hq = (AX / hw) ** 3.0 + (np.abs(Y - yc) / yh) ** 3.0
    skull = ell((0, .8, 104.2), (6.55 - (.35 if f else 0), 7.2, 8.1))
    box_q = (hq <= 1) & (Z >= (96 if f else 95)) & (Z <= 106) & ~((Y > 1) & (skull > 0) & (Z > 99))
    m.put(box_q | (skull <= 0) & ((Z > 100) | (Y > 0)) & (Z < 112.4), SKIN, "head", 5.0)
    # ears
    ear = (AX >= 6) & (AX <= 8) & (np.abs(Y - 1.0 + (Z - 103) * -0.2) <= 1.4) & (Z >= 101) & (Z <= 106)
    ear &= ~((AX >= 8) & ((Z < 103) | (Y < 0.6)))
    m.put(ear & (m.mat == 0), SKIN, "head", 4.4)
    face(m, f)
    paint_body(m, f)
    cloth(m, f)
    if hair:
        (hair_f if f else hair_m)(m)
    if dress:
        dress(m, f)
    shade(m)
    return m


def face(m, f):
    def add(x, z, n=1):
        p = m.front(x, z)
        for i in range(1, n + 1):
            q = (p[0], p[1] - i, p[2])
            m.mat[q], m.part[q], m.tone[q] = SKIN, 1, 5.4

    def dot(x, z, hexc):
        p = m.front(x, z)
        if p and p[1] - NY < -3.4 * S:
            m.over[p] = lin(hexc)

    if S > 1.1:
        return face_fine(m, f, add, dot)
    # sockets one voxel deep under the brow, then the nose
    for s in (-1, 1):
        for x in range(2, 6):
            for z in (103, 104, 105):
                p = m.front(s * x, z)
                if p:
                    m.mat[p] = 0
    nose = {103: 1, 102: 1, 101: 1} if f else {105: 1, 104: 1, 103: 1, 102: 1, 101: 2}
    for z, n in nose.items():
        add(0, z, n)
    if not f:
        for s in (-1, 1):
            add(s, 101)
            add(s, 102)
    iris_d, iris_l, white = "#123a78", "#2c84dc", "#e6eaf0"
    for s in (-1, 1):
        for x in (2, 3, 4, 5):
            dot(s * x, 102, "#c27c5c")
            dot(s * x, 105, "#24120d" if f else "#3a2018")
        for x, u, l in ((2, "#8f8a90", "#a59a98"), (3, iris_d, iris_l), (4, "#2468b8", iris_l), (5, white, white)):
            dot(s * x, 104, u)
            dot(s * x, 103, l)
        if f:
            dot(s * 6, 105, "#24120d")
            for x, z in ((2, 106), (3, 107), (4, 107), (5, 107)):
                dot(s * x, z, "#6b3d29")
        else:
            for x, z in ((1, 106), (2, 106), (3, 106), (3, 107), (4, 107), (5, 107), (6, 107)):
                dot(s * x, z, "#3c2118")
    for x in (-1, 0, 1):
        dot(x, 100, "#a9684b")                                    # nostril shadow
        dot(x, 98, "#8a4b3b" if f else "#85503d")
        dot(x, 97, "#c67a62" if f else "#c17c62")
    for x in (-2, 2):
        dot(x, 98, "#bd7c60" if f else "#92583f")


def face_fine(m, f, add, dot):
    """The face drawn cell by cell at S = 1.3: chin 124, eyes 134-137, columns -8..8."""
    for s in (-1, 1):
        for x in range(3, 8):
            for z in range(134, 138):
                q = m.front(s * x, z)
                if q:
                    m.mat[q] = 0
    for z in range(131, 139):
        add(0, z, 1 if z > 133 or f else 2)
    for s in (-1, 1):
        for z in range(131, 133 if f else 135):
            add(s, z)
        add(s * 2, 131) if not f else None
    d, k, l, w, w2 = "#123566", "#1c5cae", "#3d97e8", "#eceff3", "#b9aeac"
    lash = "#21110c" if f else "#38201a"
    for s in (-1, 1):
        rows = {136: {3: w2, 4: d, 5: d, 6: w, 7: lash if f else "#9c5f45"},
                135: {3: w2, 4: k, 5: d, 6: w, 7: "#b5714f"},
                134: {3: "#c08a72", 4: l, 5: l, 6: w2, 7: "#c98560"}}
        if not f:
            rows[134] = {3: "#c98a66", 4: k, 5: k, 6: "#c9a794", 7: "#cf8c64"}
            rows[135].update({4: l, 5: k})
        for z, cs in rows.items():
            for x, c in cs.items():
                dot(s * x, z, c)
        dot(4 if s > 0 else -4, 136, "#a9d4ff" if s < 0 else d)
        for x in range(3, 8):
            dot(s * x, 137, lash)
            dot(s * x, 133, "#c88259")
        if f:
            dot(s * 7, 136, lash)
        brow = ((2, 139), (3, 139), (4, 139), (5, 139), (6, 139)) if f else \
               ((2, 138), (3, 138), (3, 139), (4, 139), (5, 139), (6, 139), (6, 140), (7, 140))
        for x, z in brow:
            dot(s * x, z, "#633826" if f else "#3c2118")
        dot(s * 1, 130, "#a5623f")
        dot(s * 2, 130, "#b87450" if f else "#a5623f")
        dot(s * 1, 128, "#8d4c38" if f else "#85503a")
        dot(s * 2, 128, "#a1604a" if f else "#85503a")
        dot(s * 3, 128, "#c07c5a" if f else "#9c6145")
        dot(s * 1, 127, "#cc8064" if f else "#c88862")
        dot(s * 1, 126, "#c98960")
        for x, z in ((6, 130), (7, 131), (7, 132)):              # cheek hollow
            dot(s * x, z, "#c98259")
    dot(0, 130, "#a5623f")
    dot(0, 128, "#8d4c38" if f else "#85503a")
    dot(0, 127, "#cc8064" if f else "#c88862")
    dot(0, 126, "#b9744f")


def paint_body(m, f):
    """Creases the geometry is too coarse to hold, painted a few ramp steps darker."""
    def span(v):
        return [i for i in range(int((abs(v) - 1) * S), int((abs(v) + 1) * S) + 2) if abs(i / S - abs(v)) <= .5 and (v != 0 or i == 0)]

    def dk(x, z, v, back=False):
        for i in span(x):
            for k in span(z):
                q = (m.back if back else m.front)(-i if x < 0 else i, k)
                if q:
                    m.tone[q] -= v
    for z in range(62, 78):
        dk(0, z, 1.3)
    for z in range(78, 88):
        dk(0, z, 1.6 if f else 1.0)
    for s in (-1, 1):
        for z in range(62, 77):
            dk(s * 4, z, 0.9)
        for zc in (76, 72, 68, 64):
            for x in range(1, 4):
                dk(s * x, zc, 0.8)
        for i in range(6):                                        # V line
            dk(s * (7 - i), 64 - i, 1.1)
        for r in range(3):                                        # ribs
            for i in range(3):
                dk(s * (6 + i), 74 - r * 3 + i // 2, 0.9)
        if not f:
            for x in range(1, 10):
                dk(s * x, 77 + (x > 6) + (x > 8), 1.4)
            dk(s * 6, 80, 1.6)
        for i in range(9):                                        # shoulder blades
            dk(s * (3 + i // 3), 78 + i, 0.9, True)
        for x in range(3, 10):
            dk(s * x, 77, 0.8, True)
        for x in range(2, 10):
            dk(s * x, 87, 0.8)
    for z in range(58, 88):
        dk(0, z, 1.1, True)
    dk(0, 64, 2.2)
    dk(0, 65, 1.4)


def spread(a):
    g = np.zeros_like(a)
    for ax in (0, 1):
        for s in (-1, 1):
            g |= np.roll(a, s, ax)
    return g


def cloth(m, f):
    arms = np.isin(m.part, ARMS) & (m.mat > 0)
    body = (m.mat == SKIN) & ~arms
    top, bot = (60, 48) if f else (61, 46)
    band = (Z >= bot) & (Z <= top)
    zone = body & band
    shell = (spread(zone) | zone) & ~arms & band
    shell &= ~((Z < bot + 1) & (noise(5, 2, 2, 1) > 0.1))          # ragged hem
    t = np.full(X.shape, 3.4, np.float32) + noise(7, 2, 2, 3) * .35
    t[Z >= top - 1] = 4.5
    t[np.abs(Z - (top - 2)) < .5] = 2.2
    t[Z <= bot + 1] = 4.3
    t[(AX < .5) & (Y < 0) & (Z < top - 2)] = 2.3
    fold = np.abs((AX - 3) + (Z - bot - 4) * 0.7)
    t[(fold < .6) & (Y < 0) & (Z < top - 3) & (Z > bot + 1)] -= 1.0
    part = np.where(Z > 52, PARTS.index("hips"), np.where(X > 0, PARTS.index("thigh_l"), PARTS.index("thigh_r")))
    m.mat[shell] = CLOTH
    m.part[shell] = part[shell]
    m.tone[shell] = t[shell]
    if f:
        body = (m.mat == SKIN) & ~arms
        g = spread(body)
        cup = (ell((4.2, -4.4, 80), (4.6, 5.0, 4.6), x=AX) <= 0) & (Y >= -8) & (Z <= 78.5 + AX * .95) & (Y < 1)
        b = (cup | ((Z >= 75) & (Z <= 77))) & (body | g)
        head = m.part == PARTS.index("head")
        up = body | np.roll(body, 1, 2)
        over = (up | np.roll(up, 1, 1) | np.roll(up, -1, 1)) & ~body & ~head & (Z < 92)
        b |= (np.abs(AX - (4.8 + (Z - 82) * .22)) < .8) & (Z >= 80) & (Z <= 92) & over
        b |= (Z >= 75) & (Z <= 91) & (np.abs(AX - 5) < .8) & (Y > 1) & over
        b &= ~arms
        t = np.full(X.shape, 3.9, np.float32) + noise(9, 2, 2, 2) * .3
        t[Z <= 75] = 3.0
        t[(AX < 1.2) & (Z < 80)] = 2.2
        m.mat[b] = CLOTH
        m.part[b] = PARTS.index("torso")
        m.tone[b] = t[b]


def lock(m, pts, r0, r1, tone):
    """One block lock along a quadratic curve: voxels within a tapering radius."""
    p0, p1, p2 = (np.array(p, float) for p in pts)
    n = 30
    r0, r1 = r0 * (.88 if S > 1.1 else 1), max(r1, .9) / S
    best = np.full(X.shape, 9, np.float32)
    bt = np.zeros(X.shape, np.float32)
    for i in range(n + 1):
        t = i / n
        c = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t * t * p2
        dd = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - (r0 + (r1 - r0) * t ** 1.1)
        u = dd < best
        best[u] = dd[u]
        bt[u] = t
    k = (best <= 0) & ((m.mat == 0) | (m.mat == HAIR))
    m.put(k, HAIR, "head", tone + np.round(bt * 2) * .8 - 1.0)
    m.tone[k & ~np.roll(k, 1, 2)] -= 1.0                          # dark underside, lit top
    m.tone[k & ~np.roll(k, -1, 2)] += 0.7


def scalp(m, hairline, grow):
    sk = (ell((0, 0.7, 105), (6.9 + grow, 7.4 + grow, 8.2 + grow)) <= 0) & hairline
    m.put(sk & (m.mat == 0), HAIR, "head", 1.6)


def hair_m(m):
    rng = np.random.default_rng(11)
    line = (Z >= 108.5) | ((Y > 1.5) & (Z >= 102)) | ((Y > 4.5) & (Z >= 97)) | ((Y > -2.5) & (Z > 105.5))
    scalp(m, line & ~((AX > 5) & (np.abs(Y - 1) < 2.2) & (Z < 106.5)), 1.4)
    C = np.array((0, 1.0, 105.5))
    # rings of locks, low and back first, so the upper ones overlap (az 0 = the face)
    for elv, count, ln, r0, skip_front in ((-38, 8, 5.0, 2.1, 100), (-10, 11, 6.6, 2.3, 75), (16, 11, 7.2, 2.5, 48),
                                           (40, 10, 6.6, 2.5, 25), (64, 8, 5.4, 2.4, 0), (86, 3, 4.6, 2.2, 0)):
        if S > 1.1:
            count = int(count * 1.6)
        for i in range(count):
            az = 360 * (i + rng.uniform(-.3, .3) + (elv % 20) / 20) / count
            if abs((az + 180) % 360 - 180) < skip_front:
                continue
            a, e = math.radians(az), math.radians(elv + rng.uniform(-6, 6))
            dirv = np.array((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            p0 = C + dirv * np.array((6.4, 7.0, 7.4))
            tang = np.array((-.12, .4, .22)) + rng.uniform(-.35, .35, 3)          # swept back and to its right
            p1 = p0 + dirv * ln * .75 + tang
            p2 = p0 + dirv * ln * .95 + tang * ln * .6 + np.array((0, 0, -1.6 if elv < 40 else .2))
            lock(m, (p0, p1, p2), r0, 0.55, rng.choice([1.4, 2.4, 3.6, 4.8]))
    # fringe over the forehead, parted over its left eye
    for x0, x2, z2, t in ((5.5, 8.2, 102.5, 2.2), (-5.5, -8.0, 101.5, 2.0), (4.2, 6.4, 107.2, 3.8), (-3.6, -5.4, 107.0, 3.0),
                          (-1.6, -2.6, 108.2, 4.2), (.4, .6, 106.4, 2.4), (2.4, 4.2, 109.0, 4.4)):
        y0 = -3.6 if abs(x0) < 5 else -1.6
        y2 = -8.6 if abs(x2) < 5 else (-7.4 if abs(x2) < 7 else -3.8)
        lock(m, ((x0, y0, 112.6), (x0 * 1.1, y2 - .9, 113.0), (x2, y2, z2)), 2.2, 0.9, t)
    for x, y, t in ((-3, -2, 3.8), (2.4, -2.5, 2.6), (0, 1, 4.3), (5, 0, 3.0), (-5.5, 1.5, 2.2)):
        lock(m, ((x, y, 112), (x - .2, y, 117), (x + (2.4 if x > 2 else -3.0), y + 1.5, 117.6)), 2.4, .9, t)


def hair_f(m):
    rng = np.random.default_rng(5)
    line = (Z >= 108.5) | ((Y > 1.5) & (Z >= 103)) | ((Y > 4.0) & (Z >= 99)) | ((Y > -2.8) & (Z > 105.5))
    scalp(m, line & ~((AX > 5) & (np.abs(Y - 1) < 2.2) & (Z < 106.5)), 1.1)
    tie = np.array((0, 8.2, 112.6))
    # strands combed back to the tie
    for i in range(17):
        a = math.radians(-128 + 256 * i / 16)
        p0 = np.array((math.sin(a) * 7.0, -math.cos(a) * 6.2 + .6, 108.4 + max(0, math.cos(a)) * 2.0 - (2.5 if abs(a) > 1.8 else 0)))
        mid = p0 * .42 + tie * .58 + np.array((math.sin(a) * 2.2, 0, 3.0))
        lock(m, (p0, mid, tie), 1.55, 1.2, [1.8, 3.8, 2.6, 4.4][i % 4])
    for x in (-5, 5):                                             # nape
        lock(m, ((x * .8, 6, 100), (x, 8.2, 106), tie), 1.8, 1.2, 2.2)
    lock(m, ((0, 7, 99.5), (0, 9.2, 106), tie), 2.2, 1.4, 2.6)
    # ponytail: up, over and down in a few thick, separate tails
    for s, out, drop, t in ((-1, .2, 12, 2.2), (1, .1, 11, 2.6), (0, 0, 14, 1.6), (-.5, .5, 20, 3.4), (.6, .5, 18, 3.0), (0, .7, 23, 4.0),
                            (-1, .8, 15, 4.2), (1, .8, 14, 3.8), (-.3, 1, 19, 2.6), (.4, 1, 17, 4.4)):
        p1 = tie + (s * 3.4, 5.5 + out * 5.0, 8.0 + out * 4 - abs(s) * 2)
        p2 = tie + (s * 5.2, 5.5 + out * 6.5, -drop)
        lock(m, (tie, p1, p2), 2.3, .9, t)
    ring = ell(tie + (0, .8, .4), (3.2, 1.0, 3.2)) <= 0
    m.put(ring, TIE, "head", 3)
    m.over[ring] = lin("#3f92dc")
    # fringe and the two side locks
    for x0, x2, z2, t in ((4.6, 8.4, 98, 3.0), (-4.6, -8.6, 97, 2.6), (3.6, 7.0, 105.6, 4.0), (-3.6, -7.0, 106.0, 3.4),
                          (1.8, 4.6, 108.2, 2.8), (-1.2, -3.8, 107.6, 4.2), (.6, 2.0, 109.4, 3.8)):
        y2 = -7.9 if abs(x2) < 5 else (-6.8 if abs(x2) < 7 else -4.4)
        lock(m, ((x0, -3.0, 112.4), (x0 * 1.25, y2 - .8, 112.0), (x2, y2, z2)), 1.9, .9, t)


def shade(m):
    """Drop loose voxels, then bake pocket shade and blocky colour variation into the ramps."""
    occ = m.mat > 0
    nb = sum(np.roll(occ, s, a).astype(np.int8) for a in range(3) for s in (-1, 1))
    m.mat[occ & (nb <= np.where(np.isin(m.part, ARMS), 2, 1)) & (m.mat != HAIR)] = 0
    occ = m.mat > 0
    keep = np.zeros_like(occ)
    keep[NX, NY, int(70 * S)] = True
    while True:
        g = keep.copy()
        for a in range(3):
            for s in (1, -1):
                g |= np.roll(keep, s, a)
        g &= occ
        if g.sum() == keep.sum():
            break
        keep = g
    m.mat[~keep] = 0
    b = (m.mat > 0).astype(np.float32)
    for a in range(3):
        c = b
        for s in (1, 2, 3):
            c = c + np.roll(b, s, a) + np.roll(b, -s, a)
        b = c / 7
    pocket = np.clip((b - .50) / .3, -1, 1.3)
    w = (m.mat > 0).astype(np.float32)
    for a in range(3):
        c = np.cumsum(np.pad(w, [(8, 8) if q == a else (0, 0) for q in range(3)]), axis=a)
        n = w.shape[a]
        w = (np.take(c, range(15, n + 15), a) - np.take(c, range(0, n), a)) / 15
    wide = np.clip((w - .30) / .2, -1, 1.5)
    occ = m.mat > 0
    under = occ & ~np.roll(occ, 1, 2)
    m.tone[under & (m.mat == SKIN)] -= .8
    m.tone[(m.mat == SKIN) & (m.over[..., 0] < 0)] -= (wide * .7)[(m.mat == SKIN) & (m.over[..., 0] < 0)]
    t = m.tone - pocket * np.where(m.mat == SKIN, 1.5, 1.0)
    t = t + np.where(m.mat == SKIN, noise(1, 2, 2, 2) * .45 + noise(2, 4, 4, 3) * .45, 0)
    t = t + np.where(m.mat == HAIR, noise(3, 2, 2, 2) * .3, 0)
    m.rgb = np.zeros(X.shape + (3,), np.float32)
    for mat, ramp in RAMPS.items():
        r = np.array([lin(h) for h in ramp])
        k = m.mat == mat
        i = np.clip(np.round(t[k] * 2) / 2, 0, len(ramp) - 1)       # half steps: a small palette, so faces merge
        lo = np.floor(i).astype(int)
        hi = np.minimum(lo + 1, len(ramp) - 1)
        m.rgb[k] = r[lo] + (r[hi] - r[lo]) * (i - lo)[:, None]
    o = (m.over[..., 0] >= 0) & ((m.mat == SKIN) | (m.mat == TIE))
    m.rgb[o] = m.over[o]


def greedy(m):
    """Exposed faces merged into rectangles of one colour: (quads, colours, faces before)."""
    occ = m.mat > 0
    key = np.zeros(X.shape, np.int32)
    pal, inv = np.unique(np.round(m.rgb[occ] * 4096).astype(np.int32), axis=0, return_inverse=True)
    key[occ] = inv.ravel() + 1
    org = np.array((-NX, -NY, 0), float)
    quads, cols, raw = [], [], 0
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        for sgn in (1, -1):
            vis = np.where(occ & ~np.roll(occ, -sgn, ax), key, 0)
            raw += int((vis > 0).sum())
            for d in range(vis.shape[ax]):
                s = np.take(vis, d, ax).copy()
                for i, j in np.argwhere(s):
                    c = s[i, j]
                    if not c:
                        continue
                    w = hh = 1
                    while j + w < s.shape[1] and s[i, j + w] == c:
                        w += 1
                    while i + hh < s.shape[0] and (s[i + hh, j:j + w] == c).all():
                        hh += 1
                    s[i:i + hh, j:j + w] = 0
                    p = []
                    for du, dv in ((0, 0), (hh, 0), (hh, w), (0, w)):
                        q = np.zeros(3)
                        q[ax], q[u], q[v] = d + (sgn > 0), i + du, j + dv
                        p.append((q + org - (.5, .5, 0)) / S)
                    quads.append(p[::-1] if (sgn > 0) == (ax == 1) else p)
                    cols.append(pal[c - 1] / 4096)
    return np.array(quads), np.array(cols), raw
