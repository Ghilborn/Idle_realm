"""Kit v3 Garden District remodel of the props, dressing and greenery (planters) sheets, plus the shared voxel
toolkit of kit3_furn.py (furniture) and kit3_terrain.py (height pieces, docks).

Same contract as kit3_style: native builders drawn at density a on the kit v3 lattice (GV = 1/66 unit); piece
ids, meta, anchors and footprints are the kit v2 ones (kit2_families.CATALOG), only the builders are new.
Look: deep timber, dark wrought iron, amber lanterns, coursed ashlar, striped canvas (inspiration:
reference_art/cities/Garden District.png; original designs, no moss or green on stone or timber).

    builder(sheet, pid) -> callable returning a Vox, or None (the caller then uses the kit v2 builder, restyled
    to this palette by restyle())

KIT3_PROPS=0 turns the whole remodel off (the G9 look) for comparisons.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_pieces as P  # noqa: E402
import kit3_style as ST  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, rot, hsh, GV, DV, W  # noqa: E402

FAM, CAT, LM = P.FAM, P.CAT, P.LM

# --------------------------------------------------------------------------------------------------------------
# Palette (sRGB mid tones; tone jitter varies within the hue)
# --------------------------------------------------------------------------------------------------------------
PAL = {
    "wood": "#5f3f29", "woodd": "#3b2618", "woodl": "#7d5738", "plank": "#684630", "log": "#58402b",
    "endgrain": "#b99668", "barrel": "#6a4630", "iron": "#26231f", "iron2": "#3a3631", "rope": "#9a8558",
    "stone": "#8e877b", "stoned": "#6f695f", "stonel": "#a8a092", "mortar": "#57524b", "slab": "#a8a092",
    "slate": "#363f4d", "lamp": "#f1c978", "ember": "#d56a2a", "fire": "#f1a33c", "coal": "#2a2624",
    "red": "#8f3f36", "blue": "#3f5578", "ochre": "#ad8434", "cream": "#cfc3a5", "linen": "#c9bc9e",
    "straw": "#b99a52", "hay": "#c2a257", "leather": "#6b4228", "clay": "#9c6845", "brick": "#874a37",
    "pot": "#8d4e35", "gold": "#b8913a", "steel": "#8a8f94", "water": "#3f6f86", "dirt": "#6e5238",
    "purple": "#5d4470", "paper": "#d6cbb2", "wattle": "#7a5d3c", "plaster": "#d3bc97", "green": "#56633f",
    "foliage1": "#5d7a45", "foliage2": "#4d6a3a", "foliage3": "#6b8a4e", "flower1": "#b04a40",
    "flower2": "#d2a640", "flower3": "#b87086", "flower4": "#7d6aa8", "cloth_g": "#56633f", "sign": "#4a3020",
}
_IDX = {}


def m(name):
    if name not in _IDX:
        c = ST.hexrgb(PAL[name])
        ST.TONES.append(np.stack([c, c, c]))
        _IDX[name] = len(ST.TONES) - 1
    return _IDX[name]


# --------------------------------------------------------------------------------------------------------------
# Toolkit
# --------------------------------------------------------------------------------------------------------------
def planks(S, x0, x1, y0, y1, z0, z1, name, run="z", pw=0.075, seed=1, tone=0.0, seam=0.2, amp=0.13, glow=False):
    """Box of boards: run 'z' = vertical boards (seams across x+y), 'x' / 'y' = horizontal boards (seams in z)."""
    s = sub(S, x0, x1, y0, y1, z0, z1)
    if s is None:
        return None
    if run == "z":
        a, b = (s.X + s.Y) / pw, s.Z
    else:
        a, b = s.Z / pw, (s.X if run == "x" else s.Y)
    idx = np.floor(a)
    fr = (a - idx) * pw
    t = tone + (hsh(idx, seed) - 0.5) * amp + (hsh(np.floor(a * 2.3), np.floor(b / 0.28), seed + 7) - 0.5) * 0.07 \
        - (fr < 1.1 * GV) * seam
    put(S, s, True, m(name) if isinstance(name, str) else name, t, glow=glow, noise=0.025)
    return s


def lathe(S, cx, cy, z0, z1, rfn, name, tone=0.0, rmax=None, noise=0.025, glow=False, mask=None):
    """Solid of revolution: radius rfn(Z); name / tone may be callables of (s, rad, ang)."""
    if rmax is None:
        rmax = float(np.max(rfn(np.linspace(z0, z1, 24)))) + GV
    s = sub(S, cx - rmax, cx + rmax, cy - rmax, cy + rmax, z0, z1)
    if s is None:
        return None
    rad = np.hypot(s.X - cx, s.Y - cy)
    ang = np.arctan2(s.Y - cy, s.X - cx)
    mk = rad <= rfn(s.Z)
    if mask is not None:
        mk = mk & mask(s, rad, ang)
    t = tone(s, rad, ang) if callable(tone) else tone
    mm = name(s, rad, ang) if callable(name) else (m(name) if isinstance(name, str) else name)
    put(S, s, mk, mm, t, glow=glow, noise=noise)
    return s


def post(S, cx, cy, z0, z1, r, name="woodd", seed=1, cap=None):
    """Square timber post with a chamfered top."""
    s = sub(S, cx - r, cx + r, cy - r, cy + r, z0, z1)
    if s is None:
        return
    ch = np.clip((s.Z - (z1 - 2 * GV)) / (2 * GV), 0, 1) * 1.5 * GV
    mk = (np.abs(s.X - cx) <= r - ch) & (np.abs(s.Y - cy) <= r - ch)
    put(S, s, mk, m(name), (hsh(np.floor((s.X + s.Y) / 0.022), seed) - 0.5) * 0.16 - 0.02, noise=0.02)


def stone_mass(S, x0, x1, y0, y1, z0, z1, a="stone", b="stoned", rowh=0.14, bw=0.24, seed=1, recess=1.2, amp=0.2,
               topfn=None):
    """Coursed ashlar box: per-block tone, recessed mortar joints (on the x and y faces), optional ragged top."""
    s = sub(S, x0, x1, y0, y1, z0, z1)
    if s is None:
        return None
    r = np.floor((s.Z - z0) / rowh)
    u = s.X + s.Y + (r % 2) * bw * 0.5
    bi = np.floor(u / bw)
    jz = ((s.Z - z0) - r * rowh) < 1.2 * GV
    ju = (u - bi * bw) < 1.2 * GV
    mortar = jz | ju
    dface = np.minimum(np.minimum(s.X - x0, x1 - s.X), np.minimum(s.Y - y0, y1 - s.Y))
    rec = mortar & (dface < recess * GV) & (s.Z < z1 - 2 * GV)
    mk = ~rec
    if topfn is not None:
        mk = mk & (s.Z <= topfn(s))
    h = hsh(r, bi, seed)
    t = (h - 0.5) * amp - 0.05 * np.clip(((s.Z - z0) - r * rowh) / rowh, 0, 1)
    mm = np.where(mortar, m("mortar"), np.where(h > 0.5, m(a), m(b)))
    put(S, s, mk, mm, np.where(mortar, -0.04, t), noise=0.02)
    return s


def ball(S, cx, cy, cz, rx, ry, rz, name, seed=1, rough=0.1, tone=0.0, glow=False):
    s = sub(S, cx - rx * 1.3, cx + rx * 1.3, cy - ry * 1.3, cy + ry * 1.3, cz - rz * 1.3, cz + rz * 1.3)
    if s is None:
        return None
    n = (hsh(np.floor(s.X / 0.04), np.floor(s.Y / 0.04), np.floor(s.Z / 0.04), seed) - 0.5) * rough
    d = np.sqrt(((s.X - cx) / rx) ** 2 + ((s.Y - cy) / ry) ** 2 + ((s.Z - cz) / rz) ** 2)
    nm = m(name) if isinstance(name, str) else name
    put(S, s, d + n <= 1.0, nm, tone + n * 0.5, glow=glow, noise=0.03)
    return s


def beam_between(S, p0, p1, r, name, tone=0.0, glow=False):
    """Round rod from p0 to p1 (x, y, z)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    lo, hi = np.minimum(p0, p1) - r - GV, np.maximum(p0, p1) + r + GV
    s = sub(S, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if s is None:
        return
    d = p1 - p0
    L2 = float(d @ d)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / L2, 0, 1)
    dist = np.sqrt((X - p0[0] - t * d[0]) ** 2 + (Y - p0[1] - t * d[1]) ** 2 + (Z - p0[2] - t * d[2]) ** 2)
    put(S, s, dist <= r, m(name) if isinstance(name, str) else name, tone, glow=glow, noise=0.02)


