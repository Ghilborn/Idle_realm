"""Voxel farm animals and the riding horse, built like a game artist would: real anatomy
(shoulders, barrel, haunches, jointed legs), faces with eyes, ears and muzzles, and natural
markings that flow across the whole body (patches, dapples, speckles). Sized against the hero
(1.75 tall).

    build(kind, phase, yaw, graze=0.0) adds one posed animal (facing +X before `yaw`):
    phase 0..1 is the walk cycle (diagonal legs together), graze 0..1 lowers the head.
Kinds: cow, cow_brown, sheep, sheep_black, horse, horse_grey, hen, rooster, mount.

    blender -b --python tools/blender/voxel_animals.py -- <out.png> <sheets_dir>
renders a gallery (each facing SE, mid-stride) beside the hero for approval.
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
_m = {}
PLAIN = {
    "white": ["#d8d2c4", "#f2ede2"], "black": ["#141210", "#2e2a26"], "pink": ["#b07a70", "#dca098"],
    "hoof": ["#1a1714", "#3a342e"], "horn": ["#b8aa8a", "#e6dcc0"], "eye": ["#0a0806", "#1a1410"],
    "eyew": ["#d8d0c0", "#f0e8d8"], "brown": ["#6a3a1c", "#8e5228"], "brown_d": ["#3e2210", "#5a3418"],
    "tan": ["#a87a48", "#c89a60"], "wool": ["#cfc6b4", "#efe8da"], "wool_d": ["#3a3430", "#5a524a"],
    "face_d": ["#1e1a16", "#3a3028"], "bay": ["#6a3416", "#8e4a20"], "mane": ["#141008", "#2a2018"],
    "sock": ["#d8d0c0", "#f0e8dc"], "grey": ["#8a8a88", "#b8b6b0"], "grey_d": ["#4a4a48", "#6a6a66"],
    "comb": ["#9a1414", "#d02424"], "beak": ["#c09020", "#e8c040"], "hen": ["#9a5a2a", "#c47a40"],
    "hen_d": ["#5a3018", "#7a4422"], "cream": ["#d8c8a0", "#f0e2c0"], "rooster_neck": ["#c86a1c", "#f09030"],
    "tailgreen": ["#10261c", "#1e4a34"], "leather": ["#3a2010", "#5e361c"], "leather_d": ["#24140a", "#3a2412"],
    "cloth": ["#6a141c", "#9a2430"], "brass": ["#8a6a1e", "#e0b844"], "iron": ["#3a3a3e", "#6a6a70"],
    "dun": ["#9a7a44", "#c0a064"], "dun_m": ["#3a2c18", "#5a4426"], "palomino": ["#c09040", "#e8c068"], "flax": ["#e8d8a8", "#faf0d0"],
    "snowwhite": ["#cfcabd", "#f4f0e6"], "jet": ["#0c0b0a", "#24211e"], "chestnut": ["#7a3a18", "#a85a2a"], "cloth_b": ["#1c2a5a", "#2c4090"], "gold": ["#a07a1e", "#f0c850"],
}
# Markings over the whole body: (dark, light, noise scale, dark share).
PATTERN = {"holstein": ("#141210", "#f0ebe0", 1.4, 0.48), "dapple": ("#6a6a68", "#c8c6c0", 4.0, 0.42),
           "speckle": ("#5a3018", "#c47a40", 9.0, 0.35)}


def mat(name):
    if name in _m:
        return _m[name]
    if name in PATTERN:
        dark, light, scale, share = PATTERN[name]
        m, nt, bsdf = C._nodes("a_" + name)
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "wpos"
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 3.0
        nt.links.new(attr.outputs["Vector"], n.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].color = (*C.hex_rgb(dark), 1)
        ramp.color_ramp.elements[1].position = share
        ramp.color_ramp.elements[1].color = (*C.hex_rgb(light), 1)
        nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.85
        _m[name] = m
    else:
        lo, hi = PLAIN[name]
        _m[name] = C.noise_material("a_" + name, [(0.0, lo), (1.0, hi)], scale=12.0, bump=0.0)
    return _m[name]


class Poser:
    """Places parts in the animal's frame (x forward, y left, z up), turned by `yaw`; an
    optional head pivot lowers the head (and neck end) for grazing."""

    def __init__(self, yaw):
        self.yaw = yaw
        self.rot = mathutils.Matrix.Rotation(yaw, 3, "Z")
        self.head = None  # (pivot, angle)

    def p(self, v, head=False):
        v = V3(v)
        if head and self.head:
            piv, ang = self.head
            v = mathutils.Matrix.Rotation(ang, 3, "Y") @ (v - V3(piv)) + V3(piv)
        return self.rot @ v

    def ell(self, c, r, m, pitch=0.0, head=False):
        o = C.ico(1.0, (0, 0, 0), 3)
        o.scale = r
        extra = self.head[1] if head and self.head else 0.0
        o.rotation_euler = (0.0, pitch + extra, self.yaw)
        o.location = self.p(c, head)
        C.assign(o, mat(m))

    def tube(self, pts, r0, r1, m, head=False):
        """A tapering limb through points, with round joints."""
        n = len(pts) - 1
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            ra = r0 + (r1 - r0) * i / n
            rb = r0 + (r1 - r0) * (i + 1) / n
            C.assign(C.branch(self.p(a, head), self.p(b, head), ra, rb, mat(m)), mat(m))
            if i:
                o = C.ico(ra, self.p(a, head), 2)
                C.assign(o, mat(m))


def _swing(hip, pts, ang):
    """Rotate leg points about the hip (around the body's sideways axis)."""
    R = mathutils.Matrix.Rotation(ang, 3, "Y")
    return [tuple(R @ (V3(p) - V3(hip)) + V3(hip)) for p in pts]


def _legs(P, phase, front, hind, coat, lower, hoof="hoof", amp=0.4):
    """front/hind: (x, y_half, hip_z, (r_top, r_mid, r_low)) for quadruped legs with real joints."""
    for i, (x, sy, hz, rr) in enumerate((front, front, hind, hind)):
        y = sy if i % 2 == 0 else -sy
        lag = 0.5 if i in (1, 2) else 0.0
        ang = math.sin((phase + lag) * math.tau) * amp
        lift = max(0.0, math.cos((phase + lag) * math.tau)) * 0.08
        if i < 2:  # foreleg: elbow, knee, fetlock
            pts = [(x, y, hz), (x + 0.03, y, hz * 0.6), (x + 0.03, y, hz * 0.33 + lift), (x + 0.04, y, 0.13 + lift), (x + 0.07, y, 0.05 + lift)]
        else:  # hind leg: stifle, hock (bends back), fetlock
            pts = [(x, y, hz), (x + 0.1, y, hz * 0.65), (x - 0.1, y, hz * 0.4 + lift), (x - 0.05, y, 0.13 + lift), (x - 0.02, y, 0.05 + lift)]
        pts = _swing((x, y, hz), pts, ang)
        P.tube(pts[:3], rr[0], rr[1], coat)
        P.tube(pts[2:4], rr[1] * 0.85, rr[2], lower)
        P.ell(pts[4], (rr[2] * 1.3, rr[2] * 1.2, 0.05), hoof)
        P.ell(pts[3], (rr[2] * 1.15, rr[2] * 1.15, rr[2] * 1.1), lower)


def _eyes(P, at, spread, r=0.028):
    for s in (-1, 1):
        P.ell((at[0], s * spread, at[2]), (r, r * 0.7, r), "eyew", head=True)
        P.ell((at[0] + 0.012, s * (spread + 0.01), at[2]), (r * 0.7, r * 0.5, r * 0.75), "eye", head=True)


# --- Animals --------------------------------------------------------------------------

def cow(P, phase, graze, coat="holstein"):
    P.head = ((0.78, 0, 1.25), graze * 1.05)
    _legs(P, phase, (0.55, 0.2, 1.0, (0.13, 0.08, 0.06)), (-0.62, 0.2, 1.08, (0.15, 0.08, 0.06)), coat, "white" if coat == "holstein" else "brown_d")
    P.ell((0.0, 0, 1.05), (0.72, 0.37, 0.4), coat)
    P.ell((0.52, 0, 1.12), (0.36, 0.33, 0.37), coat)
    P.ell((-0.6, 0, 1.15), (0.36, 0.34, 0.37), coat)
    P.ell((0.0, 0, 0.86), (0.6, 0.31, 0.16), coat)
    P.ell((0.05, 0, 1.4), (0.75, 0.13, 0.07), coat)
    for s in (-1, 1):
        P.ell((-0.72, s * 0.24, 1.42), (0.08, 0.06, 0.06), coat)
    P.ell((-0.45, 0, 0.74), (0.17, 0.15, 0.11), "pink")
    for a in (-1, 1):
        for b in (-1, 1):
            P.tube([(-0.45 + a * 0.06, b * 0.06, 0.68), (-0.45 + a * 0.06, b * 0.06, 0.6)], 0.02, 0.016, "pink")
    P.tube([(0.75, 0, 1.25), (0.95, 0, 1.24), (1.06, 0, 1.2)], 0.24, 0.17, coat, head=True)
    P.ell((0.88, 0, 0.98), (0.14, 0.06, 0.17), coat, head=True)
    P.ell((1.16, 0, 1.2), (0.17, 0.15, 0.16), coat, head=True)
    P.ell((1.32, 0, 1.07), (0.2, 0.12, 0.12), "white" if coat == "holstein" else "tan", pitch=0.65, head=True)
    P.ell((1.44, 0, 0.97), (0.08, 0.12, 0.08), "pink", head=True)
    for s in (-1, 1):
        P.ell((1.49, s * 0.05, 0.98), (0.015, 0.02, 0.015), "eye", head=True)
        P.ell((1.12, s * 0.21, 1.24), (0.05, 0.1, 0.03), coat, pitch=0.2, head=True)
        P.tube([(1.12, s * 0.09, 1.32), (1.1, s * 0.2, 1.36), (1.15, s * 0.27, 1.45)], 0.035, 0.012, "horn", head=True)
    _eyes(P, (1.24, 0, 1.22), 0.13)
    P.tube([(-0.92, 0, 1.36), (-0.97, 0, 1.0), (-0.95, 0, 0.62)], 0.03, 0.022, coat)
    P.ell((-0.95, 0, 0.55), (0.04, 0.04, 0.09), "black")


def sheep(P, phase, graze, black=False):
    wool, face = ("wool_d", "black") if black else ("wool", "face_d")
    P.head = ((0.42, 0, 0.72), graze * 1.0)
    _legs(P, phase, (0.3, 0.13, 0.5, (0.05, 0.035, 0.03)), (-0.32, 0.13, 0.52, (0.06, 0.035, 0.03)), face, face)
    P.ell((0, 0, 0.66), (0.44, 0.29, 0.27), wool)
    r = C.rng(7)
    for k in range(46):
        u, v = r.uniform(-0.6, 1.0), r.uniform(0, math.tau)
        s = math.sqrt(max(0.0, 1 - u * u))
        P.ell((math.cos(v) * s * 0.44, math.sin(v) * s * 0.3, 0.66 + u * 0.27), (r.uniform(0.08, 0.12),) * 3, wool)
    P.tube([(0.38, 0, 0.75), (0.5, 0, 0.8)], 0.13, 0.1, wool, head=True)
    P.ell((0.6, 0, 0.78), (0.13, 0.085, 0.1), face, pitch=0.55, head=True)
    P.ell((0.52, 0, 0.88), (0.08, 0.08, 0.06), wool, head=True)
    for s in (-1, 1):
        P.ell((0.5, s * 0.12, 0.82), (0.04, 0.08, 0.025), face, pitch=0.3, head=True)
    _eyes(P, (0.62, 0, 0.84), 0.065, 0.02)
    P.ell((-0.45, 0, 0.7), (0.07, 0.06, 0.08), wool)


# coat: body, mane and tail, lower legs.
COATS = {"bay": ("bay", "mane", "mane"), "dapple": ("dapple", "grey_d", "grey_d"), "chestnut": ("chestnut", "brown_d", "brown_d"),
         "black": ("jet", "black", "black"), "dun": ("dun", "dun_m", "dun_m"), "palomino": ("palomino", "flax", "flax"),
         "white": ("snowwhite", "white", "snowwhite")}


def horse(P, phase, graze, coat="bay", saddle=False, barding=False):
    body, mane, lower = COATS[coat]
    P.head = ((0.66, 0, 1.55), graze * 1.3)
    _legs(P, phase, (0.55, 0.18, 1.08, (0.1, 0.055, 0.045)), (-0.6, 0.18, 1.15, (0.13, 0.06, 0.045)), body,
          "sock" if coat == "bay" else lower, amp=0.45)
    P.ell((0.0, 0, 1.27), (0.68, 0.3, 0.33), body)
    P.ell((0.55, 0, 1.28), (0.3, 0.27, 0.38), body)
    for s in (-1, 1):
        P.ell((0.48, s * 0.17, 1.33), (0.22, 0.1, 0.28), body, pitch=-0.4)
        P.ell((-0.6, s * 0.15, 1.2), (0.26, 0.12, 0.32), body, pitch=-0.3)  # thigh muscle, tilted forward
    P.ell((-0.5, 0, 1.28), (0.32, 0.25, 0.28), body)
    P.ell((-0.25, 0, 1.48), (0.3, 0.24, 0.14), body)  # loin
    P.ell((-0.6, 0, 1.5), (0.34, 0.23, 0.13), body, pitch=0.22)  # croup sloping to the tail
    P.ell((-0.84, 0, 1.27), (0.12, 0.19, 0.27), body)  # narrow buttock behind
    P.ell((0.38, 0, 1.6), (0.17, 0.11, 0.07), body)
    P.ell((0.0, 0, 1.03), (0.52, 0.25, 0.12), body)
    neck = [(0.58, 0, 1.46), (0.84, 0, 1.92), (1.0, 0, 2.2)]
    P.tube(neck, 0.25, 0.17, body, head=True)
    P.ell((0.8, 0, 1.92), (0.27, 0.14, 0.13), body, pitch=-1.0, head=True)
    # The head, ~35% bigger: broad jowl and forehead, a long tapering face, a soft muzzle.
    P.ell((1.13, 0, 2.24), (0.22, 0.17, 0.2), body, head=True)
    P.ell((1.06, 0, 2.08), (0.16, 0.15, 0.16), body, head=True)
    P.ell((1.32, 0, 1.98), (0.32, 0.125, 0.14), body, pitch=1.15, head=True)
    P.ell((1.47, 0, 1.74), (0.13, 0.12, 0.12), "black" if coat != "dapple" else "grey_d", head=True)
    P.ell((1.42, 0, 1.66), (0.09, 0.09, 0.06), "black" if coat != "dapple" else "grey_d", head=True)  # chin
    if coat == "bay":
        P.ell((1.33, 0, 2.0), (0.29, 0.05, 0.06), "sock", pitch=1.15, head=True)
    for s in (-1, 1):
        P.ell((1.56, s * 0.07, 1.75), (0.02, 0.03, 0.028), "eye", head=True)
        P.tube([(1.1, s * 0.09, 2.4), (1.08, s * 0.11, 2.56), (1.1, s * 0.1, 2.66)], 0.055, 0.015, body, head=True)
    _eyes(P, (1.24, 0, 2.24), 0.155, 0.034)
    # A full mane: a thick crest along the neck and long locks falling over the near side.
    r = C.rng(5)
    for k in range(16):
        t = k / 15
        c = (0.5 + 0.55 * t, 0.0, 1.55 + 0.75 * t + 0.13)
        P.ell(c, (0.07, 0.07, 0.11), mane, pitch=-0.6, head=True)
        for j in range(2):
            y0 = -0.06 - j * 0.04
            drop = r.uniform(0.32, 0.45) * (1.0 - 0.3 * t)
            P.tube([(c[0], y0, c[2] + 0.02), (c[0] - 0.05, y0 - 0.14, c[2] - drop * 0.4),
                    (c[0] - 0.08 + r.uniform(-0.03, 0.03), y0 - 0.2, c[2] - drop)], 0.05, 0.025, mane, head=True)
    for j in range(4):  # forelock over the forehead
        P.tube([(1.1, (j - 1.5) * 0.04, 2.42), (1.2, (j - 1.5) * 0.05, 2.32), (1.27, (j - 1.5) * 0.05, 2.18)], 0.04, 0.02, mane, head=True)
    r = C.rng(3)
    for k in range(6):
        sy = (k - 2.5) * 0.02
        P.tube([(-0.98, sy, 1.5), (-1.12, sy * 2, 1.3), (-1.16, sy * 3, 1.0), (-1.13 + r.uniform(-0.04, 0.04), sy * 3.5, 0.68)], 0.045, 0.02, mane)
    if saddle:
        _tack(P)
    if barding:
        _barding(P)


def _barding(P):
    """A destrier's war dress: a blue-and-gold caparison over the barrel and haunches, a plate chamfron
    over the face, and a crinet of plates down the neck."""
    P.ell((-0.05, 0, 1.2), (0.5, 0.36, 0.3), "cloth_b")
    for s in (-1, 1):
        P.ell((-0.05, s * 0.3, 1.1), (0.46, 0.05, 0.3), "cloth_b")
        P.ell((-0.05, s * 0.33, 0.92), (0.46, 0.035, 0.05), "gold")
        P.ell((-0.62, s * 0.25, 1.1), (0.22, 0.05, 0.28), "cloth_b")
        P.ell((0.52, s * 0.25, 1.1), (0.14, 0.05, 0.26), "cloth_b")
    P.ell((-0.05, 0, 1.52), (0.52, 0.3, 0.05), "gold")
    for k in range(5):
        t = k / 4
        P.ell((0.62 + 0.4 * t, 0, 1.72 + 0.55 * t), (0.1, 0.13, 0.06), "iron", pitch=-0.8, head=True)
    P.ell((1.34, 0, 1.98), (0.34, 0.14, 0.04), "iron", pitch=1.15, head=True)
    P.ell((1.34, 0, 2.02), (0.2, 0.05, 0.03), "gold", pitch=1.15, head=True)
    for s in (-1, 1):
        P.ell((1.3, s * 0.13, 1.96), (0.26, 0.025, 0.1), "iron", pitch=1.15, head=True)


def _tack(P):
    P.ell((-0.05, 0, 1.57), (0.44, 0.34, 0.04), "cloth")
    P.ell((-0.05, 0, 1.555), (0.47, 0.36, 0.025), "brass")
    P.ell((-0.05, 0, 1.63), (0.3, 0.24, 0.06), "leather")
    P.ell((-0.31, 0, 1.71), (0.07, 0.21, 0.09), "leather_d")
    P.ell((0.21, 0, 1.71), (0.07, 0.13, 0.09), "leather_d")
    for s in (-1, 1):
        P.ell((-0.05, s * 0.27, 1.47), (0.26, 0.03, 0.18), "leather")
        P.tube([(-0.05, s * 0.3, 1.6), (-0.05, s * 0.33, 1.15)], 0.012, 0.012, "leather_d")
        P.ell((-0.05, s * 0.34, 1.11), (0.06, 0.035, 0.04), "iron")
        P.ell((-0.42, s * 0.3, 1.4), (0.14, 0.07, 0.14), "leather")
        P.ell((-0.42, s * 0.36, 1.43), (0.04, 0.01, 0.03), "brass")
        P.tube([(0.1, s * 0.3, 1.6), (0.1, s * 0.31, 1.0), (0.1, 0, 0.9)], 0.02, 0.02, "leather_d")
        P.tube([(1.44, s * 0.13, 1.82), (1.18, s * 0.19, 2.3)], 0.016, 0.016, "leather_d", head=True)
        P.ell((1.52, s * 0.13, 1.72), (0.035, 0.012, 0.035), "brass", head=True)
        P.tube([(1.52, s * 0.13, 1.72), (1.1, s * 0.25, 1.8), (0.25, s * 0.18, 1.74)], 0.012, 0.012, "leather_d")
    P.tube([(0.58, -0.25, 1.35), (0.75, 0, 1.25), (0.58, 0.25, 1.35)], 0.025, 0.025, "leather_d")


def chicken(P, phase, graze, rooster=False):
    P.head = ((0.08, 0, 0.42), graze * 1.1)
    for i, y in enumerate((0.05, -0.05)):
        sw = math.sin((phase + i * 0.5) * math.tau) * 0.3
        foot = (math.sin(sw) * 0.08, y, 0.02 + max(0.0, math.cos((phase + i * 0.5) * math.tau)) * 0.03)
        P.tube([(0.0, y, 0.22), (0.02, y, 0.12), foot], 0.022, 0.012, "beak")
        for t in (-0.4, 0.0, 0.4):
            P.tube([foot, (foot[0] + math.cos(t) * 0.06, foot[1] + math.sin(t) * 0.04, 0.015)], 0.008, 0.006, "beak")
    body = "speckle" if not rooster else "rooster_neck"
    P.ell((0, 0, 0.32), (0.18, 0.13, 0.14), body, pitch=-0.25)
    P.ell((0.09, 0, 0.3), (0.1, 0.11, 0.12), body)
    for s in (-1, 1):
        P.ell((-0.02, s * 0.12, 0.33), (0.13, 0.03, 0.08), "hen_d" if not rooster else "tailgreen", pitch=-0.2)
    if rooster:
        for k in range(7):
            a = -0.4 + k * 0.13
            P.tube([(-0.15, (k - 3) * 0.012, 0.4), (-0.28, (k - 3) * 0.02, 0.62 + math.sin(a) * 0.04), (-0.36, (k - 3) * 0.025, 0.5)], 0.03, 0.01, "tailgreen")
        P.ell((0.11, 0, 0.44), (0.08, 0.08, 0.1), "rooster_neck", head=True)
    else:
        for k in range(5):
            P.ell((-0.18, (k - 2) * 0.025, 0.44), (0.05, 0.015, 0.09), "hen_d", pitch=-0.5)
        P.ell((0.11, 0, 0.43), (0.065, 0.065, 0.085), body, head=True)
    P.ell((0.14, 0, 0.53), (0.055, 0.05, 0.055), "rooster_neck" if rooster else "hen", head=True)
    for k in range(4 if rooster else 3):
        P.ell((0.11 + k * 0.025, 0, 0.6 + (0.03 if rooster else 0.0) - abs(k - 1.5) * 0.008), (0.018, 0.012, 0.035 if rooster else 0.022), "comb", head=True)
    P.ell((0.2, 0, 0.47), (0.015, 0.012, 0.03), "comb", head=True)
    P.tube([(0.19, 0, 0.53), (0.24, 0, 0.51)], 0.018, 0.004, "beak", head=True)
    _eyes(P, (0.17, 0, 0.55), 0.04, 0.012)


KINDS = {"cow": lambda P, ph, g: cow(P, ph, g), "cow_brown": lambda P, ph, g: cow(P, ph, g, "brown"),
         "sheep": lambda P, ph, g: sheep(P, ph, g), "sheep_black": lambda P, ph, g: sheep(P, ph, g, True),
         "horse": lambda P, ph, g: horse(P, ph, g), "horse_grey": lambda P, ph, g: horse(P, ph, g, "dapple"),
         "hen": lambda P, ph, g: chicken(P, ph, g), "rooster": lambda P, ph, g: chicken(P, ph, g, True),
         "mount": lambda P, ph, g: horse(P, ph, g, "bay", saddle=True),
         # The three riding horses of data/horses.json (the mount above is the riding horse).
         "pony": lambda P, ph, g: horse(P, ph, g, "chestnut", saddle=True), "riding_horse": lambda P, ph, g: horse(P, ph, g, "bay", saddle=True),
         "destrier": lambda P, ph, g: horse(P, ph, g, "black", saddle=True, barding=True)}
SCALE = {"pony": 0.78, "destrier": 1.14}


def build(kind, phase, yaw, graze=0.0):
    before = set(bpy.data.objects)
    KINDS[kind](Poser(yaw), phase, graze)
    k = SCALE.get(kind, 1.0)
    if k != 1.0:  # a pony or a destrier: the same horse, smaller or bigger
        for o in set(bpy.data.objects) - before:
            o.location = o.location * k
            o.scale = o.scale * k


def gallery(out, sheets):
    CW, CH = 512, 512
    cells = []
    f = 256
    hero = None
    for name in ("clothes", "male_head1", "longsword"):
        layer = C.load_rgba(os.path.join(sheets, f"{name}.png"))[5 * f:6 * f, 0:f]
        if hero is None:
            hero = layer.copy()
        else:
            a = layer[..., 3:4]
            hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
            hero[..., 3:4] = np.maximum(hero[..., 3:4], a)
    only = sys.argv[sys.argv.index("--") + 3:]
    for kind in [k for k in KINDS if not only or k in only]:
        C.reset()
        _m.clear()
        scene = bpy.context.scene
        scene.cycles.samples = 16
        cam = C.camera(CW, CH, base_from_bottom=110, ss=1)
        cam.data.ortho_scale /= 2
        C.lights()
        C.shadow_catcher(size=6.0)
        build(kind, 0.15, 0.0)
        V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], 0.022727, world=True)
        path = out + f".{kind}.png"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = C.load_rgba(path)
        canvas = np.zeros_like(img)
        hx, hy = 0, CH - 110 - 196
        canvas[hy:hy + f, hx:hx + f] = hero
        a = img[..., 3:4]
        canvas[..., 0:3] = img[..., 0:3] * a + canvas[..., 0:3] * (1.0 - a)
        canvas[..., 3:4] = np.maximum(canvas[..., 3:4], a)
        cells.append(canvas)
        print("animal", kind, flush=True)
    cols = 5
    rows = math.ceil(len(cells) / cols)
    sheet = np.zeros((CH * rows, CW * cols, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.12, 0.11, 0.09)
    sheet[..., 3] = 1.0
    for i, img in enumerate(cells):
        y, x = (i // cols) * CH, (i % cols) * CW
        a = img[..., 3:4]
        sheet[y:y + CH, x:x + CW, 0:3] = img[..., 0:3] * a + sheet[y:y + CH, x:x + CW, 0:3] * (1.0 - a)
    C.save_rgba(sheet, out)
    print("animals ->", out, flush=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    gallery(argv[0], argv[1])


# The riding horses of data/horses.json in every coat: "h_<breed>_<coat>" (see tools/blender/voxel_animal_sheets.py).
BREEDS = {"pony": dict(scale=0.78, saddle=True, barding=False), "riding_horse": dict(scale=1.0, saddle=True, barding=False),
          "destrier": dict(scale=1.14, saddle=True, barding=True)}
for _b, _o in BREEDS.items():
    for _c in COATS:
        KINDS[f"h_{_b}_{_c}"] = (lambda P, ph, g, c=_c, o=_o: horse(P, ph, g, c, saddle=o["saddle"], barding=o["barding"]))
        SCALE[f"h_{_b}_{_c}"] = _o["scale"]
