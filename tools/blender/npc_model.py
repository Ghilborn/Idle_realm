"""Women, NPC body types and profession wardrobes, built on hero_model's parts.

Body types are Builds with shape factors that `reshape` applies after the outfit is built
(chest / hips / limbs widened or narrowed, bust, belly), so every outfit fits every body.
`npc_spec(role, seed)` rolls a body, face, hair and a wardrobe that suits the role, with
colours from the role's palettes; `build(spec)` makes the rig and its layers.
"""
import math
import random

import bpy

import common as C
import hero_model as M
import render_characters as R

ball, box, cyl, seg, attach = R.ball, R.box, R.cyl, R.seg, R.attach
fabric = M.fabric

B = lambda **kw: R.Build(**{**dict(head_r=0.135, shoulder_w=0.195, hip_w=0.105, thigh=0.41, shin=0.40), **kw})  # noqa: E731
BUILDS = {
    "male": B(),
    "male_stout": B(shoulder_w=0.23, thigh=0.37, shin=0.36, chest_kx=1.25, chest_ky=1.3, hip_k=1.28, limb_k=1.2, belly=1.4),
    "male_lean": B(shoulder_w=0.18, thigh=0.44, shin=0.43, chest_h=0.38, chest_kx=0.85, chest_ky=0.85, hip_k=0.9, limb_k=0.8),
    "male_elder": B(shoulder_w=0.185, thigh=0.38, shin=0.37, chest_kx=0.95, chest_ky=1.0, hip_k=1.0, limb_k=0.88, hunch=17.0, belly=0.5),
    "female": B(head_r=0.128, shoulder_w=0.16, hip_w=0.11, thigh=0.39, shin=0.38, chest_h=0.33, upper_arm=0.27, forearm=0.245,
                chest_kx=0.84, chest_ky=0.88, hip_k=1.14, limb_k=0.8, bust=1.0, waist_k=0.85, female=True),
    "female_stout": B(head_r=0.128, shoulder_w=0.19, hip_w=0.115, thigh=0.36, shin=0.35, chest_h=0.33, upper_arm=0.27, forearm=0.245,
                      chest_kx=1.15, chest_ky=1.2, hip_k=1.32, limb_k=1.02, bust=1.3, belly=0.8, female=True),
    "female_elder": B(head_r=0.128, shoulder_w=0.165, hip_w=0.105, thigh=0.37, shin=0.36, chest_h=0.32, upper_arm=0.26, forearm=0.24,
                      chest_kx=0.88, chest_ky=0.95, hip_k=1.12, limb_k=0.8, bust=0.8, hunch=17.0, female=True),
}
HERO_F = BUILDS["female"]

LIMB_JOINTS = ("shoulder", "elbow", "hand", "grip", "hip", "knee", "ankle")


def _scale_mesh(o, sx, sy):
    import mathutils
    S = mathutils.Matrix.Diagonal((sx, sy, 1.0, 1.0))
    o.data.transform(S @ o.matrix_basis)
    o.matrix_basis = mathutils.Matrix.Identity(4)


def reshape(rig):
    """Fit everything already built to the body's shape factors, then add bust and belly."""
    b = rig.b
    kx, ky, hk, lk = (getattr(b, a, 1.0) for a in ("chest_kx", "chest_ky", "hip_k", "limb_k"))
    if rig.j["chest"].get("shaped"):
        return
    rig.j["chest"]["shaped"] = True
    joint_of = {}
    for name, e in rig.j.items():
        joint_of[e] = name
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.parent in joint_of]:
        if o.get("tag") == "weapon":
            continue
        n = joint_of[o.parent]
        if n == "chest":
            _scale_mesh(o, kx, ky)
            wk = getattr(b, "waist_k", 1.0)
            if wk != 1.0 and o.get("torso"):
                for v in o.data.vertices:  # pinch the waist: full at the top, wk at the bottom
                    t = max(0.0, min(1.0, v.co.z / b.chest_h))
                    k = wk + (1 - wk) * t
                    v.co.x *= k
                    v.co.y *= k
        elif n == "pelvis":
            _scale_mesh(o, hk, hk)
        elif n.startswith("skirt_"):
            wide = "front" in n or "back" in n
            _scale_mesh(o, hk if wide else 1.0, 1.0 if wide else hk)
        elif n.rsplit("_", 1)[0] in LIMB_JOINTS:
            _scale_mesh(o, lk, lk)
    for name in M.PANELS:
        if name in rig.j:
            loc = M.PANELS[name]
            rig.j[name].location = (loc[0] * hk, loc[1] * hk, loc[2])
    mat = getattr(rig, "torso_mat", None)
    if mat is None:
        return
    if getattr(b, "bust", 0) > 0:
        k = b.bust
        ball(rig.j["chest"], 0.07 * k, mat, loc=(0, 0.075 * ky, b.chest_h * 0.66), scale=(1.65 * kx / k, 0.85, 0.8), tag="body")
    if getattr(b, "belly", 0) > 0:
        k = b.belly
        ball(rig.j["chest"], 0.15, mat, loc=(0, 0.035 * ky + 0.03 * k, 0.07), scale=(1.05 * kx, 0.75 * ky + 0.2 * k, 0.85), tag="body")