def ring(S, cx, cy, cz, R, r, plane, name="iron", tone=0.0, arc=None):
    """Torus ring (plane 'xy' / 'xz' / 'yz') of major radius R, tube radius r, optional arc (a0, a1) in rad."""
    e = R + r + GV
    ex = {"xy": (e, e, r + GV), "xz": (e, r + GV, e), "yz": (r + GV, e, e)}[plane]
    s = sub(S, cx - ex[0], cx + ex[0], cy - ex[1], cy + ex[1], cz - ex[2], cz + ex[2])
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X - cx, s.Y - cy, s.Z - cz)
    if plane == "xy":
        a, bq, c = X, Y, Z
    elif plane == "xz":
        a, bq, c = X, Z, Y
    else:
        a, bq, c = Y, Z, X
    d = np.hypot(np.hypot(a, bq) - R, c)
    mk = d <= r
    if arc is not None:
        ang = np.arctan2(bq, a) % (2 * math.pi)
        a0, a1 = arc[0] % (2 * math.pi), arc[1] % (2 * math.pi)
        mk &= (ang >= a0) & (ang <= a1) if a0 <= a1 else ((ang >= a0) | (ang <= a1))
    put(S, s, mk, m(name), tone, noise=0.02)


def barrel(S, cx, cy, z0=0.0, r=0.22, h=0.56, seed=1, tilt_seed=0):
    """Oak barrel: bulged staves with seams, two iron hoops at each end, recessed planked lid."""
    bul = 0.15 * r
    hoops = [0.12, 0.27, 0.73, 0.88]

    def hoopz(Z):
        out = np.zeros_like(Z, dtype=float)
        for f in hoops:
            out = np.maximum(out, (np.abs(Z - (z0 + f * h)) < 1.4 * GV).astype(float))
        return out

    def rf(Z):
        return r * 0.93 + bul * np.sin(np.pi * np.clip((Z - z0) / h, 0, 1))

    def rfn(Z):
        return rf(Z) + GV * hoopz(Z)

    def nm(s, rad, ang):
        return np.where((hoopz(s.Z) > 0) & (rad > rf(s.Z) - 3 * GV), m("iron"), m("barrel"))

    def tn(s, rad, ang):
        st = ang / (2 * math.pi) * 15 + tilt_seed
        idx, fr = np.floor(st), st - np.floor(st)
        t = (hsh(idx, seed) - 0.5) * 0.17 - (fr < 0.07) * 0.2 + (hsh(np.floor(s.Z / 0.2), idx, seed + 2) - 0.5) * 0.05
        lid = (s.Z > z0 + h - 1.6 * GV) & (rad < rf(s.Z) - 1.2 * GV)
        t = np.where(lid, (hsh(np.floor((s.X - cx) / 0.06), seed) - 0.5) * 0.16 + 0.05, t)
        hoop = hoopz(s.Z) > 0
        return np.where(hoop & (rad > rf(s.Z) - 3 * GV), (hsh(idx, seed + 9) - 0.5) * 0.12, t)

    def mk(s, rad, ang):
        return ~((s.Z > z0 + h - 1.0 * GV) & (rad < rf(s.Z) - 1.6 * GV))

    lathe(S, cx, cy, z0, z0 + h, rfn, nm, tn, mask=mk)


def crate(S, cx, cy, z0, w, h, d=None, seed=1, lid=True):
    """Plank crate: horizontal boards, proud corner posts, top frame, diagonal brace on the two seen faces."""
    d = w if d is None else d
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    planks(S, x0 + GV, x1 - GV, y0 + GV, y1 - GV, z0, z0 + h, "plank", run="x", pw=0.075, seed=seed)
    q = 0.035
    for (px, py) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        box(S, px - q / 2 - (px > cx) * q + (px < cx) * q / 2 * 0, px + q / 2 - (px > cx) * q + (px < cx) * q, py - q / 2 - (py > cy) * q + (py < cy) * q / 2 * 0,
            py + q / 2 - (py > cy) * q + (py < cy) * q, z0, z0 + h, m("woodd"), tone=0.0)
    box(S, x0, x1, y0, y1, z0 + h - 0.03, z0 + h, m("woodd"), tone=-0.02) if lid else None
    box(S, x0, x1, y0, y0 + 0.03, z0, z0 + 0.03, m("woodd"), tone=-0.02)
    # diagonal braces (proud 1 voxel): front face (-y) and right face (+x)
    bw = 0.028
    s = sub(S, x0 + q, x1 - q, y0 - GV, y0 + GV, z0 + 0.03, z0 + h - 0.03)
    if s is not None:
        u = (s.X - (x0 + q)) / max(w - 2 * q, 1e-3)
        v = (s.Z - (z0 + 0.03)) / max(h - 0.06, 1e-3)
        put(S, s, (np.abs(u - v) * min(w, h) < bw) & (s.Y < y0), m("woodd"), -0.02, noise=0.02)
    s = sub(S, x1 - GV, x1 + GV, y0 + q, y1 - q, z0 + 0.03, z0 + h - 0.03)
    if s is not None:
        u = (s.Y - (y0 + q)) / max(d - 2 * q, 1e-3)
        v = (s.Z - (z0 + 0.03)) / max(h - 0.06, 1e-3)
        put(S, s, (np.abs(u - (1 - v)) * min(d, h) < bw) & (s.X > x1), m("woodd"), -0.02, noise=0.02)


def sack(S, cx, cy, z0=0.0, r=0.18, h=0.40, seed=1, name="linen", tie="rope"):
    """Slumped sack: fat belly, pinched neck with a tie, a frill of cloth above."""
    def rfn(Z):
        t = np.clip((Z - z0) / h, 0, 1)
        belly = r * np.sqrt(np.clip(1 - ((t - 0.40) / 0.48) ** 2, 0, 1))
        neck = r * (0.30 + 0.35 * np.clip((t - 0.80) / 0.2, 0, 1))
        return np.where(t < 0.74, np.maximum(belly, r * 0.55 * (t < 0.07)), np.where(t < 0.84, neck, neck))

    def nm(s, rad, ang):
        t = (s.Z - z0) / h
        return np.where((t > 0.74) & (t < 0.82), m(tie), m(name))

    def tn(s, rad, ang):
        return (hsh(np.floor(ang * 3.2), np.floor((s.Z - z0) / 0.07), seed) - 0.5) * 0.16 - 0.06 * ((s.Z - z0) / h > 0.84)

    lathe(S, cx, cy, z0, z0 + h, rfn, nm, tn, rmax=r + 0.02)


