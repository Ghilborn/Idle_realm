"""Gate G7 direction mock-up: Garden District houses judged at REAL GAME SCALE (cheap, not a kit batch).

  blender -b --python tools/blender/kit2_garden_mockup.py -- --density=a|b|c [--scales=1.5,2.0] [--lights=day,dusk]
          [--samples=16] [--work=<dir>]
  blender -b --python tools/blender/kit2_garden_mockup.py -- --compose [--work=<dir>]
  --flat: unlit emission shading like kit v2 (render-time control only; not composed)

Densities (voxel edge in world units; kit v2 uses 0.045 = 3 sheet px at 1.5x):
  a = 0.015  (1/3 of kit v2: 1.0 px at 1.5x, 1.4 px at 2.0x)
  b = 0.0225 (1/2 of kit v2: 1.5 px at 1.5x, 2.0 px at 2.0x)
  c = 0.045  (kit v2 size, same design and lighting: the control row)

Scene: three original Garden-District-style houses (dark layered slate, dormers, chimneys, timber over plaster
and stone, bay windows, stone steps, lanterns, lit windows), a curved cobbled path with a stone kerb, a plaza
and a small fountain, on a plain lawn (no trees or bushes: owner, G7). Unlike kit v2 (flat emission tones),
everything is LIT: one warm key from the upper left, sky fill, real bounce light and AO, lamp point lights.

Each render IS a phone frame: 720x1280 px, orthographic iso camera at art scale s, rendered straight at
sheet resolution, i.e. exactly what the game shows when a sheet of scale s is drawn at camera zoom s (1:1).
--compose builds build/mockups/kit2/g7_direction.png (one row per option: reference scaled to the same house
size | kit v2 in game now | day | dusk), a half-size copy, g7_zoom.png (2x crops), and g7_costs.json.
"""
import json
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

ROOT = "A:/IdleRealm"
OUT = f"{ROOT}/build/mockups/kit2"
DENS = {"a": 0.015, "b": 0.0225, "c": 0.045}
W_PX, H_PX = 720, 1280
PPU1 = 64.0 / math.sqrt(2.0)  # px per world unit along a grid axis at art scale 1


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return {x.split("=")[0].lstrip("-"): (x.split("=", 1)[1] if "=" in x else "1") for x in a}


# =====================================================================================================
# Materials (sRGB albedo, per-voxel jitter, shader class)
# =====================================================================================================
MATS = [
    ("none", "#000000", 0.0, "solid"),
    ("slate", "#313b4a", 0.10, "solid"),
    ("slate_edge", "#5d6b80", 0.08, "solid"),
    ("ridge", "#3d4553", 0.06, "solid"),
    ("timber", "#3a2517", 0.14, "solid"),
    ("door", "#5a3922", 0.12, "solid"),
    ("plaster", "#d8c5a3", 0.05, "solid"),
    ("stone", "#8f887c", 0.10, "solid"),
    ("mortar", "#5b564f", 0.05, "solid"),
    ("step", "#aaa294", 0.07, "solid"),
    ("iron", "#26231f", 0.05, "solid"),
    ("glass", "#f7a446", 0.03, "glass"),
    ("glass_dim", "#7a5638", 0.03, "glass"),
    ("lamp", "#ffcf78", 0.02, "lamp"),
    ("cobble", "#aca79e", 0.10, "solid"),
    ("cmortar", "#6c6862", 0.06, "solid"),
    ("kerb", "#cfc8ba", 0.06, "solid"),
    ("water", "#4f9db6", 0.04, "water"),
    ("leaf", "#3d6831", 0.22, "solid"),
    ("fl_pink", "#e68aa7", 0.10, "solid"),
    ("fl_white", "#f0eadc", 0.05, "solid"),
    ("fl_yellow", "#eecd58", 0.08, "solid"),
    ("fl_red", "#c4453b", 0.08, "solid"),
    ("pot", "#8a4b33", 0.08, "solid"),
    ("chim", "#7b6c60", 0.10, "solid"),
    ("soil", "#3b2c22", 0.10, "solid"),
]
M = {m[0]: i for i, m in enumerate(MATS)}