# --- Faces and hair ---------------------------------------------------------------------

SKINS = [("#9a6a52", "#c28d70", "#dcae90"), ("#a87a5e", "#d0a080", "#e6c0a2"), ("#7a4e36", "#9a6648", "#b47e5c"),
         ("#5a3626", "#6e4630", "#86583e"), ("#b08868", "#d8b090", "#ecccb0")]
HAIRS = {"brown": ("#4a2e1a", "#6a4428", "#8a5c36"), "black": ("#16120e", "#241e18", "#342c24"),
         "auburn": ("#5a2414", "#7e3a1e", "#9c4e2a"), "blond": ("#8a6a34", "#b48e4a", "#d0b066"),
         "grey": ("#6a6660", "#8e8a84", "#aeaaa4"), "white": ("#a8a49c", "#c8c4bc", "#e2ded6")}


def face_f(rig, tag):
    """A woman's face: finer jaw, fuller lips, lashes, slimmer brows."""
    n, r, sk = rig.j["neck"], rig.b.head_r, M.skin()
    ball(n, r, sk, loc=(0, 0.01, 0.16), scale=(0.86, 0.98, 1.08), tag=tag)
    box(n, (0.12, 0.09, 0.05), sk, loc=(0, 0.03, 0.095), tag=tag, bevel=0.022)  # jaw
    box(n, (0.018, 0.026, 0.032), sk, loc=(0, r * 0.98, 0.15), tag=tag, bevel=0.006)  # nose
    for s in (-1, 1):
        ball(n, 0.026, sk, loc=(s * r * 0.9, 0.0, 0.16), scale=(0.45, 1.0, 1.3), tag=tag, subdiv=1)
        box(n, (0.022, 0.012, 0.016), R.flat("sclera", "#d8ccb8", 0.4), loc=(s * 0.048, r * 0.84, 0.175), tag=tag)
        box(n, (0.02, 0.016, 0.026), R.flat("iris", "#120c08", 0.3), loc=(s * 0.04, r * 0.87, 0.175), tag=tag)
        box(n, (0.04, 0.012, 0.009), M.hair_mat(), loc=(s * 0.045, r * 0.86, 0.208), rot=(0, s * 0.15, 0), tag=tag)  # brow
    box(n, (0.04, 0.014, 0.014), R.flat("lip_f", "#a4564c", 0.45), loc=(0, r * 0.93, 0.105), tag=tag)


def _cap(rig, tag, back=True):
    n, r, hair = rig.j["neck"], rig.b.head_r, M.hair_mat()
    ball(n, r * 1.08, hair, loc=(0, -0.02, 0.19), scale=(0.95, 1.02, 0.9), tag=tag)
    if back:
        box(n, (0.15, 0.06, 0.1), hair, loc=(0, -r * 0.8, 0.11), tag=tag, bevel=0.02)
    return n, r, hair


def head_f_long(rig, tag="head"):
    """Long hair, parted, falling down the back past the shoulders."""
    face_f(rig, tag)
    n, r, hair = _cap(rig, tag)
    for s in (-1, 1):
        box(n, (0.07, 0.03, 0.05), hair, loc=(s * 0.04, r * 0.86, 0.24), rot=(math.radians(30), 0, math.radians(s * -20)), tag=tag)
        box(n, (0.032, 0.06, 0.2), hair, loc=(s * r * 0.84, -0.035, 0.07), tag=tag, bevel=0.012)  # side locks
    box(n, (0.2, 0.06, 0.3), hair, loc=(0, -r * 0.85, -0.02), rot=(math.radians(-8), 0, 0), tag=tag, bevel=0.025)


def head_f_ponytail(rig, tag="head"):
    face_f(rig, tag)
    n, r, hair = _cap(rig, tag, back=False)
    for k, x in enumerate((-0.045, 0.045)):
        box(n, (0.07, 0.03, 0.045), hair, loc=(x, r * 0.87, 0.24), rot=(math.radians(30), 0, math.radians(20 - 40 * k)), tag=tag)
    cyl(n, 0.022, 0.02, R.flat("tie", "#7a2a22"), loc=(0, -r * 0.98, 0.2), rot=(math.radians(70), 0, 0), tag=tag)
    for k in range(6):  # the tail, swinging out then down
        ball(n, 0.048 - k * 0.005, hair, loc=(0, -r * 1.12 - 0.012 * min(k, 2), 0.17 - k * 0.06), scale=(0.9, 0.8, 1.4), tag=tag)


