"""Kit v3 Garden District remodel (docs/art/building_kit_v3.md section 8): native voxel builders for the wall and
roof sheets of a district, drawn at density a straight on the kit v3 lattice (GV = 1/66 unit) and lit by Cycles in
kit3_render.py. Look: dark layered slate with lead ridges, near-black timber standing proud of warm plaster, coursed
ashlar with recessed mortar, recessed windows with mullions and sills, stone steps (inspiration:
reference_art/cities/Garden District.png; original designs, uniform material colours, no moss or green).

The piece ids, meta, anchors, spans and heights are the kit v2 ones (kit2_families.CATALOG, through kit3_pieces):
only the builders are new. Frames as kit v2: an edge piece is built as L (along X, facing -Y) and turned 90 deg CCW
for R; a roof slice is built with its ridge along Y and turned for ridge X; anchor = world origin, base z 0.

    build(sheet, pid) -> Vox      (has(sheet) says whether a sheet is built here; others still use kit v2 builders)

Vox has the attributes kit3_pieces.Field reads from a kit v2 Scene: org, occ, mat, jit, glow, tones.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_pieces as P  # noqa: E402

GV = P.GV
DV = 1.0 / 22.0                 # kit v2 design voxel (the catalogue's lengths are in it)
W = 2 * DV                      # half wall thickness
OVER = 0.35                     # verge overhang beyond the gable wall face
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PAL = json.load(open(os.path.join(ROOT, "docs", "art", "style_v3_palette.json")))
SETS = ("common", "wealthy")
TD0, TD1 = -0.02, 0.035         # timber: from inside the plaster skin to proud of it


def has(sheet):
    k, _s, d = sheet.partition("_")
    return k in ("walls", "roofs") and d in SETS


# ==============================================================================================================
# Materials, voxel container
# ==============================================================================================================
def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


TONES = [np.zeros((3, 3), np.float32)]
_MID = {}


def M(d, name):
    key = (d, name)
    if key not in _MID:
        e = PAL[d][name] if name in PAL.get(d, {}) else PAL["shared"][name]
        c = hexrgb(e)
        TONES.append(np.stack([c, c, c]))
        _MID[key] = len(TONES) - 1
    return _MID[key]


class Mats:
    def __init__(self, d):
        self.d = d

    def __getattr__(self, name):
        return M(self.d, name)


def hsh(*a):
    s = 0.0
    for i, x in enumerate(a):
        s = s + np.asarray(x, np.float64) * (12.9898, 78.233, 37.719, 4.581, 91.37)[i]
    return np.modf(np.abs(np.sin(s) * 43758.5453))[0].astype(np.float32)


class Vox:
    def __init__(self, x0, x1, y0, y1, z1, z0=0.0):
        lo = np.floor(np.array([x0, y0, z0]) / GV + 1e-6)
        hi = np.ceil(np.array([x1, y1, z1]) / GV - 1e-6)
        self.i0 = lo.astype(int)
        self.org = lo * GV
        self.n = tuple(int(v) for v in hi - lo)
        self.occ = np.zeros(self.n, bool)
        self.mat = np.zeros(self.n, np.int16)
        self.jit = np.zeros(self.n, np.float32)
        self.glow = np.zeros(self.n, bool)
        self.tones = TONES
        self.roofh = None


class Sub:
    pass


def sub(S, x0, x1, y0, y1, z0, z1):
    lo = np.ceil((np.array([x0, y0, z0]) - S.org) / GV - 0.5 - 1e-6).astype(int)
    hi = np.ceil((np.array([x1, y1, z1]) - S.org) / GV - 0.5 - 1e-6).astype(int)
    lo, hi = np.clip(lo, 0, S.n), np.clip(hi, 0, S.n)
    if np.any(hi <= lo):
        return None
    s = Sub()
    s.sl = tuple(slice(int(a), int(b)) for a, b in zip(lo, hi))
    s.shape = tuple(int(b - a) for a, b in zip(lo, hi))
    ix, iy, iz = (np.arange(a, b) for a, b in zip(lo, hi))
    s.X = (S.org[0] + (ix + 0.5) * GV).astype(np.float32)[:, None, None]
    s.Y = (S.org[1] + (iy + 0.5) * GV).astype(np.float32)[None, :, None]
    s.Z = (S.org[2] + (iz + 0.5) * GV).astype(np.float32)[None, None, :]
    s.gx = (ix + S.i0[0])[:, None, None]
    s.gy = (iy + S.i0[1])[None, :, None]
    s.gz = (iz + S.i0[2])[None, None, :]
    return s


def put(S, s, mask, m, tone=0.0, glow=False, noise=0.02):
    if s is None:
        return
    mask = np.broadcast_to(mask, s.shape)
    if not mask.any():
        return
    sl = s.sl
    S.occ[sl] |= mask
    S.mat[sl][mask] = np.broadcast_to(np.asarray(m, np.int16), s.shape)[mask]
    j = np.broadcast_to(np.asarray(tone, np.float32), s.shape) + (hsh(s.gx, s.gy, s.gz) - 0.5) * noise
    S.jit[sl][mask] = j[mask]
    S.glow[sl][mask] = np.broadcast_to(np.asarray(glow, bool), s.shape)[mask]


def erase(S, s, mask=True):
    if s is None:
        return
    mask = np.broadcast_to(mask, s.shape)
    S.occ[s.sl][mask] = False
    S.glow[s.sl][mask] = False


def box(S, x0, x1, y0, y1, z0, z1, m, tone=0.0, glow=False, noise=0.02):
    s = sub(S, x0, x1, y0, y1, z0, z1)
    put(S, s, True, m, tone(s) if callable(tone) and s is not None else tone, glow, noise)
    return s


def rot(S, k):
    """Turn k x 90 deg CCW about the origin, (x, y) -> (-y, x); exact on the lattice (as kit2 rot_scene)."""
    for _ in range(k % 4):
        nx, ny, _nz = S.n
        x0, y0 = float(S.org[0]), float(S.org[1])
        for a in ("occ", "mat", "jit", "glow"):
            setattr(S, a, np.ascontiguousarray(np.rot90(getattr(S, a), 1, axes=(0, 1))))
        S.org = np.array((-(y0 + ny * GV), x0, S.org[2]))
        S.i0 = np.round(S.org / GV).astype(int)
        S.n = S.occ.shape
    return S


# --- wall-face frame: (face, plane); U along the wall, D outward distance from the plane -------------------------
def fsub(S, face, plane, u0, u1, z0, z1, d0, d1):
    if face == "-y":
        s = sub(S, u0, u1, plane - d1, plane - d0, z0, z1)
        return (s, s.X, plane - s.Y) if s else (None, None, None)
    if face == "+y":
        s = sub(S, u0, u1, plane + d0, plane + d1, z0, z1)
        return (s, s.X, s.Y - plane) if s else (None, None, None)
    if face == "+x":
        s = sub(S, plane + d0, plane + d1, u0, u1, z0, z1)
        return (s, s.Y, s.X - plane) if s else (None, None, None)
    s = sub(S, plane - d1, plane - d0, u0, u1, z0, z1)
    return (s, s.Y, plane - s.X) if s else (None, None, None)


def _behind(S, face, plane, s, d=0.03):
    """Occupancy of the wall layer `d` behind the plane, broadcast over the region (skins stay on the wall)."""
    if face in ("-y", "+y"):
        y = plane + (d if face == "-y" else -d)
        j = int(np.clip(np.floor((y - S.org[1]) / GV), 0, S.n[1] - 1))
        return S.occ[s.sl[0], j, s.sl[2]][:, None, :]
    x = plane + (-d if face == "+x" else d)
    i = int(np.clip(np.floor((x - S.org[0]) / GV), 0, S.n[0] - 1))
    return S.occ[i, s.sl[1], s.sl[2]][None, :, :]


def fb(S, face, plane, u0, u1, z0, z1, d0, d1, m, fn=None, tone=0.0, glow=False, onwall=False, cut=False, noise=0.02):
    s, U, Dd = fsub(S, face, plane, u0, u1, z0, z1, d0, d1)
    if s is None:
        return
    mask = np.broadcast_to(True if fn is None else fn(U, s.Z, Dd), s.shape)
    if onwall:
        mask = mask & _behind(S, face, plane, s)
    if cut:
        erase(S, s, mask)
        return
    t = tone(U, s.Z, Dd) if callable(tone) else tone
    g = glow(U, s.Z, Dd) if callable(glow) else glow
    put(S, s, mask, m, t, g, noise)


# ==============================================================================================================
# Surfaces
# ==============================================================================================================
def mottle(seed=1, foot=None, amp=1.0):
    def f(U, Z, D):
        t = (hsh(np.floor(U / 0.11), np.floor(Z / 0.08), seed) - 0.5) * 0.07 \
            + (hsh(np.floor(U / 0.033), np.floor(Z / 0.03), seed + 1) - 0.5) * 0.035
        if foot is not None:
            t = t - 0.07 * np.clip(1 - (Z - foot) / 0.3, 0, 1)
        return t * amp
    return f


def grain_v(seed):
    return lambda U, Z, D: (hsh(np.floor(U / 0.02), seed) - 0.5) * 0.18 + (hsh(np.floor(Z / 0.25), np.floor(U / 0.05), seed + 3) - 0.5) * 0.07 - 0.02


def grain_h(seed):
    return lambda U, Z, D: (hsh(np.floor(Z / 0.02), seed) - 0.5) * 0.18 + (hsh(np.floor(U / 0.25), np.floor(Z / 0.05), seed + 3) - 0.5) * 0.07 - 0.02


def timber_v(S, m, face, plane, u0, u1, z0, z1, seed=1, d0=TD0, d1=TD1, onwall=False):
    fb(S, face, plane, u0, u1, z0, z1, d0, d1, m, tone=grain_v(seed), onwall=onwall)


def timber_h(S, m, face, plane, u0, u1, z0, z1, seed=1, d0=TD0, d1=TD1, onwall=False):
    fb(S, face, plane, u0, u1, z0, z1, d0, d1, m, tone=grain_h(seed), onwall=onwall)


def brace(S, m, face, plane, ua, za, ub, zb, wd=0.07, seed=1, d0=TD0, d1=TD1, onwall=False):
    L = math.hypot(ub - ua, zb - za)
    nu, nz = -(zb - za) / L, (ub - ua) / L
    fb(S, face, plane, min(ua, ub) - wd, max(ua, ub) + wd, min(za, zb), max(za, zb), d0, d1, m,
       fn=lambda U, Z, D: np.abs((U - ua) * nu + (Z - za) * nz) < wd / 2,
       tone=lambda U, Z, D: (hsh(np.floor(((U - ua) * nu + (Z - za) * nz) / 0.02), seed) - 0.5) * 0.18 - 0.02, onwall=onwall)


def ashlar(S, m_stone, m_mortar, face, plane, u0, u1, z0, z1, rowh=0.2, bw=1.0 / 3, seed=1, depth=0.045,
           joint=1.2, proud=0.25, amp=0.22, rust=False, onwall=False):
    """Coursed stone skin: per-block tone within the stone's hue, recessed mortar joints (two voxels deep when
    rusticated), a few blocks proud by one voxel. The pattern repeats every unit along U (bw divides 1)."""
    nb = max(1, int(round(1.0 / bw)))
    jw = joint * GV

    def geo(U, Z):
        r = np.floor((Z - z0) / rowh)
        uu = U + (r % 2) * bw * 0.5
        b = np.floor(uu / bw)
        jz = (Z - z0 - r * rowh) < jw
        ju = (uu - b * bw) < jw
        return r, np.mod(b, nb), jz | ju

    def tone(U, Z, D):
        r, b, _j = geo(U, Z)
        h = hsh(r, b, seed)
        sh = -0.05 * np.clip((Z - z0 - r * rowh) / rowh, 0, 1)   # a slightly darker upper half (worn arris)
        return (h - 0.5) * amp + sh

    fb(S, face, plane, u0, u1, z0, z1, -depth, 0.0, m_stone, tone=tone, onwall=onwall)
    jd = 2 * GV if rust else GV
    fb(S, face, plane, u0, u1, z0, z1, -jd, 0.0, 0, fn=lambda U, Z, D: geo(U, Z)[2], cut=True)
    fb(S, face, plane, u0, u1, z0, z1, -jd - GV, -jd, m_mortar, fn=lambda U, Z, D: geo(U, Z)[2], tone=0.0, onwall=onwall)
    if proud:
        fb(S, face, plane, u0, u1, z0, z1, 0.0, GV, m_stone,
           fn=lambda U, Z, D: (~geo(U, Z)[2]) & (hsh(*geo(U, Z)[:2], seed + 9) > 1 - proud), tone=tone, onwall=onwall)


# ==============================================================================================================
# Openings
# ==============================================================================================================
def _open_mask(uc, z0, w, h, arch):
    u0, u1, z1 = uc - w / 2, uc + w / 2, z0 + h
    if not arch:
        return lambda U, Z, D: (U >= u0) & (U < u1) & (Z >= z0) & (Z < z1)
    r = w / 2
    zt = z1 - r
    return lambda U, Z, D: (U >= u0) & (U < u1) & (Z >= z0) & ((Z < zt) | (np.hypot(U - uc, Z - zt) < r))


def window(S, d, face, plane, uc, z0, w, h, lights=(2, 3), depth=0.07, lit=True, arch=False, inside=False,
           surround="timber", sill=True, hood=False, key=False, seed=1):
    """Recessed window: glass deep in the reveal (glow when lit, brighter at the centre), glazing bars, a proud
    frame (timber) or architrave (stone), stone sill, timber lintel or stone hood and keystone."""
    m = Mats(d)
    u0, u1, z1 = uc - w / 2, uc + w / 2, z0 + h
    inm = _open_mask(uc, z0, w, h, arch)
    fb(S, face, plane, u0, u1, z0, z1, -depth, 0.3, 0, fn=inm, cut=True)
    gl = m.glass_int if inside else m.glass

    def gtone(U, Z, D):
        r = np.sqrt(((U - uc) / (w / 2)) ** 2 + ((Z - z0 - h * 0.45) / (h / 2)) ** 2)
        return 0.12 - 0.12 * np.clip(r, 0, 1.3) + (hsh(np.floor((U - u0) / (w / lights[0])), np.floor((Z - z0) / (h / lights[1])), seed) - 0.5) * 0.25
    fb(S, face, plane, u0, u1, z0, z1, -depth - 0.03, -depth, gl, fn=inm, tone=gtone, glow=lit and not inside, noise=0.0)
    bw = 0.022
    bar = m.sash
    for i in range(1, lights[0]):
        p = u0 + w * i / lights[0]
        fb(S, face, plane, p - bw / 2, p + bw / 2, z0, z1, -depth, -depth + 0.022, bar, fn=inm, tone=-0.02)
    for i in range(1, lights[1]):
        p = z0 + h * i / lights[1]
        fb(S, face, plane, u0, u1, p - bw / 2, p + bw / 2, -depth, -depth + 0.022, bar, fn=inm, tone=-0.02)
    if surround == "stone":
        fw, pr = 0.06, 0.03
        ring = _open_mask(uc, z0 - fw, w + 2 * fw, h + 2 * fw, arch)
        fb(S, face, plane, u0 - fw, u1 + fw, z0 - fw, z1 + fw, -depth, pr, m.stone_trim,
           fn=lambda U, Z, D: ring(U, Z, D) & ~inm(U, Z, D), tone=mottle(seed + 4, amp=0.8))
        if key:
            fb(S, face, plane, uc - 0.045, uc + 0.045, z1 - 0.03, z1 + fw + 0.05, -0.02, pr + 0.012, m.stone_trim, tone=0.06)
        if hood:
            fb(S, face, plane, u0 - fw - 0.05, u1 + fw + 0.05, z1 + fw + 0.03, z1 + fw + 0.09, -0.02, 0.07, m.stone_trim,
               tone=lambda U, Z, D: 0.05 - 0.12 * (Z < z1 + fw + 0.05))
    else:
        fw = 0.035
        ring = lambda U, Z, D: ((U < u0) | (U >= u1) | (Z < z0) | (Z >= z1))  # noqa: E731
        fb(S, face, plane, u0 - fw, u1 + fw, z0 - fw, z1 + fw, -depth, 0.028, m.timber, fn=ring, tone=grain_v(seed))
        if not inside:
            fb(S, face, plane, u0 - 0.07, u1 + 0.07, z1 + fw, z1 + fw + 0.05, -0.02, 0.04, m.timber, tone=grain_h(seed + 1))
    if sill and not inside:
        sz = z0 - (0.06 if surround == "stone" else 0.035)
        fb(S, face, plane, u0 - 0.065, u1 + 0.065, sz - 0.045, sz, -0.02, 0.075, m.stone if surround != "stone" else m.stone_trim,
           tone=lambda U, Z, D: -0.02 - 0.1 * (D > 0.06))
        if surround == "stone":
            for cu in (u0 - 0.02, u1 + 0.02):
                fb(S, face, plane, cu - 0.025, cu + 0.025, sz - 0.11, sz - 0.045, -0.02, 0.05, m.stone_trim,
                   fn=lambda U, Z, D, sz=sz: D < 0.05 - (sz - 0.045 - Z) * 0.5)


def door(S, d, face, plane, uc, z0, w, h, arch=False, opened=False, inside=False, surround="timber", steps=1,
         step_d=0.15, pane=True, seed=1):
    m = Mats(d)
    u0, u1, z1 = uc - w / 2, uc + w / 2, z0 + h
    inm = _open_mask(uc, z0, w, h, arch)
    fb(S, face, plane, u0, u1, z0, z1, -0.09, 0.3, 0, fn=inm, cut=True)
    if opened:
        fb(S, face, plane, u0, u1, z0, z1, -2 * W - GV, -0.09, 0, fn=inm, cut=True)
        fb(S, face, plane, u0, u1, z0 + GV, z1, -2 * W - 2 * GV, -2 * W, m.section, fn=inm, tone=0.0,
           glow=lambda U, Z, D: Z > z0 + 0.05)
        fb(S, face, plane, u0, u0 + 0.05, z0, z1, -2 * W, -0.09, m.door, fn=inm, tone=-0.05)
        fb(S, face, plane, u0, u1, z0, z0 + GV, -2 * W, 0.0, m.step, tone=0.0)
    else:
        pw = 0.11

        def plank(U, Z, D):
            return (hsh(np.floor((U - u0) / pw), seed) - 0.5) * 0.2 + (hsh(np.floor((U - u0) / 0.02), np.floor(Z / 0.2), seed) - 0.5) * 0.06
        fb(S, face, plane, u0, u1, z0, z1, -0.12, -0.09, m.door, fn=inm, tone=plank)
        fb(S, face, plane, u0, u1, z0, z1, -0.12, -0.09, m.door, fn=lambda U, Z, D: inm(U, Z, D) & (((U - u0) % pw) < GV),
           tone=-0.35)
        if surround == "stone":      # raised and fielded panels (painted door)
            for (pa, pb) in ((0.08, 0.42), (0.5, 0.86)):
                for (qa, qb) in ((0.08, 0.46), (0.54, 0.92)):
                    fb(S, face, plane, u0 + w * qa, u0 + w * qb, z0 + h * pa, z0 + h * pb, -0.09, -0.09 + GV, m.door,
                       fn=inm, tone=0.08)
        else:
            for zz in (z0 + 0.2 * h, z0 + 0.72 * h):
                fb(S, face, plane, u0 + 0.03, u1 - 0.12, zz - 0.02, zz + 0.02, -0.09, -0.075, m.iron, tone=0.0)
        fb(S, face, plane, uc + w * 0.28, uc + w * 0.36, z0 + 0.45 * h, z0 + 0.5 * h, -0.09, -0.06, m.iron, tone=0.25)
        if pane and not inside:
            if arch:
                r = w / 2
                zt = z1 - r
                fan = lambda U, Z, D: (Z >= zt) & (np.hypot(U - uc, Z - zt) < r - 0.04)  # noqa: E731
                fb(S, face, plane, u0, u1, zt, z1, -0.13, -0.09, 0, fn=fan, cut=True)
                fb(S, face, plane, u0, u1, zt, z1, -0.15, -0.13, m.glass, fn=fan, tone=0.05, glow=True, noise=0.0)
                spoke = lambda U, Z, D: fan(U, Z, D) & (np.abs(np.sin(np.arctan2(Z - zt, U - uc) * 3)) < 0.18)  # noqa: E731
                fb(S, face, plane, u0, u1, zt, z1, -0.13, -0.11, m.sash, fn=spoke)
                fb(S, face, plane, u0, u1, zt - 0.03, zt, -0.13, -0.08, m.sash)
            else:
                pu0, pu1, pz0, pz1 = uc - 0.14, uc + 0.14, z0 + 0.66 * h, z0 + 0.86 * h
                fb(S, face, plane, pu0, pu1, pz0, pz1, -0.13, -0.09, 0, cut=True)
                fb(S, face, plane, pu0, pu1, pz0, pz1, -0.15, -0.13, m.glass, tone=0.05, glow=True, noise=0.0)
                fb(S, face, plane, uc - 0.011, uc + 0.011, pz0, pz1, -0.13, -0.11, m.timber)
    if surround == "stone":
        fw = 0.08
        ring = _open_mask(uc, z0, w + 2 * fw, h + fw, arch)
        vous = lambda U, Z, D: (hsh(np.floor(np.arctan2(Z - (z1 - w / 2), U - uc) / 0.26), seed) - 0.5) * 0.18  # noqa: E731
        fb(S, face, plane, u0 - fw, u1 + fw, z0, z1 + fw, -0.09, 0.035, m.stone_trim,
           fn=lambda U, Z, D: ring(U, Z, D) & ~inm(U, Z, D), tone=vous)
        if arch:
            fb(S, face, plane, uc - 0.05, uc + 0.05, z1 - 0.02, z1 + fw + 0.03, -0.02, 0.05, m.stone_trim, tone=0.07)
    else:
        ring = lambda U, Z, D: (U < u0) | (U >= u1) | (Z >= z1)  # noqa: E731
        fb(S, face, plane, u0 - 0.05, u1 + 0.05, z0, z1 + 0.05, -0.09, 0.03, m.timber, fn=ring, tone=grain_v(seed))
        if not inside:
            fb(S, face, plane, u0 - 0.09, u1 + 0.09, z1 + 0.05, z1 + 0.12, -0.02, 0.045, m.stone, tone=mottle(seed, amp=1.5))
    if not inside and steps:
        sh = z0 / steps
        for i in range(steps):
            zt = z0 - i * sh
            ext = 0.12 + 0.02 * i
            fb(S, face, plane, u0 - ext, u1 + ext, 0.0, zt, 0.0, step_d * (i + 1), m.step,
               tone=lambda U, Z, D, i=i: (hsh(np.floor(U / 0.27), i, seed) - 0.5) * 0.16 - 0.06 * (Z < zt - 0.03))
            fb(S, face, plane, u0 - ext, u1 + ext, zt - GV, zt, step_d * (i + 1) - 0.02, step_d * (i + 1), m.step, tone=0.12)


# ==============================================================================================================
# Walls
# ==============================================================================================================
def dims(d):
    c = P.CAT.DISTRICTS[d]
    return dict(pl=c["pl"] * DV, top=c["top"] * DV, zeave=c["zeave"], slope=c["slope"], thick=c["thick"], stub=c["stub"])


WIN = {"common": dict(z0=0.98, w=0.52, h=0.78, lights=(2, 3)), "wealthy": dict(z0=0.92, w=0.46, h=1.4, lights=(2, 4))}
UPWIN = {"common": dict(z0=0.74, w=0.5, h=0.72, lights=(2, 3)), "wealthy": dict(z0=0.78, w=0.46, h=0.98, lights=(2, 3))}
DOOR = {"common": dict(w=0.66, h=1.62, arch=False, steps=1), "wealthy": dict(w=0.76, h=1.68, arch=True, steps=2)}
POST_R = {"common": 0.105, "wealthy": 0.118}


def _wall_scene(top, front=0.34):
    return Vox(-0.5, 0.5, -W - front, W + 0.02, top + 0.08)


def _common_frame(S, d, z0, z1, kind, style, variant, upper, wn):
    m = Mats(d)
    tm = m.timber if style != "int" else m.int_timber
    dd = dict(d0=TD0, d1=TD1) if style != "int" else dict(d0=-0.01, d1=0.012)
    pl = -W
    tv = lambda u0, u1, a, b, sd: timber_v(S, tm, "-y", pl, u0, u1, a, b, seed=sd, **dd)  # noqa: E731
    th = lambda a, b, sd, u0=-0.5, u1=0.5: timber_h(S, tm, "-y", pl, u0, u1, a, b, seed=sd, **dd)  # noqa: E731
    br = lambda ua, za, ub, zb, sd: brace(S, tm, "-y", pl, ua, za, ub, zb, seed=sd, **dd)  # noqa: E731
    tv(-0.5, -0.46, z0, z1, 1)
    tv(0.46, 0.5, z0, z1, 2)
    th(z0, z0 + 0.08, 3)
    th(z1 - 0.085, z1, 4)
    if style == "int":
        th(z0 + 0.8, z0 + 0.86, 5)
        return
    mid = (wn["z0"] - 0.06) if not upper else z0 + 0.7
    if kind == "window":
        th(mid - 0.07, mid, 6)
        tv(-0.36, -0.31, z0, z1, 7)
        tv(0.31, 0.36, z0, z1, 8)
        tv(-0.025, 0.025, z0, mid - 0.07, 9)
    elif kind == "door":
        dw = DOOR[d]["w"] / 2 + 0.05
        tv(-dw - 0.06, -dw, z0, z1, 7)
        tv(dw, dw + 0.06, z0, z1, 8)
    elif kind == "plain":
        th(mid - 0.07, mid, 6)
        if variant == 1 or upper:       # close studding below, braced above (upper storeys always)
            for k, u in enumerate((-0.25, 0.0, 0.25)):
                tv(u - 0.03, u + 0.03, z0, mid, 10 + k)
            if upper:
                br(-0.46, mid + 0.02, -0.06, z1 - 0.1, 14)
                br(0.46, mid + 0.02, 0.06, z1 - 0.1, 15)
                tv(-0.03, 0.03, mid, z1, 16)
            else:
                for k, u in enumerate((-0.25, 0.0, 0.25)):
                    tv(u - 0.03, u + 0.03, mid, z1, 17 + k)
        elif variant == 2:
            tv(-0.03, 0.03, z0, mid, 10)
            br(-0.44, mid + 0.02, 0.44, z1 - 0.09, 11)
            br(0.44, mid + 0.02, -0.44, z1 - 0.09, 12)
        else:
            tv(-0.03, 0.03, z0, mid, 10)
            br(-0.46, mid + 0.02, -0.12, z1 - 0.09, 11)
            br(0.46, mid + 0.02, 0.12, z1 - 0.09, 12)
            tv(-0.03, 0.03, z1 - 0.5, z1, 13)


def _wealthy_skin(S, d, z0, z1, kind, style, variant, upper):
    m = Mats(d)
    pl = -W
    if style == "int":
        fb(S, "-y", pl, -0.5, 0.5, z0, z0 + 0.86, -0.01, 0.012, m.int_timber,
           tone=lambda U, Z, D: (hsh(np.floor((U + 0.5) / 0.25)) - 0.5) * 0.1 - 0.12 * ((((U + 0.5) / 0.25) % 1) < 0.08))
        fb(S, "-y", pl, -0.5, 0.5, z0 + 0.86, z0 + 0.92, -0.01, 0.02, m.int_timber, tone=0.05)
        return
    if not upper:
        ashlar(S, m.stone, m.mortar, "-y", pl, -0.5, 0.5, z0, z1, rowh=0.2, bw=1.0 / 3, seed=7, rust=variant == 1, proud=0.2)
        fb(S, "-y", pl, -0.5, 0.5, z0, z0 + 0.2, -0.02, 0.028, m.stone_dark, tone=mottle(3, amp=1.4))
        fb(S, "-y", pl, -0.5, 0.5, z0 + 0.2, z0 + 0.23, -0.02, 0.012, m.stone_dark, tone=0.1)
        fb(S, "-y", pl, -0.5, 0.5, z1 - 0.14, z1, -0.02, 0.04, m.stone_trim,
           tone=lambda U, Z, D: 0.05 - 0.16 * (Z < z1 - 0.11) + (hsh(np.floor((U + 0.5) * 3)) - 0.5) * 0.08)
        if variant == 2 and kind == "plain":
            fb(S, "-y", pl, -0.08, 0.08, z0 + 0.23, z1 - 0.14, -0.02, 0.04, m.stone_trim, tone=mottle(5))
            fb(S, "-y", pl, -0.1, 0.1, z1 - 0.26, z1 - 0.14, -0.02, 0.06, m.stone_trim, tone=lambda U, Z, D: 0.06 - 0.1 * (Z < z1 - 0.22))
    else:
        fb(S, "-y", pl, -0.5, 0.5, z0, z0 + 0.1, -0.02, 0.03, m.stone_trim, tone=lambda U, Z, D: 0.04 - 0.1 * (Z < z0 + 0.03))
        fb(S, "-y", pl, -0.5, 0.5, z1 - 0.11, z1, -0.02, 0.05, m.stone_trim, tone=lambda U, Z, D: 0.06 - 0.12 * (Z < z1 - 0.08))
        fb(S, "-y", pl, -0.5, 0.5, z1 - 0.17, z1 - 0.11, -0.02, 0.03, m.stone_trim,
           fn=lambda U, Z, D: (((U + 0.5) * 12) % 1) < 0.5, tone=0.0)


def wall(d, kind, style="ext", variant=0, upper=False):
    """Wall piece (L): kind plain / window / door / door_open; style ext (outside face), int (inside face), stub."""
    c = dims(d)
    m = Mats(d)
    z0 = 0.0 if upper else c["pl"]
    z1 = (c["top"] - c["pl"]) if upper else c["top"]
    S = _wall_scene(z1)
    inside = style == "int"
    if d == "wealthy" and not upper and not inside:
        body = m.stone
    else:
        body = m.int_plaster if inside else m.plaster
    box(S, -0.5, 0.5, -W, W, z0, z1, body,
        tone=lambda s: mottle(2 + variant, foot=None if upper else z0, amp=0.6 if inside else 1.0)(s.X, s.Z, None))
    wn = UPWIN[d] if upper else WIN[d]
    if d == "common":
        _common_frame(S, d, z0, z1, kind, style, variant, upper, wn)
    else:
        _wealthy_skin(S, d, z0, z1, kind, style, variant, upper)
    sur = "stone" if d == "wealthy" else "timber"
    if kind == "window":
        if d == "wealthy" and not inside:
            window(S, d, "-y", -W, 0.0, wn["z0"], wn["w"], wn["h"], wn["lights"], lit=True, surround="stone",
                   key=not upper, hood=upper, seed=11)
        else:
            window(S, d, "-y", -W, 0.0, wn["z0"], wn["w"], wn["h"], wn["lights"], lit=not inside, inside=inside,
                   surround="timber", seed=11)
    elif kind in ("door", "door_open"):
        dr = DOOR[d]
        door(S, d, "-y", -W, 0.0, z0, dr["w"], dr["h"], arch=dr["arch"], opened=kind == "door_open", inside=inside,
             surround=sur, steps=0 if (inside or style == "stub") else dr["steps"], pane=not inside, seed=13)
    if style == "stub":
        _cut(S, d, kind)
    return S


def _cut(S, d, kind):
    c = dims(d)
    stub = c["stub"]
    erase(S, sub(S, -3, 3, -3, 3, stub, 9.0))
    if kind == "door":
        dw = DOOR[d]["w"] / 2 + 0.01
        fb(S, "-y", -W, -dw, dw, c["pl"], stub, -0.3, 0.3, 0, cut=True)
        timber_v(S, M(d, "timber"), "-y", -W, -dw - 0.04, -dw, c["pl"], stub, seed=3)
        timber_v(S, M(d, "timber"), "-y", -W, dw, dw + 0.04, c["pl"], stub, seed=4)
    s = sub(S, -3, 3, -3, 3, stub - GV, stub)
    if s is not None:
        sel = S.occ[s.sl]
        S.mat[s.sl][sel] = M(d, "section")
        S.jit[s.sl][sel] = 0.0
        S.glow[s.sl] = False


def wall_shop(d, opened):
    c = dims(d)
    m = Mats(d)
    S = wall(d, "plain", variant=1 if d == "common" else 0)
    pl, w = c["pl"], 0.76
    z0, z1 = pl + 0.42, min(pl + 1.42, c["top"] - 0.2)
    op = _open_mask(0.0, z0, w, z1 - z0, False)
    fb(S, "-y", -W, -0.5, 0.5, z0 - 0.06, z1 + 0.06, -0.3, 0.3, 0, fn=op, cut=True)
    fr = m.timber if d == "common" else m.stone_trim
    fb(S, "-y", -W, -w / 2 - 0.05, w / 2 + 0.05, z0 - 0.05, z1 + 0.06, -0.05, 0.035, fr,
       fn=lambda U, Z, D: ~op(U, Z, D), tone=grain_v(3) if d == "common" else mottle(4))
    if opened:
        fb(S, "-y", -W, -w / 2, w / 2, z0, z1, -2 * W - GV, -0.05, 0, fn=op, cut=True)
        fb(S, "-y", -W, -w / 2, w / 2, z0, z1, -2 * W - 2 * GV, -2 * W, m.section, tone=0.0, glow=True)
        fb(S, "-y", -W, -w / 2 - 0.03, w / 2 + 0.03, z0 - 0.05, z0, -2 * W, 0.24, m.deck, tone=grain_h(5))
        goods = [m.goods_red, m.goods_ochre, m.goods_cream] if d == "common" else [m.goods_cream, m.goods_blue, m.goods_red]

        def gfn(U, Z, D):
            k = np.floor((U + w / 2) / 0.11)
            hh = 0.05 + 0.08 * hsh(k, 3)
            return (Z < z0 + hh) & (hsh(k, 7) > 0.15) & (np.abs(((U + w / 2) % 0.11) - 0.055) < 0.045)
        for gi, gm in enumerate(goods):
            fb(S, "-y", -W, -w / 2 + 0.02, w / 2 - 0.02, z0, z0 + 0.14, 0.02, 0.2, gm,
               fn=lambda U, Z, D, gi=gi: gfn(U, Z, D) & (np.floor(hsh(np.floor((U + w / 2) / 0.11), 11) * 3) == gi),
               tone=lambda U, Z, D: (hsh(np.floor(U / 0.03), np.floor(D / 0.03)) - 0.5) * 0.2)
        fb(S, "-y", -W, -w / 2 - 0.03, w / 2 + 0.03, z1, z1 + 0.25, 0.0, 0.42, m.deck,
           fn=lambda U, Z, D: np.abs((Z - z1 - 0.2) + D * 0.42) < 0.018, tone=grain_h(6))
    else:
        fb(S, "-y", -W, -w / 2, w / 2, z0, z1, -0.03, 0.0, m.door,
           tone=lambda U, Z, D: (hsh(np.floor((U + w / 2) / 0.095)) - 0.5) * 0.2 - 0.3 * ((((U + w / 2) / 0.095) % 1) < 0.14))
        fb(S, "-y", -W, -w / 2, w / 2, (z0 + z1) / 2 - 0.025, (z0 + z1) / 2 + 0.025, 0.0, 0.02, m.iron, tone=0.0)
    return S


def wall_cart_door(d):
    c = dims(d)
    m = Mats(d)
    S = wall(d, "plain", variant=1 if d == "common" else 0)
    w, h = 0.86, min(1.62, c["top"] - c["pl"] - 0.2)
    z0 = c["pl"]
    op = _open_mask(0.0, z0, w, h, False)
    fb(S, "-y", -W, -w / 2, w / 2, z0, z0 + h, -0.1, 0.3, 0, fn=op, cut=True)
    fb(S, "-y", -W, -w / 2, w / 2, z0, z0 + h, -0.13, -0.1, m.door,
       tone=lambda U, Z, D: (hsh(np.floor((U + w / 2) / 0.107)) - 0.5) * 0.2 - 0.35 * ((((U + w / 2) / 0.107) % 1) < 0.12))
    fb(S, "-y", -W, -GV, GV, z0, z0 + h, -0.13, -0.09, m.section, tone=0.0)
    for zz in (z0 + 0.2, z0 + h - 0.25):
        fb(S, "-y", -W, -w / 2 + 0.03, w / 2 - 0.03, zz, zz + 0.04, -0.1, -0.085, m.iron, tone=0.0)
    for (ua, ub) in ((-w / 2, -0.02), (0.02, w / 2)):
        brace(S, m.door, "-y", -W, ua + 0.04, z0 + 0.25, ub - 0.04, z0 + h - 0.27, wd=0.06, d0=-0.1, d1=-0.085, seed=5)
    fr = m.timber if d == "common" else m.stone_trim
    fb(S, "-y", -W, -w / 2 - 0.06, w / 2 + 0.06, z0, z0 + h + 0.07, -0.1, 0.035, fr, fn=lambda U, Z, D: ~op(U, Z, D),
       tone=grain_v(2) if d == "common" else mottle(2))
    return S


def post(d):
    c = dims(d)
    m = Mats(d)
    r = POST_R[d]
    S = Vox(-0.3, 0.3, -0.3, 0.3, c["top"] + 0.1)
    z0, z1 = c["pl"], c["top"]
    if d == "common":
        s = sub(S, -r, r, -r, r, z0, z1)
        ch = (np.abs(s.X) > r - 1.5 * GV) & (np.abs(s.Y) > r - 1.5 * GV)      # chamfered arris
        put(S, s, ~ch, m.timber, tone=(hsh(np.floor((s.X - s.Y) / 0.02)) - 0.5) * 0.16 - 0.02
            + (hsh(np.floor(s.Z / 0.3)) - 0.5) * 0.05)
        box(S, -r - GV, r + GV, -r - GV, r + GV, z1 - 0.085, z1, m.timber, tone=-0.04)
    else:
        rowh, lng, sht = 0.2, 0.16, 0.118
        k = 0
        z = z0
        while z < z1 - 1e-6:
            za, zb = z, min(z + rowh, z1)
            ex, ey = (lng, sht) if k % 2 == 0 else (sht, lng)
            s = sub(S, -max(r, ex), max(r, ex), -max(r, ey), max(r, ey), za + GV, zb)
            if s is not None:
                inq = ((np.abs(s.X) <= ex) & (np.abs(s.Y) <= r)) | ((np.abs(s.X) <= r) & (np.abs(s.Y) <= ey))
                put(S, s, inq, m.stone_trim, tone=(hsh(k, 3) - 0.5) * 0.12 - 0.05)
            s = sub(S, -r + GV, r - GV, -r + GV, r - GV, za, za + GV)
            put(S, s, True, m.mortar, tone=0.0)
            z += rowh
            k += 1
    return S


def plinth_edge(d, corner=False):
    c = dims(d)
    m = Mats(d)
    t = 3 * DV
    S = Vox(-0.5, 0.5, -0.3, 0.3, c["pl"] + 0.2) if not corner else Vox(-0.3, 0.3, -0.3, 0.3, c["pl"] + 0.2)
    pl = c["pl"]
    x0, x1 = (-0.5, 0.5) if not corner else (-t, t)
    s = sub(S, x0, x1, -t, t, 0.0, pl)
    bev = 0.05
    dfront = np.minimum(s.Y + t, t - s.Y) if not corner else np.minimum(np.minimum(s.Y + t, t - s.Y), np.minimum(s.X + t, t - s.X))
    keep = (s.Z < pl - bev) | (dfront > (s.Z - (pl - bev)) * 0.8)
    rowh = pl / 2.0
    r = np.floor(s.Z / rowh)
    bw = 0.25 if d == "common" else 1.0 / 3
    uu = s.X + (r % 2) * bw / 2
    b = np.mod(np.floor(uu / bw), round(1 / bw))
    joint = ((s.Z - r * rowh) < GV) | ((uu % bw) < GV)
    frontskin = dfront < GV * 1.5
    mm = np.where(joint & frontskin, m.mortar, np.where(d == "wealthy", m.stone_dark, m.stone))
    keep = keep & ~(joint & (dfront < GV))
    put(S, s, keep, mm, tone=(hsh(r, b, 5) - 0.5) * 0.2 - 0.06 * (s.Z < 0.05))
    return S


# --- porches, steps, balconies, lean-tos, bays ---------------------------------------------------------------
STYLE = {"common": dict(cs=0.09, sw=1.0 / 8, lip=0.04, var=0.2, butt=0.12, crest=False, seed=4),
         "wealthy": dict(cs=0.075, sw=0.1, lip=0.032, var=0.15, butt=0.1, crest=True, seed=6)}


def shed_spec(d, x0, x1, y0, y1, zlow, zhigh, high="+y", T=0.1, verge=(), seed=1):
    return dict(kind="shed", x0=x0, x1=x1, y0=y0, y1=y1, zlow=zlow, zhigh=zhigh, high=high, T=T, verge=verge,
                seed=seed, d=d)


def porch_roof(d, zhigh=None, depth=0.95, posts=True):
    c = dims(d)
    m = Mats(d)
    zh = zhigh if zhigh is not None else c["top"] - 0.05
    zl = zh - depth * 0.55
    yf = -W - depth
    S = Vox(-0.5, 0.5, yf - 0.06, W, zh + 0.3)
    paint_roofs(S, [shed_spec(d, -0.5, 0.5, yf, -W, zl, zh, seed=11)])
    yp = yf + 0.07
    if posts:
        pr = 0.04
        if d == "wealthy":
            s = sub(S, -0.44 - 0.05, -0.44 + 0.05, yp - 0.05, yp + 0.05, 0.0, zl)
            rr = np.maximum(np.abs(s.X + 0.44), np.abs(s.Y - yp))
            cap = (s.Z < 0.12) | (s.Z > zl - 0.1)
            put(S, s, (rr < pr) | (cap & (rr < pr + 0.015)), m.stone_trim,
                tone=0.04 - 0.08 * (np.abs(s.X + 0.44) > pr - GV))
        else:
            s = sub(S, -0.44 - pr, -0.44 + pr, yp - pr, yp + pr, 0.0, zl)
            put(S, s, True, m.timber, tone=(hsh(np.floor((s.X + s.Y) / 0.02)) - 0.5) * 0.16)
            box(S, -0.46, -0.42, yp - 0.05, yp + 0.05, 0.0, 0.06, m.stone, tone=0.0)
            # knee braces to the beam and toward the wall
            for (ua, ub) in ((-0.44, -0.2),):
                brace(S, m.timber, "-y", yp, ua, zl - 0.33, ub, zl - 0.11, wd=0.045, d0=-0.02, d1=0.02, seed=7)
    box(S, -0.5, 0.5, yf + 0.04, yf + 0.11, zl - 0.12, zl - 0.02, m.timber,
        tone=lambda s: (hsh(np.floor(s.Z / 0.02)) - 0.5) * 0.16)
    box(S, -0.5, 0.5, -W - GV * 2, -W, zh - 0.08, zh - 0.01, m.timber, tone=-0.02)
    return S


def porch_long(d, n, depth=1.0):
    c = dims(d)
    m = Mats(d)
    zh = c["top"] - 0.05
    zl = zh - depth * 0.5
    x0, x1 = -0.5, n - 0.5
    yf = -W - depth
    S = Vox(x0, x1, yf - 0.1, W, zh + 0.35)
    paint_roofs(S, [shed_spec(d, x0, x1, yf, -W, zl, zh, seed=11 + n)])
    yp = yf + 0.07
    for k in range(n + 1):
        u = min(max(-0.5 + k, -0.44), n - 0.56)
        if d == "wealthy":
            s = sub(S, u - 0.06, u + 0.06, yp - 0.06, yp + 0.06, 0.0, zl)
            rr = np.maximum(np.abs(s.X - u), np.abs(s.Y - yp))
            cap = (s.Z < 0.12) | (s.Z > zl - 0.1)
            put(S, s, (rr < 0.045) | (cap & (rr < 0.06)), m.stone_trim, tone=0.03 - 0.08 * (np.abs(s.X - u) > 0.045 - GV))
        else:
            box(S, u - 0.04, u + 0.04, yp - 0.04, yp + 0.04, 0.0, zl, m.timber,
                tone=lambda s: (hsh(np.floor((s.X + s.Y) / 0.02)) - 0.5) * 0.16)
            for sg in (-1, 1):
                ua, ub = u, u + sg * 0.22
                if x0 <= min(ua, ub) - 0.05 and max(ua, ub) + 0.05 <= x1:
                    brace(S, m.timber, "-y", yp, ua, zl - 0.32, ub, zl - 0.11, wd=0.045, d0=-0.02, d1=0.02, seed=7 + k)
    box(S, x0, x1, yf + 0.04, yf + 0.11, zl - 0.12, zl - 0.02, m.timber, tone=lambda s: (hsh(np.floor(s.Z / 0.02)) - 0.5) * 0.16)
    _flags(S, d, x0, x1, yf, -W, max(c["pl"] - GV, 3 * GV))
    return S


def _flags(S, d, x0, x1, y0, y1, z1, seed=3):
    """Stone-flagged platform (porch floors): flags 0.25 x 0.33 with recessed joints, a pale kerb at the front."""
    m = Mats(d)
    s = sub(S, x0, x1, y0, y1, 0.0, z1)
    if s is None:
        return
    fx, fy = 0.25, 1.0 / 3
    ry = np.floor((s.Y - y0) / fy)
    xx = s.X + (ry % 2) * fx / 2
    joint = (((xx % fx) < GV) | (((s.Y - y0) % fy) < GV)) & (s.Z > z1 - GV)
    kerb = (s.Y - y0) < 0.06
    tone = (hsh(np.floor(xx / fx), ry, seed) - 0.5) * 0.16 + np.where(kerb, 0.08, 0.0) - 0.08 * (s.Z < z1 - 0.06)
    put(S, s, ~joint, np.where(kerb, m.step, m.stone), tone=tone)


def porch_floor(d):
    c = dims(d)
    S = Vox(-0.5, 0.5, -0.5, 0.5, c["pl"] + 0.1)
    _flags(S, d, -0.5, 0.5, -0.5, 0.5, c["pl"])
    return S


def porch_steps(d):
    c = dims(d)
    m = Mats(d)
    pl = c["pl"]
    n = max(1, int(round(pl / 0.12)))
    S = Vox(-0.5, 0.5, -W - 0.15 * n - 0.05, W, pl + 0.1)
    for k in range(n):
        z1 = pl * (n - k) / n
        y0 = -W - 0.14 * (k + 1)
        s = sub(S, -0.4, 0.4, y0, -W, 0.0, z1)
        bid = np.floor((s.X + 0.4) / 0.27)
        nose = (s.Y < y0 + 0.03) & (s.Z > z1 - 0.03)
        put(S, s, True, m.step, tone=(hsh(bid, k, 2) - 0.5) * 0.14 + np.where(nose, 0.1, 0.0) - 0.08 * (s.Z < z1 - 0.04))
    return S


def balcony(d):
    c = dims(d)
    m = Mats(d)
    T = c["top"]
    y0 = -W - 0.45
    S = Vox(-0.5, 0.5, y0 - 0.04, W, T + 0.6)
    if d == "wealthy":
        box(S, -0.48, 0.48, y0, -W, T - 0.09, T, m.stone_trim, tone=lambda s: 0.05 - 0.12 * (s.Z < T - 0.06))
        for u in (-0.34, 0.34):
            s = sub(S, u - 0.04, u + 0.04, y0 + 0.02, -W, T - 0.36, T - 0.09)
            put(S, s, (-W - s.Y) <= (s.Z - (T - 0.38)) * 1.3, m.stone_trim, tone=0.0)
        for k in range(13):
            u = -0.45 + k * 0.075
            box(S, u - 0.008, u + 0.008, y0 + 0.02, y0 + 0.035, T, T + 0.38, m.iron, tone=0.0, noise=0.0)
        box(S, -0.48, 0.48, y0 + 0.01, y0 + 0.045, T + 0.37, T + 0.41, m.iron, tone=0.05)
        box(S, -0.48, 0.48, y0 + 0.01, y0 + 0.045, T + 0.05, T + 0.07, m.iron, tone=0.0)
        return S
    box(S, -0.47, 0.47, y0, -W, T - 0.05, T, m.deck, tone=lambda s: (hsh(np.floor(s.X / 0.1)) - 0.5) * 0.18)
    for u in (-0.36, 0.36):
        s = sub(S, u - 0.03, u + 0.03, y0, -W, T - 0.45, T - 0.05)
        put(S, s, (-W - s.Y) <= (s.Z - (T - 0.45)) * 1.1, m.timber, tone=grain_h(2)(s.X, s.Z, None))
    for k in range(9):
        u = -0.42 + k * 0.105
        s = sub(S, u - 0.022, u + 0.022, y0 + 0.01, y0 + 0.05, T, T + 0.36)
        put(S, s, np.abs(s.X - u) < 0.022 - 0.008 * np.abs(np.sin((s.Z - T) * 18)), m.timber, tone=-0.02)
    box(S, -0.47, 0.47, y0, y0 + 0.06, T + 0.36, T + 0.42, m.timber, tone=0.02)
    for x0_ in (-0.47, 0.43):
        box(S, x0_, x0_ + 0.04, y0, -W, T + 0.36, T + 0.42, m.timber, tone=0.02)
    return S


def lean_post(d):
    c = dims(d)
    m = Mats(d)
    S = Vox(-0.15, 0.15, -0.15, 0.15, c["top"])
    s = sub(S, -0.045, 0.045, -0.045, 0.045, 0.0, c["top"] * 0.62)
    put(S, s, True, m.timber, tone=(hsh(np.floor((s.X + s.Y) / 0.02)) - 0.5) * 0.16)
    box(S, -0.06, 0.06, -0.06, 0.06, 0.0, 0.06, m.stone, tone=0.0)
    return S


def lean_to(d, n, forge=False, depth=1.4):
    c = dims(d)
    m = Mats(d)
    zh = c["top"] - 0.25
    zl = zh - depth * 0.32
    x0, x1 = -0.5, n - 0.5
    yf = -W - depth
    S = Vox(x0, x1, yf - 0.15, W, max(zh + 0.45, 2.6))
    paint_roofs(S, [shed_spec(d, x0, x1, yf, -W, zl, zh, T=0.12, seed=21 + n)])
    for u in (-0.42, (n - 1) / 2.0, n - 0.58):
        box(S, u - 0.06, u + 0.06, yf + 0.02, yf + 0.14, 0.0, zl, m.timber,
            tone=lambda s: (hsh(np.floor((s.X + s.Y) / 0.02)) - 0.5) * 0.16)
    box(S, x0, x1, yf + 0.02, yf + 0.15, zl - 0.12, zl, m.timber, tone=lambda s: (hsh(np.floor(s.Z / 0.02)) - 0.5) * 0.16)
    s = sub(S, -0.5, n - 0.5, yf, -W, 0.0, 2 * GV)
    put(S, s, True, np.where(hsh(s.gx, s.gy, 4) > 0.6, m.stone_dark, m.coal), tone=(hsh(s.gx, s.gy) - 0.5) * 0.2)
    if forge:
        fy = -W - 0.42
        box(S, -0.34, 0.34, fy - 0.3, -W, 0.0, 0.62, m.stone, tone=lambda s: (hsh(np.floor(s.X / 0.17), np.floor(s.Z / 0.12)) - 0.5) * 0.2)
        s = sub(S, -0.26, 0.26, fy - 0.22, -W - 0.02, 0.62, 0.7)
        put(S, s, True, np.where(hsh(s.gx, s.gy) > 0.45, m.ember, m.coal), tone=(hsh(s.gx, s.gy, 2) - 0.5) * 0.3,
            glow=hsh(s.gx, s.gy) > 0.45)
        box(S, -0.3, 0.3, -W - 0.2, -W, 0.7, 1.7, m.stone_dark, tone=lambda s: (hsh(np.floor(s.Z / 0.12), np.floor(s.X / 0.15)) - 0.5) * 0.18)
        ax = min(1.05, n - 1.0)
        ay = yf + 0.55
        box(S, ax - 0.08, ax + 0.08, ay - 0.05, ay + 0.05, 0.0, 0.32, m.deck, tone=-0.05)
        box(S, ax - 0.16, ax + 0.14, ay - 0.06, ay + 0.06, 0.32, 0.42, m.iron, tone=0.1)
        hx = n - 1.0 if n > 2 else 1.0
        s = sub(S, hx - 0.3, hx + 0.3, -W - 0.75, -W - 0.15, 0.0, 0.3)
        put(S, s, np.hypot(s.X - hx, (s.Y + W + 0.45) * 1.2) < 0.3 - s.Z, m.coal, tone=(hsh(s.gx, s.gy, s.gz) - 0.5) * 0.3)
    return S


def shop_bay(d):
    c = dims(d)
    m = Mats(d)
    pl = c["pl"]
    if d == "wealthy":   # glazed bow bay on a stone base, with its own lead-and-slate roof
        S = wall(d, "plain", variant=0)
        proj = 0.34
        z0, z1 = pl + 0.55, min(pl + 1.9, c["top"] - 0.35)
        u0, u1 = -0.4, 0.4
        S2 = S
        box(S2, u0, u1, -W - proj, -W, 0.0, z0, m.stone, tone=lambda s: (hsh(np.floor(s.X / 0.2), np.floor(s.Z / 0.18)) - 0.5) * 0.18)
        box(S2, u0 - 0.02, u1 + 0.02, -W - proj - 0.02, -W, z0 - 0.06, z0, m.stone_trim, tone=0.06)
        fb(S2, "-y", -W, u0, u1, z0, z1, -2 * W - GV, 0.3, 0, cut=True)
        fb(S2, "-y", -W, u0, u1, z0, z1, -2 * W - 2 * GV, -2 * W, m.section, tone=0.0, glow=True)
        fp = -W - proj
        box(S2, u0, u1, fp, fp + 0.03, z0, z1, m.glass, tone=0.0, glow=True, noise=0.0)
        box(S2, u1 - 0.03, u1, fp, -W, z0, z1, m.glass, tone=0.0, glow=True, noise=0.0)
        box(S2, u0, u0 + 0.03, fp, -W, z0, z1, m.glass, tone=0.0, glow=True, noise=0.0)
        for k in range(5):
            u = u0 + 0.01 + k * (u1 - u0 - 0.02) / 4
            box(S2, u - 0.012, u + 0.012, fp - 0.01, fp + 0.03, z0, z1, m.sash, tone=0.0)
        for zz in (z0 + (z1 - z0) * 0.66,):
            box(S2, u0, u1, fp - 0.01, fp + 0.03, zz - 0.012, zz + 0.012, m.sash, tone=0.0)
            box(S2, u1 - 0.04, u1 + 0.005, fp, -W, zz - 0.012, zz + 0.012, m.sash, tone=0.0)
        for gi, gm in enumerate((m.goods_cream, m.goods_blue, m.goods_red)):
            s = sub(S2, u0 + 0.05, u1 - 0.05, fp + 0.05, -W - 0.05, z0, z0 + 0.16)
            k = np.floor((s.X - u0) / 0.1)
            put(S2, s, (np.floor(hsh(k, 4) * 3) == gi) & (s.Z < z0 + 0.05 + 0.1 * hsh(k, 8)), gm, tone=0.0)
        box(S2, u0 - 0.03, u1 + 0.03, fp - 0.03, -W, z1, z1 + 0.07, m.stone_trim, tone=lambda s: 0.05 - 0.12 * (s.Z < z1 + 0.02))
        paint_roofs(S2, [shed_spec(d, u0 - 0.04, u1 + 0.04, fp - 0.05, -W, z1 + 0.07, z1 + 0.07 + (proj + 0.05) * 0.6,
                                   T=0.06, verge=("x0", "x1"), seed=31)])
        return S2
    S = wall(d, "plain", variant=1)
    z0, z1 = pl + 0.55, min(pl + 1.5, c["top"] - 0.2)
    w = 0.76
    op = _open_mask(0.0, z0, w, z1 - z0, False)
    fb(S, "-y", -W, -0.5, 0.5, z0, z1, -2 * W - GV, 0.3, 0, fn=op, cut=True)
    fb(S, "-y", -W, -w / 2, w / 2, z0, z1, -2 * W - 2 * GV, -2 * W, m.section, tone=0.0, glow=True)
    fb(S, "-y", -W, -w / 2 - 0.05, w / 2 + 0.05, z0 - 0.04, z1 + 0.05, -0.05, 0.035, m.timber,
       fn=lambda U, Z, D: ~op(U, Z, D), tone=grain_v(3))
    fb(S, "-y", -W, -w / 2 - 0.04, w / 2 + 0.04, z0 - 0.05, z0, -2 * W, 0.3, m.deck, tone=grain_h(4))
    fb(S, "-y", -W, -w / 2 - 0.02, -w / 2 + 0.02, 0.0, z0 - 0.05, 0.24, 0.28, m.timber, tone=-0.02)
    fb(S, "-y", -W, w / 2 - 0.02, w / 2 + 0.02, 0.0, z0 - 0.05, 0.24, 0.28, m.timber, tone=-0.02)
    for gi, gm in enumerate((m.goods_red, m.goods_ochre, m.goods_cream)):
        fb(S, "-y", -W, -w / 2 + 0.03, w / 2 - 0.03, z0, z0 + 0.15, 0.03, 0.27, gm,
           fn=lambda U, Z, D, gi=gi: (np.floor(hsh(np.floor((U + 1) / 0.09), 4) * 3) == gi)
           & (Z < z0 + 0.04 + 0.1 * hsh(np.floor((U + 1) / 0.09), 8)) & (np.abs(((U + 1) % 0.09) - 0.045) < 0.038),
           tone=lambda U, Z, D: (hsh(np.floor(U / 0.03), np.floor(D / 0.03)) - 0.5) * 0.2)
    paint_roofs(S, [shed_spec(d, -w / 2 - 0.08, w / 2 + 0.08, -W - 0.36, -W, z1 + 0.06, z1 + 0.28, T=0.06,
                              verge=("x0", "x1"), seed=33)])
    for sg in (-1, 1):
        brace(S, m.timber, "+x" if sg > 0 else "-x", sg * (w / 2 + 0.05), -W - 0.3, z1 - 0.12, -W - 0.02, z1 + 0.1,
              wd=0.035, d0=-0.03, d1=0.0, seed=9)
    return S


def jetty(d):
    c = dims(d)
    m = Mats(d)
    T = c["top"]
    S = Vox(-0.5, 0.5, -W - 0.42, W, T + 0.3)
    fb(S, "-y", -W, -0.5, 0.5, T - 0.14, T, 0.0, 0.28, m.timber, tone=lambda U, Z, D: grain_h(3)(U, Z, D) + 0.04 * (Z > T - 0.03))
    fb(S, "-y", -W, -0.5, 0.5, T - 0.09, T, 0.28, 0.35, m.timber,
       fn=lambda U, Z, D: (((U + 0.5) / 0.25) % 1) < 0.34, tone=lambda U, Z, D: 0.06 - 0.1 * (D > 0.33))
    for uc in (-0.32, 0.32):
        fb(S, "-y", -W, uc - 0.03, uc + 0.03, T - 0.62, T - 0.14, 0.0, 0.28, m.timber,
           fn=lambda U, Z, D: D <= 0.28 * np.sqrt(np.clip((Z - (T - 0.62)) / 0.48, 0, 1)), tone=grain_v(5))
    return S


def jetty_joists(d):
    c = dims(d)
    m = Mats(d)
    T = c["top"]
    S = Vox(-0.5, 0.5, -W - 0.4, W, T + 0.1)
    fb(S, "-y", -W, -0.5, 0.5, T - 0.08, T, 0.0, 0.3, m.timber,
       fn=lambda U, Z, D: (((U + 0.5) / 0.25) % 1) < 0.36, tone=lambda U, Z, D: (hsh(np.floor((U + 0.5) / 0.25)) - 0.5) * 0.14 + 0.05 * (D > 0.27))
    return S


def passage_arch(d):
    c = dims(d)
    m = Mats(d)
    S = wall(d, "plain", variant=1 if d == "common" else 0)
    w, h = 0.7, min(1.9, c["top"] - 0.3)
    z0 = 0.0
    op = _open_mask(0.0, z0, w, h, True)
    fb(S, "-y", -W, -0.5, 0.5, z0, z0 + h, -2 * W - GV, 0.3, 0, fn=op, cut=True)
    rw = 0.12
    ring = _open_mask(0.0, z0, w + 2 * rw, h + rw, True)
    zt = z0 + h - w / 2
    vous = lambda U, Z, D: (hsh(np.floor(np.arctan2(Z - zt, U) / 0.21), 3) - 0.5) * 0.2 - 0.12 * (np.hypot(U, Z - zt) > w / 2 + rw - GV * 1.5)  # noqa: E731
    stone = m.stone if d == "common" else m.stone_trim
    fb(S, "-y", -W, -w / 2 - rw, w / 2 + rw, z0, z0 + h + rw, -2 * W, 0.03, stone,
       fn=lambda U, Z, D: ring(U, Z, D) & ~op(U, Z, D) & ((Z > zt) | (np.abs(U) > w / 2)), tone=vous)
    fb(S, "-y", -W, -0.05, 0.05, z0 + h - 0.03, z0 + h + rw + 0.03, -0.02, 0.05, stone, tone=0.06)
    return S


def passage_floor(d):
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.2)
    m = Mats(d)
    s = sub(S, -0.5, 0.5, -0.5, 0.5, 0.0, 0.08)
    cw = 1.0 / 9
    r = np.floor((s.Y + 0.5) / cw)
    xx = s.X + 0.5 + (r % 2) * cw / 2
    cx = (xx % cw) / cw - 0.5
    cy = ((s.Y + 0.5) % cw) / cw - 0.5
    dome = 0.045 + 0.035 * np.sqrt(np.clip(1 - (cx * cx + cy * cy) * 3.2, 0, 1))
    stone = s.Z < dome
    put(S, s, stone, m.cobble, tone=(hsh(np.floor(xx / cw), r, 7) - 0.5) * 0.22)
    put(S, s, (~stone) & (s.Z < 0.04), m.cobble_joint, tone=0.0)
    return S


# ==============================================================================================================
# Roofs: heightfield specs -> layered slate (courses with butt lips, staggered slates with gaps, lead ridges)
# ==============================================================================================================
def gable_spec(d, x0, x1, y0, y1, zeave, slope, ridge="y", rc=None, hw=None, T=0.18, hip=None, verge=(), seed=4):
    if rc is None:
        rc = (x0 + x1) / 2 if ridge == "y" else (y0 + y1) / 2
        hw = (x1 - x0) / 2 if ridge == "y" else (y1 - y0) / 2
    return dict(kind="gable", x0=x0, x1=x1, y0=y0, y1=y1, zeave=zeave, slope=slope, ridge=ridge, rc=rc, hw=hw, T=T,
                hip=hip, verge=verge, seed=seed, d=d)


def _spec_fields(sp, X, Y):
    valid = (X >= sp["x0"] - 1e-6) & (X <= sp["x1"] + 1e-6) & (Y >= sp["y0"] - 1e-6) & (Y <= sp["y1"] + 1e-6)
    line = np.zeros(valid.shape, bool)
    if sp["kind"] == "gable":
        sl = sp["slope"]
        k = math.sqrt(1 + sl * sl)
        if sp["ridge"] == "y":
            a, along, across = np.abs(X - sp["rc"]) + 0 * Y, Y + 0 * X, X + 0 * Y
        else:
            a, along, across = np.abs(Y - sp["rc"]) + 0 * X, X + 0 * Y, Y + 0 * X
        hw = sp["hw"]
        h = sp["zeave"] + (hw - a) * sl
        s, ed = a * k, hw - a
        if sp.get("hip") is not None:
            e0, sg = sp["hip"]
            dend = (along - e0) * sg
            he = sp["zeave"] + dend * sl
            facet = he < h
            line = np.abs(he - h) < 0.05 * sl
            h = np.minimum(h, he)
            s = np.where(facet, (hw - dend) * k, s)
            along = np.where(facet, across + 50.0, along)
            ed = np.where(facet, dend, ed)
    else:
        hi = sp["high"]
        if hi in ("+y", "-y"):
            L = sp["y1"] - sp["y0"]
            f = (Y - sp["y0"]) / L + 0 * X
            if hi == "-y":
                f = 1 - f
            along = X + 0 * Y
        else:
            L = sp["x1"] - sp["x0"]
            f = (X - sp["x0"]) / L + 0 * Y
            if hi == "-x":
                f = 1 - f
            along = Y + 0 * X
        sl = (sp["zhigh"] - sp["zlow"]) / L
        h = sp["zlow"] + f * (sp["zhigh"] - sp["zlow"])
        s = (1 - f) * L * math.sqrt(1 + sl * sl) + 0.2      # no ridge roll on a shed's high edge
        ed = f * L
    return np.where(valid, h, -np.inf), s, along, ed, line, valid


def _courses(sp, s, along, ed, line):
    st = STYLE[sp["d"]]
    cs, sw, lip = st["cs"], st["sw"], st["lip"]
    N = int(round(1.0 / sw))
    sd = sp["seed"]
    k = np.floor(s / cs)
    fr = s / cs - k
    a_ = along / sw + (k % 2) * 0.5 + (hsh(k, sd) - 0.5) * 0.24
    sid = np.floor(a_)
    sidm = np.mod(sid, N)
    gap = (a_ - sid) < (GV * 1.05 / sw)
    rr = hsh(sidm, k, sd)
    dh = lip * fr - gap * lip * 0.8 + (rr - 0.5) * 0.008
    tone = (rr - 0.5) * st["var"] + np.where(rr > 0.94, 0.18, 0.0) - np.where(rr < 0.05, 0.14, 0.0) \
        + np.where(fr > 0.8, st["butt"], 0.0) - gap * 0.12
    mat = np.full(s.shape, M(sp["d"], "slate"), np.int16)
    rw = 0.062
    rcap = (s < rw) if sp["kind"] == "gable" else np.zeros(s.shape, bool)
    roll = 0.026 + 0.03 * np.sqrt(np.clip(1 - (s / rw) ** 2, 0, 1))
    if st["crest"]:
        roll = roll + np.where((((along * 8) % 1) < 0.35) & (s < 0.03), 0.035, 0.0)
    dh = np.where(rcap, roll, dh)
    dh = np.where(line, np.maximum(dh, 0.03), dh)
    lead = rcap | line
    mat = np.where(lead, M(sp["d"], "lead"), mat)
    tone = np.where(lead, (hsh(np.floor(along / 0.33), 3) - 0.5) * 0.06 + 0.04, tone)
    return mat, tone.astype(np.float32), dh.astype(np.float32)


def paint_roofs(S, specs):
    """Union of the specs' heightfields (highest wins: valleys, cross gables, dormers), slate courses on top,
    lead in the creases, timber fascia under the eaves and barge boards on the verges. Sets S.roofh (surface) and
    S.rbot (slab underside)."""
    nx, ny, nz = S.n
    X = (S.org[0] + (np.arange(nx) + 0.5) * GV)[:, None]
    Y = (S.org[1] + (np.arange(ny) + 0.5) * GV)[None, :]
    F = [_spec_fields(sp, X, Y) for sp in specs]
    H = np.stack([f[0] for f in F])
    owner = H.argmax(0)
    top = H.max(0)
    fin = np.isfinite(top)
    mat = np.zeros((nx, ny), np.int16)
    tone = np.zeros((nx, ny), np.float32)
    dh = np.zeros((nx, ny), np.float32)
    T = np.zeros((nx, ny), np.float32)
    fas = np.zeros((nx, ny), bool)
    barge = np.zeros((nx, ny), bool)
    for i, sp in enumerate(specs):
        own = (owner == i) & fin
        if not own.any():
            continue
        h, s, along, ed, line, _v = F[i]
        m2, t2, d2 = _courses(sp, s, along, ed, line)
        mat = np.where(own, m2, mat)
        tone = np.where(own, t2, tone)
        dh = np.where(own, d2, dh)
        T = np.where(own, sp["T"], T)
        fas |= own & (ed < 0.035)
        for e in sp.get("verge", ()):
            dist = {"x0": X - sp["x0"], "x1": sp["x1"] - X, "y0": Y - sp["y0"], "y1": sp["y1"] - Y}[e] + 0 * X + 0 * Y
            barge |= own & (dist < 0.045)
    top2 = np.where(fin, top + dh, -np.inf)
    if len(specs) > 1:   # creases between roof planes: lead flashing, pits filled to the lowest neighbour
        Pw = np.pad(owner, 1, mode="edge")
        Fn = np.pad(fin, 1)
        crease = np.zeros(owner.shape, bool)
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            o2 = Pw[1 + ddx:Pw.shape[0] - 1 + ddx, 1 + ddy:Pw.shape[1] - 1 + ddy]
            f2 = Fn[1 + ddx:Fn.shape[0] - 1 + ddx, 1 + ddy:Fn.shape[1] - 1 + ddy]
            crease |= (o2 != owner) & f2
        crease &= fin
        for _ in range(2):
            Hp = np.pad(np.where(fin, top2, np.inf), 1, constant_values=np.inf)
            nmin = np.minimum.reduce([Hp[2:, 1:-1], Hp[:-2, 1:-1], Hp[1:-1, 2:], Hp[1:-1, :-2]])
            top2 = np.where(crease & np.isfinite(nmin) & (nmin > top2), nmin, top2)
        mat = np.where(crease, M(specs[0]["d"], "lead"), mat)
        tone = np.where(crease, -0.06, tone)
    bot = np.where(fin, top - T, np.inf)
    d0 = specs[0]["d"]
    tm = M(d0, "timber")
    mat = np.where(barge, tm, mat)
    tone = np.where(barge, (hsh(np.floor((X + Y) / 0.02) + 0 * X + 0 * Y) - 0.5) * 0.14, tone)
    bot = np.where(barge, bot - 0.07, bot)
    zs = (S.org[2] + (np.arange(nz) + 0.5) * GV)[None, None, :]
    xs = np.where(fin.any(1))[0]
    ys = np.where(fin.any(0))[0]
    if len(xs):
        sl = (slice(xs[0], xs[-1] + 1), slice(ys[0], ys[-1] + 1))
        t3, b3 = top2[sl][:, :, None], bot[sl][:, :, None]
        mask = (zs > b3) & (zs <= t3)
        fz = fas[sl][:, :, None] & (zs > b3 - 0.06) & (zs <= b3) & ~barge[sl][:, :, None]
        occ = S.occ[sl[0], sl[1], :]
        S.occ[sl[0], sl[1], :] = occ | mask | fz
        mm = np.where(fz, tm, np.broadcast_to(mat[sl][:, :, None], mask.shape))
        jj = np.where(fz, -0.03, np.broadcast_to(tone[sl][:, :, None], mask.shape))
        sel = mask | fz
        S.mat[sl[0], sl[1], :][sel] = mm[sel]
        S.jit[sl[0], sl[1], :][sel] = jj[sel]
        S.glow[sl[0], sl[1], :][sel] = False
    S.roofh = np.where(fin, top, np.nan)
    S.rbot = np.where(fin, top - T, np.nan)
    return S


def fill_under(S, x0, x1, y0, y1, z0, m, tone_fn, margin=0.0):
    s = sub(S, x0, x1, y0, y1, z0, S.org[2] + S.n[2] * GV)
    if s is None:
        return
    rb = S.rbot[s.sl[0], s.sl[1]][:, :, None]
    mk = np.isfinite(rb) & (s.Z <= np.where(np.isfinite(rb), rb - margin, -9))
    put(S, s, mk, m, tone=tone_fn(s))


FACE_ROT = {"-y": "+x", "+x": "+y", "+y": "-x", "-x": "-y"}


def rot_face(f, r):
    for _ in range(r % 4):
        f = FACE_ROT[f]
    return f


def _gable_face(S, d, face, plane, wl, top, seed=1):
    """Decoration of a visible gable wall (above the storey top, under the roof): common = tie beam, king post,
    raking struts and a lit attic window; wealthy = render with a stone-ringed round window."""
    m = Mats(d)
    if d == "common":
        timber_h(S, m.timber, face, plane, -wl - W, wl + W, top, top + 0.09, seed=seed, onwall=True)
        window(S, d, face, plane, 0.0, top + 0.28, 0.4, 0.5, (2, 2), lit=True, surround="timber", sill=True, seed=seed + 2)
        timber_v(S, m.timber, face, plane, -0.035, 0.035, top + 0.86, 9.0, seed=seed + 1, onwall=True)
        for sg in (-1, 1):
            brace(S, m.timber, face, plane, sg * (wl - 0.12), top + 0.09, sg * 0.32, top + 0.95, wd=0.06, seed=seed + 3,
                  onwall=True)
    else:
        zc, r = top + 0.62, 0.17
        fb(S, face, plane, -r, r, zc - r, zc + r, -0.07, 0.3, 0, fn=lambda U, Z, D: np.hypot(U, Z - zc) < r, cut=True)
        fb(S, face, plane, -r, r, zc - r, zc + r, -0.1, -0.07, m.glass, fn=lambda U, Z, D: np.hypot(U, Z - zc) < r,
           tone=0.0, glow=True, noise=0.0)
        fb(S, face, plane, -r, r, zc - r, zc + r, -0.07, -0.05, m.sash,
           fn=lambda U, Z, D: (np.hypot(U, Z - zc) < r) & ((np.abs(U) < 0.011) | (np.abs(Z - zc) < 0.011)))
        rr = r + 0.06
        fb(S, face, plane, -rr, rr, zc - rr, zc + rr, -0.07, 0.03, m.stone_trim,
           fn=lambda U, Z, D: (np.hypot(U, Z - zc) < rr) & (np.hypot(U, Z - zc) >= r),
           tone=lambda U, Z, D: (hsh(np.floor(np.arctan2(Z - zc, U) / 0.5), seed) - 0.5) * 0.14)
        for zk in (zc + rr - 0.02, zc - rr - 0.03):
            fb(S, face, plane, -0.045, 0.045, zk, zk + 0.07, -0.02, 0.045, m.stone_trim, tone=0.06)
        fb(S, face, plane, -wl - W, wl + W, top, top + 0.1, -0.02, 0.035, m.stone_trim,
           tone=lambda U, Z, D: 0.05 - 0.12 * (Z < top + 0.03), onwall=True)


def roof_piece(d, part, ridge="y", rot_v=0, var=0, dormer=0, span=3):
    """Built in the ridge-Y frame (near end -Y, far +Y) and turned for ridge X (CCW: -Y end -> +X end), or for the
    valley / inner corner by the view; the same bounds, specs, fills and gables as kit v2's roof_piece."""
    c = dims(d)
    m = Mats(d)
    ZE, SL, TOP, TH = c["zeave"], c["slope"], c["top"], c["thick"]
    HWg = 1.95
    HW = span / 2 + 0.45 if part not in ("valley", "inner") else HWg
    wl = span / 2 if part not in ("valley", "inner") else 1.5
    zr = ZE + HW * SL + 1.0
    sd = STYLE[d]["seed"] + 10 * var
    T = 0.16
    specs, fills, gables = [], [], []
    if part in ("hipnear", "hipfar"):
        sg = -1 if part == "hipnear" else 1
        e = sg * (wl + W + OVER)
        lo_, hi_ = (e, 0.0) if sg < 0 else (0.0, e)
        specs.append(gable_spec(d, -HW, HW, lo_, hi_, ZE, SL, "y", 0.0, HW, T, hip=(sg * HW, -sg), seed=sd))
        ew = sg * wl
        ya, yb = (ew - W, 0.0) if sg < 0 else (0.0, ew + W)
        fills = [(-wl - W, -wl + W, ya, yb), (wl - W, wl + W, ya, yb), (-wl - W, wl + W, ew - W, ew + W)]
        bounds = (-HW - 0.05, HW + 0.05, lo_ - 0.05, hi_ + 0.05)
    elif part == "mid":
        specs.append(gable_spec(d, -HW, HW, -0.5, 0.5, ZE, SL, "y", 0.0, HW, T, seed=sd))
        fills = [(-wl - W, -wl + W, -0.5, 0.5), (wl - W, wl + W, -0.5, 0.5)]
        bounds = (-HW - 0.05, HW + 0.05, -0.5, 0.5)
    elif part == "near":
        e = -0.5 - W - OVER
        specs.append(gable_spec(d, -HW, HW, e, 0.5, ZE, SL, "y", 0.0, HW, T, verge=("y0",), seed=sd))
        fills = [(-wl - W, -wl + W, -0.5 - W, 0.5), (wl - W, wl + W, -0.5 - W, 0.5), (-wl - W, wl + W, -0.5 - W, -0.5 + W)]
        gables = [("-y", -0.5 - W)]
        bounds = (-HW - 0.05, HW + 0.05, e - 0.05, 0.5)
    elif part == "far":
        e = 0.5 + W + OVER
        specs.append(gable_spec(d, -HW, HW, -0.5, e, ZE, SL, "y", 0.0, HW, T, verge=("y1",), seed=sd))
        fills = [(-wl - W, -wl + W, -0.5, 0.5 + W), (wl - W, wl + W, -0.5, 0.5 + W), (-wl - W, wl + W, 0.5 - W, 0.5 + W)]
        gables = [("+y", 0.5 + W)]
        bounds = (-HW - 0.05, HW + 0.05, -0.5, e + 0.05)
    elif part == "inner":
        specs += [gable_spec(d, 0.3, 1.0, 0.0, 0.5, ZE, SL, "y", -1.0, HWg, T, seed=sd),
                  gable_spec(d, 0.3, 1.0, 0.05, 0.5, ZE, SL, "x", 2.0, HWg, T, seed=sd + 1)]
        bounds = (0.3, 1.0, 0.0, 0.5)
    else:  # valley
        e = 1.5 + W + OVER
        specs += [gable_spec(d, -HWg, 1.5, -1.5, e, ZE, SL, "y", 0.0, HWg, T, verge=("y1",), seed=sd),
                  gable_spec(d, 0.0, 1.5, -1.5, HWg, ZE, SL, "x", 0.0, HWg, T, seed=sd + 1)]
        fills = [(-1.5 - W, -1.5 + W, -1.5, 1.5 + W), (-1.5 - W, 1.5 + W, 1.5 - W, 1.5 + W)]
        gables = [("+y", 1.5 + W)]
        bounds = (-HWg - 0.05, 1.5, -1.5, e + 0.05)
    r = rot_v if part in ("valley", "inner") else (1 if ridge == "x" else 0)
    hmain = ZE + (HW - 1.45) * SL
    b = list(bounds)
    if dormer > 0:
        b[1] += 0.3
    elif dormer < 0:
        b[0] -= 0.3
    S = Vox(b[0], b[1], b[2], b[3], zr + (1.5 if dormer else 0.0), z0=ZE - 0.45)
    if dormer:
        dx0, dx1 = (0.45, 1.5) if dormer > 0 else (-1.5, -0.45)
        specs.append(gable_spec(d, dx0, dx1, -0.5, 0.5, hmain + 0.9, 1.3, "x", 0.0, 0.5, 0.14,
                                verge=("x1",) if dormer > 0 else ("x0",), seed=sd + 7))
    paint_roofs(S, specs)
    wall_m = m.plaster
    for fl in fills:
        fill_under(S, *fl, TOP, wall_m, lambda s: mottle(2)(s.X + s.Y, s.Z, None))
    if dormer:
        sgn = 1 if dormer > 0 else -1
        fr = (0.5, 1.4, -0.4, 0.4) if sgn > 0 else (-1.4, -0.5, -0.4, 0.4)
        fill_under(S, *fr, TOP, wall_m, lambda s: mottle(3)(s.Y, s.Z, None))
        face = "+x" if sgn > 0 else "-x"
        plane = 1.4 * sgn
        zb = hmain + 0.2
        window(S, d, face, plane, 0.0, zb, 0.4, 0.5, (2, 2), lit=True,
               surround="stone" if d == "wealthy" else "timber", sill=True, seed=21)
        if d == "common":
            for u in (-0.37, 0.37):
                timber_v(S, m.timber, face, plane, u - 0.035, u + 0.035, TOP, 9.0, seed=22, onwall=True)
        for cy in (-0.4, 0.4):
            cf = "-y" if cy < 0 else "+y"
            u0, u1 = (0.5, 1.4) if sgn > 0 else (-1.4, -0.5)
            fb(S, cf, cy, u0, u1, TOP, 9.0, -0.01, 0.018, m.slate, onwall=True,
               tone=lambda U, Z, D: (hsh(np.floor(Z / 0.06), np.floor(U / 0.1)) - 0.5) * 0.2 + 0.1 * (((Z / 0.06) % 1) > 0.75))
    for (face, plane) in gables:
        if rot_face(face, r) in ("-y", "+x"):
            _gable_face(S, d, face, plane, wl, TOP, seed=31)
    if part == "inner":
        _drop_slivers(S)
        iz = int(round((ZE + 0.3 - S.org[2]) / GV))
        S.occ[:, :, :max(iz, 0)] = False
        S.glow[:, :, :max(iz, 0)] = False
    return rot(S, r)


