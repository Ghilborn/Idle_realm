"""The hero, redesigned (from a character-art review): sturdier heroic proportions (about
7 heads), a real shoulder line, shaped legs and calves, hands with palm and thumb, proper
boots, tailored clothes, and a palette lifted so the hero reads against the ground.

Skirts, tassets and tabards hang as panels on their own joints (skirt_front/back/left/right)
that `drive_skirt` swings from the hip angles every frame, so legs never clip through.

    HERO: the hero's Build. BODIES / HEADS: layer builders like render_characters'.
    add_skirt(rig) before building; drive_skirt(rig) after each pose.
"""
import math

import bpy

import common as C
import render_characters as R

HERO = R.Build(head_r=0.135, shoulder_w=0.195, hip_w=0.105, thigh=0.41, shin=0.40)

attach, ball, box, cyl, seg = R.attach, R.ball, R.box, R.cyl, R.seg
_mats = {}


def fabric(name, cols, scale=10.0):
    """Cloth that reads as cloth at 2px voxels: soft value range, faint speckle, the
    noise stretched vertically so it suggests folds."""
    if name not in _mats:
        m = C.noise_material("h_" + name, [(0.0, cols[0]), (0.5, cols[1]), (1.0, cols[2])], scale=scale, fine_scale=40.0,
                             fine_mix=0.15, bump=0.0, roughness=0.9)
        for n in m.node_tree.nodes:
            if n.type == "MAPPING":
                n.inputs["Scale"].default_value = (1.0, 1.0, 3.0)
        _mats[name] = m
    return _mats[name]