def _hex(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


BASE = np.array([_hex(m[1]) for m in MATS], np.float32)
JIT = np.array([m[2] for m in MATS], np.float32)
CLS = np.array([m[3] for m in MATS])


def hsh(*a):
    s = 0.0
    for i, x in enumerate(a):
        s = s + np.asarray(x, np.float64) * (12.9898, 78.233, 37.719, 4.581, 91.37)[i]
    return np.modf(np.abs(np.sin(s) * 43758.5453))[0]


# =====================================================================================================
# Voxel field
# =====================================================================================================
class Sub:
    pass


class Field:
    def __init__(self, x0, x1, y0, y1, z0, z1, v):
        self.v = v
        self.o = np.array([math.floor(x0 / v) * v, math.floor(y0 / v) * v, math.floor(z0 / v) * v])
        self.n = tuple(int(math.ceil((b - a) / v)) for a, b in zip(self.o, (x1, y1, z1)))
        self.mat = np.zeros(self.n, np.uint8)
        self.tone = np.full(self.n, 128, np.uint8)
        self.lights = []  # (x, y, z, watts) in field-local coords
        self.doors = []   # (x, y, nx, ny): step end and outward normal

    def sub(self, x0, x1, y0, y1, z0, z1):
        v = self.v
        lo = np.ceil((np.array([x0, y0, z0]) - self.o) / v - 0.5).astype(int)
        hi = np.ceil((np.array([x1, y1, z1]) - self.o) / v - 0.5).astype(int)
        lo = np.clip(lo, 0, self.n)
        hi = np.clip(hi, 0, self.n)
        if np.any(hi <= lo):
            return None
        s = Sub()
        s.sl = tuple(slice(int(a), int(b)) for a, b in zip(lo, hi))
        s.shape = tuple(int(b - a) for a, b in zip(lo, hi))
        ix, iy, iz = (np.arange(a, b) for a, b in zip(lo, hi))
        s.I, s.J, s.K = ix[:, None, None], iy[None, :, None], iz[None, None, :]
        s.X = (self.o[0] + (s.I + 0.5) * v).astype(np.float32)
        s.Y = (self.o[1] + (s.J + 0.5) * v).astype(np.float32)
        s.Z = (self.o[2] + (s.K + 0.5) * v).astype(np.float32)
        return s

    def paint(self, s, mask, mid, tone=None):
        if s is None:
            return
        mask = np.broadcast_to(mask, s.shape)
        m = self.mat[s.sl]
        if isinstance(mid, np.ndarray):
            m[mask] = np.broadcast_to(mid, s.shape)[mask]
        else:
            m[mask] = mid
        if tone is not None:
            t = self.tone[s.sl]
            if isinstance(tone, np.ndarray):
                t[mask] = np.clip(np.broadcast_to(tone, s.shape)[mask], 0, 255).astype(np.uint8)
            else:
                t[mask] = int(tone)

    def box(self, x0, x1, y0, y1, z0, z1, mid, tone=None):
        s = self.sub(x0, x1, y0, y1, z0, z1)
        self.paint(s, True, mid, tone)

    def erase(self, x0, x1, y0, y1, z0, z1):
        s = self.sub(x0, x1, y0, y1, z0, z1)
        if s is not None:
            self.mat[s.sl] = 0


# --- face-relative helpers: (face, plane) = wall plane; u along the wall, d outward distance ------------
def _fbounds(face, plane, u0, u1, d0, d1):
    if face == "-y":
        return (u0, u1, plane - d1, plane - d0)
    if face == "+y":
        return (u0, u1, plane + d0, plane + d1)
    if face == "+x":
        return (plane + d0, plane + d1, u0, u1)
    return (plane - d1, plane - d0, u0, u1)  # -x


def _ud(s, face, plane):
    if face == "-y":
        return s.X, plane - s.Y
    if face == "+y":
        return s.X, s.Y - plane
    if face == "+x":
        return s.Y, s.X - plane
    return s.Y, plane - s.X


def fb(F, face, plane, u0, u1, z0, z1, d0, d1, mid, fn=None, tone=None, onwall=False):
    """Paint a box given in wall coordinates. onwall: only where the wall exists 0.03 behind the plane
    (skins and timber never stick out above a gable slope or into an opening)."""
    x0, x1, y0, y1 = _fbounds(face, plane, u0, u1, d0, d1)
    s = F.sub(x0, x1, y0, y1, z0, z1)
    if s is None:
        return
    U, D = _ud(s, face, plane)
    mask = True if fn is None else fn(U, s.Z, D)
    if onwall:
        px, py = fpos(face, plane, 0.0 if face in ("+x", "-x") else 0.0, -0.03)
        if face in ("-y", "+y"):
            j = int(np.clip(np.floor((py - F.o[1]) / F.v), 0, F.n[1] - 1))
            wl = (F.mat[s.sl[0], j, s.sl[2]] > 0)[:, None, :]
        else:
            i = int(np.clip(np.floor((px - F.o[0]) / F.v), 0, F.n[0] - 1))
            wl = (F.mat[i, s.sl[1], s.sl[2]] > 0)[None, :, :]
        mask = np.broadcast_to(mask, s.shape) & wl
    t = tone(U, s.Z, D) if callable(tone) else tone
    if mid == 0:
        m = F.mat[s.sl]
        m[np.broadcast_to(mask, s.shape)] = 0
    else:
        F.paint(s, mask, mid, t)


def fpos(face, plane, u, d):
    """Field-local (x, y) of a point at u along the wall, d outward."""
    if face == "-y":
        return u, plane - d
    if face == "+y":
        return u, plane + d
    if face == "+x":
        return plane + d, u
    return plane - d, u


def fnorm(face):
    return {"-y": (0, -1), "+y": (0, 1), "+x": (1, 0), "-x": (-1, 0)}[face]


# =====================================================================================================
# Building parts (all sizes in world units, so the shapes are the same at every voxel density)
# =====================================================================================================
class Roof:
    """kind 'gable' (ridge along `axis` through the middle) or 'shed' (falls toward side `low`)."""

    def __init__(self, x0, x1, y0, y1, eave, slope, axis="x", kind="gable", low="-y", T=0.12, seed=1):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.eave, self.slope, self.axis, self.kind, self.low, self.T, self.seed = eave, slope, axis, kind, low, T, seed
        if kind == "gable":
            self.half = ((y1 - y0) if axis == "x" else (x1 - x0)) / 2
            self.zmax = eave + self.half * slope
        else:
            span = (y1 - y0) if low in ("-y", "+y") else (x1 - x0)
            self.half = span
            self.zmax = eave + span * slope

    def geo(self, X, Y):
        if self.kind == "gable":
            if self.axis == "x":
                d, along, a0, a1 = Y - (self.y0 + self.y1) / 2, X, self.x0, self.x1
            else:
                d, along, a0, a1 = X - (self.x0 + self.x1) / 2, Y, self.y0, self.y1
            dist = self.half - np.abs(d)
        else:
            lo = self.low
            dist = {"-y": Y - self.y0, "+y": self.y1 - Y, "-x": X - self.x0, "+x": self.x1 - X}[lo]
            along, a0, a1 = (X, self.x0, self.x1) if lo in ("-y", "+y") else (Y, self.y0, self.y1)
        return self.eave + dist * self.slope, dist, along, a0, a1


def roof(F, R, verge=True):
    """Layered slate: per-course lip (each course overlaps the one below), staggered slates with gaps,
    per-slate tone, lighter lower edges, lead ridge, barge boards and fascia."""
    s = F.sub(R.x0, R.x1, R.y0, R.y1, R.eave - R.T - 0.08, R.zmax + 0.08)
    if s is None:
        return
    X, Y, Z = s.X, s.Y, s.Z
    h, dist, along, a0, a1 = R.geo(X, Y)
    cs, sw, lip = 0.095, 0.12, 0.045
    k = np.floor(dist / cs)
    frac = dist / cs - k
    a = along + (k % 2) * sw * 0.5 + hsh(k, R.seed) * 0.05
    sid = np.floor(a / sw)
    gap = (a - sid * sw) < 0.013
    top = h + lip * (1.0 - frac) - gap * lip * 0.75 + (hsh(k, sid, R.seed) - 0.5) * 0.012
    bot = h - R.T
    mask = (Z >= bot) & (Z < top)
    r = hsh(sid, k, R.seed + 3)
    tone = np.where(r > 0.96, 185, 95 + 70 * hsh(sid, k, R.seed + 1)).astype(np.float32)
    F.paint(s, mask, M["slate"], np.broadcast_to(tone, s.shape))
    edge = mask & (frac < 0.16) & (Z > top - 0.035)
    F.paint(s, edge, M["slate_edge"], np.broadcast_to(tone, s.shape))
    if R.kind == "gable":
        rid = (R.half - dist) < 0.07
        F.paint(s, rid & (Z >= bot) & (Z < R.zmax + 0.045), M["ridge"], 128)
    if verge:
        bb = ((along - a0) < 0.045) | ((a1 - along) < 0.045)
        F.paint(s, bb & (Z >= bot - 0.05) & (Z < top + 0.012), M["timber"], 110)
    fas = (dist < 0.035) & (Z >= bot - 0.05) & (Z < bot)
    F.paint(s, fas, M["timber"], 110)


def infill(F, R, x0, x1, y0, y1, z0, mid=None):
    """Solid body from z0 up to the underside of roof R inside the footprint."""
    s = F.sub(x0, x1, y0, y1, z0, R.zmax)
    if s is None:
        return
    h = R.geo(s.X, s.Y)[0]
    F.paint(s, s.Z < h - R.T, M["plaster"] if mid is None else mid, 128)


def plaster_skin(F, face, plane, u0, u1, z0, z1):
    """Warm plaster with faint mottling and a darker band at the foot."""
    def tone(U, Z, D):
        return 120 + 18 * hsh(np.floor(U / 0.09), np.floor(Z / 0.07)) - 30 * np.clip(1 - (Z - z0) / 0.35, 0, 1)
    fb(F, face, plane, u0, u1, z0, z1, -0.02, 0.0, M["plaster"], tone=tone, onwall=True)


def ashlar(F, face, plane, u0, u1, z0, z1, rowh=0.13, bw=0.25, seed=1, mid="stone"):
    """Coursed stone with recessed mortar joints and a few proud blocks."""
    def geo(U, Z):
        r = np.floor((Z - z0) / rowh)
        uu = U + (r % 2) * bw * 0.5 + hsh(r, seed) * 0.08
        b = np.floor(uu / bw)
        joint = ((Z - z0 - r * rowh) < 0.016) | ((uu - b * bw) < 0.016)
        return r, b, joint

    def tone(U, Z, D):
        r, b, _ = geo(U, Z)
        return 85 + 90 * hsh(r, b, seed)

    proud = lambda U, Z, D: (~geo(U, Z)[2]) & (hsh(*geo(U, Z)[:2], seed + 9) > 0.7)
    fb(F, face, plane, u0, u1, z0, z1, 0.0, 0.014, M[mid], fn=proud, tone=tone, onwall=True)
    fb(F, face, plane, u0, u1, z0, z1, -0.04, 0.0, M[mid], tone=tone, onwall=True)
    fb(F, face, plane, u0, u1, z0, z1, -0.04, -0.02, M["mortar"], fn=lambda U, Z, D: geo(U, Z)[2], tone=128,
       onwall=True)
    fb(F, face, plane, u0, u1, z0, z1, -0.02, 0.0, 0, fn=lambda U, Z, D: geo(U, Z)[2])


def timber(F, face, plane, u0, u1, z0, z1, posts=(), rails=(), braces=(), W=0.07, depth=0.035, seed=1):
    """Heavy timber standing proud of the plaster (deep relief)."""
    for i, p in enumerate(posts):
        fb(F, face, plane, p - W / 2, p + W / 2, z0, z1, -0.02, depth, M["timber"], tone=90 + 50 * hsh(i, seed),
           onwall=True)
    for i, r in enumerate(rails):
        fb(F, face, plane, u0, u1, r - W / 2, r + W / 2, -0.02, depth, M["timber"], tone=90 + 50 * hsh(i, seed + 5),
           onwall=True)
    for i, (ua, za, ub, zb) in enumerate(braces):
        L = math.hypot(ub - ua, zb - za)
        nu, nz = -(zb - za) / L, (ub - ua) / L

        def fn(U, Z, D, ua=ua, za=za, ub=ub, zb=zb, nu=nu, nz=nz):
            return np.abs((U - ua) * nu + (Z - za) * nz) < W / 2

        fb(F, face, plane, min(ua, ub), max(ua, ub), min(za, zb), max(za, zb), -0.02, depth, M["timber"], fn=fn,
           tone=90 + 50 * hsh(i, seed + 7), onwall=True)


def window(F, face, plane, uc, z0, w, h, lights=(2, 2), depth=0.07, lit=True, sill="step", box=False, seed=1):
    """Recessed window: glass deep in the wall (brighter at the centre), mullions and transom, proud frame,
    sill and lintel; optional flower box."""
    u0, u1, z1 = uc - w / 2, uc + w / 2, z0 + h
    fb(F, face, plane, u0, u1, z0, z1, -depth, 0.2, 0)
    gl = M["glass"] if lit else M["glass_dim"]

    def gtone(U, Z, D):
        r = np.sqrt(((U - uc) / (w / 2)) ** 2 + ((Z - z0 - h * 0.45) / (h / 2)) ** 2)
        return 150 - 55 * np.clip(r, 0, 1.3) + 20 * hsh(seed)
    fb(F, face, plane, u0, u1, z0, z1, -depth - 0.03, -depth, gl, tone=gtone)
    mw = 0.022
    for i in range(1, lights[0]):
        p = u0 + w * i / lights[0]
        fb(F, face, plane, p - mw / 2, p + mw / 2, z0, z1, -depth, -depth + 0.025, M["timber"], tone=100)
    for i in range(1, lights[1]):
        p = z0 + h * i / lights[1]
        fb(F, face, plane, u0, u1, p - mw / 2, p + mw / 2, -depth, -depth + 0.025, M["timber"], tone=100)
    fw = 0.04
    ring = lambda U, Z, D: (U < u0) | (U >= u1) | (Z < z0) | (Z >= z1)
    fb(F, face, plane, u0 - fw, u1 + fw, z0 - fw, z1 + fw, -depth, 0.028, M["timber"], fn=ring, tone=95)
    if sill:
        fb(F, face, plane, u0 - 0.06, u1 + 0.06, z0 - fw - 0.04, z0 - fw, -0.02, 0.07, M[sill], tone=150)
    fb(F, face, plane, u0 - 0.07, u1 + 0.07, z1 + fw, z1 + fw + 0.05, -0.02, 0.04, M["timber"], tone=80)
    if box:
        flower_box(F, face, plane, uc, z0 - fw - 0.045, w + 0.06, seed)
    if lit:
        x, y = fpos(face, plane, uc, 0.3)
        F.lights.append((x, y, z0 + h * 0.5, 4.0 * w * h / 0.2))


def flower_box(F, face, plane, uc, ztop, w, seed=1):
    u0, u1 = uc - w / 2, uc + w / 2
    fb(F, face, plane, u0, u1, ztop - 0.1, ztop, 0.03, 0.13, M["door"], tone=110)
    fb(F, face, plane, u0 + 0.015, u1 - 0.015, ztop - 0.01, ztop, 0.045, 0.115, M["soil"], tone=128)
    fl = [M["fl_pink"], M["fl_white"], M["fl_red"], M["fl_yellow"]]

    def plant(U, Z, D):
        hgt = 0.03 + 0.05 * hsh(np.floor(U / 0.03), np.floor(D / 0.03), seed)
        return (Z - ztop) < hgt * (1 - 0.6 * hsh(np.floor(U / 0.015), np.floor(Z / 0.015), seed))
    fb(F, face, plane, u0, u1, ztop, ztop + 0.09, 0.02, 0.14, M["leaf"], fn=plant, tone=128)

    def bloom(U, Z, D):
        return plant(U, Z, D) & (hsh(np.floor(U / 0.025), np.floor(Z / 0.025), np.floor(D / 0.025), seed) > 0.62)
    x0, x1, y0, y1 = _fbounds(face, plane, u0, u1, 0.02, 0.14)
    s = F.sub(x0, x1, y0, y1, ztop + 0.015, ztop + 0.09)
    if s is not None:
        U, D = _ud(s, face, plane)
        pick = np.floor(hsh(np.floor(U / 0.04), seed + 2) * 4).astype(int) % 4
        F.paint(s, bloom(U, s.Z, D), np.broadcast_to(np.array(fl, np.uint8)[pick], s.shape), 128)


def door(F, face, plane, uc, z0, w=0.4, h=0.95, steps=3, step_h=None, seed=1):
    u0, u1, z1 = uc - w / 2, uc + w / 2, z0 + h
    fb(F, face, plane, u0, u1, z0, z1, -0.09, 0.2, 0)
    fb(F, face, plane, u0, u1, z0, z1, -0.12, -0.09, M["door"],
       tone=lambda U, Z, D: 95 + 60 * hsh(np.floor((U - u0) / 0.075), seed))
    groove = lambda U, Z, D: ((U - u0) % 0.075) < 0.014
    fb(F, face, plane, u0, u1, z0, z1, -0.12, -0.09, M["timber"], fn=groove, tone=60)
    for zz in (z0 + 0.2 * h, z0 + 0.75 * h):
        fb(F, face, plane, u0 + 0.03, u1 - 0.03, zz - 0.02, zz + 0.02, -0.09, -0.075, M["iron"], tone=128)
    fb(F, face, plane, uc + w * 0.28, uc + w * 0.36, z0 + 0.45 * h, z0 + 0.5 * h, -0.09, -0.06, M["iron"], tone=170)
    ring = lambda U, Z, D: (U < u0) | (U >= u1) | (Z >= z1)
    fb(F, face, plane, u0 - 0.05, u1 + 0.05, z0, z1 + 0.05, -0.09, 0.03, M["timber"], fn=ring, tone=95)
    fb(F, face, plane, u0 - 0.09, u1 + 0.09, z1 + 0.05, z1 + 0.12, -0.02, 0.045, M["stone"], tone=150)
    # stone steps down to the ground
    sh = z0 / steps if step_h is None else step_h
    for i in range(steps):
        fb(F, face, plane, u0 - 0.12 - 0.02 * i, u1 + 0.12 + 0.02 * i, 0, z0 - i * sh, 0.0, 0.17 * (i + 1),
           M["step"], tone=110 + 40 * hsh(i, seed))
        fb(F, face, plane, u0 - 0.12 - 0.02 * i, u1 + 0.12 + 0.02 * i, z0 - i * sh - 0.012, z0 - i * sh,
           0.17 * (i + 1) - 0.02, 0.17 * (i + 1), M["kerb"], tone=150)
    x, y = fpos(face, plane, uc, 0.17 * steps + 0.05)
    F.doors.append((x, y) + fnorm(face))


def lantern(F, face, plane, uc, zc, watts=45.0):
    fb(F, face, plane, uc - 0.012, uc + 0.012, zc + 0.08, zc + 0.105, 0.0, 0.11, M["iron"], tone=128)
    fb(F, face, plane, uc - 0.012, uc + 0.012, zc + 0.02, zc + 0.10, 0.0, 0.025, M["iron"], tone=128)
    fb(F, face, plane, uc - 0.05, uc + 0.05, zc - 0.07, zc + 0.08, 0.06, 0.16, M["iron"], tone=128)
    fb(F, face, plane, uc - 0.038, uc + 0.038, zc - 0.055, zc + 0.065, 0.068, 0.16, M["lamp"], tone=150)
    fb(F, face, plane, uc - 0.065, uc + 0.065, zc + 0.08, zc + 0.11, 0.045, 0.175, M["iron"], tone=128)
    x, y = fpos(face, plane, uc, 0.11)
    F.lights.append((x, y, zc, watts))


def chimney(F, x, y, w, z0, z1, seed=1):
    F.box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1, M["chim"], 128)
    ashlar(F, "-y", y - w / 2, x - w / 2, x + w / 2, z0, z1, rowh=0.09, bw=0.14, seed=seed, mid="chim")
    ashlar(F, "+x", x + w / 2, y - w / 2, y + w / 2, z0, z1, rowh=0.09, bw=0.14, seed=seed + 1, mid="chim")
    F.box(x - w / 2 - 0.04, x + w / 2 + 0.04, y - w / 2 - 0.04, y + w / 2 + 0.04, z1, z1 + 0.06, M["stone"], 150)
    for i, dx in enumerate((-w * 0.22, w * 0.22)):
        s = F.sub(x + dx - 0.05, x + dx + 0.05, y - 0.05, y + 0.05, z1 + 0.06, z1 + 0.2)
        if s is not None:
            r = np.sqrt((s.X - x - dx) ** 2 + (s.Y - y) ** 2)
            F.paint(s, r < 0.045, M["pot"], 110 + 30 * i)
            F.paint(s, (r < 0.022) & (s.Z > z1 + 0.15), M["iron"], 40)


