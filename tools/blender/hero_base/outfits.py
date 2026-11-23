"""Simple voxel outfits grown on the 146-voxel bases, one per armour look the game has.
Each is called by build.build(dress=...) before the shading pass. Stand-ins until the
per-item equipment layers are modelled."""
import numpy as np

import build as B

X, Y, Z, AX = B.X, B.Y, B.Z, B.AX
TUNIC, TROUSER, BOOT, LEATHER, PLATE, MAIL, BELT, LINEN = 6, 7, 8, 9, 10, 11, 12, 13
B.RAMPS.update({
    TUNIC: ["#24384c", "#2e475f", "#395873", "#466988", "#557b9c", "#688fae"],
    TROUSER: ["#33281f", "#42352a", "#524335", "#625141", "#73604d", "#85715b"],
    BOOT: ["#24170f", "#332116", "#442d1d", "#573a25", "#6b492f", "#80593b"],
    LEATHER: ["#3a2415", "#4d301c", "#623f25", "#774f30", "#8c603d", "#a1734c"],
    PLATE: ["#4b5058", "#646a73", "#7d848d", "#969da6", "#b0b6be", "#cdd2d8"],
    MAIL: ["#33373c", "#42474d", "#525860", "#636a72", "#747c85", "#878f98"],
    BELT: ["#1e140c", "#2b1d12", "#392718", "#48321f", "#573e28", "#674b32"],
    LINEN: ["#7d7058", "#95876b", "#ab9d7f", "#bfb193", "#d1c4a7", "#e0d5bb"],
})


def ids(*names):
    return [i for i, p in enumerate(B.PARTS) if any(p.startswith(n) for n in names)]


def is_part(m, *names):
    return np.isin(m.part, ids(*names)) & (m.mat > 0)


def put(m, sel, mat, tone=3.0, grow=0, noise=.35):
    """Recolours `sel` and grows it outwards by `grow` voxels, each taking its neighbour's part."""
    t = tone + B.noise(mat + 20, 2, 2, 2) * noise
    for _ in range(grow):
        new = np.zeros_like(sel)
        part = np.zeros_like(m.part)
        for a in range(3):
            for s in (1, -1):
                n = np.roll(sel, s, a) & (m.mat == 0)
                part = np.where(n & ~new, np.roll(m.part, s, a), part)
                new |= n
        if sel.any():
            zz = np.nonzero(sel.any((0, 1)))[0]
            new[..., :zz[0]] = False
            new[..., zz[-1] + 1:] = False                # no lids above or below the garment
        m.part[new] = part[new]
        m.mat[new] = mat
        sel = sel | new
    m.mat[sel] = mat
    m.over[sel] = -1
    m.tone[sel] = t[sel]
    return sel


def hem(m, sel, lo, d=1.0):
    k = sel & (np.abs(Z - lo) < .6)
    m.tone[k] -= d


def boots(m, top, mat=BOOT):
    b = is_part(m, "shin", "foot") & (Z <= top)
    b = put(m, b, mat, 2.8, 1)
    k = b & (Z >= top - 2)
    m.tone[k] += 1.0
    m.tone[b & (Z < 1.4)] -= 1.6


def trousers(m, mat=TROUSER):
    put(m, is_part(m, "thigh", "shin") | is_part(m, "hips"), mat, 3.0)


def belt(m, f):
    z = 60 if f else 61
    b = put(m, (is_part(m, "hips", "torso")) & (np.abs(Z - z) <= 1.4), BELT, 2.6, 1, .2)
    k = b & (AX < 1.8) & (Y < 0)
    m.mat[k] = LINEN
    m.tone[k] = 2.4


