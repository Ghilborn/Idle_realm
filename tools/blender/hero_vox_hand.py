"""Hand-placed voxel hero base (underwear only), chibi anime style after
reference_art/characters/hero_voxel_mage_reference.png. Every rigid part is an explicit voxel dict
{(x, y, z): palette_name}, authored in rest-pose voxel coordinates (x right, y forward, z up, z=0 is
the sole; a voxel (x, y, z) fills x-0.5..x+0.5, y-0.5..y+0.5, z..z+1). Parts hang on the shared rig
(render_characters.Rig) so hero_anims can pose them.

    blender -b --python tools/blender/hero_vox_hand.py -- <out.png> [--zoom=1] [--row=5] [--samples=24]
"""
import math
import os
import random
import sys

import bpy

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402

F = 256
VOX = 0.045
BUILD = R.Build(head_r=0.17, thigh=0.225, shin=0.18, ankle=0.11, hip_w=0.09, spine=0.09, chest_h=0.315,
                shoulder_w=0.2475, upper_arm=0.18, forearm=0.16)
PAL = {
    "skin": "#eab08c", "skin_sh": "#cc8c6c", "hair_d": "#35200f", "hair": "#573220", "hair_l": "#7a4a2a",
    "blue": "#2d6bea", "blue_l": "#7db0ff", "white": "#f8f4ec", "line": "#2b1a24", "mouth": "#b5574a",
    "short": "#e8e3d4", "short_sh": "#bdb7a6", "band": "#8e887b", "nail": "#f4c8aa",
}
ORDER = list(PAL)


def box(d, x0, x1, y0, y1, z0, z1, c):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                d[(x, y, z)] = c


def leg_parts():
    """Right leg (x > 0); mirrored by the caller."""
    thigh, shin, foot = {}, {}, {}
    box(thigh, 1, 3, -1, 1, 9, 12, "short")
    box(thigh, 1, 3, -2, 2, 12, 12, "short")
    box(thigh, 1, 3, -1, 1, 8, 8, "skin")
    box(shin, 1, 3, -1, 1, 2, 7, "skin")
    box(foot, 1, 3, -1, 3, 0, 1, "skin")
    box(foot, 1, 3, 3, 3, 0, 0, "skin_sh")
    box(foot, 1, 3, 4, 4, 0, 0, "skin")
    foot[(1, 3, 1)] = "nail"
    return thigh, shin, foot


def arm_parts():
    up, fore, hand = {}, {}, {}
    box(up, 5, 6, -1, 0, 17, 21, "skin")
    box(fore, 5, 6, -1, 0, 14, 16, "skin")
    box(hand, 5, 6, -1, 1, 11, 13, "skin")
    box(hand, 5, 6, 1, 1, 11, 11, "skin_sh")
    hand[(4, 1, 13)] = "skin"
    hand[(4, 1, 12)] = "skin"
    return up, fore, hand


def torso_part():
    t = {}
    box(t, -3, 3, -2, 2, 16, 18, "skin")
    box(t, -4, 4, -2, 2, 19, 21, "skin")
    box(t, -1, 1, -1, 1, 22, 22, "skin")
    return t


def pelvis_part():
    p = {}
    box(p, -4, 4, -2, 2, 13, 14, "short")
    box(p, -4, 4, -2, 2, 15, 15, "band")
    p[(0, 3, 13)] = "short_sh"
    return p