def head_f_bun(rig, tag="head"):
    face_f(rig, tag)
    n, r, hair = _cap(rig, tag, back=False)
    box(n, (0.13, 0.03, 0.05), hair, loc=(0, r * 0.86, 0.245), rot=(math.radians(35), 0, 0), tag=tag)
    ball(n, 0.06, hair, loc=(0, -r * 0.9, 0.25), scale=(1.0, 0.9, 0.85), tag=tag)


def head_f_braid(rig, tag="head"):
    """A thick braid over the right shoulder."""
    face_f(rig, tag)
    n, r, hair = _cap(rig, tag)
    box(n, (0.13, 0.03, 0.05), hair, loc=(0, r * 0.86, 0.245), rot=(math.radians(35), 0, math.radians(10)), tag=tag)
    for k in range(5):
        ball(n, 0.042 - k * 0.003, hair, loc=(0.1 + 0.01 * k, 0.03 + 0.025 * k, 0.07 - k * 0.06), scale=(1.0, 1.0, 1.3), tag=tag)
    cyl(n, 0.024, 0.024, R.flat("tie", "#7a2a22"), loc=(0.15, 0.155, -0.24), tag=tag)


def head_f_kerchief(rig, tag="head"):
    """Hair tucked under a headscarf knotted at the nape."""
    face_f(rig, tag)
    n, r = rig.j["neck"], rig.b.head_r
    cloth = fabric("kerchief_" + CUR_ACC["kerchief"][1], CUR_ACC["kerchief"])
    ball(n, r * 1.12, cloth, loc=(0, -0.025, 0.2), scale=(0.97, 1.02, 0.88), tag=tag)
    ball(n, 0.035, cloth, loc=(0, -r * 1.12, 0.14), tag=tag)  # knot
    for s in (-1, 1):  # tails
        box(n, (0.04, 0.025, 0.11), cloth, loc=(s * 0.03, -r * 1.15, 0.07), rot=(math.radians(-15), s * 0.35, 0), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.05, minor_radius=0.016)
    attach(bpy.context.active_object, n, (0, 0.0, 0.215), rot=(math.radians(-20), 0, 0), tag=tag, mat=cloth)  # folded edge


def head_m_short(rig, tag="head"):
    M.head_hair(rig, tag)


def head_m_beard(rig, tag="head"):
    """Short hair and a full beard."""
    M.head_hair(rig, tag)
    n, r, hair = rig.j["neck"], rig.b.head_r, M.hair_mat()
    ball(n, r * 0.72, hair, loc=(0, r * 0.45, 0.08), scale=(1.0, 0.8, 1.0), tag=tag)
    box(n, (0.07, 0.02, 0.016), hair, loc=(0, r * 0.95, 0.122), tag=tag)


def head_m_bald(rig, tag="head"):
    """Bald on top, a fringe of hair round the back, and a beard."""
    M.face(rig, tag)
    n, r, hair = rig.j["neck"], rig.b.head_r, M.hair_mat()
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 0.88, minor_radius=0.03)
    t = bpy.context.active_object
    attach(t, n, (0, -0.02, 0.15), scale=(1.0, 1.0, 0.8), rot=(math.radians(-15), 0, 0), tag=tag, mat=hair)
    ball(n, r * 0.72, hair, loc=(0, r * 0.45, 0.075), scale=(1.0, 0.8, 1.0), tag=tag)
    box(n, (0.07, 0.02, 0.016), hair, loc=(0, r * 0.95, 0.122), tag=tag)


def head_m_shaggy(rig, tag="head"):
    """Collar-length shaggy hair and stubble-short beard."""
    M.face(rig, tag)
    n, r, hair = rig.j["neck"], rig.b.head_r, M.hair_mat()
    ball(n, r * 1.12, hair, loc=(0, -0.025, 0.19), scale=(0.98, 1.02, 0.95), tag=tag)
    for k in range(5):
        a = math.radians(-60 + 30 * k)
        box(n, (0.05, 0.04, 0.12), hair, loc=(math.sin(a) * r * 0.9, -math.cos(a) * r * 0.9 + 0.01, 0.07),
            rot=(0, 0, a), tag=tag, bevel=0.012)
    for k, x in enumerate((-0.05, 0.0, 0.05)):
        box(n, (0.055, 0.03, 0.06), hair, loc=(x, r * 0.88, 0.23), rot=(math.radians(20), 0, math.radians(15 - k * 15)), tag=tag)
    ball(n, r * 0.68, hair, loc=(0, r * 0.47, 0.075), scale=(1.0, 0.7, 0.85), tag=tag)


HEADS_F = {"f_long": head_f_long, "f_ponytail": head_f_ponytail, "f_bun": head_f_bun, "f_braid": head_f_braid,
           "f_kerchief": head_f_kerchief}
HEADS_M = {"m_short": head_m_short, "m_beard": head_m_beard, "m_bald": head_m_bald, "m_shaggy": head_m_shaggy}


# --- Hats -------------------------------------------------------------------------------