def bay(F, face, plane, u0, u1, z0, z1, proj, seed=1, base="stone"):
    """Projecting bay window on a stone base with its own layered-slate shed roof."""
    x0, x1, y0, y1 = _fbounds(face, plane, u0, u1, -0.05, proj)
    F.box(x0, x1, y0, y1, 0, z0, M[base], 128)
    F.box(x0, x1, y0, y1, z0, z1, M["plaster"], 128)
    fplane = plane - proj if face == "-y" else plane + proj
    ashlar(F, face, fplane, u0, u1, 0, z0, seed=seed)
    w = u1 - u0
    window(F, face, fplane, (u0 + u1) / 2, z0 + 0.08, w - 0.14, z1 - z0 - 0.2, lights=(3, 2), depth=0.05,
           sill="step", seed=seed)
    side = "+x" if face == "-y" else "-y"
    splane = x1 if face == "-y" else y0
    su0, su1 = (y0, y1) if face == "-y" else (x0, x1)
    if su1 - su0 > 0.28:
        ashlar(F, side, splane, su0, su1, 0, z0, seed=seed + 2)
        window(F, side, splane, (su0 + su1) / 2, z0 + 0.08, su1 - su0 - 0.12, z1 - z0 - 0.2, lights=(1, 2),
               depth=0.04, seed=seed + 1)
    timber(F, face, fplane, u0, u1, z0, z1, posts=(u0 + 0.035, u1 - 0.035), rails=(z1 - 0.035,), seed=seed)
    low = "-y" if face == "-y" else "+x"
    rx0, rx1, ry0, ry1 = _fbounds(face, plane, u0 - 0.07, u1 + 0.07, -0.05, proj + 0.09)
    R = Roof(rx0, rx1, ry0, ry1, z1, 0.62, kind="shed", low=low, T=0.08, seed=seed + 4)
    roof(F, R)