def lantern_cage(S, cx, cy, zb, a=0.09, h=0.26, cap=True):
    """Iron lantern: base plate, four posts, glowing glass core, mid band, hipped cap with a ring."""
    mi = m("iron")
    box(S, cx - a - 0.025, cx + a + 0.025, cy - a - 0.025, cy + a + 0.025, zb, zb + 0.035, mi, tone=0.03)
    box(S, cx - a + 0.01, cx + a - 0.01, cy - a + 0.01, cy + a - 0.01, zb + 0.035, zb + h, m("lamp"), glow=True, noise=0.04)
    p = 0.014
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(S, cx + sx * a - p, cx + sx * a + p, cy + sy * a - p, cy + sy * a + p, zb + 0.035, zb + h, mi, tone=0.02)
    for z in (zb + 0.035 + 0.5 * (h - 0.035) - 0.01,):
        box(S, cx - a - 0.01, cx + a + 0.01, cy - a - 0.01, cy + a + 0.01, z, z + 0.02, mi, tone=0.0)
    if cap:
        s = sub(S, cx - a - 0.045, cx + a + 0.045, cy - a - 0.045, cy + a + 0.045, zb + h, zb + h + 0.13)
        k = np.clip((s.Z - (zb + h)) / 0.13, 0, 1)
        put(S, s, np.maximum(np.abs(s.X - cx), np.abs(s.Y - cy)) <= (a + 0.045) * (1 - 0.82 * k), mi, tone=0.02)
        box(S, cx - 0.018, cx + 0.018, cy - 0.018, cy + 0.018, zb + h + 0.13, zb + h + 0.17, mi, tone=0.04)
        ring(S, cx, cy, zb + h + 0.2, 0.03, 0.008, "xz", "iron", tone=0.03)


# --------------------------------------------------------------------------------------------------------------
# Props
# --------------------------------------------------------------------------------------------------------------
def lantern_wall():
    S = Vox(-0.25, 0.25, -0.55, 0.12, 2.35, 1.3)
    mi = m("iron")
    yw = -W
    # wall plate and the arm with a scroll
    box(S, -0.035, 0.035, yw - 0.025, yw, 1.78, 2.12, mi, tone=0.02)
    box(S, -0.012, 0.012, yw - 0.40, yw, 2.02, 2.05, mi, tone=0.03)
    beam_between(S, (0, yw - 0.02, 1.80), (0, yw - 0.30, 2.03), 0.011, "iron", 0.02)
    ring(S, 0, yw - 0.12, 1.93, 0.05, 0.009, "yz", "iron", tone=0.03, arc=(math.pi * 0.5, math.pi * 1.9))
    ring(S, 0, yw - 0.40, 2.065, 0.024, 0.008, "yz", "iron", tone=0.03)
    beam_between(S, (0, yw - 0.40, 2.04), (0, yw - 0.40, 1.93), 0.007, "iron", 0.0)
    lantern_cage(S, 0, yw - 0.40, 1.60, a=0.085, h=0.25)
    return S


def lantern_post():
    S = Vox(-0.25, 0.25, -0.3, 0.25, 2.55)
    mi = m("iron")
    stone_mass(S, -0.1, 0.1, -0.1, 0.1, 0.0, 0.2, "stone", "stoned", rowh=0.1, bw=0.2, seed=3)
    box(S, -0.115, 0.115, -0.115, 0.115, 0.2, 0.23, m("stonel"), tone=0.03)
    lathe(S, 0, 0, 0.23, 1.92, lambda Z: 0.046 - 0.018 * np.clip((Z - 0.23) / 1.5, 0, 1) + 0.014 * (np.abs(Z - 0.5) < 0.03)
          + 0.012 * (np.abs(Z - 1.25) < 0.025), mi, lambda s, r, a: (hsh(np.floor(a * 2.5), 2) - 0.5) * 0.1 + 0.02,
          rmax=0.07)
    lathe(S, 0, 0, 0.23, 0.45, lambda Z: 0.07 * (1 - (Z - 0.23) / 0.22) + 0.046, mi, 0.03, rmax=0.12)
    box(S, -0.1, 0.1, -0.012, 0.012, 1.86, 1.9, mi, tone=0.03)
    ring(S, -0.07, 0, 1.78, 0.07, 0.008, "xz", "iron", tone=0.03, arc=(math.pi * 0.0, math.pi * 1.0))
    ring(S, 0.07, 0, 1.78, 0.07, 0.008, "xz", "iron", tone=0.03, arc=(math.pi * 0.0, math.pi * 1.0))
    lantern_cage(S, 0, 0, 1.92, a=0.115, h=0.34)
    return S


def brazier():
    S = Vox(-0.4, 0.4, -0.4, 0.4, 1.35)
    mi = m("iron")
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        beam_between(S, (0.28 * math.cos(a), 0.28 * math.sin(a), 0.0), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.5), 0.024, "iron", 0.02)
    ring(S, 0, 0, 0.24, 0.22, 0.01, "xy", "iron", tone=0.02)
    lathe(S, 0, 0, 0.42, 0.74, lambda Z: 0.13 + 0.17 * np.clip((Z - 0.42) / 0.32, 0, 1) ** 0.85, mi,
          lambda s, r, a: (hsh(np.floor(s.Z / 0.04), 1) - 0.5) * 0.08,
          mask=lambda s, r, a: (r > 0.115 + 0.17 * np.clip((s.Z - 0.42) / 0.32, 0, 1) ** 0.85 - 0.04) | (s.Z < 0.46))
    ring(S, 0, 0, 0.74, 0.30, 0.016, "xy", "iron", tone=0.04)
    f = sub(S, -0.27, 0.27, -0.27, 0.27, 0.5, 1.15)
    rad = np.hypot(f.X, f.Y)
    zt = 0.62 + 0.38 * np.clip(1 - rad / 0.27, 0, 1) ** 0.7 + (hsh(np.floor(f.X / 0.05), np.floor(f.Y / 0.05)) - 0.5) * 0.22
    put(S, f, (rad <= 0.27) & (f.Z <= zt), np.where(f.Z < 0.66, m("coal"), np.where(f.Z < 0.82, m("ember"), m("fire"))),
        0.0, glow=f.Z >= 0.58, noise=0.12)
    return S


def crates_pile():
    S = Vox(-0.6, 0.6, -0.6, 0.6, 1.3)
    crate(S, -0.15, 0.1, 0.0, 0.45, 0.42, d=0.4, seed=2)
    crate(S, 0.3, -0.1, 0.0, 0.38, 0.36, seed=5)
    crate(S, -0.12, 0.1, 0.42, 0.34, 0.33, seed=8)
    return S


def sacks_pile():
    S = Vox(-0.6, 0.6, -0.6, 0.6, 1.3)
    for k, (x, y, z) in enumerate(((-0.2, 0.1, 0.0), (0.15, 0.15, 0.0), (0.0, -0.2, 0.0), (-0.03, 0.05, 0.33))):
        sack(S, x, y, z, r=0.2, h=0.44, seed=k + 3, name="linen" if k % 2 == 0 else "straw")
    return S


def fence_plank(gate=False):
    S = Vox(-0.5, 0.5, -0.12, 0.12, 1.05)
    for z in (0.28, 0.62):
        box(S, -0.5, 0.5, 0.0, 0.032, z, z + 0.055, m("woodd"), tone=lambda s: (hsh(np.floor(s.X / 0.2)) - 0.5) * 0.1)
    for k in range(6):
        x = -0.42 + k * 0.168
        top = 0.84 + 0.03 * (k % 2)
        s = sub(S, x - 0.052, x + 0.052, -0.03, 0.0, 0.04, top + 0.05)
        pt = top - np.abs(s.X - x) * 0.55
        put(S, s, s.Z <= pt + 0.05, m("plank"), (hsh(k, 3) - 0.5) * 0.15 + (hsh(np.floor(s.X / 0.02), 1) - 0.5) * 0.08, noise=0.025)
        for z in (0.30, 0.64):
            box(S, x - 0.008, x + 0.008, -0.033, -0.03, z + 0.02, z + 0.035, m("iron"), tone=0.04)
    if gate:
        beam_between(S, (-0.44, -0.04, 0.3), (0.44, -0.04, 0.8), 0.024, "woodd", -0.02)
        box(S, -0.45, -0.38, -0.05, -0.03, 0.33, 0.4, m("iron"), tone=0.03)
        box(S, -0.45, -0.38, -0.05, -0.03, 0.66, 0.73, m("iron"), tone=0.03)
        box(S, 0.36, 0.42, -0.05, -0.03, 0.5, 0.54, m("iron"), tone=0.04)
    return S


