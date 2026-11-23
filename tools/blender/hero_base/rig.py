"""Cuts the 146-voxel hero models into rigid parts on render_characters' joint rig, so the
existing animations (hero_anims.py) and render_layers.py pose and render them.

    rig = hero_rig("m"); body(rig, "m", "clothes", "show"); hair(rig, "m", "tousled", "show")
"""
import os
import sys

os.environ["HERO_S"] = "1.3"
os.environ["HERO_STAGGER"] = "0"                    # feet level: the animations place them
D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [D, os.path.dirname(D)]
import bpy  # noqa: E402
import mathutils  # noqa: E402
import numpy as np  # noqa: E402
import build as B  # noqa: E402
import models as M  # noqa: E402
import outfits as O  # noqa: E402
import render_characters as R  # noqa: E402

U = .01523                                          # world units per model unit (112 = the crown)
# The man keeps the old hero's joints, so weapons and capes made for it still fit his hands.
BUILDS = {"m": R.Build(head_r=.135, shoulder_w=.195, hip_w=.085, thigh=.41, shin=.40),
          "f": R.Build(head_r=.128, shoulder_w=.166, hip_w=.080, thigh=.41, shin=.40, upper_arm=.272, forearm=.245)}
# joints in model units (the +x side)
PTS = {"m": dict(sh=(13.2, .8, 86), el=(16.2, 1.8, 69), wr=(18.4, -.8, 53.5), hp=(4.9, .3, 56.5), kn=(7.0, -.8, 30.2), an=(9.0, 1.0, 4.8)),
       "f": dict(sh=(10.6, .8, 86), el=(13.4, 1.8, 69), wr=(15.4, -.6, 54), hp=(4.9, .3, 56.5), kn=(6.2, -.8, 30.2), an=(7.8, 1.0, 4.8))}
RAD = {"m": dict(sh=4.2, el=3.4, wr=2.4, hp=6.0, kn=4.0, an=2.8), "f": dict(sh=3.2, el=2.8, wr=2.0, hp=6.0, kn=3.6, an=2.4)}
_cache = {}


def _model(sex, outfit):
    k = (sex, outfit)
    if k not in _cache:
        _cache[k] = B.build(sex == "f", False, dress=O.OUTFITS[outfit])
    return _cache[k]


def _mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links
        b = n["Principled BSDF"]
        b.inputs["Roughness"].default_value = .75
        b.inputs["Specular IOR Level"].default_value = .2
        at = n.new("ShaderNodeAttribute")
        at.attribute_name = "Col"
        l.new(at.outputs["Color"], b.inputs["Base Color"])
    return m


class _Sub:
    pass


def _mesh(m, keep, anchor, rot, joint, role, name, matname):
    """The kept voxels as one mesh in the joint's space."""
    if not keep.any():
        return
    s = _Sub()
    s.mat, s.rgb = np.where(keep, m.mat, 0), m.rgb
    q, c, _ = B.greedy(s)
    v = (q.reshape(-1, 3) - np.array(anchor)) * U
    v[:, :2] *= -1                                  # the rig faces +Y with its right at +X
    v = v @ np.array(rot.to_3x3()).T
    n = len(q)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], np.arange(n * 4).reshape(-1, 4).tolist())
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    ca.data.foreach_set("color", np.repeat(np.c_[c, np.ones(n)], 4, 0).astype(np.float32).ravel())
    me.materials.append(_mat(matname))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = joint
    o["role"] = role
    o["vox"] = True


def _down(a, b):
    """Rotation that stands the bone a -> b (model units) straight down in rig space."""
    d = mathutils.Vector((-(b[0] - a[0]), -(b[1] - a[1]), b[2] - a[2])).normalized()
    return d.rotation_difference(mathutils.Vector((0, 0, -1))).to_matrix()


def _ball(p, r):
    return (B.X - p[0]) ** 2 + (B.Y - p[1]) ** 2 + (B.Z - p[2]) ** 2 <= r * r


def hero_rig(sex):
    return R.Rig(BUILDS[sex])