def dormer(F, face, x0, x1, y0, y1, zb, zt, slope=1.2, seed=1):
    """Dormer on a roof slope facing `face` ('-y': front at y0; '+x': front at x1)."""
    F.box(x0, x1, y0, y1, zb, zt, M["plaster"], 128)
    if face == "-y":
        uc, w, plane = (x0 + x1) / 2, x1 - x0, y0
        R = Roof(x0 - 0.08, x1 + 0.08, y0 - 0.08, y1, zt, slope, axis="y", seed=seed)
        cheek = ("+x", x1, y0, y1)
    else:
        uc, w, plane = (y0 + y1) / 2, y1 - y0, x1
        R = Roof(x0, x1 + 0.08, y0 - 0.08, y1 + 0.08, zt, slope, axis="x", seed=seed)
        cheek = ("-y", y0, x0, x1)
    infill(F, R, x0, x1, y0, y1, zt)
    window(F, face, plane, uc, zb + 0.22, w * 0.55, zt - zb - 0.32, lights=(2, 2), depth=0.05, seed=seed)
    timber(F, face, plane, uc - w / 2, uc + w / 2, zb, zt + 0.1, posts=(uc - w / 2 + 0.035, uc + w / 2 - 0.035),
           rails=(zt - 0.03,), seed=seed)
    # slate-hung cheek (the visible side)
    cf, cp, cu0, cu1 = cheek
    fb(F, cf, cp, cu0, cu1, zb, zt, -0.01, 0.015, M["slate"],
       tone=lambda U, Z, D: 90 + 60 * hsh(np.floor(Z / 0.05), np.floor(U / 0.08)))
    roof(F, R)


# =====================================================================================================
# The three houses (original designs in the spirit of the owner's Garden District reference)
# =====================================================================================================
def house_a(v):
    """Two-storey manor: stone ground floor, jettied timber-and-plaster upper floor, front cross gable with
    the door and stone steps, a bay window, one dormer, two chimneys, lanterns."""
    F = Field(-2.15, 2.15, -2.85, 1.75, 0, 5.3, v)
    R = Roof(-2.0, 2.0, -1.65, 1.55, 2.75, 1.15, axis="x", seed=11)
    Rw = Roof(0.05, 1.65, -2.32, -0.7, 2.75, 1.25, axis="y", seed=12)
    infill(F, R, -1.8, 1.8, -1.3, 1.3, 0)
    infill(F, R, -1.8, 1.8, -1.42, -1.3, 1.45)  # jetty
    infill(F, Rw, 0.2, 1.5, -2.1, -1.3, 0)
    F.box(-1.8, 1.8, -1.3, 1.3, 0, 1.45, M["stone"], 128)
    F.box(0.2, 1.5, -2.1, -1.3, 0, 1.45, M["stone"], 128)
    # skins
    ashlar(F, "-y", -1.3, -1.8, 0.2, 0, 1.45, seed=1)
    ashlar(F, "+x", 1.8, -1.3, 1.3, 0, 1.45, seed=2)
    ashlar(F, "-y", -2.1, 0.2, 1.5, 0, 1.45, seed=3)
    ashlar(F, "+x", 1.5, -2.1, -1.3, 0, 1.45, seed=4)
    plaster_skin(F, "-y", -1.42, -1.8, 0.2, 1.45, 3.2)
    plaster_skin(F, "+x", 1.8, -1.3, 1.3, 1.45, 4.6)
    plaster_skin(F, "-y", -2.1, 0.2, 1.5, 1.45, 3.8)
    plaster_skin(F, "+x", 1.5, -2.1, -1.3, 1.45, 3.0)
    # jetty bressumer and floor beams
    fb(F, "-y", -1.42, -1.8, 0.2, 1.38, 1.5, -0.02, 0.05, M["timber"], tone=90)
    fb(F, "-y", -1.3, -1.8, 0.2, 1.33, 1.42, 0.0, 0.12, M["timber"], fn=lambda U, Z, D: ((U + 1.8) % 0.22) < 0.06,
       tone=80)
    fb(F, "-y", -2.1, 0.2, 1.5, 1.4, 1.5, -0.02, 0.05, M["timber"], tone=90)
    fb(F, "+x", 1.8, -1.3, 1.3, 1.4, 1.5, -0.02, 0.05, M["timber"], tone=90)
    # timber frame, upper floor
    timber(F, "-y", -1.42, -1.8, 0.2, 1.45, 2.95, posts=(-1.76, -1.32, -0.87, -0.66, -0.2, 0.16),
           rails=(2.7,), braces=((-0.85, 1.5, -0.68, 2.0),), seed=1)
    timber(F, "+x", 1.8, -1.3, 1.3, 1.45, 3.2, posts=(-1.26, -0.95, -0.2, 0.2, 0.8, 1.26), rails=(2.7,),
           braces=((-0.2, 1.5, -0.95, 2.65), (0.2, 1.5, 0.8, 2.65), (-0.6, 2.7, 0.0, 3.6), (0.6, 2.7, 0.0, 3.6)),
           seed=2)
    timber(F, "+x", 1.8, -0.06, 0.06, 2.7, 4.5, posts=(0.0,), seed=3)
    timber(F, "-y", -2.1, 0.2, 1.5, 1.45, 3.5, posts=(0.24, 0.55, 1.15, 1.46), rails=(2.7,),
           braces=((0.4, 2.7, 0.85, 3.55), (1.3, 2.7, 0.85, 3.55)), seed=4)
    # windows
    window(F, "-y", -1.42, -1.1, 1.85, 0.36, 0.55, lights=(2, 3), box=True, seed=1)
    window(F, "-y", -1.42, -0.43, 1.85, 0.36, 0.55, lights=(2, 3), box=True, seed=2)
    window(F, "-y", -2.1, 0.85, 1.85, 0.5, 0.6, lights=(3, 3), box=True, seed=3)
    window(F, "-y", -2.1, 0.85, 2.95, 0.2, 0.3, lights=(1, 2), sill=None, seed=4)
    window(F, "+x", 1.8, -0.6, 0.5, 0.42, 0.6, lights=(2, 3), seed=5)
    window(F, "+x", 1.8, 0.55, 0.5, 0.42, 0.6, lights=(2, 3), lit=False, seed=6)
    window(F, "+x", 1.8, -0.58, 1.85, 0.34, 0.55, lights=(2, 3), box=True, seed=7)
    window(F, "+x", 1.8, 0.5, 1.85, 0.34, 0.55, lights=(2, 3), seed=8)
    window(F, "+x", 1.8, 0.0, 3.05, 0.24, 0.36, lights=(1, 2), sill=None, seed=9)
    window(F, "+x", 1.5, -1.7, 1.85, 0.34, 0.5, lights=(2, 2), seed=10)
    # bay window and door
    bay(F, "-y", -1.3, -1.48, -0.35, 0.45, 1.3, 0.38, seed=21)
    door(F, "-y", -2.1, 0.85, 0.27, seed=5)
    lantern(F, "-y", -2.1, 0.47, 1.05)
    lantern(F, "-y", -2.1, 1.23, 1.05)
    # roofs, dormer, chimneys
    roof(F, R)
    roof(F, Rw)
    dormer(F, "-y", -1.32, -0.72, -0.98, -0.15, 3.3, 3.95, seed=31)
    chimney(F, -1.5, 0.3, 0.36, 2.5, 5.0, seed=41)
    chimney(F, 1.25, 0.55, 0.32, 2.5, 4.9, seed=42)
    return F