def fence_post_plank():
    S = Vox(-0.15, 0.15, -0.15, 0.15, 1.05)
    post(S, 0, 0, 0.0, 0.95, 0.055, "woodd", seed=3)
    s = sub(S, -0.08, 0.08, -0.08, 0.08, 0.95, 1.05)
    k = np.clip((s.Z - 0.95) / 0.1, 0, 1)
    put(S, s, np.maximum(np.abs(s.X), np.abs(s.Y)) <= 0.075 * (1 - 0.85 * k), m("woodd"), 0.03)
    return S


def fence_stone():
    S = Vox(-0.5, 0.5, -0.12, 0.12, 0.7)
    top = lambda s: 0.47 + 0.07 * hsh(np.floor(s.X / 0.14), 2)
    stone_mass(S, -0.5, 0.5, -0.1, 0.1, 0.0, 0.62, "stone", "stoned", rowh=0.12, bw=0.2, seed=4, topfn=top)
    return S


def fence_post_stone():
    S = Vox(-0.18, 0.18, -0.18, 0.18, 0.78)
    stone_mass(S, -0.11, 0.11, -0.11, 0.11, 0.0, 0.6, "stone", "stoned", rowh=0.12, bw=0.22, seed=6)
    box(S, -0.135, 0.135, -0.135, 0.135, 0.6, 0.65, m("stonel"), tone=0.03)
    s = sub(S, -0.12, 0.12, -0.12, 0.12, 0.65, 0.76)
    k = np.clip((s.Z - 0.65) / 0.11, 0, 1)
    put(S, s, np.maximum(np.abs(s.X), np.abs(s.Y)) <= 0.12 * (1 - 0.8 * k), m("stonel"), 0.04)
    return S


def fence_wattle():
    S = Vox(-0.5, 0.5, -0.1, 0.1, 0.9)
    for x in (-0.45, -0.3, -0.15, 0.0, 0.15, 0.3, 0.45):
        lathe(S, x, 0, 0.0, 0.8 + 0.03 * (hsh(x * 10, 1) > 0.5), lambda Z: 0.026, "log", 0.0, rmax=0.03)
    s = sub(S, -0.5, 0.5, -0.07, 0.07, 0.07, 0.72)
    rows = np.floor(s.Z / 0.055)
    wv = np.sin((s.X + 0.5) / 0.15 * math.pi + rows * math.pi) * 0.032
    put(S, s, (np.abs(s.Y - wv) <= 0.026) & ((s.Z / 0.055) % 1 < 0.78),
        np.where(hsh(rows, 3) > 0.5, m("wattle"), m("log")), (hsh(rows, 5) - 0.5) * 0.18, noise=0.04)
    return S


def fence_post_wattle():
    S = Vox(-0.15, 0.15, -0.15, 0.15, 1.0)
    lathe(S, 0, 0, 0.0, 0.92, lambda Z: 0.045 - 0.012 * (Z > 0.85), "log", lambda s, r, a: (hsh(np.floor(a * 2), 3) - 0.5) * 0.15)
    return S


def hitching_post():
    S = Vox(-0.5, 0.5, -0.15, 0.15, 1.0)
    for x in (-0.4, 0.4):
        post(S, x, 0, 0.0, 0.88, 0.05, "woodd", seed=int(x * 10) + 4)
        box(S, x - 0.065, x + 0.065, -0.065, 0.065, 0.0, 0.05, m("stonel"), tone=0.0)
    planks(S, -0.46, 0.46, -0.03, 0.03, 0.70, 0.80, "wood", run="x", pw=0.05, seed=3)
    ring(S, -0.12, -0.045, 0.64, 0.045, 0.009, "xz", "iron", tone=0.03)
    ring(S, 0.14, -0.045, 0.64, 0.045, 0.009, "xz", "iron", tone=0.03)
    for x in (-0.4, 0.4):
        s = sub(S, x - 0.06, x + 0.06, -0.06, 0.06, 0.62, 0.7)
        put(S, s, True, m("rope"), (hsh(np.floor(s.Z / 0.02), 2) - 0.5) * 0.2)
    return S


def notice_board():
    S = Vox(-0.55, 0.55, -0.2, 0.2, 1.95)
    for x in (-0.44, 0.44):
        post(S, x, 0, 0.0, 1.62, 0.04, "woodd", seed=int(x * 9))
    planks(S, -0.46, 0.46, -0.02, 0.025, 0.78, 1.52, "wood", run="z", pw=0.1, seed=8)
    for (z0_, z1_) in ((0.78, 0.82), (1.48, 1.52)):
        box(S, -0.47, 0.47, -0.03, 0.03, z0_, z1_, m("woodd"), tone=0.0)
    for x in (-0.46, 0.46):
        box(S, x - 0.02, x + 0.02, -0.03, 0.03, 0.78, 1.52, m("woodd"), tone=0.0)
    notes = ((-0.28, 1.2, 0.1, 0.15), (-0.06, 1.28, 0.09, 0.12), (0.18, 1.1, 0.12, 0.17), (0.3, 1.32, 0.08, 0.1), (-0.2, 0.95, 0.1, 0.1))
    for k, (x, z, w, h) in enumerate(notes):
        box(S, x - w / 2, x + w / 2, -0.036, -0.03, z - h / 2, z + h / 2, m("paper") if k % 2 else m("linen"), tone=(hsh(k, 4) - 0.5) * 0.1)
        box(S, x - 0.008, x + 0.008, -0.04, -0.036, z + h / 2 - 0.02, z + h / 2, m("red"), tone=0.0)
    s = sub(S, -0.52, 0.52, -0.17, 0.17, 1.52, 1.78)
    put(S, s, (s.Z - 1.52) <= (0.17 - np.abs(s.Y)) * 1.5 + 0.0, m("slate"), (hsh(np.floor(s.X / 0.08), np.floor(s.Z / 0.045)) - 0.5) * 0.1)
    return S


def pole():
    S = Vox(-0.15, 0.15, -0.15, 0.15, 2.65)
    post(S, 0, 0, 0.0, 2.35, 0.04, "woodd", seed=2)
    box(S, -0.07, 0.07, -0.07, 0.07, 0.0, 0.06, m("stonel"), tone=0.0)
    box(S, -0.06, 0.06, -0.06, 0.06, 2.0, 2.04, m("iron"), tone=0.03)
    lantern_cage(S, 0, 0, 2.28, a=0.05, h=0.15, cap=False)
    s = sub(S, -0.07, 0.07, -0.07, 0.07, 2.43, 2.56)
    k = np.clip((s.Z - 2.43) / 0.13, 0, 1)
    put(S, s, np.maximum(np.abs(s.X), np.abs(s.Y)) <= 0.07 * (1 - 0.85 * k), m("iron"), 0.02)
    return S


def market_cross():
    S = Vox(-0.6, 0.6, -0.6, 0.6, 2.45)
    for k in range(3):
        a = 0.52 - k * 0.12
        stone_mass(S, -a, a, -a, a, k * 0.15, (k + 1) * 0.15, "stonel", "stone", rowh=0.15, bw=0.26, seed=k + 2, recess=1.0)
    lathe(S, 0, 0, 0.45, 1.95, lambda Z: 0.075 - 0.025 * np.clip((Z - 0.6) / 1.35, 0, 1) * 0.0 + 0.0, "stonel",
          lambda s, r, a: (hsh(np.floor(s.Z / 0.16), 7) - 0.5) * 0.16, rmax=0.1,
          mask=lambda s, r, a: ST.oct_rad(s.X, s.Y) <= (0.075 - 0.02 * np.clip((s.Z - 0.6) / 1.35, 0, 1)) * 1.0)
    box(S, -0.1, 0.1, -0.1, 0.1, 0.45, 0.58, m("stonel"), tone=0.02)
    box(S, -0.3, 0.3, -0.045, 0.045, 1.58, 1.72, m("stonel"), tone=0.02)
    for sx in (-1, 1):
        box(S, sx * 0.3 - 0.04 + (sx > 0) * 0.0, sx * 0.3 + 0.04, -0.06, 0.06, 1.56, 1.74, m("stonel"), tone=0.04)
    box(S, -0.06, 0.06, -0.06, 0.06, 1.95, 2.1, m("stonel"), tone=0.04)
    s = sub(S, -0.07, 0.07, -0.07, 0.07, 2.1, 2.3)
    k = np.clip((s.Z - 2.1) / 0.2, 0, 1)
    put(S, s, np.maximum(np.abs(s.X), np.abs(s.Y)) <= 0.07 * (1 - k), m("stonel"), 0.05)
    return S