def head_part(seed=3):
    rnd = random.Random(seed)
    h = {}
    box(h, -5, 5, -3, 4, 25, 31, "skin")
    box(h, -4, 4, -3, 4, 24, 24, "skin")
    box(h, -3, 3, -2, 4, 23, 23, "skin_sh")
    for x in (-5, 5):
        for y in (-3, 4):
            for z in (25, 31):
                h.pop((x, y, z), None)
    for s in (-1, 1):
        for x in (2, 3, 4):
            h[(s * x, 4, 28)] = "line"
        rows = {27: ("white", "blue"), 26: ("blue", "blue"), 25: ("blue_l", "blue_l")}
        for z, cs in rows.items():
            for i, c in enumerate(cs):
                h[(s * (2 + i), 4, z)] = c
        h[(s * 4, 4, 27)] = "line"
        h[(s * 4, 4, 26)] = "line"
        h[(s * 6, 0, 27)] = "skin"
        h[(s * 6, 0, 28)] = "skin_sh"
    h[(0, 5, 25)] = "skin_sh"
    h[(0, 4, 24)] = "mouth"
    h[(1, 4, 24)] = "mouth"

    def shade(x, y, z):
        v = rnd.random() * 0.5 + (z - 30) * 0.16 + 0.3 - x * 0.03 - (0.2 if y < -2 else 0)
        return "hair_l" if v > 1.0 else ("hair" if v > 0.35 else "hair_d")

    hair = {}
    for x in range(-7, 8):
        for y in range(-7, 7):
            for z in range(24, 39):
                e = (x / 6.2) ** 2 + ((y + 0.5) / 5.6) ** 2 + ((z - 30.0) / 5.6) ** 2
                if e > 1.0:
                    continue
                if y >= 2 and z <= 30:
                    continue
                if z < 29 and not (y <= -2 and z >= 25):
                    continue
                hair[(x, y, z)] = shade(x, y, z)
    for x in range(-5, 6):
        drop = {0: 1, 5: 2, -5: 2, 1: 1}.get(x, 0) if rnd.random() < 0.9 else 0
        for z in range(31 - drop - 1, 33):
            hair[(x, 4, z)] = shade(x, 4, z)
        if rnd.random() < 0.7:
            hair[(x, 5, 31)] = "hair_d"
            hair[(x, 5, 32)] = shade(x, 5, 32)
    for s in (-1, 1):
        box(hair, s * 5, s * 5, 1, 3, 28, 31, "hair_d")
        box(hair, s * 6, s * 6, -2, 2, 29, 31, "hair")
    for k in range(13):
        a = rnd.uniform(0, 2 * math.pi)
        e = rnd.uniform(0.3, 1.45)
        x = round(6.0 * math.cos(a) * math.sin(e))
        y = round(5.4 * math.sin(a) * math.sin(e) - 0.5)
        z = round(30 + 5.4 * math.cos(e))
        if y > 1 and z < 32:
            continue
        hh = rnd.choice((1, 2))
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in range(hh + (1 if dx == dy == 0 else 0)):
                    hair[(x + dx, y + dy, z + dz)] = shade(x, y, z + dz)
    for x in (-3, -1, 1, 3):
        hair[(x, -6, 24)] = "hair_d"
        hair[(x, -6, 25)] = "hair_d"
    h.update(hair)
    return h


NB = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def hollow(d):
    return {k: c for k, c in d.items() if not all((k[0] + a, k[1] + b, k[2] + e) in d for a, b, e in NB)}


def all_parts():
    P = {}
    t, s_, f = leg_parts()
    u, fo, ha = arm_parts()
    for side, sg in (("r", 1), ("l", -1)):
        for name, d in (("hip", t), ("knee", s_), ("ankle", f), ("shoulder", u), ("elbow", fo), ("hand", ha)):
            P[f"{name}_{side}"] = {(x * sg, y, z): c for (x, y, z), c in d.items()}
    P["chest"] = torso_part()
    P["pelvis"] = pelvis_part()
    P["neck"] = head_part()
    out = {}
    for k, v in P.items():
        if k.startswith("knee"):
            v = {(x, y, z - (z > 4) - (z > 6)): c for (x, y, z), c in v.items() if z not in (4, 6)}
        elif not k.startswith("ankle"):
            v = {(x, y, z - 2): c for (x, y, z), c in v.items()}
        out[k] = hollow(v)
    return out


QUADS = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
         (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
         (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}


def make_mesh(name, vox, joint, mats):
    verts, faces, midx, vi = [], [], [], {}

    def vert(p):
        if p not in vi:
            vi[p] = len(verts)
            verts.append((p[0] * VOX, p[1] * VOX, p[2] * VOX))
        return vi[p]

    for (x, y, z), c in vox.items():
        for (dx, dy, dz), cs in QUADS.items():
            if (x + dx, y + dy, z + dz) in vox:
                continue
            faces.append([vert((x - 0.5 + a, y - 0.5 + b, z + e)) for a, b, e in cs])
            midx.append(ORDER.index(c))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    for p, mi in zip(me.polygons, midx):
        p.material_index = mi
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = joint
    o.matrix_parent_inverse = joint.matrix_world.inverted()
    return o


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = [a for a in argv if not a.startswith("--")][0]
    opt = {a[2:].split("=")[0]: (a.split("=")[1] if "=" in a else "1") for a in argv if a.startswith("--")}
    zoom = int(opt.get("zoom", 1))
    R._mats.clear()
    C.reset()
    scene = bpy.context.scene
    cam = C.camera(F * zoom, F * zoom, base_from_bottom=60 * zoom, ss=1)
    cam.data.ortho_scale /= zoom
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    rig = R.Rig(BUILD)
    bpy.context.view_layer.update()
    mats = [R.flat(k, v, 0.95) for k, v in PAL.items()]
    parts = all_parts()
    total = 0
    for jn, vox in parts.items():
        total += len(vox)
        make_mesh(jn, vox, rig.j[jn], mats)
    zs = [z for v in parts.values() for (_, _, z) in v]
    scene.cycles.samples = int(opt.get("samples", 24))
    yaw = R.row_yaws(cam)[int(opt.get("row", 5))]
    rig.pose(H.ANIMS["stance"][1](BUILD, 0), yaw)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"voxels={total} height={max(zs) + 1} -> {out}", flush=True)


main()