def house_b(v):
    """Steep one-and-a-half storey cottage, ridge front to back: gable end with a bay window and timbered
    gable, door with steps and lantern on the side, two dormers, chimney."""
    F = Field(-1.75, 2.25, -2.2, 1.95, 0, 4.6, v)
    R = Roof(-1.55, 1.55, -1.82, 1.82, 1.55, 1.45, axis="y", seed=13)
    infill(F, R, -1.3, 1.3, -1.6, 1.6, 0)
    F.box(-1.3, 1.3, -1.6, 1.6, 0, 0.22, M["stone"], 128)
    ashlar(F, "-y", -1.6, -1.3, 1.3, 0, 0.22, seed=5)
    ashlar(F, "+x", 1.3, -1.6, 1.6, 0, 0.22, seed=6)
    plaster_skin(F, "-y", -1.6, -1.3, 1.3, 0.22, 3.8)
    plaster_skin(F, "+x", 1.3, -1.6, 1.6, 0.22, 2.0)
    fb(F, "-y", -1.6, -1.3, 1.3, 0.2, 0.27, -0.02, 0.05, M["timber"], tone=90)
    fb(F, "+x", 1.3, -1.6, 1.6, 0.2, 0.27, -0.02, 0.05, M["timber"], tone=90)
    timber(F, "-y", -1.6, -1.3, 1.3, 0.22, 3.8, posts=(-1.26, -0.62, 0.62, 1.26, 0.0), rails=(1.62,),
           braces=((-1.2, 1.66, -0.62, 2.45), (1.2, 1.66, 0.62, 2.45), (-0.62, 2.6, 0.0, 3.3), (0.62, 2.6, 0.0, 3.3)),
           seed=11)
    fb(F, "-y", -1.6, -1.3, 1.3, 1.58, 1.66, -0.02, 0.06, M["timber"], tone=80)
    timber(F, "+x", 1.3, -1.6, 1.6, 0.22, 1.8, posts=(-1.56, -1.15, -0.45, 0.55, 1.2, 1.56), rails=(1.72,),
           braces=((-1.15, 0.3, -0.45, 1.0), (1.2, 0.3, 0.55, 1.0)), seed=12)
    bay(F, "-y", -1.6, -0.55, 0.55, 0.4, 1.25, 0.4, seed=22)
    window(F, "-y", -1.6, -0.28, 1.85, 0.34, 0.52, lights=(2, 3), box=True, seed=11)
    window(F, "-y", -1.6, 0.3, 1.85, 0.34, 0.52, lights=(2, 3), lit=False, seed=12)
    window(F, "-y", -1.6, 0.0, 2.85, 0.22, 0.32, lights=(1, 2), sill=None, seed=13)
    window(F, "-y", -1.6, -0.95, 0.45, 0.28, 0.5, lights=(2, 2), seed=14)
    window(F, "+x", 1.3, -0.82, 0.5, 0.42, 0.55, lights=(2, 3), box=True, seed=15)
    window(F, "+x", 1.3, 0.92, 0.5, 0.42, 0.55, lights=(2, 3), seed=16)
    door(F, "+x", 1.3, 0.05, 0.22, steps=2, seed=6)
    lantern(F, "+x", 1.3, -0.33, 1.05)
    roof(F, R)
    dormer(F, "+x", 0.0, 0.78, -1.0, -0.35, 2.4, 3.2, seed=32)
    dormer(F, "+x", 0.0, 0.78, 0.4, 1.05, 2.4, 3.2, seed=33)
    chimney(F, -0.3, 1.15, 0.34, 1.6, 4.35, seed=43)
    return F


def house_c(v):
    """Tall townhouse: stone ground floor, jettied timber upper floor, slate porch on posts over the door,
    an oriel bay on the side, dormer, chimney."""
    F = Field(-1.6, 1.85, -2.5, 1.5, 0, 5.4, v)
    R = Roof(-1.45, 1.45, -1.35, 1.35, 2.95, 1.25, axis="x", seed=14)
    infill(F, R, -1.25, 1.25, -1.1, 1.1, 0)
    infill(F, R, -1.25, 1.25, -1.22, -1.1, 1.4)
    F.box(-1.25, 1.25, -1.1, 1.1, 0, 1.4, M["stone"], 128)
    ashlar(F, "-y", -1.1, -1.25, 1.25, 0, 1.4, seed=7)
    ashlar(F, "+x", 1.25, -1.1, 1.1, 0, 1.4, seed=8)
    plaster_skin(F, "-y", -1.22, -1.25, 1.25, 1.4, 3.3)
    plaster_skin(F, "+x", 1.25, -1.1, 1.1, 1.4, 4.7)
    fb(F, "-y", -1.22, -1.25, 1.25, 1.33, 1.45, -0.02, 0.05, M["timber"], tone=90)
    fb(F, "-y", -1.1, -1.25, 1.25, 1.28, 1.38, 0.0, 0.12, M["timber"], fn=lambda U, Z, D: ((U + 1.25) % 0.22) < 0.06,
       tone=80)
    fb(F, "+x", 1.25, -1.1, 1.1, 1.35, 1.45, -0.02, 0.05, M["timber"], tone=90)
    timber(F, "-y", -1.22, -1.25, 1.25, 1.4, 3.3, posts=(-1.21, -0.85, -0.33, -0.12, 0.2, 0.9, 1.21), rails=(2.25, 3.1),
           braces=((-0.33, 2.25, -0.12, 1.45),), seed=21)
    timber(F, "+x", 1.25, -1.1, 1.1, 1.4, 4.7, posts=(-1.06, -0.6, 0.45, 1.06, 0.0), rails=(2.25, 3.1),
           braces=((-0.6, 3.15, 0.0, 3.9), (0.6, 3.15, 0.0, 3.9)), seed=22)
    window(F, "-y", -1.1, -0.62, 0.5, 0.5, 0.58, lights=(3, 3), box=True, seed=21)
    window(F, "-y", -1.22, -0.6, 1.62, 0.36, 0.5, lights=(2, 3), box=True, seed=22)
    window(F, "-y", -1.22, 0.55, 1.62, 0.36, 0.5, lights=(2, 3), seed=23)
    window(F, "-y", -1.22, -0.6, 2.45, 0.32, 0.45, lights=(2, 3), lit=False, seed=24)
    window(F, "-y", -1.22, 0.55, 2.45, 0.32, 0.45, lights=(2, 3), seed=25)
    window(F, "+x", 1.25, -0.6, 0.55, 0.36, 0.55, lights=(2, 3), seed=26)
    window(F, "+x", 1.25, 0.0, 3.35, 0.22, 0.34, lights=(1, 2), sill=None, seed=27)
    window(F, "+x", 1.25, -0.75, 2.45, 0.3, 0.45, lights=(2, 3), seed=28)
    # porch over the door: stone platform, posts, slate shed roof
    F.box(0.08, 1.02, -1.78, -1.1, 0, 0.25, M["stone"], 128)
    ashlar(F, "-y", -1.78, 0.08, 1.02, 0, 0.25, seed=9)
    ashlar(F, "+x", 1.02, -1.78, -1.1, 0, 0.25, seed=10)
    door(F, "-y", -1.1, 0.55, 0.25, steps=1, step_h=0.0, seed=7)
    F.doors.pop()
    for px in (0.14, 0.96):
        F.box(px - 0.035, px + 0.035, -1.74, -1.67, 0.25, 1.32, M["timber"], 100)
    fb(F, "-y", -1.7, 0.08, 1.02, 1.26, 1.34, -0.03, 0.04, M["timber"], tone=90)
    roof(F, Roof(0.02, 1.08, -1.84, -1.1, 1.32, 0.5, kind="shed", low="-y", T=0.08, seed=15))
    door_steps_y = -1.78
    for i in range(2):
        F.box(0.25 - 0.02 * i, 0.85 + 0.02 * i, door_steps_y - 0.17 * (i + 1), door_steps_y, 0, 0.25 - (i + 1) * 0.083,
              M["step"], 120 + 30 * i)
    F.doors.append((0.55, door_steps_y - 0.39, 0, -1))
    lantern(F, "-y", -1.1, 0.2, 1.0, watts=28.0)
    # oriel on the side, carried on a timber bracket
    fb(F, "+x", 1.25, -0.4, 0.4, 1.45, 1.6, 0.0, 0.3, M["timber"], fn=lambda U, Z, D: D < (Z - 1.3) * 2.0, tone=90)
    s0 = F.sub(1.25, 1.55, -0.4, 0.4, 1.6, 2.35)
    F.paint(s0, True, M["plaster"], 128)
    window(F, "+x", 1.55, 0.0, 1.7, 0.62, 0.5, lights=(3, 2), depth=0.05, seed=29)
    window(F, "-y", -0.4, 1.4, 1.7, 0.2, 0.5, lights=(1, 2), depth=0.04, seed=30)
    timber(F, "+x", 1.55, -0.4, 0.4, 1.6, 2.35, posts=(-0.365, 0.365), rails=(2.3,), seed=23)
    roof(F, Roof(1.2, 1.64, -0.47, 0.47, 2.35, 0.6, kind="shed", low="+x", T=0.08, seed=16))
    roof(F, R)
    dormer(F, "-y", -0.3, 0.3, -0.78, 0.0, 3.4, 4.12, seed=34)
    chimney(F, -0.95, 0.4, 0.34, 2.8, 5.15, seed=44)
    return F


# =====================================================================================================
# Fountain, lamp post, ground (cobbles, kerb)
# =====================================================================================================
def fountain(v):
    F = Field(-0.85, 0.85, -0.85, 0.85, 0, 1.15, v)
    s = F.sub(-0.85, 0.85, -0.85, 0.85, 0, 1.15)
    r = np.sqrt(s.X ** 2 + s.Y ** 2)
    ang = np.arctan2(s.Y, s.X)
    blk = np.floor((ang + math.pi) / (2 * math.pi) * 22)
    gap = (((ang + math.pi) / (2 * math.pi) * 22) % 1.0) < 0.05
    Z = s.Z
    F.paint(s, (r < 0.78) & (r >= 0.62) & (Z < 0.26) & ~gap, M["stone"], 100 + 60 * hsh(blk))
    F.paint(s, (r < 0.8) & (r >= 0.6) & (Z >= 0.26) & (Z < 0.32), M["kerb"], 120 + 40 * hsh(blk, 2))
    F.paint(s, (r < 0.62) & (Z < 0.06), M["stone"], 90)
    F.paint(s, (r < 0.62) & (Z >= 0.06) & (Z < 0.2), M["water"],
            128 + 30 * np.sin(r * 40 + 0 * Z) * (r > 0.14))
    F.paint(s, (r < 0.11) & (Z < 0.62), M["stone"], 130)
    F.paint(s, (r < 0.15) & (Z < 0.2), M["kerb"], 140)
    bowl = (Z >= 0.56) & (Z < 0.68) & (r < 0.32 - (0.68 - Z) * 1.2)
    F.paint(s, bowl, M["kerb"], 140)
    F.paint(s, (r < 0.27) & (Z >= 0.64) & (Z < 0.68), M["water"], 140)
    F.paint(s, (r < 0.05) & (Z >= 0.62) & (Z < 0.86), M["stone"], 140)
    F.paint(s, (r < 0.1 - np.abs(Z - 0.9) * 1.0) & (Z >= 0.82) & (Z < 0.98), M["kerb"], 150)
    # falling water sheet from the bowl lip, and a jet
    F.paint(s, (r >= 0.3) & (r < 0.34) & (Z >= 0.2) & (Z < 0.62) & (hsh(np.floor(ang * 30)) > 0.35), M["water"], 175)
    F.paint(s, (r < 0.025) & (Z >= 0.98) & (Z < 1.1), M["water"], 190)
    return F