CUR_ACC = {"kerchief": ("#6e2a24", "#8a3a2e", "#a04c3c"), "hat": ("#8a7244", "#b09460", "#c8ac78")}


def hat_straw(rig, tag="head"):
    n, r = rig.j["neck"], rig.b.head_r
    straw = fabric("straw", ("#9a8048", "#c0a462", "#d8c07e"), 40.0)
    cyl(n, r * 1.9, 0.025, straw, loc=(0, -0.01, 0.235), rot=(math.radians(-6), 0, 0), tag=tag, verts=20)
    cyl(n, r * 1.0, 0.09, straw, loc=(0, -0.02, 0.28), tag=tag, verts=16)
    cyl(n, r * 1.02, 0.02, R.flat("hatband", "#6a2a20"), loc=(0, -0.02, 0.25), tag=tag, verts=16)


def hat_cap(rig, tag="head"):
    """A soft felt cap (merchants, bakers)."""
    n, r = rig.j["neck"], rig.b.head_r
    felt = fabric("cap_" + CUR_ACC["hat"][1], CUR_ACC["hat"])
    ball(n, r * 1.12, felt, loc=(0, -0.03, 0.25), scale=(1.05, 1.1, 0.55), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.1, minor_radius=0.026)
    attach(bpy.context.active_object, n, (0, -0.01, 0.225), rot=(math.radians(-8), 0, 0), tag=tag, mat=felt)


def hat_wide(rig, tag="head"):
    """A wide-brimmed traveller's hat (hermits, herbalists)."""
    n, r = rig.j["neck"], rig.b.head_r
    felt = fabric("widehat", ("#2e2a22", "#403a2e", "#544c3c"))
    cyl(n, r * 1.75, 0.022, felt, loc=(0, -0.01, 0.24), rot=(math.radians(-8), 0, 0), tag=tag, verts=20)
    t = C.cone(r * 1.0, r * 0.45, 0.17, (0, 0, 0), verts=12)
    attach(t, n, (0, -0.03, 0.32), rot=(math.radians(-12), 0, 0), tag=tag, mat=felt)


HATS = {"straw": hat_straw, "cap": hat_cap, "wide": hat_wide}


# --- Garments ---------------------------------------------------------------------------

def _f(cols, tag=""):
    return fabric(tag + cols[1], cols)


def collar(rig, mat, tag):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.02)
    attach(bpy.context.active_object, rig.j["chest"], (0, 0.0, rig.b.chest_h - 0.02), scale=(0.9, 0.8, 0.7), tag=tag, mat=mat)


def outfit_tunic(rig, P, tag="body"):
    """Belted tunic over a shirt, trousers, boots (the hero's clothes, recoloured)."""
    M.add_skirt(rig)
    top, shirt, trim = _f(P["top"]), _f(P["shirt"]), _f(P["trim"])
    M.torso(rig, top, tag=tag)
    ball(rig.j["pelvis"], 0.16, top, loc=(0, 0, -0.01), scale=(1.0, 0.72, 0.75), tag=tag)
    M.deltoids(rig, shirt, tag)
    M.skirt(rig, top, 0.22, hem=trim, tag=tag)
    collar(rig, shirt, tag)
    M.legs(rig, _f(P["legs"]), _f(P["boots"]), _f(P["boots"], "c"), tag)
    M.arms(rig, shirt, shirt, tag)
    M.neck(rig, M.skin(), tag)
    M.belt(rig, tag, pouch=P.get("pouch", True))


def outfit_vest(rig, P, tag="body"):
    """Shirt with rolled sleeves, a laced vest, trousers."""
    M.add_skirt(rig)
    shirt, vest = _f(P["shirt"]), _f(P["top"])
    M.torso(rig, vest, tag=tag)
    box(rig.j["chest"], (0.06, 0.03, rig.b.chest_h - 0.04), shirt, loc=(0, 0.12, rig.b.chest_h / 2), tag=tag)  # shirt at the opening
    for k in range(3):
        box(rig.j["chest"], (0.07, 0.01, 0.008), R.flat("lace", "#2a1c12"), loc=(0, 0.137, 0.1 + k * 0.07), tag=tag)
    ball(rig.j["pelvis"], 0.16, _f(P["legs"]), loc=(0, 0, -0.01), scale=(1.0, 0.72, 0.75), tag=tag)
    M.deltoids(rig, shirt, tag)
    collar(rig, shirt, tag)
    M.legs(rig, _f(P["legs"]), _f(P["boots"]), _f(P["boots"], "c"), tag)
    M.arms(rig, shirt, shirt, tag)
    M.neck(rig, M.skin(), tag)
    M.belt(rig, tag, pouch=P.get("pouch", True))