def metal(name, base, dark, roughness=0.5):
    if name not in _mats:
        m, nt, bsdf = C._nodes("h_" + name)
        tex = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 30.0
        nt.links.new(tex.outputs["Object"], n.inputs["Vector"])
        ramp = C._ramp(nt, [(0.0, dark), (0.45, base), (1.0, base)], n.outputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = roughness
        _mats[name] = m
    return _mats[name]


SKIN = ("#9a6a52", "#c28d70", "#dcae90")
SHIRT = ("#8f8064", "#b8a684", "#d4c4a0")
TUNIC = ("#34506b", "#46698a", "#5f86a8")
TROUSERS = ("#4a3c30", "#5e4c3c", "#725e4a")
BOOTS = ("#3a2618", "#573a24", "#6e4c30")
CUFF = ("#6e4c30", "#8a6440", "#a07850")
BELT = ("#2e1e12", "#3c281a", "#4a3220")
HAIR = ("#4a2e1a", "#6a4428", "#8a5c36")
OCHRE = ("#8a6a30", "#a8843e", "#c49c50")
JERKIN = ("#5a3a22", "#7a5230", "#94683e")
JERKIN_D = ("#3e2716", "#4e321c", "#5e3c22")
UNDER = ("#24221e", "#2e2a24", "#3a352e")
TABARD = ("#6e1f1a", "#8e2e24", "#a8402f")
MAIL = ("#4a4e54", "#5e6268", "#6e7378")


HAIR_HI = ("#7a5232", "#966a40", "#b0844e")  # sun-caught strands
DETAIL = False  # extra small parts and contrast (detail pass mock-up; see detail_clothes / detail_head)

CUR = {"skin": SKIN, "hair": HAIR, "plate": ("#8e949c", "#3c4048", None)}


def skin():
    return fabric("skin_" + CUR["skin"][1], CUR["skin"], scale=8.0)


def hair_mat():
    return fabric("hair_" + CUR["hair"][1], CUR["hair"], 14.0)


def set_metal(color, color2=None):
    """Plate, mail, greaves and gauntlets in an ore's colour (gear.json color/color2)."""
    if color is None:
        CUR["plate"] = ("#8e949c", "#3c4048", None)
        return
    c = [int(color[i:i + 2], 16) for i in (0, 2, 4)]
    dark = "#%02x%02x%02x" % tuple(max(0x26, int(v * 0.45)) for v in c)
    CUR["plate"] = ("#" + color, dark, ("#" + color2) if color2 else None)


def plate_mat(name="plate", k=1.0):
    base, dark, hi = CUR["plate"]
    key = f"{name}_{base}_{k}"
    if key not in _mats:
        m, nt, bsdf = C._nodes("h_" + key)
        tex = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 30.0
        nt.links.new(tex.outputs["Object"], n.inputs["Vector"])
        sc = lambda h: "#%02x%02x%02x" % tuple(min(255, int(int(h[i:i + 2], 16) * k)) for i in (1, 3, 5))  # noqa: E731
        stops = [(0.0, sc(dark)), (0.45, sc(base)), (1.0, sc(base))] if hi is None else             [(0.0, sc(dark)), (0.5, sc(base)), (0.68, sc(base)), (0.9, sc(hi)), (1.0, sc(hi))]
        ramp = C._ramp(nt, stops, n.outputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.5
        _mats[key] = m
    return _mats[key]


def brass():
    return metal("brass", "#c8a050", "#6a5020", 0.35)


# --- Body parts -------------------------------------------------------------------------

def torso(rig, mat, top_r=0.2, waist_r=0.15, depth=0.62, tag="body"):
    b = rig.b
    rig.torso_mat = mat
    t = C.cone(waist_r, top_r, b.chest_h, (0, 0, 0), verts=16)
    attach(t, rig.j["chest"], (0, 0, b.chest_h / 2.0), scale=(1.0, depth, 1.0), tag=tag, mat=mat)
    t["torso"] = True
    ball(rig.j["chest"], top_r * 0.98, mat, loc=(0, 0, b.chest_h - 0.04), scale=(1.0, depth, 0.32), tag=tag)
    ball(rig.j["pelvis"], waist_r * 1.02, mat, loc=(0, 0, 0.08), scale=(1.0, depth * 1.05, 0.9), tag=tag)


def deltoids(rig, mat, tag="body", r=0.06):
    for side, s in (("l", -1), ("r", 1)):
        ball(rig.j[f"shoulder_{side}"], r, mat, loc=(s * 0.012, 0, -0.015), scale=(1.05, 1.0, 0.85), tag=tag)


def legs(rig, trouser, boot_mat, cuff_mat, tag="body", knee_mat=None, boot_bands=None):
    b = rig.b
    for side in ("l", "r"):
        seg(rig.j[f"hip_{side}"], b.thigh, 0.09, 0.065, trouser, tag)
        ball(rig.j[f"knee_{side}"], 0.06 if knee_mat is None else 0.065, trouser if knee_mat is None else knee_mat, tag=tag)
        seg(rig.j[f"knee_{side}"], b.shin, 0.065, 0.048, trouser, tag)
        ball(rig.j[f"knee_{side}"], 0.055, trouser, loc=(0, -0.012, -0.12), tag=tag)  # calf
        a = rig.j[f"ankle_{side}"]
        cyl(a, 0.058, 0.2, boot_mat, loc=(0, 0, 0.06), tag=tag)  # shaft
        bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.016)
        cf = bpy.context.active_object
        attach(cf, a, (0, 0, 0.16), tag=tag, mat=cuff_mat)  # turned-down cuff
        box(a, (0.085, 0.13, 0.06), boot_mat, loc=(0, 0.02, -0.04), tag=tag, bevel=0.015)  # foot
        box(a, (0.085, 0.09, 0.055), boot_mat, loc=(0, 0.1, -0.045), rot=(math.radians(8), 0, 0), tag=tag, bevel=0.02)  # toe
        box(a, (0.07, 0.06, 0.03), fabric("sole", ("#1e140c", "#2a1c12", "#36261a")), loc=(0, -0.03, -0.065), tag=tag)  # heel
        if boot_bands:
            for k in range(3):
                box(a, (0.09, 0.03, 0.02), boot_bands, loc=(0, 0.05 + k * 0.035, -0.012 + k * 0.004), tag=tag)


def arms(rig, sleeve, cuff_mat, tag="body", glove=None, bracer=None, full_sleeve=False, couter=None):
    b = rig.b
    sk = skin()
    for side in ("l", "r"):
        seg(rig.j[f"shoulder_{side}"], b.upper_arm, 0.055, 0.047, sleeve, tag)
        ball(rig.j[f"elbow_{side}"], 0.049, sleeve if couter is None else couter, tag=tag, loc=(0, 0, 0))
        if couter is not None:
            ball(rig.j[f"elbow_{side}"], 0.055, couter, loc=(0, -0.01, 0), tag=tag)
        seg(rig.j[f"elbow_{side}"], b.forearm, 0.044, 0.036, sk if not full_sleeve else sleeve, tag)
        if not full_sleeve:
            seg(rig.j[f"elbow_{side}"], b.forearm * 0.5, 0.05, 0.046, sleeve, tag)
            cyl(rig.j[f"elbow_{side}"], 0.053, 0.04, cuff_mat, loc=(0, 0, -b.forearm * 0.5), tag=tag)  # rolled cuff
        if bracer is not None:
            cyl(rig.j[f"elbow_{side}"], 0.055, b.forearm * 0.62, bracer, loc=(0, 0, -b.forearm * 0.62), tag=tag)
            for k in (0.45, 0.75):
                cyl(rig.j[f"elbow_{side}"], 0.058, 0.012, cuff_mat, loc=(0, 0, -b.forearm * k), tag=tag)
        h = rig.j[f"hand_{side}"]
        hm = glove if glove is not None else sk
        box(h, (0.05, 0.035, 0.06), hm, loc=(0, 0.005, -0.03), tag=tag, bevel=0.01)  # palm
        box(h, (0.018, 0.022, 0.035), hm, loc=(0.02 if side == "r" else -0.02, 0.022, -0.02), rot=(0.3, 0, 0), tag=tag)  # thumb
        ball(rig.j[f"grip_{side}"], 0.04, hm, tag=tag)  # fingers closed round the grip


def neck(rig, mat, tag="body"):
    cyl(rig.j["neck"], 0.055, 0.17, mat, loc=(0, 0, 0.0), tag=tag)


def belt(rig, tag="body", pouch=True):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.158, minor_radius=0.02)
    o = bpy.context.active_object
    attach(o, rig.j["pelvis"], (0, 0, 0.1), scale=(1.0, 0.68, 1.7), tag=tag, mat=fabric("belt", BELT))
    box(rig.j["pelvis"], (0.05, 0.025, 0.045), brass(), loc=(0, 0.112, 0.1), tag=tag, bevel=0.006)
    if pouch:
        box(rig.j["pelvis"], (0.07, 0.04, 0.07), fabric("pouch", JERKIN), loc=(0.15, 0.04, 0.05), tag=tag, bevel=0.01)
        box(rig.j["pelvis"], (0.074, 0.044, 0.025), fabric("belt", BELT), loc=(0.15, 0.042, 0.08), tag=tag)
        box(rig.j["pelvis"], (0.03, 0.025, 0.16), fabric("belt", BELT), loc=(-0.15, 0.0, 0.0), rot=(0, math.radians(-20), 0), tag=tag)
        box(rig.j["pelvis"], (0.022, 0.02, 0.04), brass(), loc=(-0.13, 0.0, 0.085), tag=tag)