def well():
    S = Vox(-0.7, 0.7, -0.7, 0.7, 2.45)
    h0 = 0.8
    ang_blocks = lambda s, r, a: np.floor((a + math.pi) / (2 * math.pi) * 16)
    lathe(S, 0, 0, 0.0, h0, lambda Z: 0.56 + 0.0 * Z,
          lambda s, r, a: np.where(hsh(ang_blocks(s, r, a), np.floor(s.Z / 0.14), 3) > 0.5, m("stone"), m("stoned")),
          lambda s, r, a: (hsh(ang_blocks(s, r, a), np.floor(s.Z / 0.14), 4) - 0.5) * 0.2,
          mask=lambda s, r, a: (r > 0.38) & ~(((((s.Z) / 0.14) % 1) < 0.1) & (r > 0.52)) &
          ~((((a + math.pi) / (2 * math.pi) * 16) % 1 < 0.06) & (r > 0.52)))
    lathe(S, 0, 0, h0 - 0.04, h0, lambda Z: 0.60, "stonel", 0.03, mask=lambda s, r, a: r > 0.36)
    lathe(S, 0, 0, 0.0, 0.5, lambda Z: 0.4, "water", 0.0, mask=lambda s, r, a: (r <= 0.38) & (s.Z > 0.44))
    for x in (-0.5, 0.5):
        post(S, x, 0, h0 - 0.04, 1.75, 0.045, "woodd", seed=int(x * 6) + 1)
    box(S, -0.56, 0.56, -0.04, 0.04, 1.5, 1.58, m("woodd"), tone=lambda s: (hsh(np.floor(s.X / 0.04)) - 0.5) * 0.1)
    lathe(S, 0, 0, 0, 0, lambda Z: 0.0, "wood")
    s = sub(S, -0.5, 0.5, -0.05, 0.05, 1.15, 1.3)
    put(S, s, np.hypot(s.Y, s.Z - 1.22) <= 0.06, m("wood"), (hsh(np.floor(s.X / 0.05)) - 0.5) * 0.1)
    beam_between(S, (-0.5, 0.0, 1.22), (-0.62, -0.1, 1.22), 0.018, "iron", 0.0)
    beam_between(S, (0.0, 0.0, 1.2), (0.0, 0.0, 0.92), 0.008, "rope", 0.0)
    lathe(S, 0, 0, 0.84, 0.94, lambda Z: 0.07 + 0.02 * (Z - 0.84) / 0.1, "barrel",
          lambda s, r, a: (hsh(np.floor(a * 2), 3) - 0.5) * 0.1, mask=lambda s, r, a: (r > 0.055) | (s.Z < 0.85))
    S2 = [ST.gable_spec("common", -0.68, 0.68, -0.4, 0.4, 1.62, 0.9, ridge="x", T=0.1, seed=5)]
    ST.paint_roofs(S, S2)
    return S


# --- stall and awnings ---------------------------------------------------------------------------------------
def canvas(S, x0, x1, y0, y1, zf, zb, ca, cb, seed=1, sag=0.03, valance=True, stripe=0.2):
    """Striped canvas pitched from the front edge (y0, low at zf) to the back (y1, zb), scalloped valance."""
    s = sub(S, x0, x1, y0, y1, min(zf, zb) - 0.12, max(zf, zb) + 0.05)
    f = (s.Y - y0) / (y1 - y0)
    xs = (s.X - x0)
    zt = zf + (zb - zf) * f - sag * np.sin(np.pi * ((xs / stripe) % 1)) * (1 - 0.5 * f)
    ix = np.floor(xs / stripe)
    col = np.where(ix % 2 == 0, m(ca), m(cb))
    fold = (((xs / stripe) % 1) < 0.05) * -0.1
    put(S, s, (s.Z <= zt) & (s.Z > zt - 0.04), col, fold + (hsh(ix, seed) - 0.5) * 0.06, noise=0.03)
    if valance:
        s2 = sub(S, x0, x1, y0 - 0.0, y0 + 0.04, zf - 0.2, zf + 0.03)
        ph = ((s2.X - x0) / stripe) % 1
        low = zf - 0.045 - 0.06 * np.sin(np.pi * ph) ** 0.8
        iz = np.floor((s2.X - x0) / stripe)
        put(S, s2, (s2.Z >= low) & (s2.Z <= zf + 0.01), np.where(iz % 2 == 0, m(ca), m(cb)), (hsh(iz, seed + 1) - 0.5) * 0.06, noise=0.03)


def awning_piece(n, col):
    S = Vox(-0.6, n - 0.4, -W - 1.0, W, 2.5, 1.5)
    yf, yb = -W - 0.82, -W + GV
    canvas(S, -0.5, n - 0.5, yf, yb, 1.85, 2.2, col, "cream", seed=n, sag=0.035)
    box(S, -0.5, n - 0.5, yf - 0.01, yf + 0.014, 1.86, 1.89, m("iron"), tone=0.03)       # front rod
    for k in range(n + 1):
        x = min(max(-0.5 + k, -0.47), n - 0.53)
        beam_between(S, (x, -W - 0.01, 1.86), (x, yf + 0.03, 1.855), 0.009, "iron", 0.03)
        beam_between(S, (x, -W - 0.01, 1.96), (x, -W - 0.5, 1.862), 0.007, "iron", 0.02)
    return S


def awning_edge(col="red"):
    S = Vox(-0.55, 0.55, -0.78, 0.05, 2.4, 1.5)
    yf, yb = -0.68, -0.02
    canvas(S, -0.5, 0.5, yf, yb, 1.85, 2.15, col, "cream", seed=2, sag=0.03)
    for x in (-0.47, 0.47):
        beam_between(S, (x, -0.0, 1.9), (x, yf + 0.03, 1.855), 0.009, "iron", 0.03)
    return S