def lamppost(v):
    F = Field(-0.12, 0.12, -0.12, 0.12, 0, 1.45, v)
    F.box(-0.07, 0.07, -0.07, 0.07, 0, 0.1, M["stone"], 130)
    F.box(-0.028, 0.028, -0.028, 0.028, 0.1, 1.17, M["iron"], 128)
    F.box(-0.045, 0.045, -0.045, 0.045, 0.5, 0.54, M["iron"], 128)
    F.box(-0.07, 0.07, -0.07, 0.07, 1.15, 1.18, M["iron"], 128)
    F.box(-0.065, 0.065, -0.065, 0.065, 1.18, 1.36, M["iron"], 128)
    F.box(-0.05, 0.05, -0.05, 0.05, 1.2, 1.34, M["lamp"], 150)
    for (x0, x1, y0, y1) in ((-0.066, -0.05, -0.066, 0.066), (0.05, 0.066, -0.066, 0.066),
                             (-0.066, 0.066, -0.066, -0.05), (-0.066, 0.066, 0.05, 0.066)):
        F.erase(x0, x1, y0, y1, 1.21, 1.33)
    for (x0, x1, y0, y1) in ((-0.066, -0.05, -0.066, -0.05), (0.05, 0.066, -0.066, -0.05),
                             (-0.066, -0.05, 0.05, 0.066), (0.05, 0.066, 0.05, 0.066)):
        F.box(x0, x1, y0, y1, 1.18, 1.36, M["iron"], 128)
    s = F.sub(-0.09, 0.09, -0.09, 0.09, 1.36, 1.45)
    F.paint(s, (np.abs(s.X) + np.abs(s.Y)) < 0.09 - (s.Z - 1.36) * 1.0, M["iron"], 128)
    F.lights.append((0.0, 0.0, 1.27, 22.0))
    return F


AMP, PER, HALF = 3.3, 13.0, 0.66  # path centre u_c(w) = -AMP sin(w pi / PER); half width (world units)


def uc_of(w):
    return -AMP * np.sin(w * math.pi / PER)


def to_world(u, w):
    return (u - w) / 2.0, (u + w) / 2.0


def ground(v, spurs, extent=17.0):
    """Cobbled path (curving through the frame), round plaza and spurs to the doors, with a pale kerb."""
    F = Field(-extent, extent, -extent, extent, 0, 0.1, v)
    nx, ny = F.n[0], F.n[1]
    xs = (F.o[0] + (np.arange(nx) + 0.5) * v).astype(np.float32)
    ys = (F.o[1] + (np.arange(ny) + 0.5) * v).astype(np.float32)
    val = np.full((nx, ny), -9.0, np.float32)
    CH = 256
    for i0 in range(0, nx, CH):
        X = xs[i0:i0 + CH, None]
        Y = ys[None, :]
        u, w = X + Y, Y - X
        d_path = np.abs(u - uc_of(w)) / math.sqrt(2.0) * np.cos(np.arctan(AMP * math.pi / PER * np.cos(w * math.pi / PER)))
        vv = np.maximum(HALF - d_path, 1.55 - np.sqrt(X ** 2 + Y ** 2))
        for (ax, ay, bx, by) in spurs:
            dx, dy = bx - ax, by - ay
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
            d = np.sqrt((X - ax - t * dx) ** 2 + (Y - ay - t * dy) ** 2)
            vv = np.maximum(vv, 0.36 - d)
        val[i0:i0 + CH] = vv
    pi, pj = np.nonzero(val > 0)
    PX, PY = xs[pi], ys[pj]
    V = val[pi, pj]
    # cobbles: jittered-grid Voronoi stones with sunken mortar
    g = 0.105
    cx, cy = np.floor(PX / g), np.floor(PY / g)
    d1 = np.full(PX.shape, 9.0, np.float32)
    d2 = np.full(PX.shape, 9.0, np.float32)
    sid = np.zeros(PX.shape, np.float64)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            ix, iy = cx + ox, cy + oy
            sx = (ix + 0.5 + (hsh(ix, iy) - 0.5) * 0.75) * g
            sy = (iy + 0.5 + (hsh(iy, ix, 3) - 0.5) * 0.75) * g
            d = np.sqrt((PX - sx) ** 2 + (PY - sy) ** 2).astype(np.float32)
            closer = d < d1
            d2 = np.where(closer, d1, np.minimum(d2, d))
            sid = np.where(closer, ix * 1000.0 + iy, sid)
            d1 = np.where(closer, d, d1)
    edge = (d2 - d1) * 0.5
    top = np.where(edge < 0.011, 0.013, 0.028 + 0.022 * np.sqrt(np.clip(edge / 0.04, 0, 1)) + (hsh(sid, 7) - 0.5) * 0.012)
    tone = 85 + 90 * hsh(sid, 1)
    mid = np.where(edge < 0.011, M["cmortar"], M["cobble"]).astype(np.uint8)
    # kerb: the outer 0.075 of the paved area, in blocks
    kb = V < 0.075
    kc = np.floor(PX / 0.22) * 1000 + np.floor(PY / 0.22)
    kgap = ((PX % 0.22) < 0.014) | ((PY % 0.22) < 0.014)
    top = np.where(kb, np.where(kgap, 0.04, 0.07), top)
    mid = np.where(kb, np.where(kgap, M["cmortar"], M["kerb"]), mid).astype(np.uint8)
    tone = np.where(kb, 110 + 50 * hsh(kc, 5), tone)
    zc = (F.o[2] + (np.arange(F.n[2]) + 0.5) * v)
    for k, z in enumerate(zc):
        on = top > z
        F.mat[pi[on], pj[on], k] = mid[on]
        F.tone[pi[on], pj[on], k] = np.clip(tone[on], 0, 255).astype(np.uint8)
    return F


# =====================================================================================================
# Meshing and Blender scene
# =====================================================================================================
SHADERS = {}
FLAT = False