# --- Skirt panels that swing with the legs ------------------------------------------------

PANELS = {"skirt_front": (0, 0.1, -0.02), "skirt_back": (0, -0.1, -0.02), "skirt_left": (-0.13, 0, -0.02), "skirt_right": (0.13, 0, -0.02)}


def add_skirt(rig):
    """Also lifts the head on a slightly longer neck (once), so it doesn't sink into the collar."""
    if not rig.j["neck"].get("raised"):
        rig.j["neck"].location.z += 0.06
        rig.j["neck"]["raised"] = True
    for name, loc in PANELS.items():
        if name not in rig.j:
            rig._empty(name, rig.j["pelvis"], loc)


def drive_skirt(rig):
    """Panel angles from the legs: the front follows the leg that's further forward, the
    back the one further back, each side its own leg (degrees, like the poses)."""
    if "skirt_front" not in rig.j:
        return
    hl = math.degrees(rig.j["hip_l"].rotation_euler.x)
    hr = math.degrees(rig.j["hip_r"].rotation_euler.x)
    yl = math.degrees(rig.j["hip_l"].rotation_euler.y)
    yr = math.degrees(rig.j["hip_r"].rotation_euler.y)
    setr = lambda n, x, y=0.0: setattr(rig.j[n], "rotation_euler", (math.radians(x), math.radians(y), 0.0))  # noqa: E731
    setr("skirt_front", 0.6 * max(hl, hr, 0.0) + 4)
    setr("skirt_back", 0.6 * min(hl, hr, 0.0) - 4)
    setr("skirt_left", 0.5 * hl, -(6 + 0.4 * abs(yl)))
    setr("skirt_right", 0.5 * hr, 6 + 0.4 * abs(yr))