def stall_piece(col):
    S = Vox(-0.75, 1.75, -0.75, 0.75, 2.4)
    cx, cy = 0.5, 0.0
    w, d = 1.7, 1.0
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    for (px, py, zh) in ((x0, y0, 1.95), (x1, y0, 1.95), (x0, y1, 1.65), (x1, y1, 1.65)):
        post(S, px, py, 0.0, zh, 0.04, "woodd", seed=int(px * 7 + py * 3))
        box(S, px - 0.055, px + 0.055, py - 0.055, py + 0.055, 0.0, 0.05, m("stonel"), tone=0.0)
    planks(S, x0, x1, y1 - 0.04, y1, 0.05, 1.6, "plank", run="z", pw=0.11, seed=3)
    box(S, x0, x1, y1 - 0.05, y1, 1.0, 1.04, m("woodd"), tone=0.0)
    # counter: vertical board front, overhanging top, lower shelf
    planks(S, x0 + 0.05, x1 - 0.05, y0 + 0.12, y0 + 0.5, 0.0, 0.62, "plank", run="z", pw=0.1, seed=5)
    for x in np.linspace(x0 + 0.08, x1 - 0.08, 5):
        box(S, x - 0.012, x + 0.012, y0 + 0.1, y0 + 0.12, 0.04, 0.6, m("woodd"), tone=0.0)
    box(S, x0 + 0.03, x1 - 0.03, y0 + 0.1, y0 + 0.54, 0.62, 0.68, m("woodl"), tone=lambda s: (hsh(np.floor(s.X / 0.1)) - 0.5) * 0.14)
    box(S, x0 + 0.03, x1 - 0.03, y0 + 0.1, y0 + 0.115, 0.6, 0.64, m("woodd"), tone=0.0)
    canvas(S, x0 - 0.12, x1 + 0.12, y0 - 0.2, y1 + 0.12, 1.98, 1.62, col, "cream", seed=4, sag=0.04)
    for x in (x0, x1):
        beam_between(S, (x, y0 - 0.02, 1.94), (x, y0 - 0.2, 1.97), 0.009, "iron", 0.02)
    if col == "red":                                   # apples in crates
        for k in range(3):
            gx = x0 + 0.3 + k * 0.5
            planks(S, gx - 0.17, gx + 0.17, y0 + 0.17, y0 + 0.45, 0.68, 0.8, "plank", run="x", pw=0.05, seed=k)
            for j in range(7):
                ball(S, gx - 0.13 + (j % 4) * 0.087, y0 + 0.24 + (j // 4) * 0.12 + 0.02 * (j % 2), 0.81, 0.04, 0.04, 0.035,
                     "flower1" if (j + k) % 3 else "flower2", seed=j + k)
    elif col == "ochre":                               # loaves and sheaves
        for k in range(4):
            gx = x0 + 0.25 + k * 0.4
            for j in range(2):
                ball(S, gx - 0.07 + j * 0.14, y0 + 0.3, 0.74, 0.075, 0.055, 0.05, "hay" if (k + j) % 2 else "ochre", seed=k * 3 + j, rough=0.2)
    else:                                              # cloth bolts
        for k in range(4):
            gx = x0 + 0.25 + k * 0.4
            box(S, gx - 0.13, gx + 0.13, y0 + 0.2, y0 + 0.45, 0.68, 0.9, m(["red", "blue", "ochre", "cream"][k % 4]),
                tone=lambda s: (hsh(np.floor(s.X / 0.025)) - 0.5) * 0.12, noise=0.04)
    barrel(S, x1 + 0.28, y0 + 0.2, 0.0, r=0.17, h=0.42, seed=3)
    crate(S, x0 - 0.3, y0 + 0.25, 0.0, 0.3, 0.3, seed=9)
    return S


# --- signs ---------------------------------------------------------------------------------------------------
def sign(trade):
    S = Vox(-0.12, 0.12, -0.8, 0.05, 2.62, 1.45)
    mi = m("iron")
    yw = -W
    box(S, -0.012, 0.012, yw - 0.66, yw, 2.3, 2.33, mi, tone=0.03)
    beam_between(S, (0, yw - 0.01, 2.04), (0, yw - 0.40, 2.3), 0.011, "iron", 0.02)
    ring(S, 0, yw - 0.15, 2.2, 0.07, 0.008, "yz", "iron", tone=0.03, arc=(math.pi * 0.05, math.pi * 1.1))
    box(S, -0.03, 0.03, yw - 0.025, yw, 2.0, 2.36, mi, tone=0.02)
    box(S, -0.014, 0.014, yw - 0.69, yw - 0.64, 2.3, 2.36, mi, tone=0.05)
    if trade is None:
        return S
    y0, y1, z0, z1 = yw - 0.67, yw - 0.1, 1.5, 2.08
    for y in (y0 + 0.05, y1 - 0.05):
        beam_between(S, (0, y, 2.3), (0, y, z1), 0.004, "iron", 0.0)
    box(S, -0.03, 0.03, y0, y1, z0, z1, m("woodd"), tone=0.0)                                # frame
    box(S, -0.018, 0.018 + 0.012, y0 + 0.035, y1 - 0.035, z0 + 0.035, z1 - 0.035, m("sign"), tone=0.0)      # field
    ic = FAM.ICONS[trade]
    col = ic[7]
    cn = {"log": "woodl", "stone": "stonel", "iron": "iron2", "coal": "coal"}.get(col, col)
    iw, ih = y1 - y0 - 0.12, z1 - z0 - 0.12
    grid = np.array([[c == "#" for c in row] for row in ic[:7]])
    s = sub(S, 0.012, 0.034, y0 + 0.06, y1 - 0.06, z0 + 0.06, z1 - 0.06)
    iy = np.clip(np.floor((s.Y - (y0 + 0.06)) / (iw / 7)).astype(int), 0, 6)
    iz = np.clip(6 - np.floor((s.Z - (z0 + 0.06)) / (ih / 7)).astype(int), 0, 6)
    put(S, s, grid[iz, iy], m(cn), (hsh(iy, iz, 3) - 0.5) * 0.1, noise=0.03)
    return S


def sign_L_bracket():
    return sign(None)


# --------------------------------------------------------------------------------------------------------------
# Dressing
# --------------------------------------------------------------------------------------------------------------
def dress(fn, size=0.7, h=2.0):
    def run():
        S = Vox(-size, size, -size, size, h)
        fn(S)
        return S
    return run


def D_barrels(n):
    def f(S):
        for k, (x, y) in enumerate([(0, 0), (0.3, 0.15), (-0.25, 0.2)][:n]):
            barrel(S, x, y, 0.0, r=0.2 - 0.02 * k, h=0.52 - 0.05 * k, seed=k + 2, tilt_seed=k)
    return f


def D_crates(n):
    def f(S):
        for k, (x, y, z, w) in enumerate([(0, 0, 0, 0.42), (0.35, 0.1, 0, 0.34), (0.05, 0.05, 0.42, 0.3)][:n]):
            crate(S, x, y, z, w, w * 0.92, seed=k + 2)
    return f


def D_sacks(n):
    def f(S):
        for k, (x, y, z) in enumerate(((0, 0, 0), (0.3, 0.12, 0), (0.12, 0.05, 0.3))[:n]):
            sack(S, x, y, z, r=0.18, h=0.42, seed=k + 3, name="linen" if k != 1 else "straw")
    return f


def D_kegs(S):
    for x in (-0.25, 0.25):
        barrel(S, x, 0.0, 0.0, r=0.2, h=0.5, seed=4, tilt_seed=x)
    barrel(S, 0, 0.0, 0.5, r=0.18, h=0.44, seed=6)


def D_logs(S):
    for k, (y, z) in enumerate(((-0.25, 0.12), (0.0, 0.12), (0.25, 0.12), (-0.12, 0.33), (0.13, 0.33))):
        s = sub(S, -0.45, 0.45, y - 0.125, y + 0.125, z - 0.125, z + 0.125)
        rr = np.hypot(s.Y - y, s.Z - z)
        ang = np.arctan2(s.Z - z, s.Y - y)
        end = np.abs(s.X) > 0.435
        rings = (np.floor(rr / 0.022) % 2 == 0)
        put(S, s, rr <= 0.115 + 0.006 * hsh(k, np.floor(s.X / 0.1)),
            np.where(end, m("endgrain"), m("log")),
            np.where(end, np.where(rings, -0.06, 0.02), (hsh(np.floor(ang * 3), k) - 0.5) * 0.16), noise=0.03)


def D_hay_bales(S):
    for k, (x, y, z) in enumerate(((-0.2, 0, 0), (0.2, 0, 0), (0, 0, 0.36))):
        s = sub(S, x - 0.19, x + 0.19, y - 0.3, y + 0.3, z, z + 0.36)
        st = hsh(np.floor(s.X / GV) * 1.3, np.floor(s.Y / 0.06) + k, np.floor(s.Z / 0.05))
        put(S, s, True, np.where(st > 0.7, m("straw"), m("hay")), (st - 0.5) * 0.2, noise=0.05)
        for yy in (-0.15, 0.15):
            box(S, x - 0.195, x + 0.195, y + yy - 0.012, y + yy + 0.012, z - 0.0, z + 0.365, m("rope"), tone=0.0)


def D_coal_heap(S):
    s = sub(S, -0.4, 0.4, -0.4, 0.4, 0, 0.38)
    rr = np.hypot(s.X, s.Y)
    put(S, s, s.Z < 0.34 * (1 - rr / 0.4) + 0.05 * hsh(np.floor(s.X / 0.05), np.floor(s.Y / 0.05)), m("coal"), 0.0, noise=0.2)


def D_sawhorse(S):
    planks(S, -0.4, 0.4, -0.03, 0.03, 0.55, 0.63, "wood", run="x", pw=0.05, seed=3)
    for x in (-0.3, 0.3):
        for sg in (-1, 1):
            beam_between(S, (x, sg * 0.03, 0.58), (x, sg * 0.22, 0.0), 0.022, "woodd", 0.0)
    beam_between(S, (-0.3, 0, 0.3), (0.3, 0, 0.3), 0.014, "woodd", 0.0)
    planks(S, -0.45, 0.2, -0.09, 0.09, 0.63, 0.77, "log", run="x", pw=0.07, seed=5)


def D_bolts(S):
    cols = ["red", "blue", "ochre", "cream", "purple"]
    for k in range(5):
        x = -0.36 + k * 0.18
        s = sub(S, x - 0.09, x + 0.09, -0.26, 0.26, 0, 0.2)
        r_ = np.hypot(s.X - x, s.Z - 0.1)
        put(S, s, r_ <= 0.095, m(cols[k]), (hsh(np.floor(s.Y / 0.03), k) - 0.5) * 0.12 - 0.08 * (r_ < 0.03), noise=0.03)
        box(S, x - 0.012, x + 0.012, -0.265, -0.255, 0.06, 0.14, m("cream"), tone=0.0)


def D_dye_vats(S):
    for x, col in ((-0.25, "purple"), (0.25, "blue")):
        lathe(S, x, 0, 0, 0.42, lambda Z: 0.22 + 0.012 * np.sin((Z / 0.42) * math.pi), lambda s, r, a: np.where(
            (np.abs(s.Z - 0.1) < 1.3 * GV) | (np.abs(s.Z - 0.32) < 1.3 * GV), m("iron"), m("barrel")),
            lambda s, r, a: (hsh(np.floor(a / (2 * math.pi) * 14), 3) - 0.5) * 0.15,
            mask=lambda s, r, a: ~((s.Z > 0.4) & (r < 0.19)))
        lathe(S, x, 0, 0.35, 0.4, lambda Z: 0.195, col, lambda s, r, a: (hsh(np.floor(s.X / 0.04), np.floor(s.Y / 0.04)) - 0.5) * 0.12)


def D_bottles(S):
    box(S, -0.35, 0.35, -0.15, 0.15, 0, 0.5, m("woodd"), tone=0.0)
    box(S, -0.37, 0.37, -0.17, 0.17, 0.5, 0.54, m("woodl"), tone=0.0)
    mags = set()
    for k in range(6):
        x = -0.28 + k * 0.11
        nm_ = m(("purple", "blue", "purple")[k % 3])
        mags.add(nm_)
        lathe(S, x, 0, 0.54, 0.54 + 0.1 + 0.05 * (k % 2), lambda Z: 0.045 - 0.025 * (Z > 0.6 + 0.05 * (k % 2)), nm_, 0.0)
        s = sub(S, x - 0.06, x + 0.06, -0.06, 0.06, 0.54, 0.64)
        S.glow[s.sl] |= S.occ[s.sl] & (S.mat[s.sl] == nm_)
    S.magic_mats = mags


def D_anvil(S):
    stone_mass(S, -0.12, 0.12, -0.12, 0.12, 0.0, 0.0, "stone", "stoned") if False else None
    lathe(S, 0, 0, 0.0, 0.42, lambda Z: 0.2, "log", lambda s, r, a: (hsh(np.floor(a * 2.5), 3) - 0.5) * 0.18,
          mask=lambda s, r, a: ~((s.Z < 0.04) & False))
    box(S, -0.09, 0.09, -0.1, 0.1, 0.42, 0.56, m("iron"), tone=0.04)
    box(S, -0.25, 0.22, -0.11, 0.11, 0.56, 0.7, m("iron"), tone=0.06)
    box(S, -0.25, 0.22, -0.11, 0.11, 0.7, 0.72, m("iron2"), tone=0.1)
    s = sub(S, 0.2, 0.4, -0.06, 0.06, 0.6, 0.72)
    put(S, s, (s.X - 0.2) < (s.Z - 0.6) * 1.8 + 0.0, m("iron"), 0.05)
    for z in (0.12, 0.3):
        s = sub(S, -0.23, 0.23, -0.23, 0.23, z, z + 0.025)
        put(S, s, (np.hypot(s.X, s.Y) <= 0.205 + 0.008) & (np.hypot(s.X, s.Y) > 0.19), m("iron"), 0.0)


def D_quench(S):
    barrel(S, 0, 0, 0.0, r=0.3, h=0.4, seed=7)
    lathe(S, 0, 0, 0.33, 0.37, lambda Z: 0.26, "water", 0.0)


def D_trough(S):
    for x in (-0.36, 0.36):
        planks(S, x - 0.04, x + 0.04, -0.2, 0.2, 0.0, 0.1, "woodd", run="x", pw=0.05, seed=2)
    planks(S, -0.46, 0.46, -0.2, 0.2, 0.1, 0.46, "plank", run="x", pw=0.06, seed=4)
    box(S, -0.42, 0.42, -0.16, 0.16, 0.37, 0.43, m("water"), tone=0.0)
    for x in (-0.3, 0.3):
        box(S, x - 0.012, x + 0.012, -0.205, 0.205, 0.1, 0.46, m("iron"), tone=0.02)


def D_chopping_block(S):
    lathe(S, 0, 0, 0.0, 0.4, lambda Z: 0.22, lambda s, r, a: np.where(s.Z > 0.4 - GV * 1.5, m("endgrain"), m("log")),
          lambda s, r, a: np.where(s.Z > 0.4 - GV * 1.5, np.where(np.floor(r / 0.03) % 2 == 0, -0.07, 0.02),
                                   (hsh(np.floor(a * 2.5), 3) - 0.5) * 0.18))
    s = sub(S, -0.03, 0.03, -0.26, 0.1, 0.38, 0.8)
    put(S, s, np.abs((s.Z - 0.42) - (-0.0 - s.Y) * 1.3) < 0.025, m("log"), 0.0)
    box(S, -0.025, 0.025, -0.03, 0.12, 0.36, 0.46, m("steel"), tone=0.0)


def D_tool_rack(S):
    planks(S, -0.42, 0.42, 0.34, 0.4, 0.4, 1.5, "woodd", run="z", pw=0.1, seed=3)
    box(S, -0.44, 0.44, 0.31, 0.4, 1.46, 1.52, m("woodl"), tone=0.0)
    for k, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
        box(S, x - 0.014, x + 0.014, 0.3, 0.34, 0.55, 1.35, m("log"), tone=0.0)
        box(S, x - 0.06, x + 0.06, 0.3, 0.34, 1.2 if k % 2 else 0.55, 1.35 if k % 2 else 0.7, m("steel"), tone=0.0)


def D_herbs(S):
    box(S, -0.4, 0.4, -0.12, -0.05, 1.9, 1.96, m("woodd"), tone=0.0)
    for k in range(6):
        x = -0.33 + k * 0.13
        box(S, x - 0.004, x + 0.004, -0.09, -0.08, 1.86, 1.9, m("rope"), tone=0.0)
        ball(S, x, -0.085, 1.73, 0.05, 0.04, 0.15, ("foliage1", "foliage3", "ochre", "flower4")[k % 4], seed=k, rough=0.3)


def D_hides(S):
    for x in (-0.38, 0.38):
        post(S, x, 0, 0.0, 1.3, 0.03, "woodd", seed=int(x * 9))
    box(S, -0.4, 0.4, -0.02, 0.02, 1.2, 1.27, m("woodd"), tone=0.0)
    for k in range(5):
        x = -0.3 + k * 0.15
        s = sub(S, x - 0.065, x + 0.065, -0.05, 0.0, 0.55, 1.2)
        put(S, s, np.abs(s.X - x) < 0.065 - 0.02 * np.clip((0.7 - s.Z) / 0.15, 0, 1) - 0.01 * hsh(np.floor(s.Z / 0.05), k),
            m("leather"), (hsh(k, 6) - 0.5) * 0.2, noise=0.05)


def dressing_builder(pid):
    table = {"anvil_out": dress(D_anvil), "coal_heap": dress(D_coal_heap), "quench_barrel": dress(D_quench),
             "log_pile": dress(D_logs), "sawhorse": dress(D_sawhorse), "cloth_bolts": dress(D_bolts),
             "dye_vats": dress(D_dye_vats), "glow_bottles": dress(D_bottles), "keg_stack": dress(D_kegs),
             "trough_out": dress(D_trough), "hay_bales": dress(D_hay_bales), "chopping_block_out": dress(D_chopping_block)}
    if pid in table:
        return table[pid]
    for n in (1, 2, 3):
        if pid == f"barrels_{n}":
            return dress(D_barrels(n))
        if pid == f"crates_{n}":
            return dress(D_crates(n), h=1.4)
        if pid == f"sacks_{n}":
            return dress(D_sacks(n))
    f = pid[-1] if pid.endswith(("_L", "_R")) else None
    base = pid[:-2] if f else pid
    one = {"tool_rack_out": dress(D_tool_rack), "herbs_hanging": dress(D_herbs, h=2.2), "drying_hides": dress(D_hides)}.get(base)
    if one is not None:
        return (lambda: rot(one(), 1)) if f == "R" else one
    return None


# --------------------------------------------------------------------------------------------------------------
# Greenery: planters (trees, shrubs and hedges are omitted in kit v3)
# --------------------------------------------------------------------------------------------------------------
def planter(k):
    S = Vox(-0.4, 0.4, -0.4, 0.4, 1.0)
    if k == 1:   # clay urn with a rolled rim and a band of relief
        lathe(S, 0, 0, 0.0, 0.4, lambda Z: 0.1 + 0.15 * np.sin(np.clip(Z / 0.4, 0, 1) * math.pi * 0.85 + 0.25) + 0.03 * (Z > 0.37),
              lambda s, r, a: m("pot"), lambda s, r, a: (hsh(np.floor(a * 3), np.floor(s.Z / 0.05)) - 0.5) * 0.1
              + 0.07 * (np.abs(s.Z - 0.22) < 0.02), mask=lambda s, r, a: ~((s.Z > 0.36) & (r < 0.17)))
        lathe(S, 0, 0, 0.0, 0.05, lambda Z: 0.1, "stoned", 0.0)
        cz, rx = 0.4, 0.2
    else:        # timber planter box with iron straps on a stone plinth
        stone_mass(S, -0.3, 0.3, -0.3, 0.3, 0.0, 0.07, "stonel", "stone", rowh=0.07, bw=0.3, seed=4)
        planks(S, -0.29, 0.29, -0.29, 0.29, 0.07, 0.36, "wood", run="x", pw=0.07, seed=5)
        for x in (-0.2, 0.0, 0.2):
            box(S, x - 0.016, x + 0.016, -0.295, -0.285, 0.07, 0.36, m("iron"), tone=0.02)
            box(S, 0.285, 0.295, x - 0.016, x + 0.016, 0.07, 0.36, m("iron"), tone=0.02)
        box(S, -0.31, 0.31, -0.31, 0.31, 0.34, 0.37, m("woodd"), tone=0.0)
        box(S, -0.26, 0.26, -0.26, 0.26, 0.35, 0.37, m("dirt"), tone=0.0, noise=0.1)
        cz, rx = 0.37, 0.25
    leaves = ("foliage1", "foliage2", "foliage3")
    for j in range(7):
        a = j * 2.4
        ball(S, 0.55 * rx * math.cos(a) * (j > 0), 0.55 * rx * math.sin(a) * (j > 0), cz + 0.12 + 0.03 * (j % 3), 0.11, 0.11, 0.11,
             leaves[j % 3], seed=j, rough=0.4)
    fl = ("flower1", "flower2", "flower3", "flower4")
    for j in range(6):
        a = j * 1.1 + 0.4
        ball(S, 0.8 * rx * math.cos(a), 0.8 * rx * math.sin(a), cz + 0.2 + 0.04 * (j % 2), 0.035, 0.035, 0.035, fl[j % 4], seed=j + 3)
    return S


# --------------------------------------------------------------------------------------------------------------
# Restyle of the kit v2 builders that stay (recolour to the Garden District palette)
# --------------------------------------------------------------------------------------------------------------
_RESTYLED = [False]


def restyle():
    """Retint the kit v2 material tables the remaining v2 builders read (furniture, docks, ...)."""
    if _RESTYLED[0]:
        return

    def t(h):
        return (h, h, h)

    for k, n in (("wood", "wood"), ("woodd", "woodd"), ("iron", "iron"), ("red", "red"), ("blue", "blue"), ("ochre", "ochre"),
                 ("cream", "cream"), ("rope", "rope"), ("gold", "gold"), ("steel", "steel"), ("leather", "leather"),
                 ("linen", "linen"), ("straw", "straw"), ("stone", "stone"), ("clay", "clay"), ("brick", "brick"),
                 ("log", "log"), ("endgrain", "endgrain"), ("coal", "coal"), ("dirt", "dirt"), ("water", "water"),
                 ("purple", "purple"), ("green", "green")):
        FAM.RAW[k] = t(PAL[n])
    FAM.RAW["rust"] = t("#7a4a32")
    for nm_, val in (("IRON", PAL["iron"]), ("RED", PAL["red"]), ("BLUE", PAL["blue"]), ("OCHRE", PAL["ochre"]),
                     ("CREAM", PAL["cream"]), ("WOODD", PAL["woodd"]), ("ROPE", PAL["rope"]), ("WATER", PAL["water"]),
                     ("GOLD", PAL["gold"])):
        setattr(LM, nm_, t(val))
    _RESTYLED[0] = True


# --------------------------------------------------------------------------------------------------------------
# Dispatch
# --------------------------------------------------------------------------------------------------------------
def has(sheet):
    return os.environ.get("KIT3_PROPS", "1") != "0" and sheet in ("props", "dressing", "greenery", "furniture", "terrain", "docks_farm")


def _lr(fn, f):
    return (lambda: rot(fn(), 1)) if f == "R" else fn


def props_builder(pid):
    f = pid[-1] if pid.endswith(("_L", "_R")) else None
    base = pid[:-2] if f else pid
    if base.startswith("awning") and base != "awning":
        n = int(base[len("awning")])
        col = base.split("_")[1]
        return _lr(lambda: awning_piece(n, col), f)
    one = {"awning": lambda: awning_edge("red"), "lantern_wall": lantern_wall, "fence_plank": fence_plank,
           "fence_gate": lambda: fence_plank(True), "fence_stone": fence_stone, "fence_wattle": fence_wattle,
           "hitching_post": hitching_post, "notice_board": notice_board, "sign_bracket": lambda: sign(None)}
    import kit3_old as OLD
    if base in OLD.PROPS_LR:
        return _lr(OLD.PROPS_LR[base], f)
    if base in one:
        return _lr(one[base], f)
    if base.startswith("sign_"):
        return _lr(lambda: sign(base[5:]), f)
    if base.startswith("stall_"):
        col = base[6:]
        return _lr(lambda: stall_piece(col), f)
    cell = {"lantern_post": lantern_post, "brazier": brazier, "crates": crates_pile, "sacks": sacks_pile,
            "fence_plank_post": fence_post_plank, "fence_stone_post": fence_post_stone, "fence_wattle_post": fence_post_wattle,
            "market_cross": market_cross, "pole": pole, "well": well}
    if pid in OLD.PROPS:
        return OLD.PROPS[pid]
    if pid in cell:
        return cell[pid]
    if pid == "bench":
        import kit3_furn as FU
        return lambda: FU.furn_scene("bench")
    return None


def builder(sheet, pid):
    if not has(sheet):
        return None
    restyle()
    if sheet == "props":
        return props_builder(pid)
    if sheet == "dressing":
        return dressing_builder(pid)
    if sheet == "greenery":
        if pid.startswith("planter_"):
            k = int(pid[-1])
            return lambda: planter(k)
        return None
    import kit3_furn as FU
    if sheet == "furniture":
        return FU.builder(pid)
    import kit3_terrain as TE
    return TE.builder(sheet, pid)