def top(m, mat, lo, sleeve, f, neck=89.2, tone=3.0, grow=1):
    """A shirt: torso and hips above lo, sleeves down to z = sleeve, open at the neck."""
    straps = (m.mat == B.CLOTH) & (Z > 70)
    m.mat[straps] = mat
    m.tone[straps] = tone
    v = (AX < np.clip((Z - 83) * .55, 0, 3.2)) & (Y < 0) & (Z > 83)
    s = (is_part(m, "torso") | is_part(m, "hips") | is_part(m, "thigh")) & (Z >= lo) & ((Z <= neck) | (AX > (4.6 if f else 7))) & ~v
    s = put(m, s, mat, tone, grow)
    a = is_part(m, "uarm", "farm") & (Z >= sleeve)
    a = put(m, a, mat, tone, grow)
    hem(m, s, lo)
    hem(m, a, sleeve)
    m.tone[s & (AX < .5) & (Y < 0) & (Z > 62)] -= .8
    return s


def clothes(m, f):
    trousers(m)
    boots(m, 19)
    put(m, is_part(m, "farm") & (Z > 57), LINEN, 3.2)
    top(m, TUNIC, 46, 67, f)
    belt(m, f)


def leather(m, f):
    trousers(m, BELT)
    boots(m, 24)
    s = top(m, LEATHER, 45, 78, f)
    put(m, is_part(m, "uarm") & (Z <= 78) | is_part(m, "farm") & (Z > 66), LINEN, 2.4)
    put(m, is_part(m, "farm") & (Z <= 66) & (Z > 54.5), LEATHER, 2.2, 1)                      # bracers
    put(m, is_part(m, "uarm") & (Z > 83), LEATHER, 2.2, 1)                                    # shoulder caps
    put(m, is_part(m, "shin") & (Z > 24) & (Z < 34) & (Y < 1), LEATHER, 2.6, 1)               # knees
    for z in range(48, 84, 6):                                                                # stitched bands
        m.tone[s & (np.abs(Z - z) < .45) & (AX > 3)] -= .9
    m.tone[s & (np.abs(AX - 3.4) < .45) & (Z > 62) & (Y < 0)] -= 1.0
    belt(m, f)


def steel(m, f):
    trousers(m, MAIL)
    m.tone[(m.mat == MAIL)] += B.noise(44, 1, 1, 1)[m.mat == MAIL] * .8
    put(m, is_part(m, "uarm", "farm"), MAIL, 3.0, 0, .9)
    s = top(m, PLATE, 62, 99, f, neck=89.4, tone=3.2, grow=1)
    m.tone[s & (np.abs(Z - 75) < .6)] -= 1.4
    m.tone[s & (Z > 75) & (Z < 77)] += .9
    for z in (47, 51.5, 56):                                                                  # lames over the hips
        t = put(m, (is_part(m, "hips") | is_part(m, "thigh")) & (np.abs(Z - z) < 2.0), PLATE, 3.0, 1, .2)
        m.tone[t & (Z < z - 1.4)] -= 1.6
    p = put(m, is_part(m, "uarm") & (Z > 80.5), PLATE, 3.4, 2, .2)                            # pauldrons
    m.tone[p & (np.abs(Z - 84) < .6)] -= 1.5
    v = put(m, is_part(m, "farm") & (Z <= 66.5) & (Z > 55), PLATE, 3.0, 1, .2)                # vambraces
    m.tone[v & (np.abs(Z - 58) < .5)] -= 1.2
    put(m, is_part(m, "hand"), MAIL, 2.6)
    put(m, is_part(m, "thigh") & (Z > 33) & (Z < 42) & (Y < 2), PLATE, 3.0, 1, .2)
    g = put(m, is_part(m, "shin"), PLATE, 3.0, 1, .2)                                         # greaves
    m.tone[g & (np.abs(Z - 27) < .6)] -= 1.4
    k = put(m, is_part(m, "foot"), PLATE, 2.6, 1, .2)
    for y in range(-12, 0, 3):
        m.tone[k & (np.abs(Y - y) < .4)] -= 1.0
    belt(m, f)


OUTFITS = {"base": None, "clothes": clothes, "leather_armor": leather, "steel_armor": steel}