def skirt(rig, mat, length=0.24, hem=None, tag="body", front_w=0.26, side_w=0.2):
    """Four overlapping panels hanging from the skirt joints, with an optional hem band."""
    for name in PANELS:
        j = rig.j[name]
        wide = name in ("skirt_front", "skirt_back")
        size = (front_w, 0.04, length) if wide else (0.04, side_w, length)
        box(j, size, mat, loc=(0, 0, -length / 2.0), tag=tag, bevel=0.01)
        if hem is not None:
            hs = (front_w + 0.01, 0.046, 0.03) if wide else (0.046, side_w + 0.01, 0.03)
            box(j, hs, hem, loc=(0, 0, -length + 0.015), tag=tag)


# --- Outfits ----------------------------------------------------------------------------

def body_clothes(rig, tag="body"):
    add_skirt(rig)
    tunic, shirt = fabric("tunic", TUNIC), fabric("shirt", SHIRT)
    torso(rig, tunic, tag=tag)
    ball(rig.j["pelvis"], 0.16, tunic, loc=(0, 0, -0.01), scale=(1.0, 0.72, 0.75), tag=tag)
    deltoids(rig, shirt, tag)
    skirt(rig, tunic, 0.22, hem=fabric("ochre", OCHRE), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.02)
    col = bpy.context.active_object
    attach(col, rig.j["chest"], (0, 0.0, rig.b.chest_h - 0.02), scale=(0.9, 0.8, 0.7), tag=tag, mat=shirt)  # collar
    box(rig.j["chest"], (0.07, 0.03, 0.1), fabric("shirt_d", ("#6e624c", "#857558", "#9a8866")), loc=(0, 0.125, 0.3),
        rot=(math.radians(-12), 0, 0), tag=tag)  # V-neck showing the shirt
    legs(rig, fabric("trousers", TROUSERS), fabric("boots", BOOTS), fabric("cuff", CUFF), tag)
    arms(rig, shirt, fabric("shirt_d", ("#6e624c", "#857558", "#9a8866")), tag)
    neck(rig, skin(), tag)
    belt(rig, tag)
    if DETAIL:
        detail_clothes(rig, tag)


def detail_clothes(rig, tag="body"):
    """Small high-contrast parts that read at game size: placket and lacing, neckline trim,
    belt studs and a framed buckle, a knife at the hip, knee patches, boot straps."""
    ch, pv = rig.j["chest"], rig.j["pelvis"]
    dark = fabric("tunic_d", ("#0e161e", "#121c28", "#18242e"))
    lace = fabric("belt", BELT)
    ochre = fabric("ochre", OCHRE)
    box(ch, (0.026, 0.02, 0.2), dark, loc=(0, 0.121, 0.13), tag=tag)  # placket seam
    for z in (0.33, 0.29):  # crossed laces over the V-neck
        for a in (-35, 35):
            box(ch, (0.07, 0.014, 0.016), lace, loc=(0, 0.14, z), rot=(0, math.radians(a), 0), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.088, minor_radius=0.016)
    t = bpy.context.active_object
    attach(t, ch, (0, 0.0, rig.b.chest_h - 0.04), scale=(1.0, 0.85, 0.6), tag=tag, mat=ochre)  # neckline trim
    for s in (-1, 1):  # trim where the sleeves meet the tunic
        ball(rig.j[f"shoulder_{s < 0 and 'l' or 'r'}"], 0.062, ochre, loc=(0, 0, -0.045), scale=(1.1, 1.1, 0.3), tag=tag)
    box(pv, (0.03, 0.03, 0.028), R.flat("buckle_d", "#1a120a", 0.6), loc=(0, 0.122, 0.1), tag=tag)  # buckle opening
    for x in (-0.1, -0.06, 0.06, 0.1):  # studs
        box(pv, (0.022, 0.02, 0.022), brass(), loc=(x, 0.1 - abs(x) * 0.25, 0.1), tag=tag)
    sheath = fabric("sheath", ("#2a1a0e", "#3a2414", "#4a301c"))
    box(pv, (0.035, 0.035, 0.15), sheath, loc=(-0.14, 0.07, -0.02), rot=(0, math.radians(15), 0), tag=tag)
    box(pv, (0.06, 0.03, 0.02), brass(), loc=(-0.128, 0.07, 0.06), rot=(0, math.radians(15), 0), tag=tag)  # crossguard
    ball(pv, 0.018, brass(), loc=(-0.12, 0.07, 0.11), tag=tag)  # pommel
    patch = fabric("patch", ("#6a5a40", "#7a6848", "#8a7650"))
    tie = fabric("cuff", CUFF)
    for side in ("l", "r"):
        box(rig.j[f"knee_{side}"], (0.075, 0.025, 0.08), patch, loc=(0, 0.05, -0.01), tag=tag)  # knee patch
        a = rig.j[f"ankle_{side}"]
        cyl(a, 0.064, 0.025, tie, loc=(0, 0, 0.08), tag=tag)  # boot strap
        box(a, (0.03, 0.02, 0.03), brass(), loc=(0, 0.064, 0.08), tag=tag)  # its buckle


