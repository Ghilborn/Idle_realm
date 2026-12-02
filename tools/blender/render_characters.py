"""Renders Idle Realm's character sprite sheets in Blender (original, procedural art).

    blender -b --python tools/blender/render_characters.py -- <out_dir> <work_dir> [job ...] [--rows=N]

Every sheet matches the layout HeroSprites expects: 8 rows (facing w, nw, n, ne, e, se,
s, sw on screen), 32 columns of 128x128 frames: stance 0-3, run 4-11, swing 12-15,
block 16-17, die 18-23, cast 24-27, shoot 28-31; feet at (64, 98) in each frame.

People are layered like the old sheets: a body (clothes / leather_armor / steel_armor),
a head (male_head1 short hair, male_head2 bald and bearded, male_head3 hood) and a
weapon. Heads and weapons are rendered with the body as a holdout (it masks them where
it is in front), so the game can simply stack body, head, weapon in that order.
Monsters (goblin, skeleton, ...) are single sheets with their weapon included.
Sheets carry no ground shadow; the game draws one (strip_shadows.py cleans old sheets).

The figure is a jointed rig of simple shapes posed frame by frame from the animation
functions below; the lighting and camera are the shared ones from common.py.
"""
import json
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402


FRAME = 128
COLS = 32
ROWS = 8
SS = 2
ANCHOR_Y = 98
## Voxel art: cube size in world units (0 = smooth shapes) and frame size multiplier
## (--voxel=0.0225 --scale=2 gives 256px frames with 2px voxels).
VOXEL = 0.0
SCALE = C.ART_SCALE  # frame size multiplier; written to <name>.json as "scale" (--scale= overrides)
## Screen angle (degrees, y down) each sheet row faces: w nw n ne e se s sw.
ROW_ANGLES = [180, 225, 270, 315, 0, 45, 90, 135]
ANIMS = [("stance", 0, 4), ("run", 4, 8), ("swing", 12, 4), ("block", 16, 2), ("die", 18, 6),
         ("cast", 24, 4), ("shoot", 28, 4)]


# --- Proportions -----------------------------------------------------------------------

class Build:
    def __init__(self, **kw):
        self.thigh = 0.43
        self.shin = 0.42
        self.ankle = 0.07
        self.hip_w = 0.095
        self.spine = 0.12  # pelvis -> chest base
        self.chest_h = 0.36
        self.shoulder_w = 0.19
        self.upper_arm = 0.29
        self.forearm = 0.26
        self.head_r = 0.112
        self.girth = 1.0
        self.hunch = 0.0  # forward lean of the chest (degrees), e.g. ghouls
        self.__dict__.update(kw)

    @property
    def hip_z(self):
        return self.thigh + self.shin + self.ankle


HUMAN = Build()


# --- Rig -------------------------------------------------------------------------------

class Rig:
    """Empties for joints; meshes are parented to them. Character faces +Y, right is +X."""

    def __init__(self, b):
        self.b = b
        self.j = {}
        root = self._empty("root", None, (0, 0, 0))
        pelvis = self._empty("pelvis", root, (0, 0, b.hip_z))
        chest = self._empty("chest", pelvis, (0, 0, b.spine))
        self._empty("neck", chest, (0, 0, b.chest_h))
        for side, s in (("l", -1), ("r", 1)):
            sh = self._empty(f"shoulder_{side}", chest, (s * b.shoulder_w, 0, b.chest_h - 0.05))
            el = self._empty(f"elbow_{side}", sh, (0, 0, -b.upper_arm))
            hand = self._empty(f"hand_{side}", el, (0, 0, -b.forearm))
            self._empty(f"grip_{side}", hand, (0, 0, -0.035))
            hip = self._empty(f"hip_{side}", pelvis, (s * b.hip_w, 0, -0.02))
            knee = self._empty(f"knee_{side}", hip, (0, 0, -b.thigh))
            self._empty(f"ankle_{side}", knee, (0, 0, -b.shin))

    def _empty(self, name, parent, loc):
        e = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(e)
        e.parent = parent
        e.location = loc
        e.rotation_mode = "XYZ"
        self.j[name] = e
        return e

    def pose(self, p, yaw):
        """Applies a pose dict {joint: (rx, ry, rz) degrees, "root_loc": (x, y, z)}."""
        for name, e in self.j.items():
            if name == "root":
                continue
            r = p.get(name, (0, 0, 0))
            e.rotation_euler = tuple(math.radians(a) for a in r)
        rr = p.get("root", (0, 0, 0))
        root = self.j["root"]
        root.rotation_euler = (math.radians(rr[0]), math.radians(rr[1]), yaw + math.radians(rr[2]))
        loc = mathutils.Vector(p.get("root_loc", (0, 0, 0)))
        # Root offsets are given in the character's own frame (forward = +Y).
        root.location = mathutils.Matrix.Rotation(yaw, 3, "Z") @ loc

    def key(self, frame):
        for e in self.j.values():
            e.keyframe_insert("rotation_euler", frame=frame)
            e.keyframe_insert("location", frame=frame)