def outfit_dress(rig, P, tag="body"):
    """Bodice with a square neckline, long two-tier skirt, sleeves to the wrist or rolled."""
    M.add_robe_skirt(rig)
    body, skirt, shirt = _f(P["top"]), _f(P["skirt"]), _f(P["shirt"])
    M.torso(rig, body, tag=tag)
    box(rig.j["chest"], (0.1, 0.03, 0.06), M.skin(), loc=(0, 0.118, rig.b.chest_h - 0.06), tag=tag)  # neckline
    box(rig.j["chest"], (0.12, 0.03, 0.02), shirt, loc=(0, 0.125, rig.b.chest_h - 0.095), tag=tag)  # chemise edge
    for k in range(3):  # lacing
        box(rig.j["chest"], (0.05, 0.01, 0.008), R.flat("lace", "#2a1c12"), loc=(0, 0.13, 0.06 + k * 0.06), tag=tag)
    ball(rig.j["pelvis"], 0.165, skirt, loc=(0, 0, -0.01), scale=(1.0, 0.75, 0.8), tag=tag)
    M.deltoids(rig, shirt, tag)
    M.legs(rig, _f(P["skirt"]), _f(P["boots"]), _f(P["boots"], "c"), tag)
    M.arms(rig, shirt, shirt, tag, full_sleeve=P.get("long_sleeve", False))
    M.neck(rig, M.skin(), tag)
    M._robe_panels(rig, skirt, hem=(_f(P["trim"]),) if P.get("trim") else None, tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.016)
    attach(bpy.context.active_object, rig.j["pelvis"], (0, 0, 0.11), scale=(1.0, 0.7, 1.0), tag=tag, mat=_f(P["belt"]))


def outfit_robe(rig, P, tag="body"):
    """A plain belted robe (healers, hermits, guild mages), recoloured."""
    M.add_robe_skirt(rig)
    robe = _f(P["top"])
    M.torso(rig, robe, tag=tag)
    ball(rig.j["pelvis"], 0.165, robe, loc=(0, 0, -0.01), scale=(1.0, 0.75, 0.8), tag=tag)
    M.deltoids(rig, robe, tag)
    M.legs(rig, robe, _f(P["boots"]), _f(P["boots"], "c"), tag)
    M.arms(rig, robe, robe, tag, full_sleeve=True)
    for side in ("l", "r"):
        seg(rig.j[f"elbow_{side}"], rig.b.forearm * 0.8, 0.052, 0.1, robe, tag)
    M.neck(rig, M.skin(), tag)
    collar(rig, robe, tag)
    M._robe_panels(rig, robe, hem=(_f(P["trim"]),), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.158, minor_radius=0.018)
    attach(bpy.context.active_object, rig.j["pelvis"], (0, 0, 0.1), scale=(1.0, 0.7, 1.0), tag=tag, mat=_f(P["belt"]))
    if P.get("hood_down"):
        ball(rig.j["chest"], 0.1, robe, loc=(0, -0.13, rig.b.chest_h + 0.02), scale=(1.2, 0.7, 0.6), tag=tag)


def apron(rig, P, tag="body", bib=True, long=True):
    """Worn over anything: a bib on the chest and a long panel on the front skirt joint."""
    mat = _f(P["apron"])
    b = rig.b
    kx, ky, hk = (getattr(b, a, 1.0) for a in ("chest_kx", "chest_ky", "hip_k"))
    front = 0.135 * ky + 0.035 * getattr(b, "bust", 0) + 0.04 * getattr(b, "belly", 0)
    if bib:
        box(rig.j["chest"], (0.17 * kx, 0.03, 0.2), mat, loc=(0, front, 0.13), rot=(math.radians(-6 * getattr(b, "bust", 0)), 0, 0), tag=tag)
        for s in (-1, 1):
            box(rig.j["chest"], (0.02, 0.02, 0.16), mat, loc=(s * 0.075 * kx, 0.1 * ky, 0.3), rot=(math.radians(-25), 0, 0), tag=tag)
    ln = 0.5 if long else 0.3
    j = rig.j["skirt_front"]
    box(j, (0.24 * hk, 0.03, ln), mat, loc=(0, 0.035 + 0.03 * getattr(b, "belly", 0), -ln / 2 + 0.08), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.165, minor_radius=0.01)
    attach(bpy.context.active_object, rig.j["pelvis"], (0, 0, 0.13), scale=(hk * 1.02, 0.72 * hk + 0.03, 1.0), tag=tag, mat=mat)


def shawl(rig, P, tag="body"):
    mat = _f(P["shawl"])
    b = rig.b
    kx, ky = getattr(b, "chest_kx", 1.0), getattr(b, "chest_ky", 1.0)
    ball(rig.j["chest"], 0.2, mat, loc=(0, -0.01, b.chest_h - 0.05), scale=(1.15 * kx, 0.85 * ky, 0.42), tag=tag)
    box(rig.j["chest"], (0.03, 0.03, 0.04), R.flat("knot", "#3a2a1a"), loc=(0, 0.13 * ky + 0.03 * getattr(b, "bust", 0), b.chest_h - 0.12), tag=tag)