def body_leather(rig, tag="body"):
    add_skirt(rig)
    jerk, dark, shirt = fabric("jerkin", JERKIN, 12.0), fabric("jerkin_d", JERKIN_D, 12.0), fabric("shirt", SHIRT)
    torso(rig, jerk, top_r=0.205, waist_r=0.155, tag=tag)
    ball(rig.j["pelvis"], 0.162, dark, loc=(0, 0, -0.01), scale=(1.0, 0.72, 0.75), tag=tag)
    for k in range(3):  # panel seams
        bpy.ops.mesh.primitive_torus_add(major_radius=0.17 + k * 0.012, minor_radius=0.008)
        o = bpy.context.active_object
        attach(o, rig.j["chest"], (0, 0, 0.08 + k * 0.09), scale=(1.0, 0.64, 1.0), tag=tag, mat=dark)
    for s in (-1, 1):
        for k in range(3):  # front closure buckles
            box(rig.j["chest"], (0.02, 0.02, 0.016), brass(), loc=(s * 0.03, 0.135, 0.1 + k * 0.08), tag=tag)
    box(rig.j["chest"], (0.035, 0.02, 0.5), dark, loc=(0.0, 0.13, 0.17), rot=(0, math.radians(-38), 0), tag=tag)  # baldric
    for side, s in (("l", -1), ("r", 1)):  # layered pauldrons
        for k in range(2):
            ball(rig.j[f"shoulder_{side}"], 0.07 - k * 0.01, jerk if k == 0 else dark, loc=(s * 0.015, 0, 0.02 - k * 0.03),
                 scale=(1.15, 1.05, 0.55), tag=tag)
    skirt(rig, fabric("under", UNDER), 0.2, tag=tag)
    for name in ("skirt_front", "skirt_left", "skirt_right"):  # tassets
        j = rig.j[name]
        size = (0.2, 0.05, 0.17) if name == "skirt_front" else (0.05, 0.16, 0.17)
        box(j, size, jerk, loc=(0, 0.01 if name == "skirt_front" else 0, -0.085), tag=tag, bevel=0.01)
    legs(rig, fabric("trousers", TROUSERS), fabric("boots", BOOTS), fabric("cuff", CUFF), tag)
    arms(rig, shirt, dark, tag, glove=fabric("glove", JERKIN_D), bracer=jerk)
    neck(rig, skin(), tag)
    belt(rig, tag)