def body(rig, sex, outfit, role):
    m = _model(sex, outfit)
    occ = m.mat > 0
    P = lambda n: occ & (m.part == B.PARTS.index(n))  # noqa: E731
    one = mathutils.Matrix.Identity(3)
    J, b = rig.j, rig.b
    parts = []                                      # cells, anchor, rotation, joint
    up = {"pelvis": b.hip_z / U, "chest": (b.hip_z + b.spine) / U, "neck": (b.hip_z + b.spine + b.chest_h) / U}
    z = B.Z
    neck = (0, .8, 90)
    head = P("head") | (P("torso") & _ball(neck, 3.6))
    core = occ.copy()                               # copies at the waist stay inside the skin: no coincident faces
    for a in range(3):
        core &= np.roll(occ, 1, a) & np.roll(occ, -1, a)
    torso = P("torso") | (P("hips") & core & (z > 57)) | (P("head") & (z < 92))
    hips = P("hips") | (P("torso") & core & (z < 65))
    for side, sg in (("l", 1), ("r", -1)):
        p = {k: (v[0] * sg, v[1], v[2]) for k, v in PTS[sex].items()}
        r = RAD[sex]
        near = {k: _ball(p[k], r[k] + (1.2 if outfit == "steel_armor" and k in ("sh", "kn") else 0)) for k in p}
        U_, F, H = P("uarm_" + side), P("farm_" + side), P("hand_" + side)
        T, S, A = P("thigh_" + side), P("shin_" + side), P("foot_" + side)
        torso = torso | (U_ & near["sh"] & (np.abs(B.X) < abs(p["sh"][0]) + .5))
        hips = hips | (T & near["hp"] & (z > 51))
        r1, r2 = _down(p["sh"], p["el"]), _down(p["el"], p["wr"])
        l1, l2 = _down(p["hp"], p["kn"]), _down(p["kn"], p["an"])
        parts += [(U_ | F & near["el"], p["sh"], r1, "shoulder_" + side), (F | U_ & near["el"] | H & near["wr"], p["el"], r2, "elbow_" + side),
                  (H | F & near["wr"], p["wr"], r2, "hand_" + side),
                  (T | S & near["kn"] | (P("hips") & core & near["hp"] & (B.X * sg > 0)), p["hp"], l1, "hip_" + side),
                  (S | T & near["kn"] | A & near["an"], p["kn"], l2, "knee_" + side),
                  (A | S & near["an"], p["an"], one, "ankle_" + side)]
    parts += [(head, (0, 0, up["neck"]), one, "neck"), (torso, (0, 0, up["chest"]), one, "chest"), (hips, (0, 0, up["pelvis"]), one, "pelvis")]
    metal = (m.mat == O.PLATE) | (m.mat == O.MAIL)
    for cells, anchor, rot, joint in parts:
        _mesh(m, cells & ~metal, anchor, rot, J[joint], role, "v_" + joint, "vox")
        _mesh(m, cells & metal, anchor, rot, J[joint], role, "p_" + joint, "vox_plate")


def hair(rig, sex, style, role):
    h = M.worn(_model(sex, "base"), M.hair(style))
    _mesh(h, h.mat > 0, (0, 0, (rig.b.hip_z + rig.b.spine + rig.b.chest_h) / U), mathutils.Matrix.Identity(3), rig.j["neck"], role, "v_hair", "vox")


def jobs(anims):
    """render_layers jobs: hero_<sex>_<outfit> and hero_<sex>_hair_<style>."""
    J = {}
    for sex in "mf":
        for o in O.OUTFITS:
            J[f"hero_{sex}_{o}"] = dict(vox=sex, parts=[(lambda rig, sex=sex, o=o: body(rig, sex, o, "show"))], anims=anims, mask=o == "steel_armor")
        for st in M.HAIRS:
            J[f"hero_{sex}_hair_{st}"] = dict(vox=sex, anims=anims, parts=[lambda rig, sex=sex: body(rig, sex, "base", "hold"),
                                                                           lambda rig, sex=sex, st=st: hair(rig, sex, st, "show")])
    return J