def _drop_slivers(S, k=1):
    col = S.occ.any(2)

    def shift_all(a, op):
        out = a.copy()
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                b = np.zeros_like(a)
                xs = slice(max(dx, 0), a.shape[0] + min(dx, 0))
                xd = slice(max(-dx, 0), a.shape[0] + min(-dx, 0))
                ys = slice(max(dy, 0), a.shape[1] + min(dy, 0))
                yd = slice(max(-dy, 0), a.shape[1] + min(-dy, 0))
                b[xd, yd] = a[xs, ys]
                out = op(out, b)
        return out
    keep = shift_all(shift_all(col, np.logical_and), np.logical_or) & col
    drop = col & ~keep
    S.occ[drop] = False
    S.glow[drop] = False


def chimney(d, var):
    c = dims(d)
    m = Mats(d)
    ZE, SL = c["zeave"], c["slope"]
    hgt = (ZE + 1.9 * SL * 0.6, ZE + 1.9 * SL * 0.75, ZE + 1.9 * SL * 0.5)[var]
    w = (0.36, 0.42, 0.32)[var]
    dpt = w * 0.8
    S = Vox(-0.3, 0.3, -0.3, 0.3, hgt + 0.35, z0=ZE - 0.1)
    brick = var == 1
    sm = m.brick if brick else m.chimney
    box(S, -w / 2, w / 2, -dpt / 2, dpt / 2, ZE, hgt, sm, tone=0.0)
    rowh, bw = (0.055, 0.11) if brick else (0.09, 0.14)
    for face, plane, u0, u1 in (("-y", -dpt / 2, -w / 2, w / 2), ("+x", w / 2, -dpt / 2, dpt / 2)):
        ashlar(S, sm, m.mortar, face, plane, u0, u1, ZE, hgt, rowh=rowh, bw=bw, seed=40 + var, depth=0.03, proud=0.0,
               amp=0.16 if brick else 0.22)
    cap = m.stone_trim if d == "wealthy" else m.stone
    box(S, -w / 2 - 0.04, w / 2 + 0.04, -dpt / 2 - 0.04, dpt / 2 + 0.04, hgt, hgt + 0.06, cap,
        tone=lambda s: 0.06 - 0.12 * (s.Z < hgt + 0.02))
    if d == "wealthy":
        box(S, -w / 2 - 0.02, w / 2 + 0.02, -dpt / 2 - 0.02, dpt / 2 + 0.02, hgt - 0.12, hgt - 0.08, cap, tone=0.02)
    pots = ((-w * 0.22,), (-w * 0.28, 0.0, w * 0.28), (0.0,))[var]
    for i, dx in enumerate(pots):
        ph = 0.16 + 0.04 * hsh(i, var)
        s = sub(S, dx - 0.06, dx + 0.06, -0.06, 0.06, hgt + 0.06, hgt + 0.06 + ph)
        if s is None:
            continue
        rr = np.hypot(s.X - dx, s.Y)
        rad = 0.048 - 0.012 * np.clip((s.Z - hgt - 0.06) / ph, 0, 1) + 0.008 * (s.Z > hgt + 0.06 + ph - 0.025)
        put(S, s, rr < rad, m.pot, tone=(hsh(i, 5) - 0.5) * 0.12 - 0.06 * (s.Z < hgt + 0.08))
        put(S, s, (rr < 0.024) & (s.Z > hgt + 0.06 + ph - 0.03), m.section, tone=0.0)
    if var == 0 and len(pots) == 1:
        dx = w * 0.22
        s = sub(S, dx - 0.06, dx + 0.06, -0.06, 0.06, hgt + 0.06, hgt + 0.2)
        rr = np.hypot(s.X - dx, s.Y)
        put(S, s, rr < 0.044, m.pot, tone=0.04)
        put(S, s, (rr < 0.022) & (s.Z > hgt + 0.17), m.section, tone=0.0)
    return S