def body_steel(rig, tag="body"):
    add_skirt(rig)
    plate = plate_mat()
    trim = metal("trim", "#b0904a", "#5a4820", 0.4)
    mail = plate_mat("mail", 0.62)
    torso(rig, plate, top_r=0.21, waist_r=0.16, tag=tag)
    box(rig.j["chest"], (0.025, 0.03, 0.3), plate, loc=(0, 0.14, 0.18), tag=tag, bevel=0.008)  # central ridge
    ball(rig.j["pelvis"], 0.165, mail, loc=(0, 0, -0.01), scale=(1.0, 0.72, 0.75), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.08, minor_radius=0.03)
    g = bpy.context.active_object
    attach(g, rig.j["chest"], (0, 0, rig.b.chest_h + 0.02), scale=(1.0, 0.9, 1.0), tag=tag, mat=plate)  # gorget
    for side, s in (("l", -1), ("r", 1)):
        for k in range(3):  # pauldron lames
            ball(rig.j[f"shoulder_{side}"], 0.075 - k * 0.007, plate, loc=(s * 0.015, 0, 0.025 - k * 0.027), scale=(1.1, 1.05, 0.5), tag=tag)
        ball(rig.j[f"shoulder_{side}"], 0.077, trim, loc=(s * 0.015, 0, 0.022), scale=(1.11, 1.06, 0.12), tag=tag)
    skirt(rig, mail, 0.24, tag=tag)
    r_, g_, b_ = (int(CUR["plate"][0][i:i + 2], 16) for i in (1, 3, 5))
    warm = r_ > 1.6 * max(g_, b_) and r_ > 0x60  # red metals: a dark blue tabard so it doesn't vanish
    tab = fabric("tabard_navy", ("#1e2a40", "#2a3a56", "#3a4c6c")) if warm else fabric("tabard", TABARD)
    for name in ("skirt_front", "skirt_back"):
        box(rig.j[name], (0.16, 0.05, 0.36), tab, loc=(0, 0.012 if name == "skirt_front" else -0.012, -0.16), tag=tag)
        box(rig.j[name], (0.165, 0.056, 0.03), trim, loc=(0, 0.012 if name == "skirt_front" else -0.012, -0.33), tag=tag)
    box(rig.j["chest"], (0.16, 0.03, 0.26), tab, loc=(0, 0.14, 0.12), tag=tag)
    legs(rig, mail, plate_mat("sabaton", 0.85), plate, tag, knee_mat=plate, boot_bands=plate)
    for side in ("l", "r"):
        seg(rig.j[f"knee_{side}"], rig.b.shin * 0.75, 0.07, 0.056, plate, tag)  # greaves
    arms(rig, mail, trim, tag, glove=plate_mat("sabaton", 0.85), bracer=plate, full_sleeve=True, couter=plate)
    neck(rig, mail, tag)
    belt(rig, tag, pouch=False)


BODIES = {"clothes": body_clothes, "leather_armor": body_leather, "steel_armor": body_steel}


# --- Heads ------------------------------------------------------------------------------

def face(rig, tag):
    n = rig.j["neck"]
    r = rig.b.head_r
    sk = skin()
    ball(n, r, sk, loc=(0, 0.01, 0.16), scale=(0.88, 1.0, 1.08), tag=tag)
    box(n, (0.15, 0.1, 0.06), sk, loc=(0, 0.03, 0.09), tag=tag, bevel=0.025)  # jaw
    box(n, (0.022, 0.03, 0.04), sk, loc=(0, r * 0.98, 0.15), tag=tag, bevel=0.006)  # nose
    for s in (-1, 1):
        ball(n, 0.03, sk, loc=(s * r * 0.9, 0.0, 0.16), scale=(0.45, 1.0, 1.3), tag=tag, subdiv=1)  # ears
        box(n, (0.022, 0.012, 0.016), R.flat("sclera", "#d8ccb8", 0.4), loc=(s * 0.052, r * 0.84, 0.175), tag=tag)
        box(n, (0.022, 0.016, 0.026), R.flat("iris", "#120c08", 0.3), loc=(s * 0.042, r * 0.87, 0.175), tag=tag)
        box(n, (0.05, 0.014, 0.014), hair_mat(), loc=(s * 0.045, r * 0.86, 0.207), tag=tag)  # brow
    box(n, (0.04, 0.012, 0.01), R.flat("lip", "#8a5040", 0.5), loc=(0, r * 0.93, 0.105), tag=tag)


def head_hair(rig, tag="head"):
    face(rig, tag)
    hair = hair_mat()
    n, r = rig.j["neck"], rig.b.head_r
    ball(n, r * 1.07, hair, loc=(0, -0.02, 0.19), scale=(0.94, 1.0, 0.9), tag=tag)  # skull cap
    for k, x in enumerate((-0.05, 0.0, 0.05)):  # fringe
        box(n, (0.055, 0.03, 0.05), hair, loc=(x, r * 0.88, 0.235), rot=(math.radians(25), 0, math.radians(15 - k * 15)), tag=tag)
    for s in (-1, 1):
        box(n, (0.02, 0.04, 0.07), hair, loc=(s * r * 0.86, 0.03, 0.14), tag=tag)  # sideburns
    box(n, (0.14, 0.05, 0.1), hair, loc=(0, -r * 0.82, 0.11), tag=tag, bevel=0.02)  # nape
    if DETAIL:
        detail_head(rig, tag)