# --- Profession props (worn, so they move with the body) ---------------------------------

def _wood():
    return fabric("haft", ("#3a2616", "#5a3c22", "#7a5634"), 20.0)


def _iron():
    return M.metal("tool_iron", "#9a9ea4", "#3c4048")


def _front(rig):
    b = rig.b
    return getattr(b, "chest_ky", 1.0), 0.04 * getattr(b, "bust", 0) + 0.05 * getattr(b, "belly", 0)


def prop_axe_back(rig, tag="body"):
    """A felling axe slung across the back."""
    c = rig.j["chest"]
    ky = getattr(rig.b, "chest_ky", 1.0)
    cyl(c, 0.018, 0.7, _wood(), loc=(0, -0.15 * ky, 0.16), rot=(0, math.radians(35), 0), tag=tag)
    box(c, (0.03, 0.14, 0.12), _iron(), loc=(0.19, -0.15 * ky, 0.43), rot=(0, math.radians(35), math.radians(90)), tag=tag, bevel=0.006)
    ky2, extra = _front(rig)
    box(c, (0.035, 0.02, 0.5), fabric("strap", ("#2e1e12", "#3c281a", "#4a3220")), loc=(0, 0.125 * ky2 + extra, 0.18),
        rot=(0, math.radians(-35), 0), tag=tag)


def prop_hammer(rig, tag="body"):
    p = rig.j["pelvis"]
    hk = getattr(rig.b, "hip_k", 1.0)
    cyl(p, 0.016, 0.3, _wood(), loc=(0.17 * hk, 0.03, -0.05), tag=tag)
    box(p, (0.05, 0.12, 0.05), _iron(), loc=(0.17 * hk, 0.03, 0.12), tag=tag, bevel=0.008)


def prop_saw(rig, tag="body"):
    c = rig.j["chest"]
    ky = getattr(rig.b, "chest_ky", 1.0)
    box(c, (0.32, 0.012, 0.11), _iron(), loc=(0, -0.15 * ky, 0.2), rot=(0, math.radians(-20), 0), tag=tag)
    box(c, (0.1, 0.03, 0.06), _wood(), loc=(0.19, -0.15 * ky, 0.26), rot=(0, math.radians(-20), 0), tag=tag, bevel=0.01)


def prop_satchel(rig, tag="body"):
    """Healer's bag on a cross strap, a red cross on the flap."""
    p, c = rig.j["pelvis"], rig.j["chest"]
    hk = getattr(rig.b, "hip_k", 1.0)
    bag = fabric("satchel", ("#5a3a22", "#7a5230", "#94683e"))
    box(p, (0.05, 0.13, 0.11), bag, loc=(-0.18 * hk, 0.02, 0.06), tag=tag, bevel=0.012)
    box(p, (0.012, 0.025, 0.07), R.flat("cross", "#a8302a"), loc=(-0.21 * hk, 0.02, 0.07), tag=tag)
    box(p, (0.012, 0.07, 0.025), R.flat("cross", "#a8302a"), loc=(-0.21 * hk, 0.02, 0.07), tag=tag)
    ky, extra = _front(rig)
    box(c, (0.03, 0.02, 0.55), bag, loc=(0, 0.13 * ky + extra, 0.17), rot=(0, math.radians(38), 0), tag=tag)


def prop_basket(rig, tag="body"):
    """Herb basket on the hip, greens spilling over."""
    p = rig.j["pelvis"]
    hk = getattr(rig.b, "hip_k", 1.0)
    wicker = fabric("wicker", ("#7a5a30", "#a07a44", "#bc965a"), 40.0)
    cyl(p, 0.08, 0.1, wicker, loc=(-0.22 * hk, 0.04, 0.0), tag=tag, verts=12)
    ball(p, 0.07, fabric("herbs", ("#2e4a1e", "#46682a", "#5e863a"), 30.0), loc=(-0.22 * hk, 0.04, 0.06), scale=(1.0, 1.0, 0.6), tag=tag)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.01)
    attach(bpy.context.active_object, p, (-0.22 * hk, 0.04, 0.08), rot=(0, math.radians(90), 0), tag=tag, mat=wicker)


def prop_purse(rig, tag="body"):
    p = rig.j["pelvis"]
    hk = getattr(rig.b, "hip_k", 1.0)
    y = 0.12 * hk + 0.04 * getattr(rig.b, "belly", 0)
    ball(p, 0.05, fabric("purse", ("#4a2a40", "#603a54", "#764a68")), loc=(0.1 * hk, y, 0.02), scale=(1.0, 0.8, 1.1), tag=tag)
    cyl(p, 0.022, 0.015, M.brass(), loc=(0.1 * hk, y, 0.065), tag=tag)