# ==============================================================================================================
# Dispatch: kit v2 ids -> native builders
# ==============================================================================================================
def _wall_builder(d, base):
    if base in ("wall_plain", "wall_plain2", "wall_plain3"):
        return lambda: wall(d, "plain", variant={"wall_plain": 0, "wall_plain2": 1, "wall_plain3": 2}[base])
    simple = {"wall_window": ("window", "ext", False), "wall_door_closed": ("door", "ext", False),
              "wall_door_open": ("door_open", "ext", False), "upper_plain": ("plain", "ext", True),
              "upper_window": ("window", "ext", True), "interior_plain": ("plain", "int", False),
              "interior_window": ("window", "int", False), "interior_door": ("door", "int", False),
              "stub_plain": ("plain", "stub", False), "stub_window": ("window", "stub", False),
              "stub_door": ("door", "stub", False)}
    if base in simple:
        k, st, up = simple[base]
        return lambda: wall(d, k, st, 0, up)
    c = dims(d)
    table = {"shop_open": lambda: wall_shop(d, True), "shop_closed": lambda: wall_shop(d, False),
             "cart_door": lambda: wall_cart_door(d), "jetty": lambda: jetty(d), "plinth": lambda: plinth_edge(d),
             "post_outer": lambda: post(d), "plinth_corner": lambda: plinth_edge(d, corner=True),
             "porch_floor": lambda: porch_floor(d), "porch_roof": lambda: porch_roof(d),
             "porch_steps": lambda: porch_steps(d), "balcony": lambda: balcony(d),
             "lean_roof": lambda: porch_roof(d, c["top"] * 0.62 + 0.3, 1.0), "lean_post": lambda: lean_post(d),
             "shop_bay": lambda: shop_bay(d), "jetty_joists": lambda: jetty_joists(d),
             "passage_arch": lambda: passage_arch(d), "passage_floor": lambda: passage_floor(d)}
    if base in table:
        return table[base]
    if base.startswith("porch_long"):
        return lambda: porch_long(d, int(base[len("porch_long"):]))
    if base.startswith("lean_to"):
        n = int(base[len("lean_to")])
        return lambda: lean_to(d, n, forge=base.endswith("_forge"))
    return None