def make_shaders():
    def principled(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Col"
        return m, nt, b, at

    m, nt, b, at = principled("solid")
    if FLAT:  # timing control: kit v2's unlit emission shading
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(at.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.25
    SHADERS["solid"] = (m, None)
    for name, base, rough in (("glass", (0.012, 0.015, 0.022, 1), 0.15), ("lamp", (0.05, 0.04, 0.03, 1), 0.5)):
        m, nt, b, at = principled(name)
        b.inputs["Base Color"].default_value = base
        b.inputs["Roughness"].default_value = rough
        nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
        SHADERS[name] = (m, b.inputs["Emission Strength"])
    m, nt, b, at = principled("water")
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Roughness"].default_value = 0.06
    SHADERS["water"] = (m, b.inputs["Emission Strength"])


def build(F, name):
    """One Blender object per shader class; only faces the camera can see (+x, -y, +z)."""
    occ = F.mat > 0
    parts = {}
    v = F.v
    for ax, sg in ((0, 1), (1, -1), (2, 1)):
        nb = np.zeros_like(occ)
        if ax == 0:
            nb[:-1] = occ[1:]
        elif ax == 1:
            nb[:, 1:] = occ[:, :-1]
        else:
            nb[:, :, :-1] = occ[:, :, 1:]
        idx = np.argwhere(occ & ~nb).astype(np.int32)
        del nb
        if not len(idx):
            continue
        t = (idx[:, 0], idx[:, 1], idx[:, 2])
        m = F.mat[t]
        tn = F.tone[t].astype(np.float32)
        c = (F.o + (idx + 0.5) * v).astype(np.float32)
        o = [0, 1, 2]
        o.remove(ax)
        a, b = o
        q = np.repeat(c[:, None, :], 4, axis=1)
        q[:, :, ax] += sg * v / 2
        for k, (da, db) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            q[:, k, a] += da * v / 2
            q[:, k, b] += db * v / 2
        h = hsh(idx[:, 0], idx[:, 1], idx[:, 2], ax).astype(np.float32)
        col = BASE[m] * (0.75 + 0.5 * tn / 255.0)[:, None] * (1.0 + JIT[m] * (h - 0.5))[:, None]
        col = np.power(np.clip(col, 0, 1), 2.2)
        cls = CLS[m]
        for cl in np.unique(cls):
            sel = cls == cl
            parts.setdefault(cl, []).append((q[sel], col[sel]))
    obs = []
    nfaces = 0
    for cl, lst in parts.items():
        q = np.concatenate([p[0] for p in lst])
        col = np.concatenate([p[1] for p in lst])
        n = len(q)
        nfaces += n
        mesh = bpy.data.meshes.new(f"{name}_{cl}")
        mesh.vertices.add(4 * n)
        mesh.vertices.foreach_set("co", q.reshape(-1))
        mesh.loops.add(4 * n)
        mesh.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
        mesh.polygons.add(n)
        mesh.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * 4)
        mesh.update()
        at = mesh.attributes.new("Col", "FLOAT_COLOR", "FACE")
        at.data.foreach_set("color", np.concatenate([col, np.ones((n, 1), np.float32)], 1).reshape(-1))
        mesh.materials.append(SHADERS[cl][0])
        ob = bpy.data.objects.new(f"{name}_{cl}", mesh)
        obs.append(ob)
    return obs, nfaces


def place(obs, x, y, scene):
    out = []
    for ob in obs:
        c = ob.copy()
        c.location = (x, y, 0.0)
        scene.collection.objects.link(c)
        out.append(c)
    return out


def lawn(scene):
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
    p = bpy.context.active_object
    m = bpy.data.materials.new("lawn")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[c ** 2.2 for c in _hex("#3f5f2f")], 1)
    ramp.color_ramp.elements[1].color = (*[c ** 2.2 for c in _hex("#607f3e")], 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.1
    p.data.materials.append(m)
    return p


def camera(scene, s):
    scene.render.resolution_x, scene.render.resolution_y = W_PX, H_PX
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = max(W_PX, H_PX) / (PPU1 * s)
    cd.clip_start, cd.clip_end = 0.1, 300.0
    cam = bpy.data.objects.new("Cam", cd)
    rot = mathutils.Euler((math.pi / 2.0 - C.ELEVATION, 0.0, math.radians(45.0)), "XYZ")
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0.0, 0.0, 100.0))
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def light_rig(scene):
    cam = scene.camera.rotation_euler.to_matrix()
    sun = bpy.data.lights.new("Sun", "SUN")
    so = bpy.data.objects.new("Sun", sun)
    to_light = (cam @ mathutils.Vector((-0.75, 0.55, 0.55))).normalized()
    so.rotation_euler = (-to_light).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(so)
    return sun


def set_mode(scene, sun, lamps, mode):
    bg = scene.world.node_tree.nodes["Background"]
    if mode == "day":
        sun.energy, sun.color, sun.angle = 2.4, (1.0, 0.92, 0.78), math.radians(5)
        bg.inputs["Color"].default_value = (0.56, 0.64, 0.80, 1)
        bg.inputs["Strength"].default_value = 0.75
        em = {"glass": 0.10, "lamp": 0.25, "water": 0.0}
        lw = 0.0
    else:
        sun.energy, sun.color, sun.angle = 0.7, (1.0, 0.55, 0.32), math.radians(8)
        bg.inputs["Color"].default_value = (0.19, 0.26, 0.47, 1)
        bg.inputs["Strength"].default_value = 1.15
        em = {"glass": 1.05, "lamp": 1.6, "water": 0.12}
        lw = 1.0
    for k, val in em.items():
        SHADERS[k][1].default_value = val
    for lo, watts in lamps:
        lo.data.energy = watts * lw
        lo.hide_render = lw == 0.0


# =====================================================================================================
# Layout (u = screen right, w = screen up, both in "dx+dy" / "dy-dx" units)
# =====================================================================================================
HOUSES = [("a", 2.4, 7.0), ("b", -5.2, -2.0), ("b", -3.6, -12.0), ("c", 2.6, -17.0), ("c", -2.6, 17.5),
          ("a", 3.0, -26.0)]
LAMPS_UW = [(-1.6, 2.2), (1.6, -2.2), (-2.6, 10.5), (2.5, -10.0), (0.4, -14.0), (1.5, 13.5), (-1.2, -21.0), (-0.2, 21.5)]


def render_density(opt):
    global FLAT
    FLAT = "flat" in opt
    dname = opt.get("density", "c")
    v = DENS[dname]
    scales = [float(x) for x in opt.get("scales", "1.5,2.0").split(",")]
    modes = opt.get("lights", "day,dusk").split(",")
    samples = int(opt.get("samples", "16"))
    work = opt.get("work", f"{OUT}/g7_work")
    os.makedirs(work, exist_ok=True)
    times = {"density": dname, "voxel": v, "renders": {}}
    t0 = time.time()
    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 3
    scene.render.film_transparent = False
    scene.render.filter_size = 0.6
    make_shaders()
    builders = {"a": house_a, "b": house_b, "c": house_c}
    built, lights, doors = {}, [], []
    tb = {}
    nf = 0
    for kind in sorted(set(h[0] for h in HOUSES)):
        t1 = time.time()
        F = builders[kind](v)
        obs, n = build(F, f"house_{kind}")
        built[kind] = (obs, F.lights, F.doors)
        tb[kind] = (round(time.time() - t1, 1), n, int((F.mat > 0).sum()))
        nf += n
        print(f"built house {kind}: {n} faces {tb[kind][2]} voxels {tb[kind][0]}s", flush=True)
        del F
    spurs = []
    for kind, u, w in HOUSES:
        x, y = to_world(u, w)
        obs, ls, ds = built[kind]
        place(obs, x, y, scene)
        lights += [(x + lx, y + ly, lz, wt) for lx, ly, lz, wt in ls]
        for (dx, dy, nx_, ny_) in ds:
            ax, ay = x + dx, y + dy
            mx, my = ax + nx_ * 0.35, ay + ny_ * 0.35
            uu, ww = mx + my, my - mx
            tx, ty = to_world(float(uc_of(ww)), ww)
            spurs += [(ax - nx_ * 0.3, ay - ny_ * 0.3, mx, my), (mx, my, tx, ty)]
    t1 = time.time()
    G = ground(v, spurs)
    gobs, n = build(G, "ground")
    nf += n
    for ob in gobs:
        scene.collection.objects.link(ob)
    del G
    print(f"built ground {n} faces {time.time() - t1:.1f}s", flush=True)
    Fo = fountain(v)
    fobs, n = build(Fo, "fountain")
    nf += n
    place(fobs, 0, 0, scene)
    Lp = lamppost(v)
    lobs, n = build(Lp, "lamp")
    for u, w in LAMPS_UW:
        if abs(w) < 3:
            x, y = to_world(u, w)
        else:
            x, y = to_world(float(uc_of(w)) + math.copysign(1.25, u), w)
        place(lobs, x, y, scene)
        lights.append((x, y, 1.27, 120.0))
        nf += n
    times["build_s"] = round(time.time() - t0, 1)
    times["houses"] = tb
    times["faces_total"] = nf
    lawn(scene)
    lamps = []
    for (x, y, z, wt) in lights:
        ld = bpy.data.lights.new("L", "POINT")
        ld.color = (1.0, 0.66, 0.34)
        ld.shadow_soft_size = 0.06
        lo = bpy.data.objects.new("L", ld)
        lo.location = (x, y, z)
        scene.collection.objects.link(lo)
        lamps.append((lo, wt))
    for s in scales:
        for ob in [o for o in scene.objects if o.type == "CAMERA"]:
            bpy.data.objects.remove(ob)
        camera(scene, s)
        for ob in [o for o in scene.objects if o.name.startswith("Sun")]:
            bpy.data.objects.remove(ob)
        sun = light_rig(scene)
        for mode in modes:
            set_mode(scene, sun, lamps, mode)
            path = f"{work}/g7_{dname}_{s:.1f}_{mode}{'_flat' if FLAT else ''}.png"
            t1 = time.time()
            C.render(path)
            dt = round(time.time() - t1, 1)
            times["renders"][f"{s:.1f}_{mode}"] = dt
            print(f"saved {path} Time {dt}s", flush=True)
    with open(f"{work}/g7_times_{dname}{'_flat' if FLAT else ''}.json", "w") as fh:
        json.dump(times, fh, indent=1)
    print(f"Time total {time.time() - t0:.1f}s faces {nf}", flush=True)


# =====================================================================================================
# Compose
# =====================================================================================================
def _font():
    src = open(os.path.join(os.path.dirname(__file__), "kit2_style_mockup.py"), encoding="utf-8").read()
    i = src.index("FONT = {")
    j = src.index("}\n", i) + 1
    ns = {}
    exec(src[i:j], ns)
    f = ns["FONT"]
    f.update({"/": "00001 00010 00010 00100 01000 01000 10000", ":": "00000 01100 01100 00000 01100 01100 00000",
              "=": "00000 00000 11111 00000 11111 00000 00000", "(": "00010 00100 01000 01000 01000 00100 00010",
              ")": "01000 00100 00010 00010 00010 00100 01000", "~": "00000 00000 01000 10101 00010 00000 00000",
              ",": "00000 00000 00000 00000 00110 00100 01000"})
    return f