def prop_ledger(rig, tag="body"):
    """A ledger carried under the left arm."""
    box(rig.j["elbow_l"], (0.04, 0.17, 0.22), fabric("ledger", ("#3e1a14", "#5a2a1e", "#6e3626")), loc=(0.04, 0.03, 0.02), tag=tag, bevel=0.01)
    box(rig.j["elbow_l"], (0.042, 0.16, 0.2), R.flat("pages", "#d8ccb0"), loc=(0.04, 0.035, 0.02), tag=tag)


def prop_tape(rig, tag="body"):
    """Tailor's measuring tape round the neck."""
    c = rig.j["chest"]
    ky, extra = _front(rig)
    tape = R.flat("tape", "#d8b84a")
    bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.01)
    attach(bpy.context.active_object, c, (0, 0.0, rig.b.chest_h - 0.01), scale=(1.0, 0.85, 1.0), tag=tag, mat=tape)
    for s_ in (-1, 1):
        box(c, (0.018, 0.012, 0.2), tape, loc=(s_ * 0.05, 0.125 * ky + extra, rig.b.chest_h - 0.12), tag=tag)


PROPS = {"axe_back": prop_axe_back, "hammer": prop_hammer, "saw": prop_saw, "satchel": prop_satchel, "basket": prop_basket,
         "purse": prop_purse, "ledger": prop_ledger, "tape": prop_tape}


OUTFITS = {"tunic": outfit_tunic, "vest": outfit_vest, "dress": outfit_dress, "robe": outfit_robe,
           "leather": lambda rig, P, tag="body": M.body_leather(rig, tag),
           "steel": lambda rig, P, tag="body": M.body_steel(rig, tag)}

# --- Palettes ---------------------------------------------------------------------------

COL = {  # muted dyes a village could make
    "linen": ("#a89c80", "#c8bc9c", "#ddd2b4"), "oat": ("#8f8064", "#b8a684", "#d4c4a0"),
    "brown": ("#4a3c30", "#5e4c3c", "#725e4a"), "umber": ("#3e2a1c", "#54392a", "#6a4a36"),
    "green": ("#3a4a2c", "#4e6238", "#647a48"), "moss": ("#4a5030", "#626a3e", "#7a8450"),
    "blue": ("#34506b", "#46698a", "#5f86a8"), "navy": ("#1e2a40", "#2a3a56", "#3a4c6c"),
    "red": ("#6e1f1a", "#8e2e24", "#a8402f"), "rust": ("#7a3a1e", "#9a4e28", "#b06434"),
    "ochre": ("#8a6a30", "#a8843e", "#c49c50"), "plum": ("#4a2a40", "#603a54", "#764a68"),
    "grey": ("#4e4c48", "#64625c", "#7a7872"), "black": ("#1e1c1a", "#2a2826", "#383532"),
    "cream": ("#b8ae96", "#d2c8ae", "#e8e0cc"), "teal": ("#24504c", "#326a64", "#43827a"),
    "leather": ("#5a3a22", "#7a5230", "#94683e"), "boots": ("#3a2618", "#573a24", "#6e4c30"),
    "white": ("#c0b8a8", "#dcd6c8", "#eeeae0"),
}
DRAB = ["brown", "umber", "green", "moss", "oat", "grey", "rust"]
DYED = ["blue", "navy", "red", "plum", "teal", "green", "ochre"]