def _roof_builder(d, pid):
    if pid in ("chimney", "chimney2", "chimney3"):
        return lambda: chimney(d, {"chimney": 0, "chimney2": 1, "chimney3": 2}[pid])
    p = pid.split("_")
    if p[0] == "roof" and p[1] in ("valley", "inner"):
        return lambda: roof_piece(d, p[1], rot_v=int(p[2]))
    if p[0] in ("roof", "hip"):
        ridge, span = p[1][0], int(p[1][1:])
        if p[2] == "dormer":
            return lambda: roof_piece(d, "mid", ridge, dormer=1 if ridge == "y" else -1, span=span)
        part = p[2]
        if p[0] == "hip":
            return lambda: roof_piece(d, "hip" + part, ridge, span=span)
        var = 1 if part == "mid2" else 0
        return lambda: roof_piece(d, "mid" if part == "mid2" else part, ridge, var=var, span=span)
    return None


def builder(sheet, pid):
    kind, _s, d = sheet.partition("_")
    if kind == "walls":
        f = pid[-1] if pid.endswith(("_L", "_R")) else None
        base = pid[:-2] if f else pid
        b = _wall_builder(d, base)
        if b is None:
            return None
        return (lambda: rot(b(), 1)) if f == "R" else b
    return _roof_builder(d, pid)


def build(sheet, pid):
    b = builder(sheet, pid)
    if b is None:
        raise KeyError(f"kit3_style: no native builder for {sheet}/{pid}")
    return b()