def attach(obj, joint, loc=(0, 0, 0), rot=(0, 0, 0), scale=None, tag="body", mat=None):
    obj.parent = joint
    obj.location = loc
    obj.rotation_euler = rot
    if scale is not None:
        obj.scale = scale
    obj["tag"] = tag
    if mat is not None:
        C.assign(obj, mat)
    return obj


def seg(joint, length, r_top, r_bottom, mat, tag="body", verts=12, sx=1.0, sy=1.0):
    """A limb segment hanging down from a joint."""
    o = C.cone(r_top, r_bottom, length, (0, 0, 0), verts=verts)
    return attach(o, joint, (0, 0, -length / 2.0), scale=(sx, sy, 1.0), tag=tag, mat=mat)


def ball(joint, r, mat, loc=(0, 0, 0), scale=None, tag="body", subdiv=2):
    o = C.ico(r, (0, 0, 0), subdiv=subdiv)
    return attach(o, joint, loc, scale=scale, tag=tag, mat=mat)


def box(joint, size, mat, loc=(0, 0, 0), rot=(0, 0, 0), tag="body", bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    o = bpy.context.active_object
    if bevel > 0:
        m = o.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
    return attach(o, joint, loc, rot, scale=size, tag=tag, mat=mat)


def cyl(joint, r, length, mat, loc=(0, 0, 0), rot=(0, 0, 0), tag="body", verts=10):
    o = C.cylinder(r, length, (0, 0, 0), verts=verts)
    return attach(o, joint, loc, rot, tag=tag, mat=mat)


# --- Materials -------------------------------------------------------------------------

_mats = {}


def cloth(name, colors, scale=18.0, bump=0.3):
    key = ("cloth", name)
    if key not in _mats:
        _mats[key] = C.noise_material(name, colors, scale=scale, fine_scale=70.0, fine_mix=0.4, bump=bump, roughness=0.9)
    return _mats[key]


def flat(name, color, roughness=0.6):
    key = ("flat", name)
    if key not in _mats:
        _mats[key] = C.flat_material(name, color, roughness)
    return _mats[key]


def metal(name, color, roughness=0.32, dark="#2a2a2e"):
    key = ("metal", name)
    if key not in _mats:
        mat, nt, bsdf = C._nodes(name)
        tex = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 30.0
        n.inputs["Detail"].default_value = 4.0
        nt.links.new(tex.outputs["Object"], n.inputs["Vector"])
        ramp = C._ramp(nt, [(0.0, dark), (0.45, color), (1.0, color)], n.outputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = roughness
        _mats[key] = mat
    return _mats[key]


def glow(name, color, strength=4.0):
    key = ("glow", name)
    if key not in _mats:
        mat, nt, bsdf = C._nodes(name)
        bsdf.inputs["Base Color"].default_value = (*C.hex_rgb(color), 1.0)
        bsdf.inputs["Emission Color"].default_value = (*C.hex_rgb(color), 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
        _mats[key] = mat
    return _mats[key]


SKIN = [(0.0, "#a8745a"), (0.5, "#c48e70"), (1.0, "#d6a486")]


def skin():
    return cloth("skin", SKIN, scale=8.0, bump=0.05)


# --- Bodies ----------------------------------------------------------------------------

def torso(rig, mat, top_r=0.2, waist_r=0.15, depth=0.62, tag="body"):
    b = rig.b
    g = b.girth
    t = C.cone(waist_r * g, top_r * g, b.chest_h, (0, 0, 0), verts=16)
    attach(t, rig.j["chest"], (0, 0, b.chest_h / 2.0), scale=(1.0, depth, 1.0), tag=tag, mat=mat)
    # Rounded shoulders and chest top.
    ball(rig.j["chest"], top_r * g * 0.98, mat, loc=(0, 0, b.chest_h - 0.02), scale=(1.0, depth, 0.45), tag=tag)
    # Belly / waist joining the pelvis.
    ball(rig.j["pelvis"], waist_r * g * 1.02, mat, loc=(0, 0, 0.08), scale=(1.0, depth * 1.05, 0.9), tag=tag)


def pelvis(rig, mat, tag="body"):
    g = rig.b.girth
    ball(rig.j["pelvis"], 0.15 * g, mat, loc=(0, 0, -0.02), scale=(1.0, 0.7, 0.75), tag=tag)


def legs(rig, thigh_mat, shin_mat, boot_mat, tag="body", boot=True, greave=None):
    b = rig.b
    g = b.girth
    for side in ("l", "r"):
        seg(rig.j[f"hip_{side}"], b.thigh, 0.082 * g, 0.06 * g, thigh_mat, tag)
        ball(rig.j[f"knee_{side}"], 0.06 * g, shin_mat if greave is None else greave, tag=tag)
        seg(rig.j[f"knee_{side}"], b.shin, 0.058 * g, 0.045 * g, shin_mat, tag)
        if greave is not None:
            seg(rig.j[f"knee_{side}"], b.shin * 0.8, 0.066 * g, 0.054 * g, greave, tag)
        if boot:
            ball(rig.j[f"ankle_{side}"], 0.05 * g, boot_mat, tag=tag)
            box(rig.j[f"ankle_{side}"], (0.09 * g, 0.19, 0.07), boot_mat, loc=(0, 0.04, -0.035), tag=tag, bevel=0.02)


def arms(rig, upper_mat, fore_mat, hand_mat, tag="body", pad=None, cuff=None):
    b = rig.b
    g = b.girth
    for side in ("l", "r"):
        ball(rig.j[f"shoulder_{side}"], 0.068 * g, upper_mat, tag=tag)
        seg(rig.j[f"shoulder_{side}"], b.upper_arm, 0.06 * g, 0.048 * g, upper_mat, tag)
        ball(rig.j[f"elbow_{side}"], 0.047 * g, fore_mat, tag=tag)
        seg(rig.j[f"elbow_{side}"], b.forearm, 0.046 * g, 0.037 * g, fore_mat, tag)
        if cuff is not None:
            seg(rig.j[f"elbow_{side}"], b.forearm * 0.7, 0.054 * g, 0.045 * g, cuff, tag)
        ball(rig.j[f"hand_{side}"], 0.042 * g, hand_mat, loc=(0, 0, -0.03), scale=(0.9, 1.0, 1.15), tag=tag)
        if pad is not None:
            ball(rig.j[f"shoulder_{side}"], 0.095 * g, pad, loc=(0, 0, 0.02), scale=(1.1, 1.0, 0.8), tag=tag)


def neck(rig, mat, tag="body"):
    cyl(rig.j["neck"], 0.05, 0.12, mat, loc=(0, 0, 0.03), tag=tag)


def belt(rig, mat, tag="body"):
    g = rig.b.girth
    bpy.ops.mesh.primitive_torus_add(major_radius=0.155 * g, minor_radius=0.022)
    o = bpy.context.active_object
    C.smooth(o)
    attach(o, rig.j["pelvis"], (0, 0, 0.1), scale=(1.0, 0.68, 1.0), tag=tag, mat=mat)
    box(rig.j["pelvis"], (0.05, 0.02, 0.045), metal("buckle", "#b89a50"), loc=(0, 0.11 * g, 0.1), tag=tag)


TROUSERS = [(0.0, "#2e2620"), (0.5, "#3e342a"), (1.0, "#4e4234")]
BOOTS = [(0.0, "#1e140c"), (0.5, "#33241a"), (1.0, "#4a3626")]
LINEN = [(0.0, "#8a7a5c"), (0.5, "#a89676"), (1.0, "#c4b290")]
TUNIC = [(0.0, "#3a4a5a"), (0.5, "#4a6074"), (1.0, "#5e7890")]
LEATHER = [(0.0, "#3a2414"), (0.5, "#5a3a20"), (1.0, "#7a5230")]
BELT = [(0.0, "#24160c"), (1.0, "#3e2a1a")]


def body_clothes(rig, tag="body"):
    tunic = cloth("tunic", TUNIC)
    torso(rig, tunic, tag=tag)
    pelvis(rig, tunic, tag=tag)
    # Tunic skirt over the hips.
    g = rig.b.girth
    sk = C.cone(0.17 * g, 0.2 * g, 0.2, (0, 0, 0), verts=16)
    attach(sk, rig.j["pelvis"], (0, 0, -0.03), scale=(1.0, 0.72, 1.0), tag=tag, mat=tunic)
    legs(rig, cloth("trousers", TROUSERS), cloth("trousers", TROUSERS), cloth("boots", BOOTS), tag)
    arms(rig, cloth("linen", LINEN), skin(), skin(), tag)
    neck(rig, skin(), tag)
    belt(rig, cloth("belt", BELT), tag)


def body_leather(rig, tag="body"):
    jerkin = cloth("leather", LEATHER, scale=10.0, bump=0.6)
    dark = cloth("leather_dark", [(0.0, "#24160c"), (0.5, "#3a2616"), (1.0, "#4e3420")], scale=10.0, bump=0.6)
    torso(rig, jerkin, top_r=0.21, waist_r=0.16, tag=tag)
    pelvis(rig, dark, tag=tag)
    g = rig.b.girth
    sk = C.cone(0.175 * g, 0.21 * g, 0.22, (0, 0, 0), verts=8)
    attach(sk, rig.j["pelvis"], (0, 0, -0.04), scale=(1.0, 0.72, 1.0), tag=tag, mat=dark)
    # Straps across the chest.
    for s in (-1, 1):
        box(rig.j["chest"], (0.03, 0.02, 0.42), dark, loc=(s * 0.06, 0.125 * g, 0.18), rot=(0, math.radians(s * 25), 0), tag=tag)
    legs(rig, cloth("trousers", TROUSERS), cloth("trousers", TROUSERS), cloth("boots", BOOTS), tag)
    arms(rig, jerkin, skin(), cloth("glove", BOOTS), tag, pad=dark, cuff=dark)
    neck(rig, skin(), tag)
    belt(rig, cloth("belt", BELT), tag)


def body_steel(rig, tag="body"):
    plate = metal("plate", "#a4a8ae")
    dark = metal("plate_dark", "#6a6e74", roughness=0.45)
    mail = cloth("mail", [(0.0, "#3a3c40"), (0.5, "#6a6e74"), (1.0, "#8a8e94")], scale=60.0, bump=0.8)
    torso(rig, plate, top_r=0.215, waist_r=0.165, tag=tag)
    pelvis(rig, mail, tag=tag)
    g = rig.b.girth
    sk = C.cone(0.18 * g, 0.21 * g, 0.24, (0, 0, 0), verts=16)
    attach(sk, rig.j["pelvis"], (0, 0, -0.05), scale=(1.0, 0.72, 1.0), tag=tag, mat=mail)
    tabard = cloth("tabard", [(0.0, "#5a1a16"), (0.5, "#7a2620"), (1.0, "#94342a")])
    box(rig.j["pelvis"], (0.14, 0.02, 0.3), tabard, loc=(0, 0.125 * g, -0.08), tag=tag)
    legs(rig, mail, mail, dark, tag, greave=plate)
    arms(rig, mail, mail, dark, tag, pad=plate, cuff=plate)
    neck(rig, mail, tag)
    belt(rig, cloth("belt", BELT), tag)


BODIES = {"clothes": body_clothes, "leather_armor": body_leather, "steel_armor": body_steel}


# --- Heads -----------------------------------------------------------------------------

def face(rig, tag):
    n = rig.j["neck"]
    r = rig.b.head_r
    sk = skin()
    ball(n, r, sk, loc=(0, 0.01, 0.15), scale=(0.9, 1.0, 1.1), tag=tag)
    nose = C.cone(0.022, 0.0, 0.05, (0, 0, 0), verts=6)
    attach(nose, n, (0, r * 0.98, 0.14), rot=(math.radians(-80), 0, 0), tag=tag, mat=sk)
    for s in (-1, 1):
        ball(n, 0.026, sk, loc=(s * r * 0.9, 0.0, 0.15), scale=(0.5, 1.0, 1.3), tag=tag, subdiv=1)
        ball(n, 0.013, flat("eye", "#1a1410", 0.3), loc=(s * 0.04, r * 0.86, 0.17), tag=tag, subdiv=1)
        box(n, (0.045, 0.012, 0.012), flat("brow", "#3a2618"), loc=(s * 0.042, r * 0.88, 0.2), tag=tag)


def head_hair(rig, tag="head"):
    face(rig, tag)
    hair = cloth("hair", [(0.0, "#24140a"), (0.5, "#3e2614"), (1.0, "#5a3a20")], scale=40.0, bump=0.8)
    r = rig.b.head_r
    ball(rig.j["neck"], r * 1.06, hair, loc=(0, -0.018, 0.175), scale=(0.95, 1.0, 0.95), tag=tag)


def head_bald(rig, tag="head"):
    face(rig, tag)
    beard = cloth("beard", [(0.0, "#3a2c20"), (0.5, "#5a4634"), (1.0, "#7a6450")], scale=40.0, bump=0.8)
    r = rig.b.head_r
    ball(rig.j["neck"], r * 0.72, beard, loc=(0, r * 0.45, 0.08), scale=(1.0, 0.8, 1.0), tag=tag)
    box(rig.j["neck"], (0.06, 0.02, 0.015), beard, loc=(0, r * 0.95, 0.115), tag=tag)


def head_hood(rig, tag="head"):
    face(rig, tag)
    hood = cloth("hood", [(0.0, "#22261e"), (0.5, "#343a2c"), (1.0, "#46503a")], scale=14.0, bump=0.4)
    r = rig.b.head_r
    ball(rig.j["neck"], r * 1.28, hood, loc=(0, -0.045, 0.18), scale=(0.95, 1.0, 1.08), tag=tag)
    tip = C.cone(0.06, 0.0, 0.16, (0, 0, 0), verts=8)
    attach(tip, rig.j["neck"], (0, -0.13, 0.2), rot=(math.radians(-60), 0, 0), tag=tag, mat=hood)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.05)
    cowl = bpy.context.active_object
    C.smooth(cowl)
    attach(cowl, rig.j["neck"], (0, 0, 0.02), scale=(1.0, 0.85, 1.0), tag=tag, mat=hood)


HEADS = {"male_head1": head_hair, "male_head2": head_bald, "male_head3": head_hood}


# --- Weapons (built along the grip's +Y, the blade / head pointing away from the hand) ----

def _blade(grip, length, width, mat, tag, start=0.07):
    box(grip, (0.012, length, width), mat, loc=(0, start + length / 2.0, 0), tag=tag, bevel=0.004)
    tip = C.cone(width * 0.72, 0.0, width * 1.4, (0, 0, 0), verts=4)
    attach(tip, grip, (0, start + length + width * 0.7 - 0.002, 0), rot=(math.radians(-90), 0, 0),
           scale=(0.25, 1.0, 1.0), tag=tag, mat=mat)


def sword(rig, length, width, tag="weapon", guard=0.1):
    g = rig.j["grip_r"]
    steel = metal("blade", "#c4c8cc", roughness=0.25)
    _blade(g, length, width, steel, tag)
    box(g, (0.022, 0.022, guard), metal("guard", "#8a7040"), loc=(0, 0.06, 0), tag=tag, bevel=0.005)
    cyl(g, 0.016, 0.12, cloth("grip", BELT), loc=(0, 0.0, 0), rot=(math.radians(-90), 0, 0), tag=tag)
    ball(g, 0.024, metal("guard", "#8a7040"), loc=(0, -0.065, 0), tag=tag, subdiv=1)


def weapon_dagger(rig):
    sword(rig, 0.2, 0.035, guard=0.06)


def weapon_shortsword(rig):
    sword(rig, 0.46, 0.042)


def weapon_longsword(rig):
    sword(rig, 0.68, 0.045, guard=0.13)


def weapon_greatsword(rig):
    sword(rig, 0.95, 0.06, guard=0.18)


def weapon_hatchet(rig):
    g = rig.j["grip_r"]
    wood = C.bark_material("haft", ("#3a2616", "#5a3c22", "#7a5634", "#8a6640"))
    cyl(g, 0.016, 0.5, wood, loc=(0, 0.17, 0), rot=(math.radians(-90), 0, 0), tag="weapon")
    head = metal("axehead", "#9a9ea4")
    box(g, (0.016, 0.06, 0.13), head, loc=(0, 0.37, -0.05), tag="weapon", bevel=0.006)  # blade leads the swing
    box(g, (0.008, 0.11, 0.03), metal("edge", "#d0d4d8", 0.2), loc=(0, 0.37, -0.115), tag="weapon")


def weapon_pickaxe(rig):
    g = rig.j["grip_r"]
    wood = C.bark_material("haft", ("#3a2616", "#5a3c22", "#7a5634", "#8a6640"))
    cyl(g, 0.017, 0.62, wood, loc=(0, 0.22, 0), rot=(math.radians(-90), 0, 0), tag="weapon")
    head = metal("pickhead", "#8a8e94", roughness=0.4)
    # A curved iron head across the haft: two tapering spikes.
    for s in (-1, 1):
        spike = C.cone(0.03, 0.006, 0.22, (0, 0, 0), verts=6)
        attach(spike, g, (0, 0.5, s * 0.1), rot=(math.radians(-90 + s * 80), 0, 0), tag="weapon", mat=head)
    box(g, (0.035, 0.05, 0.06), head, loc=(0, 0.5, 0), tag="weapon", bevel=0.008)


def weapon_fishing_rod(rig):
    g = rig.j["grip_r"]
    cane = C.bark_material("cane", ("#6a4a1e", "#9a7438", "#c09a52", "#d8b870"))
    cyl(g, 0.026, 0.2, cloth("grip", BELT), loc=(0, 0.04, 0), rot=(math.radians(-90), 0, 0), tag="weapon")  # cork grip
    cyl(g, 0.018, 0.74, cane, loc=(0, 0.52, 0), rot=(math.radians(-90), 0, 0), tag="weapon")
    cyl(g, 0.011, 0.85, cane, loc=(0, 1.31, 0), rot=(math.radians(-90), 0, 0), tag="weapon")  # the thin tip
    cyl(g, 0.036, 0.045, metal("reel", "#8a8e94", roughness=0.35), loc=(0.045, 0.14, 0), rot=(0, math.radians(90), 0), tag="weapon")
    cyl(g, 0.005, 0.4, flat("line", "#e8e4d4"), loc=(0, 1.93, 0.02), rot=(math.radians(-90), 0, 0), tag="weapon")  # a little line off the tip


def weapon_mace(rig):
    g = rig.j["grip_r"]
    cyl(g, 0.018, 0.48, cloth("grip", BELT), loc=(0, 0.16, 0), rot=(math.radians(-90), 0, 0), tag="weapon")
    head = metal("macehead", "#8a8e94", roughness=0.35)
    ball(g, 0.065, head, loc=(0, 0.42, 0), tag="weapon")
    for i in range(6):
        a = i * math.tau / 6
        box(g, (0.012, 0.09, 0.05), head, loc=(math.cos(a) * 0.06, 0.42, math.sin(a) * 0.06),
            rot=(0, -a, 0), tag="weapon")


def staff(rig, length, top):
    g = rig.j["grip_r"]
    wood = C.bark_material("staffwood", ("#2a1a0e", "#46301c", "#634628", "#7a5a38"))
    # A staff stands upright in the hand: along the grip's Z axis (down the arm when it hangs).
    cyl(g, 0.02, length, wood, loc=(0, 0.0, length * 0.22), tag="weapon", verts=8)
    top(g, length * 0.72)


def weapon_staff(rig):
    def top(g, z):
        ball(g, 0.035, C.bark_material("staffwood", ("#2a1a0e", "#46301c", "#634628", "#7a5a38")), loc=(0, 0, z), tag="weapon")
    staff(rig, 1.4, top)


def weapon_greatstaff(rig):
    def top(g, z):
        for s in (-1, 1):
            box(g, (0.015, 0.015, 0.14), metal("prong", "#b89a50"), loc=(s * 0.035, 0, z + 0.02), rot=(0, math.radians(-s * 20), 0), tag="weapon")
        ball(g, 0.05, glow("orb", "#6ab0ff", 3.0), loc=(0, 0, z + 0.09), tag="weapon")
    staff(rig, 1.6, top)


def weapon_longbow(rig):
    g = rig.j["grip_l"]
    wood = C.bark_material("bowwood", ("#3a2210", "#5a3a1c", "#7a5428", "#8e6634"))
    # The bow stands along the left grip's Y axis (vertical when the arm is raised to shoot).
    n = 8
    half = 0.72
    pts = []
    for i in range(n + 1):
        t = -1.0 + 2.0 * i / n
        pts.append(mathutils.Vector((0, t * half, 0.12 * (1 - t * t) - 0.02)))
    for a, b in zip(pts, pts[1:]):
        d = b - a
        o = C.cone(0.02 * (1.2 - abs((a.y + b.y) / 2) / half * 0.6), 0.018, d.length, (0, 0, 0), verts=6)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = d.to_track_quat("Z", "Y")
        attach(o, g, tuple((a + b) / 2), tag="weapon", mat=wood)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o = C.cylinder(0.004, half * 2, (0, 0, 0), verts=4)
    attach(o, g, (0, 0, -0.02), rot=(math.radians(-90), 0, 0), tag="weapon", mat=flat("string", "#d8d0b8"))
    cyl(g, 0.026, 0.1, cloth("grip", BELT), loc=(0, 0, 0.09), rot=(math.radians(-90), 0, 0), tag="weapon")


WEAPONS = {
    "dagger": weapon_dagger, "shortsword": weapon_shortsword, "longsword": weapon_longsword,
    "greatsword": weapon_greatsword, "hatchet": weapon_hatchet, "mace": weapon_mace, "pickaxe": weapon_pickaxe, "fishing_rod": weapon_fishing_rod,
    "staff": weapon_staff, "greatstaff": weapon_greatstaff, "longbow": weapon_longbow,
}


# --- Animations ------------------------------------------------------------------------

def _base(b):
    """Relaxed stance: arms a little out and forward, knees soft, left wrist turned so a
    bow in that hand stands upright, right hand ready with its weapon."""
    return {
        "chest": (b.hunch, 0, 0),
        "neck": (-b.hunch * 0.7, 0, 0),
        "shoulder_l": (8, 8, 0), "elbow_l": (25, 0, 0), "hand_l": (-70, 0, 0),
        "shoulder_r": (18, -10, 0), "elbow_r": (45, 0, 0), "hand_r": (-25, 0, 0),
        "hip_l": (3, 4, 0), "knee_l": (-6, 0, 0), "ankle_l": (3, 0, 0),
        "hip_r": (-3, -4, 0), "knee_r": (-6, 0, 0), "ankle_r": (3, 0, 0),
    }


def _add(p, joint, d):
    a = p.get(joint, (0, 0, 0))
    p[joint] = (a[0] + d[0], a[1] + d[1], a[2] + d[2])


def anim_stance(b, i):
    p = _base(b)
    s = math.sin(i / 4.0 * math.tau)
    _add(p, "chest", (1.5 * s, 0, 0))
    _add(p, "shoulder_l", (-2 * s, 0, 0))
    _add(p, "shoulder_r", (-2 * s, 0, 0))
    p["root_loc"] = (0, 0, -0.006 * (1 - s))
    return p


def anim_run(b, i):
    p = _base(b)
    ph = i / 8.0 * math.tau
    s, c = math.sin(ph), math.cos(ph)
    _add(p, "chest", (12, 0, -8 * s))
    _add(p, "pelvis", (0, 0, 8 * s))
    _add(p, "hip_l", (38 * s, 0, 0))
    _add(p, "hip_r", (-38 * s, 0, 0))
    _add(p, "knee_l", (-(12 + 62 * max(0.0, c)), 0, 0))
    _add(p, "knee_r", (-(12 + 62 * max(0.0, -c)), 0, 0))
    _add(p, "ankle_l", (10 * c, 0, 0))
    _add(p, "ankle_r", (-10 * c, 0, 0))
    _add(p, "shoulder_l", (-32 * s, 0, 0))
    _add(p, "shoulder_r", (24 * s, 0, 0))
    _add(p, "elbow_l", (40, 0, 0))
    _add(p, "elbow_r", (25, 0, 0))
    p["root_loc"] = (0, 0, 0.045 * abs(math.sin(ph)) - 0.03)
    return p


SWING = [  # wind up overhead, cut down, follow through, recover
    {"shoulder_r": (160, -25, 0), "elbow_r": (70, 0, 0), "hand_r": (-10, 0, 0), "chest": (-6, 0, -22), "shoulder_l": (35, 15, 0)},
    {"shoulder_r": (115, -15, 0), "elbow_r": (25, 0, 0), "hand_r": (-5, 0, 0), "chest": (4, 0, -5), "shoulder_l": (30, 15, 0)},
    {"shoulder_r": (45, 5, 0), "elbow_r": (5, 0, 0), "hand_r": (10, 0, 0), "chest": (18, 0, 22), "shoulder_l": (10, 10, 0)},
    {"shoulder_r": (35, -5, 0), "elbow_r": (35, 0, 0), "hand_r": (-10, 0, 0), "chest": (8, 0, 8), "shoulder_l": (15, 10, 0)},
]


def anim_swing(b, i):
    p = _base(b)
    for k, v in SWING[i].items():
        p[k] = (v[0] + (b.hunch if k == "chest" else 0), v[1], v[2])
    lunge = [0.2, 0.6, 1.0, 0.6][i]
    _add(p, "hip_l", (28 * lunge, 0, 0))
    _add(p, "knee_l", (-22 * lunge, 0, 0))
    _add(p, "hip_r", (-18 * lunge, 0, 0))
    _add(p, "knee_r", (-10 * lunge, 0, 0))
    p["root_loc"] = (0, 0.04 * lunge, -0.03 * lunge)
    return p


def anim_block(b, i):
    p = _base(b)
    k = 0.6 if i == 0 else 1.0
    p["shoulder_r"] = (75 * k, -5, 0)
    p["elbow_r"] = (75 * k, 0, 0)
    p["hand_r"] = (-40 * k, 0, 45 * k)
    p["shoulder_l"] = (70 * k, 20, 0)
    p["elbow_l"] = (40 * k, 0, 0)
    _add(p, "chest", (-5 * k, 0, -10 * k))
    _add(p, "knee_l", (-12 * k, 0, 0))
    _add(p, "knee_r", (-12 * k, 0, 0))
    p["root_loc"] = (0, -0.03 * k, -0.025 * k)
    return p


def anim_die(b, i):
    p = _base(b)
    fall = [0.0, 0.08, 0.35, 0.7, 0.93, 1.0][i]
    sag = [0.25, 0.6, 0.6, 0.4, 0.15, 0.0][i]
    _add(p, "chest", (-15 * sag - 10 * fall, 0, 0))
    _add(p, "neck", (-20 * fall, 0, 0))
    _add(p, "knee_l", (-50 * sag, 0, 0))
    _add(p, "knee_r", (-40 * sag, 0, 0))
    _add(p, "hip_l", (40 * sag, 0, 0))
    _add(p, "hip_r", (30 * sag, 0, 0))
    p["shoulder_l"] = (30 + 60 * fall, 40 * fall, 0)
    p["shoulder_r"] = (30 + 50 * fall, -50 * fall, 0)
    p["elbow_l"] = (30, 0, 0)
    p["elbow_r"] = (20, 0, 0)
    # Falls backward, pivoting near the feet, coming to rest centred over the anchor.
    p["root"] = (88 * fall, 0, 0)
    p["root_loc"] = (0, 0.75 * fall, -0.25 * sag + 0.12 * fall)
    return p


def anim_cast(b, i):
    p = _base(b)
    k = [0.4, 0.8, 1.0, 0.7][i]
    p["shoulder_l"] = (40 + 60 * k, 25 * (1 - k) + 5, 0)
    p["shoulder_r"] = (40 + 60 * k, -25 * (1 - k) - 5, 0)
    p["elbow_l"] = (40 * (1 - k), 0, 0)
    p["elbow_r"] = (40 * (1 - k), 0, 0)
    _add(p, "chest", (-6 * k, 0, 0))
    p["root_loc"] = (0, 0, 0.01 * k)
    return p


def anim_shoot(b, i):
    p = _base(b)
    draw = [0.3, 0.8, 1.0, 0.2][i]
    p["chest"] = (b.hunch, 0, -35)
    p["shoulder_l"] = (88, 30, 0)
    p["elbow_l"] = (0, 0, 0)
    p["hand_l"] = (0, 0, 0)
    p["shoulder_r"] = (85, 5 + 15 * draw, 0)
    p["elbow_r"] = (40 + 100 * draw, 0, 0)
    p["neck"] = (0, 0, 30)
    _add(p, "hip_l", (10, 0, 0))
    _add(p, "hip_r", (-8, 0, 0))
    return p


ANIM_FUNCS = {"stance": anim_stance, "run": anim_run, "swing": anim_swing, "block": anim_block,
              "die": anim_die, "cast": anim_cast, "shoot": anim_shoot}


# --- Directions ------------------------------------------------------------------------

def row_yaws(cam):
    """Yaw (radians about Z) that makes a +Y-facing character face each row's screen
    direction (in the game's squash-undone screen space, like HeroSprites.dir_for)."""
    m = cam.matrix_world.to_3x3()
    right = mathutils.Vector((m[0][0], m[1][0], 0.0)).normalized()
    up = mathutils.Vector((m[0][1], m[1][1], 0.0)).normalized()
    out = []
    for deg in ROW_ANGLES:
        a = math.radians(deg)
        f = right * math.cos(a) - up * math.sin(a)  # screen y points down
        out.append(math.atan2(f.y, f.x) - math.pi / 2.0)
    return out


# --- Jobs ------------------------------------------------------------------------------

def job_list():
    jobs = {}
    for name, fn in BODIES.items():
        jobs[name] = dict(build=HUMAN, parts=[(fn, "body")], visible="body", shadow=True)
    for name, fn in HEADS.items():
        jobs[name] = dict(build=HUMAN, parts=[(body_clothes, "hold"), (fn, "head")], visible="head", shadow=False)
    for name, fn in WEAPONS.items():
        jobs[name] = dict(build=HUMAN, parts=[(body_clothes, "hold"), (head_hair, "hold"), (fn, "weapon")],
                          visible="weapon", shadow=False)
    try:
        import render_monsters as M
        jobs.update(M.jobs(sys.modules[__name__]))
    except ImportError:
        pass
    return jobs


def build_job(job):
    rig = Rig(job["build"])
    for fn, role in job["parts"]:
        before = set(bpy.data.objects)
        fn(rig) if role != "weapon" else fn(rig)
        for o in set(bpy.data.objects) - before:
            if o.type != "MESH":
                continue
            o.is_holdout = role == "hold"
    return rig


def render_job(name, job, out_dir, work, rows):
    _mats.clear()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 16 if VOXEL > 0.0 else 32
    scene.render.use_persistent_data = True
    f = round(FRAME * SCALE)
    cam = C.camera(f, f, base_from_bottom=round((FRAME - ANCHOR_Y) * SCALE), ss=SS)
    cam.data.ortho_scale /= SCALE / C.ART_SCALE  # same view of the world, SCALE times the pixels (camera() already has ART_SCALE)
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)  # softer self-shadows
    # No ground shadow in the sheets: the game draws a soft oval under each character
    # (baked shadows made the sheets several times larger).
    rig = build_job(job)
    if VOXEL > 0.0:
        import voxelize
        voxelize.voxelize([o for o in bpy.data.objects if o.type == "MESH"], VOXEL)
    yaws = row_yaws(cam)
    b = job["build"]
    frame = 1
    order = []
    for row in rows:
        for anim, start, count in ANIMS:
            for i in range(count):
                rig.pose(ANIM_FUNCS[anim](b, i), yaws[row])
                rig.key(frame)
                order.append((row, start + i, frame))
                frame += 1
    scene.frame_start = 1
    scene.frame_end = frame - 1
    d = os.path.join(work, name)
    os.makedirs(d, exist_ok=True)
    scene.render.filepath = os.path.join(d, "f_")
    bpy.ops.render.render(animation=True)
    sheet = np.zeros((f * ROWS, f * COLS, 4), dtype=np.float32)
    out_path = os.path.join(out_dir, f"{name}.png")
    if len(rows) < ROWS:
        old = load_sheet(out_path)
        if old is not None and old.shape == sheet.shape:
            sheet = old
    for row, col, fr in order:
        px = C.downsample(C.load_rgba(os.path.join(d, f"f_{fr:04d}.png")), SS)
        sheet[row * f:(row + 1) * f, col * f:(col + 1) * f] = px
    save_sheet(sheet, out_path)
    with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as fh:
        json.dump({"scale": SCALE}, fh)  # ArtScale / HeroSprites.layer_scale read this
    print(f"sheet {name} -> {out_path}", flush=True)


MAX_TEX = 4096  # phone GPUs: no texture over 4096 px (HeroSprites joins the halves)


def sheet_halves(path):
    base = path[:-4]
    return base + "_a.png", base + "_b.png"


def load_sheet(path):
    """The whole sheet, from <name>.png or from its two halves <name>_a/_b.png (or None)."""
    import numpy as np
    if os.path.exists(path):
        return C.load_rgba(path)
    a, b = sheet_halves(path)
    if os.path.exists(a) and os.path.exists(b):
        return np.concatenate([C.load_rgba(a), C.load_rgba(b)], axis=1)
    return None


def save_sheet(sheet, path):
    """Writes the sheet as <name>.png, or as two halves (frames 0-15, 16-31) when over MAX_TEX wide."""
    w = sheet.shape[1]
    if w <= MAX_TEX and sheet.shape[0] <= MAX_TEX:
        C.save_rgba(sheet, path)
        return
    a, b = sheet_halves(path)
    C.save_rgba(sheet[:, : w // 2], a)
    C.save_rgba(sheet[:, w // 2:], b)
    if os.path.exists(path):
        os.remove(path)  # a stale unsplit sheet would win over the halves


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, work = argv[0], argv[1]
    rows = list(range(ROWS))
    names = []
    global VOXEL, SCALE, SS
    for a in argv[2:]:
        if a.startswith("--rows="):
            rows = [int(x) for x in a.split("=")[1].split(",")]
        elif a.startswith("--voxel="):
            VOXEL = float(a.split("=")[1])
            SS = 1  # 2px voxels need no supersampling
        elif a.startswith("--scale="):
            SCALE = float(a.split("=")[1])
        else:
            names.append(a)
    os.makedirs(out_dir, exist_ok=True)
    jobs = job_list()
    for name in names or list(jobs):
        render_job(name, jobs[name], out_dir, work, rows)


if __name__ == "__main__":
    main()