def detail_head(rig, tag="head"):
    """Face and hair detail sized for the finer head voxels: sun-caught strands, deeper
    brows and eye shadow, nostrils, a darker mouth line and a stubbled jaw."""
    n, r = rig.j["neck"], rig.b.head_r
    hi = fabric("hair_hi", HAIR_HI, scale=14.0)
    for k, (x, rz) in enumerate(((-0.06, 20), (-0.02, 5), (0.025, -8), (0.065, -22))):
        box(n, (0.022, 0.13, 0.016), hi, loc=(x, -0.01 - k % 2 * 0.02, 0.19 + r * 0.92 - abs(x) * 0.5),
            rot=(math.radians(-10), math.radians(-x * 300), math.radians(rz)), tag=tag)
    shade = R.flat("skin_shadow", "#6a4434", 0.7)
    brow = R.flat("brow", "#2a180c", 0.7)
    for s in (-1, 1):
        box(n, (0.04, 0.01, 0.012), shade, loc=(s * 0.047, r * 0.86, 0.195), tag=tag)  # eye socket shadow
        box(n, (0.052, 0.016, 0.014), brow, loc=(s * 0.045, r * 0.88, 0.21), rot=(0, math.radians(s * 10), 0), tag=tag)
        box(n, (0.008, 0.01, 0.008), R.flat("nostril", "#2a1610", 0.7), loc=(s * 0.008, r * 1.05, 0.13), tag=tag)
    box(n, (0.046, 0.01, 0.008), R.flat("mouth", "#4a2418", 0.6), loc=(0, r * 0.95, 0.112), tag=tag)
    box(n, (0.13, 0.03, 0.04), R.flat("stubble", "#7a5442", 0.8), loc=(0, 0.06, 0.08), tag=tag, bevel=0.012)


def head_bald(rig, tag="head"):
    face(rig, tag)
    beard = fabric("beard", ("#5a4634", "#7a6450", "#8e7a62"), 30.0)
    n, r = rig.j["neck"], rig.b.head_r
    ball(n, r * 0.75, beard, loc=(0, r * 0.45, 0.075), scale=(1.0, 0.8, 1.05), tag=tag)
    box(n, (0.07, 0.02, 0.016), beard, loc=(0, r * 0.95, 0.122), tag=tag)  # moustache
    for s in (-1, 1):
        box(n, (0.025, 0.05, 0.08), beard, loc=(s * r * 0.82, 0.04, 0.11), tag=tag)


def head_hood(rig, tag="head"):
    face(rig, tag)
    hood = fabric("hood", ("#2e3428", "#424a38", "#56604a"), 14.0)
    n, r = rig.j["neck"], rig.b.head_r
    ball(n, r * 1.28, hood, loc=(0, -0.045, 0.19), scale=(0.95, 1.0, 1.08), tag=tag)
    tip = C.cone(0.06, 0.0, 0.16, (0, 0, 0), verts=8)
    attach(tip, n, (0, -0.14, 0.21), rot=(math.radians(-60), 0, 0), tag=tag, mat=hood)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.125, minor_radius=0.05)
    cowl = bpy.context.active_object
    attach(cowl, n, (0, 0, 0.02), scale=(1.0, 0.85, 1.0), tag=tag, mat=hood)


HEADS = {"male_head1": head_hair, "male_head2": head_bald, "male_head3": head_hood}


# --- Robes: floor-length, the skirt in two tiers so the legs can stride inside it --------

ROBE_UPPER = 0.42
ROBE_LOWER = 0.47
MAGE = ("#3c2a5a", "#523c78", "#6a5094")
PRIEST = ("#b8ae96", "#d2c8ae", "#e8e0cc")
STOLE = ("#24486e", "#2e5a8a", "#3e6c9e")
GOLD = ("#a8843e", "#c8a050", "#dcb868")


def add_robe_skirt(rig):
    add_skirt(rig)
    for name in PANELS:
        lo = name + "_lo"
        if lo not in rig.j:
            rig._empty(lo, rig.j[name], (0, 0, -ROBE_UPPER))


def drive_robe(rig):
    """The lower tier hangs back toward plumb and swings a little with the knees."""
    drive_skirt(rig)
    if "skirt_front_lo" not in rig.j:
        return
    kl = math.degrees(rig.j["knee_l"].rotation_euler.x)
    kr = math.degrees(rig.j["knee_r"].rotation_euler.x)
    for name in PANELS:
        up = math.degrees(rig.j[name].rotation_euler.x)
        knee = kl if name == "skirt_left" else kr if name == "skirt_right" else min(kl, kr)
        side = math.degrees(rig.j[name].rotation_euler.y)
        rig.j[name + "_lo"].rotation_euler = (math.radians(-0.55 * up + 0.15 * knee), math.radians(-0.85 * side), 0.0)