# role -> list of wardrobes: (outfit, extras, colour choices per slot)
ROLES = {
    "farmer": dict(m=[("vest", ["straw"], dict(top=DRAB, shirt=["linen", "oat"])), ("tunic", ["straw"], dict(top=DRAB))],
                   f=[("dress", ["apron_s", "kerchief"], dict(top=DRAB, skirt=DRAB))]),
    "blacksmith": dict(m=[("vest", ["apron_l", "hammer"], dict(top=["umber", "black", "grey"], shirt=["oat", "grey"]))],
                       f=[("vest", ["apron_l", "hammer"], dict(top=["umber", "black"], shirt=["oat"]))]),
    "carpenter": dict(m=[("tunic", ["apron_c", "saw"], dict(top=DRAB)), ("vest", ["apron_c", "saw"], dict(top=DRAB))],
                      f=[("dress", ["apron_c", "saw"], dict(top=DRAB, skirt=DRAB))]),
    "innkeeper": dict(m=[("vest", ["apron_w"], dict(top=DYED, shirt=["linen", "white"]))],
                      f=[("dress", ["apron_w"], dict(top=DYED, skirt=DRAB))]),
    "merchant": dict(m=[("tunic", ["cap", "purse"], dict(top=DYED, trim=["ochre"])), ("vest", ["cap", "purse"], dict(top=DYED))],
                     f=[("dress", ["shawl", "purse"], dict(top=DYED, skirt=DYED, trim=["ochre"]))]),
    "banker": dict(m=[("robe", ["cap", "ledger"], dict(top=["navy", "black", "plum"], trim=["ochre"]))],
                   f=[("dress", ["ledger"], dict(top=["navy", "black", "plum"], skirt=["navy", "black"], trim=["ochre"], long_sleeve=[True]))]),
    "tailor": dict(m=[("tunic", ["tape"], dict(top=DYED, trim=DYED))], f=[("dress", ["tape"], dict(top=DYED, skirt=DYED, trim=DYED))]),
    "healer": dict(m=[("robe", ["satchel"], dict(top=["cream", "white"], trim=["teal", "green"]))],
                   f=[("robe", ["satchel"], dict(top=["cream", "white"], trim=["teal", "green"]))]),
    "hermit": dict(m=[("robe", ["wide"], dict(top=["umber", "grey", "brown"], trim=["umber"], hood_down=[True]))],
                   f=[("robe", ["wide"], dict(top=["umber", "grey"], trim=["umber"], hood_down=[True]))]),
    "herbalist": dict(m=[("vest", ["wide", "basket"], dict(top=["green", "moss"]))], f=[("dress", ["apron_s", "basket"], dict(top=["green", "moss"], skirt=DRAB))]),
    "woodcutter": dict(m=[("vest", ["axe_back"], dict(top=["red", "rust", "green"], shirt=["oat", "grey"]))], f=[("vest", ["axe_back"], dict(top=["red", "rust"]))]),
    "guard": dict(m=[("steel", [], {})], f=[("steel", [], {})]),
    "resident": dict(m=[("tunic", [], dict(top=DRAB + DYED)), ("vest", [], dict(top=DRAB))],
                     f=[("dress", [], dict(top=DRAB + DYED, skirt=DRAB)), ("dress", ["shawl"], dict(top=DYED, skirt=DRAB))]),
}
BUILD_ODDS = {"m": [("male", 5), ("male_stout", 2), ("male_lean", 2), ("male_elder", 1)],
              "f": [("female", 5), ("female_stout", 2), ("female_elder", 1)]}


def _pick(rng, odds):
    tot = sum(w for _, w in odds)
    x = rng.uniform(0, tot)
    for k, w in odds:
        x -= w
        if x <= 0:
            return k
    return odds[-1][0]


def npc_spec(role, seed, sex=None):
    rng = random.Random(seed)
    sex = sex or rng.choice("mf")
    odds = [(k, w) for k, w in BUILD_ODDS[sex] if not (role == "guard" and "elder" in k)]
    build = _pick(rng, odds)
    outfit, extras, choice = rng.choice(ROLES[role][sex])
    P = dict(shirt=COL[rng.choice(["linen", "oat", "white", "grey", "blue", "rust", "ochre", "moss", "teal"])],
             legs=COL[rng.choice(["brown", "grey", "oat", "moss", "navy", "rust"])],
             boots=COL["boots"], trim=COL[rng.choice(DYED + ["ochre"])], belt=COL["leather"], skirt=COL[rng.choice(DRAB)],
             apron=COL["linen"], shawl=COL[rng.choice(DYED + DRAB)])
    for slot, opts in choice.items():
        v = rng.choice(opts)
        P[slot] = COL[v] if isinstance(v, str) else v
    P.setdefault("top", COL[rng.choice(DRAB)])
    old = "elder" in build
    hair = rng.choice(["grey", "white"]) if old else rng.choice(["brown", "brown", "black", "auburn", "blond"])
    heads = HEADS_F if sex == "f" else HEADS_M
    head = "f_kerchief" if "kerchief" in extras else rng.choice([h for h in heads if h != "f_kerchief"])
    hats = [e for e in extras if e in HATS]
    if hats and head in ("f_kerchief",):
        hats = []
    return dict(role=role, sex=sex, build=build, outfit=outfit, extras=extras, P=P, skin=rng.choice(SKINS), hair=HAIRS[hair],
                head=head, hat=hats[0] if hats and rng.random() < 0.8 else None,
                kerchief=COL[rng.choice(["red", "blue", "cream", "ochre"])], hatcol=COL[rng.choice(["umber", "navy", "red", "grey"])])


def build(spec):
    M.CUR["skin"], M.CUR["hair"] = spec["skin"], spec["hair"]
    CUR_ACC["kerchief"], CUR_ACC["hat"] = spec["kerchief"], spec["hatcol"]
    rig = R.Rig(BUILDS[spec["build"]])
    P = spec["P"]
    OUTFITS[spec["outfit"]](rig, P)
    reshape(rig)
    for e in spec["extras"]:
        if e.startswith("apron"):
            kind = e.split("_")[1]
            P2 = dict(P, apron={"l": COL["leather"], "w": COL["white"], "s": COL["linen"], "c": COL["oat"]}[kind])
            apron(rig, P2, bib=kind in ("l", "w", "c"), long=kind != "s")
        elif e == "shawl":
            shawl(rig, P)
        elif e in PROPS:
            PROPS[e](rig)
    (HEADS_F if spec["sex"] == "f" else HEADS_M)[spec["head"]](rig)
    if spec["hat"]:
        HATS[spec["hat"]](rig)
    return rig