FONT = None


def text(img, s, x, y, sc=3, color=(0.95, 0.9, 0.75)):
    for ch in s.upper():
        g = FONT.get(ch, FONT[" "]).split()
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    img[y + r * sc:y + (r + 1) * sc, x + c * sc:x + (c + 1) * sc, :3] = color
        x += 6 * sc


def load(path):
    return C.load_rgba(path)


def resize(px, w, h):
    """Area-ish resize with Blender's image scaler (used for the reference only)."""
    H, W = px.shape[:2]
    im = bpy.data.images.new("rs", W, H, alpha=True, float_buffer=True)
    im.pixels = np.ascontiguousarray(px[::-1]).ravel()
    im.scale(w, h)
    out = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return out


def fit_frame(px, cx, cy):
    """720x1280 window of px centred on (cx, cy), padded dark."""
    fr = np.zeros((H_PX, W_PX, 4), np.float32)
    fr[..., :3] = 0.08
    fr[..., 3] = 1
    x0, y0 = int(cx - W_PX / 2), int(cy - H_PX / 2)
    sx0, sy0 = max(0, x0), max(0, y0)
    sx1, sy1 = min(px.shape[1], x0 + W_PX), min(px.shape[0], y0 + H_PX)
    fr[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = px[sy0:sy1, sx0:sx1]
    return fr


def webp_bytes(px, tmp):
    h, w = px.shape[:2]
    im = bpy.data.images.new("wp", w, h, alpha=True)
    im.pixels = np.ascontiguousarray(px[::-1]).ravel()
    im.filepath_raw = tmp
    im.file_format = "WEBP"
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "WEBP"
    sc.render.image_settings.quality = 49
    sc.render.image_settings.color_mode = "RGBA"
    im.save_render(tmp, scene=sc)
    bpy.data.images.remove(im)
    n = os.path.getsize(tmp)
    os.remove(tmp)
    return n


def house_px(s, u=2.4, w=7.0):
    """Screen box of house A in a frame at scale s (x0, y0, x1, y1)."""
    cx = W_PX / 2 + u * 32 * s
    gy = H_PX / 2 - w * 16 * s
    return int(cx - 4.4 * 32 * s), int(gy - 5.5 * 39.2 * s - 2.0 * 16 * s), int(cx + 3.7 * 32 * s), int(gy + 4.0 * 16 * s)


def compose(opt):
    global FONT
    FONT = _font()
    C.reset()
    work = opt.get("work", f"{OUT}/g7_work")
    ref = load(f"{ROOT}/reference_art/cities/Garden District.png")
    v2 = load(f"{ROOT}/build/mockups/ingame/district_v2_wide.png")
    rows = [("c", 1.5), ("a", 1.5), ("a", 2.0), ("b", 1.5), ("b", 2.0)]
    rows = [r for r in rows if os.path.exists(f"{work}/g7_{r[0]}_{r[1]:.1f}_day.png")]
    times = {}
    for d in "abc":
        p = f"{work}/g7_times_{d}.json"
        if os.path.exists(p):
            times[d] = json.load(open(p))
    GAP, HEAD, TOP = 16, 56, 70
    cols = 4
    Wt = cols * W_PX + (cols + 1) * GAP
    Ht = TOP + len(rows) * (HEAD + H_PX + GAP)
    sheet = np.zeros((Ht, Wt, 4), np.float32)
    sheet[..., :3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1
    for i, t in enumerate(("REFERENCE (SAME HOUSE SIZE)", "KIT V2 IN GAME NOW (1.5X)", "OPTION: DAY", "OPTION: DUSK")):
        text(sheet, t, GAP + i * (W_PX + GAP) + 10, 22, sc=4)
    names = {"a": "FINE VOXEL 0.015 (1/3)", "b": "FINE VOXEL 0.0225 (1/2)", "c": "CONTROL: KIT V2 VOXEL 0.045"}
    costs = {}
    # reference: its top-centre house is ~560 px wide; scale so it matches our house A width at s
    ref_house_w = 560.0
    zoom_tiles = []
    for ri, (d, s) in enumerate(rows):
        y = TOP + ri * (HEAD + H_PX + GAP)
        v = DENS[d]
        lab = f"{d.upper()}{s:.1f}  {names[d]}  ART SCALE {s:.1f}  VOXEL = {v * PPU1 * s:.1f} PX ON SCREEN"
        text(sheet, lab, GAP + 10, y + 14, sc=4, color=(1.0, 0.82, 0.45))
        f = (7.85 * 32 * s) / ref_house_w
        rs = resize(ref, int(ref.shape[1] * f), int(ref.shape[0] * f))
        rf = fit_frame(rs, rs.shape[1] * 0.5, rs.shape[0] * 0.47)
        frames = [rf, v2, load(f"{work}/g7_{d}_{s:.1f}_day.png"), load(f"{work}/g7_{d}_{s:.1f}_dusk.png")]
        for ci, fr in enumerate(frames):
            x = GAP + ci * (W_PX + GAP)
            sheet[y + HEAD:y + HEAD + H_PX, x:x + W_PX, :3] = fr[..., :3]
        # cost: lossy WebP (Godot quality 0.49) of house A's box, versus the control at 1.5x
        x0, y0, x1, y1 = house_px(s)
        x0, y0 = max(0, x0), max(0, y0)
        crop = frames[2][y0:y1, x0:min(W_PX, x1)]
        costs[f"{d}{s:.1f}"] = {"webp_bytes_houseA": webp_bytes(crop, f"{work}/_t.webp"), "px": int(crop.shape[0] * crop.shape[1])}
        # zoom tiles: house A, day + dusk, 2x nearest
        for fr in frames[2:]:
            c = fr[y0:y1, x0:min(W_PX, x1)]
            zoom_tiles.append((f"{d}{s:.1f}", np.repeat(np.repeat(c, 2, 0), 2, 1)))
    C.save_rgba(sheet, f"{OUT}/g7_direction.png")
    C.save_rgba(C.downsample(sheet, 2), f"{OUT}/g7_direction_half.png")
    # zoom sheet: one row per option (day, dusk), 2x nearest, next to the reference and the v2 crop at 2x
    zh = max(t[1].shape[0] for t in zoom_tiles)
    zw = max(t[1].shape[1] for t in zoom_tiles)
    nrow = len(zoom_tiles) // 2
    Z = np.zeros((TOP + nrow * (zh + HEAD), 2 * zw + 3 * GAP, 4), np.float32)
    Z[..., :3] = (0.12, 0.11, 0.09)
    Z[..., 3] = 1
    text(Z, "HOUSE A AT 2X (NEAREST) - DAY / DUSK", GAP, 22, sc=4)
    for i in range(nrow):
        for j in range(2):
            lab, t = zoom_tiles[2 * i + j]
            y = TOP + i * (zh + HEAD)
            x = GAP + j * (zw + GAP)
            if j == 0:
                text(Z, lab, GAP, y + 12, sc=4, color=(1.0, 0.82, 0.45))
            Z[y + HEAD:y + HEAD + t.shape[0], x:x + t.shape[1], :3] = t[..., :3]
    C.save_rgba(Z, f"{OUT}/g7_zoom.png")
    # full-kit estimates (baseline: kit v2 batch = 36.2 MP of sheets, 8.56 MB as lossy WebP, ~15-20 min GPU)
    base = costs.get("c1.5")
    est = {}
    for k, cst in costs.items():
        d, s = k[0], float(k[1:])
        # bytes per pixel of the same house vs the control, times the pixel growth of the whole kit (s/1.5)^2
        size_ratio = ((cst["webp_bytes_houseA"] / cst["px"]) / (base["webp_bytes_houseA"] / base["px"]) * (s / 1.5) ** 2
                      if base else None)
        tm = times.get(d, {})
        rt = tm.get("renders", {}).get(f"{s:.1f}_day")
        rt_c = times.get("c", {}).get("renders", {}).get("1.5_day")
        hb = tm.get("houses", {}).get("a", [None])[0]
        hb_c = times.get("c", {}).get("houses", {}).get("a", [None])[0]
        est[k] = {"webp_ratio_vs_control": round(size_ratio, 2) if size_ratio else None,
                  "apk_mb_est": round(8.56 * size_ratio, 1) if size_ratio else None,
                  "sheet_mp_est": round(36.2 * (s / 1.5) ** 2, 1),
                  "frame_render_s": rt, "frame_render_ratio_vs_control": round(rt / rt_c, 2) if rt and rt_c else None,
                  "house_a_build_s": hb, "build_ratio_vs_control": round(hb / hb_c, 1) if hb and hb_c else None}
    json.dump({"costs": costs, "estimates": est, "times": times}, open(f"{OUT}/g7_costs.json", "w"), indent=1)
    print("compose ->", f"{OUT}/g7_direction.png", json.dumps(est), flush=True)


def main():
    opt = args()
    if "compose" in opt:
        compose(opt)
    else:
        render_density(opt)


main()