def _robe_panels(rig, mat, hem=None, tag="body"):
    for name in PANELS:
        wide = name in ("skirt_front", "skirt_back")
        for tier, (ln, w) in (("", (ROBE_UPPER, 0.32 if wide else 0.28)), ("_lo", (ROBE_LOWER, 0.44 if wide else 0.36))):
            size = (w, 0.04, ln + 0.04) if wide else (0.04, w, ln + 0.04)
            box(rig.j[name + tier], size, mat, loc=(0, 0, -ln / 2.0), tag=tag, bevel=0.01)
        if hem is not None:
            w = 0.44 if wide else 0.36
            for k, m in enumerate(hem):
                size = (w + 0.006, 0.046, 0.025) if wide else (0.046, w + 0.006, 0.025)
                box(rig.j[name + "_lo"], size, m, loc=(0, 0, -ROBE_LOWER + 0.0125 + k * 0.025), tag=tag)


def body_robe(rig, kind="mage", tag="body"):
    add_robe_skirt(rig)
    cols = MAGE if kind == "mage" else PRIEST
    robe = fabric("robe_" + kind, cols)
    torso(rig, robe, tag=tag)
    ball(rig.j["pelvis"], 0.165, robe, loc=(0, 0, -0.01), scale=(1.0, 0.75, 0.8), tag=tag)
    deltoids(rig, robe, tag)
    legs(rig, fabric("trousers", TROUSERS), fabric("boots", BOOTS), fabric("cuff", CUFF), tag)
    arms(rig, robe, robe, tag, full_sleeve=True)
    for side in ("l", "r"):  # wide bell sleeves
        seg(rig.j[f"elbow_{side}"], rig.b.forearm * 0.8, 0.052, 0.11, robe, tag)
    neck(rig, skin(), tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.08, minor_radius=0.022)
    col = bpy.context.active_object
    attach(col, rig.j["chest"], (0, 0, rig.b.chest_h - 0.02), scale=(0.95, 0.85, 0.8), tag=tag, mat=robe)
    if kind == "mage":
        _robe_panels(rig, robe, hem=(fabric("gold", GOLD), fabric("mage_d", ("#1e1430", "#2a1e40", "#362850"))), tag=tag)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.024)
        sash = bpy.context.active_object
        attach(sash, rig.j["pelvis"], (0, 0, 0.1), scale=(1.0, 0.7, 1.2), tag=tag, mat=fabric("gold", GOLD))
        for x in (-0.04, 0.03):
            box(rig.j["skirt_front"], (0.04, 0.05, 0.26), fabric("gold", GOLD), loc=(x, 0.012, -0.11), tag=tag)
    else:
        _robe_panels(rig, robe, hem=(fabric("stole", STOLE),), tag=tag)
        stole = fabric("stole", STOLE)
        for x in (-0.05, 0.05):  # the stole: over the shoulders, down the front to the knees
            box(rig.j["chest"], (0.045, 0.03, 0.34), stole, loc=(x, 0.13, 0.17), tag=tag)
            box(rig.j["skirt_front"], (0.045, 0.05, ROBE_UPPER), stole, loc=(x, 0.012, -ROBE_UPPER / 2), tag=tag)
            box(rig.j["skirt_front_lo"], (0.045, 0.05, 0.08), fabric("gold", GOLD), loc=(x, 0.012, -0.04), tag=tag)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.158, minor_radius=0.016)
        rope = bpy.context.active_object
        attach(rope, rig.j["pelvis"], (0, 0, 0.1), scale=(1.0, 0.7, 1.0), tag=tag, mat=fabric("rope", ("#6a5634", "#8a7450", "#a08a66")))
        box(rig.j["skirt_front"], (0.025, 0.05, 0.3), fabric("rope", ("#6a5634", "#8a7450", "#a08a66")), loc=(0.07, 0.014, -0.13), tag=tag)


BODIES["robe_mage"] = lambda rig, tag="body": body_robe(rig, "mage", tag)
BODIES["robe_priest"] = lambda rig, tag="body": body_robe(rig, "priest", tag)
