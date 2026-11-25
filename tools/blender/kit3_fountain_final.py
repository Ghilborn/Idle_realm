"""Final render of the market fountain (4x4 tiles, variant A): true-mesh stone + translucent animated water.

    blender -b --python tools/blender/kit3_fountain_final.py -- <out_dir> [--samples=24] [--frames=12] [--half] [--only=stone|water|shadow]

Writes <out_dir>/fountain4.png + fountain4.json (stone, ground shadow, 12 water frames packed tight; scale 2.0, shadow
half-res) and <out_dir>/stills (day composite, close-up). Uses the kit v3 Cycles rig (kit3_render.setup: warm key from
the upper left, cool sky, invisible bounce ground, OIDN) but meshes instead of voxels, so the stone is smooth and the
water can be see-through. Water frames are rendered with the stone as a holdout (it still shades and shadows the water),
so stone sprite and water frames stack at one anchor and the basin floor shows through the water.
"""
import json
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_render as R  # noqa: E402
import common as C  # noqa: E402

TAU = 2 * math.pi
SEG = 160
NF = 12
ZTOP = 3.75
LO, HI = (-2.1, -2.1, 0.0), (2.1, 2.1, ZTOP)
CAM_R = np.array(R.ROT.to_matrix() @ mathutils.Vector((1, 0, 0)), np.float32)
CAM_U = np.array(R.ROT.to_matrix() @ mathutils.Vector((0, 1, 0)), np.float32)

# design (units; one cell = 1)
BASIN_ZW = 0.60
TIERS = [dict(zw=1.48, rm=1.18, n=8, off=0.5), dict(zw=2.40, rm=0.70, n=6, off=0.0)]


# --------------------------------------------------------------------------------------------------------------
# Mesh helpers
# --------------------------------------------------------------------------------------------------------------
def fillet(pts, n=4):
    """pts (r, z, rad): corners with rad > 0 are rounded by a quadratic arc; rad 0 stays a hard corner (flag True)."""
    out = []
    for i, (r, z, rad) in enumerate(pts):
        if rad <= 0 or i == 0 or i == len(pts) - 1:
            out.append((r, z, True))
            continue
        p0, p1 = np.array(pts[i - 1][:2]), np.array(pts[i + 1][:2])
        c = np.array((r, z))
        d0, d1 = np.linalg.norm(p0 - c), np.linalg.norm(p1 - c)
        d = min(rad, d0 * 0.5, d1 * 0.5)
        a, b = c + (p0 - c) / d0 * d, c + (p1 - c) / d1 * d
        for t in np.linspace(0, 1, n):
            q = (1 - t) ** 2 * a + 2 * (1 - t) * t * c + t * t * b
            out.append((float(q[0]), float(q[1]), False))
    return out


def revolve(name, pts, mat, seg=SEG, close_axis=True):
    prof = fillet(pts)
    rows = []                    # a hard corner gets two rows at the same place (split normals)
    for i, (r, z, hard) in enumerate(prof):
        rows.append((r, z, False))
        if hard and 0 < i < len(prof) - 1:
            rows.append((r, z, True))
    th = np.arange(seg) * TAU / seg
    verts = []
    for (r, z, _d) in rows:
        for t in th:
            verts.append((r * math.cos(t), r * math.sin(t), z))
    faces = []
    for i in range(len(rows) - 1):
        if rows[i][2]:
            continue
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            c, d = (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j
            faces.append((a, b, c, d))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_from(name, v, f, mat, attr=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v, np.float32).tolist(), [], np.asarray(f, np.int32).tolist())
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    if attr is not None:
        at = me.attributes.new("a", "FLOAT", "POINT")
        at.data.foreach_set("value", np.asarray(attr, np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def drop(ob):
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)


# --------------------------------------------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------------------------------------------
class N:
    def __init__(self, nt):
        self.nt = nt

    def node(self, t, **kw):
        n = self.nt.nodes.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def sock(self, x):
        return x

    def link(self, a, b):
        self.nt.links.new(a, b)

    def val(self, x):
        if isinstance(x, (int, float)):
            n = self.node("ShaderNodeValue")
            n.outputs[0].default_value = x
            return n.outputs[0]
        return x

    def m(self, op, a, b=None, c=None):
        n = self.node("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.link(v, n.inputs[i])
        return n.outputs[0]

    def mr(self, x, a, b, lo=0.0, hi=1.0):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.link(x, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
        n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = lo, hi
        return n.outputs[0]


def lin3(c):
    return tuple(float(x) for x in R.lin(c))


def stone_mat(name, N_blocks, rh, bw, light, dark, joints=True, wet=None, seed=1.0, rough=0.78, inner_r=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    k = N(nt)
    out = k.node("ShaderNodeOutputMaterial")
    bs = k.node("ShaderNodeBsdfPrincipled")
    k.link(bs.outputs[0], out.inputs[0])
    geo = k.node("ShaderNodeNewGeometry")
    sep = k.node("ShaderNodeSeparateXYZ")
    k.link(geo.outputs["Position"], sep.inputs[0])
    x, y, z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    noise = k.node("ShaderNodeTexNoise", noise_dimensions="3D")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 38.0, 5.0
    k.link(geo.outputs["Position"], noise.inputs["Vector"])
    fine = k.node("ShaderNodeTexNoise", noise_dimensions="3D")
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 140.0, 2.0
    k.link(geo.outputs["Position"], fine.inputs["Vector"])
    if joints:
        ang = k.m("ARCTAN2", y, x)
        uf = k.m("ADD", k.m("DIVIDE", ang, TAU), 0.5)
        zr = k.m("DIVIDE", z, rh)
        row = k.m("FLOOR", zr)
        odd = k.m("MODULO", row, 2.0)
        u = k.m("ADD", k.m("MULTIPLY", uf, float(N_blocks)), k.m("MULTIPLY", odd, 0.5))
        cell = k.m("FLOOR", u)
        fu = k.m("FRACT", u)
        fz = k.m("FRACT", zr)
        du = k.m("MULTIPLY", k.m("MINIMUM", fu, k.m("SUBTRACT", 1.0, fu)), bw)
        dz = k.m("MULTIPLY", k.m("MINIMUM", fz, k.m("SUBTRACT", 1.0, fz)), rh)
        d = k.m("MINIMUM", du, dz)
        joint = k.m("SUBTRACT", 1.0, k.mr(d, 0.005, 0.017))
        comb = k.node("ShaderNodeCombineXYZ")
        k.link(cell, comb.inputs[0])
        k.link(row, comb.inputs[1])
        comb.inputs[2].default_value = seed
        wn = k.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        k.link(comb.outputs[0], wn.inputs["Vector"])
        tone = k.m("ADD", k.m("MULTIPLY", wn.outputs["Value"], 0.75), k.m("MULTIPLY", noise.outputs["Fac"], 0.35))
    else:
        joint = k.val(0.0)
        zr = k.m("DIVIDE", z, 0.17)
        band = k.m("MULTIPLY", k.m("ABSOLUTE", k.m("SINE", k.m("MULTIPLY", zr, math.pi))), 0.15)
        tone = k.m("ADD", k.m("MULTIPLY", noise.outputs["Fac"], 0.8), band)
    mix = k.node("ShaderNodeMix", data_type="RGBA")
    k.link(tone, mix.inputs[0])
    mix.inputs[6].default_value = lin3(dark) + (1,)
    mix.inputs[7].default_value = lin3(light) + (1,)
    # fine grain
    gr = k.node("ShaderNodeMix", data_type="RGBA")
    k.link(k.m("MULTIPLY", fine.outputs["Fac"], 0.35), gr.inputs[0])
    k.link(mix.outputs[2], gr.inputs[6])
    gr.inputs[7].default_value = (0.02, 0.02, 0.02, 1)
    col = gr.outputs[2]
    mt = k.node("ShaderNodeMix", data_type="RGBA")
    k.link(k.m("MULTIPLY", joint, 0.85), mt.inputs[0])
    k.link(col, mt.inputs[6])
    mt.inputs[7].default_value = lin3((0.30, 0.285, 0.26)) + (1,)
    col = mt.outputs[2]
    rough_v = rough
    if wet is not None:
        z0, z1, rmax = wet
        w = k.m("SUBTRACT", 1.0, k.mr(z, z0, z1))
        if rmax is not None:
            r = k.m("SQRT", k.m("ADD", k.m("MULTIPLY", x, x), k.m("MULTIPLY", y, y)))
            w = k.m("MULTIPLY", w, k.m("SUBTRACT", 1.0, k.mr(r, rmax - 0.01, rmax + 0.01)))
        wm = k.node("ShaderNodeMix", data_type="RGBA")
        k.link(k.m("MULTIPLY", w, 0.62), wm.inputs[0])
        k.link(col, wm.inputs[6])
        wm.inputs[7].default_value = lin3((0.22, 0.22, 0.215)) + (1,)
        col = wm.outputs[2]
        rough_v = k.m("SUBTRACT", rough, k.m("MULTIPLY", w, 0.32))
    k.link(col, bs.inputs["Base Color"])
    if isinstance(rough_v, float):
        bs.inputs["Roughness"].default_value = rough_v
    else:
        k.link(rough_v, bs.inputs["Roughness"])
    bs.inputs["Specular IOR Level"].default_value = 0.35
    h = k.m("ADD", k.m("MULTIPLY", k.m("SUBTRACT", 1.0, joint), 0.55), k.m("MULTIPLY", noise.outputs["Fac"], 0.25))
    h = k.m("ADD", h, k.m("MULTIPLY", fine.outputs["Fac"], 0.12))
    bump = k.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.9, 0.02
    k.link(h, bump.inputs["Height"])
    k.link(bump.outputs[0], bs.inputs["Normal"])
    return mat


def water_mat(name, opacity=0.34, fres=0.55, tint=(0.62, 0.78, 0.86)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    k = N(nt)
    out = k.node("ShaderNodeOutputMaterial")
    fr = k.node("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.33
    gl = k.node("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = lin3((0.86, 0.93, 1.0)) + (1,)
    gl.inputs["Roughness"].default_value = 0.04
    df = k.node("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = lin3(tint) + (1,)
    tr = k.node("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = lin3((0.90, 0.96, 1.0)) + (1,)
    m1 = k.node("ShaderNodeMixShader")
    k.link(k.m("ADD", k.m("MULTIPLY", fr.outputs[0], 0.9), 0.06), m1.inputs[0])
    k.link(df.outputs[0], m1.inputs[1])
    k.link(gl.outputs[0], m1.inputs[2])
    m2 = k.node("ShaderNodeMixShader")
    k.link(k.m("ADD", opacity, k.m("MULTIPLY", fr.outputs[0], fres)), m2.inputs[0])
    k.link(tr.outputs[0], m2.inputs[1])
    k.link(m1.outputs[0], m2.inputs[2])
    k.link(m2.outputs[0], out.inputs[0])
    return mat


def spray_mat(name, strength=0.9, emit=0.35, col=(0.93, 0.97, 1.0)):
    """Translucent white-blue water droplets / strands: opacity from the vertex attribute 'a'."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    k = N(nt)
    out = k.node("ShaderNodeOutputMaterial")
    at = k.node("ShaderNodeAttribute", attribute_name="a", attribute_type="GEOMETRY")
    df = k.node("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = lin3(col) + (1,)
    em = k.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin3(col) + (1,)
    em.inputs["Strength"].default_value = emit
    ad = k.node("ShaderNodeAddShader")
    k.link(df.outputs[0], ad.inputs[0])
    k.link(em.outputs[0], ad.inputs[1])
    tr = k.node("ShaderNodeBsdfTransparent")
    mx = k.node("ShaderNodeMixShader")
    k.link(k.m("MULTIPLY", at.outputs["Fac"], strength), mx.inputs[0])
    k.link(tr.outputs[0], mx.inputs[1])
    k.link(ad.outputs[0], mx.inputs[2])
    k.link(mx.outputs[0], out.inputs[0])
    return mat


# --------------------------------------------------------------------------------------------------------------
# Stone
# --------------------------------------------------------------------------------------------------------------
STONE_L, STONE_D = (0.64, 0.61, 0.56), (0.50, 0.475, 0.44)
KERB_L, KERB_D = (0.72, 0.69, 0.64), (0.60, 0.575, 0.535)


def build_stone():
    obs = []
    m_base = stone_mat("st_base", 36, 0.155, 0.30, STONE_L, STONE_D, wet=(0.40, 0.70, 1.44), seed=3.0)
    m_kerb = stone_mat("st_kerb", 30, 0.155, 0.36, KERB_L, KERB_D, seed=9.0)
    m_col = stone_mat("st_col", 1, 1, 1, KERB_L, STONE_L, joints=False, wet=(1.0, 1.0, None))
    m_bowl = stone_mat("st_bowl", 1, 1, 1, KERB_L, STONE_L, joints=False, wet=(1.40, 1.58, 1.06))
    m_bowl2 = stone_mat("st_bowl2", 1, 1, 1, KERB_L, STONE_L, joints=False, wet=(2.30, 2.46, 0.58))
    # steps, basin wall, coping (one revolve): outside from the foot up over the coping, down the inside to the floor
    P1 = [(1.98, 0.0, 0), (1.98, 0.045, 0.02), (1.90, 0.062, 0.015), (1.90, 0.15, 0.015), (1.80, 0.172, 0.015),
          (1.80, 0.27, 0.015), (1.74, 0.292, 0.015), (1.70, 0.31, 0.03), (1.67, 0.42, 0.06), (1.64, 0.43, 0.02),
          (1.64, 0.62, 0.02), (1.69, 0.64, 0.015), (1.69, 0.70, 0.03), (1.71, 0.74, 0.03), (1.70, 0.79, 0.05),
          (1.60, 0.835, 0.07), (1.50, 0.835, 0.07), (1.42, 0.78, 0.04), (1.42, 0.58, 0.02), (1.42, 0.40, 0.04),
          (1.30, 0.36, 0.05), (0.80, 0.36, 0)]
    obs.append(revolve("basin", P1, m_base))
    # pedestal and baluster column up to the first bowl
    P2 = [(0.80, 0.36, 0), (0.80, 0.46, 0.04), (0.58, 0.50, 0.03), (0.44, 0.52, 0.02), (0.44, 0.60, 0.03),
          (0.34, 0.64, 0.03), (0.33, 0.72, 0.05), (0.42, 0.84, 0.08), (0.42, 0.92, 0.06), (0.30, 1.02, 0.07),
          (0.26, 1.10, 0.04), (0.34, 1.16, 0.03), (0.40, 1.19, 0)]
    obs.append(revolve("column1", P2, m_col, seg=96))
    # bowl 1 (outer, rim, inner, floor); the notches are cut below
    P3 = [(0.40, 1.19, 0), (0.62, 1.22, 0.1), (0.92, 1.33, 0.2), (1.12, 1.46, 0.12), (1.20, 1.55, 0.06),
          (1.205, 1.605, 0.02), (1.15, 1.625, 0.015), (1.07, 1.60, 0.02), (1.05, 1.52, 0.12), (0.88, 1.40, 0.2),
          (0.55, 1.33, 0.1), (0.25, 1.31, 0)]
    b1 = revolve("bowl1", P3, m_bowl)
    # stem with a knop, to bowl 2
    P4 = [(0.25, 1.31, 0), (0.22, 1.40, 0.04), (0.19, 1.62, 0.06), (0.15, 1.78, 0.04), (0.27, 1.90, 0.1),
          (0.15, 2.02, 0.04), (0.17, 2.10, 0.04), (0.24, 2.16, 0.0)]
    obs.append(revolve("stem1", P4, m_col, seg=96))
    P5 = [(0.24, 2.16, 0), (0.34, 2.22, 0.08), (0.52, 2.32, 0.14), (0.67, 2.44, 0.08), (0.715, 2.51, 0.04),
          (0.715, 2.535, 0.01), (0.65, 2.55, 0.015), (0.605, 2.53, 0.01), (0.59, 2.46, 0.1), (0.42, 2.37, 0.12),
          (0.2, 2.33, 0)]
    b2 = revolve("bowl2", P5, m_bowl2, seg=128)
    # finial: plain stone, a slim stem with rings, a cup at the top for the jet
    P6 = [(0.2, 2.33, 0), (0.11, 2.36, 0.03), (0.09, 2.55, 0.04), (0.14, 2.62, 0.05), (0.09, 2.70, 0.04),
          (0.08, 2.84, 0.04), (0.15, 2.92, 0.07), (0.09, 3.00, 0.05), (0.07, 3.06, 0.02), (0.12, 3.12, 0.03),
          (0.14, 3.20, 0.03), (0.12, 3.215, 0.01), (0.08, 3.20, 0.0), (0.0, 3.18, 0)]
    obs.append(revolve("finial", P6, m_col, seg=64))
    # spill notches cut through the rims (Boolean), floor flush with the water level
    for ob, t, thick in ((b1, TIERS[0], 0.0), (b2, TIERS[1], 0.0)):
        for j in range(t["n"]):
            a0 = (t["off"] + j) * TAU / t["n"]
            ctr = (t["rm"] - 0.04, 0.0)
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            cu = bpy.context.active_object
            cu.scale = (0.30, 0.15, 0.20)
            cu.location = (t["rm"] - 0.04, 0, t["zw"] + 0.10)
            cu.rotation_euler = (0, 0, 0)
            # rotate about the origin
            cu.location = (math.cos(a0) * (t["rm"] - 0.04), math.sin(a0) * (t["rm"] - 0.04), t["zw"] + 0.10)
            cu.rotation_euler = (0, 0, a0)
            bm = ob.modifiers.new(f"n{j}", "BOOLEAN")
            bm.object, bm.operation, bm.solver = cu, "DIFFERENCE", "EXACT"
            cu.hide_render = True
            cu.hide_viewport = True
            obs.append(cu)
        bpy.context.view_layer.objects.active = ob
        for md in list(ob.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=md.name)
            except Exception as e:
                print("modifier", e)
    obs += [b1, b2]
    for ob in obs:
        if ob.type == "MESH":
            ob.data.update()
    return obs


# --------------------------------------------------------------------------------------------------------------
# Water frame
# --------------------------------------------------------------------------------------------------------------
def disc(r_in, r_out, z0, zfn, nr=34, nt=SEG):
    """Polar grid between radii, z = zfn(x, y) (smooth-shaded). Returns v, f."""
    rr = np.linspace(r_in, r_out, nr)
    th = np.arange(nt) * TAU / nt
    R_, T_ = np.meshgrid(rr, th, indexing="ij")
    X, Y = R_ * np.cos(T_), R_ * np.sin(T_)
    Z = z0 + zfn(X, Y)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    f = []
    for i in range(nr - 1):
        for j in range(nt):
            a, b = i * nt + j, i * nt + (j + 1) % nt
            f.append((a, b, (i + 1) * nt + (j + 1) % nt, (i + 1) * nt + j))
    return v, f


def landing_pts(t_idx):
    t = TIERS[t_idx]
    rl = LAND[t_idx]
    return [(rl * math.cos((t["off"] + j + 0.0) * TAU / t["n"]), rl * math.sin((t["off"] + j) * TAU / t["n"]), (t["off"] + j) * TAU / t["n"]) for j in range(t["n"])]


LAND = [1.27, 0.86]
LAND_Z = [BASIN_ZW, TIERS[0]["zw"]]


def ripple_fn(p, lands, kc, rin, rout):
    def fn(X, Y):
        r = np.hypot(X, Y)
        z = 0.012 * np.sin(TAU * (kc * r - 2 * p)) * np.exp(-0.9 * np.clip(r - rin, 0, None))
        for (lx, ly, _a) in lands:
            d = np.hypot(X - lx, Y - ly)
            z += 0.013 * np.sin(TAU * (7.0 * d - 2 * p)) * np.exp(-5.0 * d)
        z += 0.003 * np.sin(TAU * (9 * X + 7 * Y + p * 3)) + 0.003 * np.sin(TAU * (6 * X - 11 * Y - p * 2))
        return z
    return fn


def water_frame(k, mats, rng_seed=5):
    p = k / NF
    objs = []
    # ---- surfaces with ring waves
    for i, (zw, rin, rout, kc) in enumerate(((BASIN_ZW, 0.44, 1.43, 4.4), (TIERS[0]["zw"], 0.24, 1.075, 5.0), (TIERS[1]["zw"], 0.12, 0.60, 6.0))):
        lands = landing_pts(i) if i == 0 else (landing_pts(1) if i == 1 else [])
        v, f = disc(rin, rout, zw + 0.004, ripple_fn(p, lands if i < 2 else [], kc, rin, rout), nr=38 if i == 0 else 26)
        objs.append(mesh_from(f"surf{i}", v, f, mats["water"]))
    # ---- sheets
    V, F, A = [], [], []

    def add_strip(path, tau, hw_fn, a_fn):
        """Ribbon along path (n x 3) widened sideways (tau unit vector) by hw_fn(s) with alpha a_fn(s) per point."""
        n = len(path)
        base = len(V)
        for s in range(n):
            hw = hw_fn(s / (n - 1))
            V.append(path[s] - tau * hw)
            V.append(path[s] + tau * hw)
            al = a_fn(s / (n - 1))
            A.append(al)
            A.append(al)
        for s in range(n - 1):
            a = base + 2 * s
            F.append((a, a + 1, a + 3, a + 2))

    drops = []
    rng = np.random.default_rng(rng_seed)
    for ti, t in enumerate(TIERS):
        zs = t["zw"]
        zl = LAND_Z[ti]
        rl = LAND[ti]
        for j in range(t["n"]):
            a0 = (t["off"] + j) * TAU / t["n"]
            rad = np.array((math.cos(a0), math.sin(a0), 0.0))
            tan = np.array((-math.sin(a0), math.cos(a0), 0.0))
            lip = t["rm"] + 0.035
            nst = 7
            for s_i in range(nst):
                off = (s_i - (nst - 1) / 2) / ((nst - 1) / 2)       # -1..1
                ph_i = (s_i * 0.37 + j * 0.173) % 1.0
                npt = 34
                path = []
                svals = []
                x_start = t["rm"] - 0.24
                nflat = 8
                for q in range(npt):
                    if q < nflat:                        # flat run over the water surface and the notch floor
                        rho = x_start + (lip - x_start) * q / (nflat - 1)
                        zz = zs + 0.014 + 0.0
                        f_ = 0.0
                    else:
                        f_ = (q - nflat + 1) / (npt - nflat)
                        # curl over the lip: z leaves the surface tangentially, then falls
                        rho = lip + (rl - lip) * math.sqrt(f_) * (1 - 0.0)
                        zz = zs + 0.014 - (zs + 0.014 - zl - 0.01) * f_
                    # fan out sideways as it falls
                    y_off = off * (0.055 + 0.065 * f_ ** 0.8) + 0.01 * math.sin(TAU * (f_ * 1.5 + ph_i))
                    path.append(rad * rho + tan * y_off + np.array((0, 0, zz)))
                    svals.append(f_)
                path = np.array(path)

                def alpha(s, f_vals=svals, ph_i=ph_i, off=off):
                    q = int(round(s * (npt - 1)))
                    f_ = f_vals[q]
                    if f_ <= 0:
                        return 0.5 if q > 1 else 0.2 * q
                    wave = 0.5 + 0.5 * math.sin(TAU * (2.2 * f_ - 4 * p + ph_i))
                    brk = np.clip((f_ - 0.40) / 0.35, 0, 1)                                     # strands break up lower down
                    gap = 0.5 + 0.5 * math.sin(TAU * (5.5 * f_ - 8 * p + ph_i * 3 + off))
                    a = 0.30 + 0.5 * wave
                    a *= (1 - brk) + brk * np.clip((gap - 0.45) * 3.0, 0, 1)
                    return float(a * (1 - 0.7 * max(0, f_ - 0.85) / 0.15) * (0.55 + 0.45 * (1 - abs(off))))
                add_strip(path, tan, lambda s, ff=svals: 0.0135 * (1 + 0.5 * ff[int(round(s * (npt - 1)))]), alpha)
                # droplets shed by this strand lower down
                for q2 in range(2):
                    fd = (0.45 + 0.5 * ((ph_i * 7 + q2 * 0.5 + p * (1 + q2)) % 1.0)) % 1.0
                    fd = 0.5 + 0.5 * fd
                    rho = lip + (rl - lip) * math.sqrt(min(fd, 1)) + 0.02 * (q2 - 0.5)
                    zz = zs + 0.014 - (zs + 0.014 - zl - 0.01) * fd
                    pos = rad * rho + tan * (off * (0.055 + 0.065 * fd ** 0.8) + 0.02 * (q2 - 0.5)) + np.array((0, 0, zz))
                    drops.append((pos, 0.016 - 0.005 * fd, 0.75))
            # landing foam: a soft ring that grows and fades, plus blobs
            lx, ly = rl * math.cos(a0), rl * math.sin(a0)
            for q3 in range(2):
                ph = (p + q3 * 0.5) % 1.0
                rr = 0.04 + 0.26 * ph
                nseg = 22
                for sg in range(nseg):
                    th0, th1 = sg * TAU / nseg, (sg + 1) * TAU / nseg
                    rg = rng.random() * 0.02
                    base = len(V)
                    for (r0_, th_) in ((rr - 0.012, th0), (rr + 0.012, th0), (rr + 0.012, th1), (rr - 0.012, th1)):
                        V.append(np.array((lx + r0_ * math.cos(th_), ly + r0_ * math.sin(th_), zl + 0.012)))
                        A.append(0.9 * (1 - ph) ** 1.3 * (0.5 + 0.5 * math.sin(th_ * 3 + j + q3)))
                    F.append((base, base + 1, base + 2, base + 3))
            # foam patch under the sheet
            for q4 in range(7):
                ang = rng.random() * TAU
                d = rng.random() * 0.1
                pos = np.array((lx + d * math.cos(ang), ly + d * math.sin(ang), zl + 0.02 + 0.03 * (0.5 + 0.5 * math.sin(TAU * (p + q4 / 7.0)))))
                drops.append((pos, 0.03 + 0.012 * rng.random(), 0.55))
    # ---- top jet: spray on arcs, periodic in p, plus mist
    zt = 3.19
    for arc in range(9):
        a0 = arc * TAU / 9 + 0.35
        rad = np.array((math.cos(a0), math.sin(a0), 0.0))
        vr = 0.22 + 0.1 * ((arc * 5) % 3) / 2.0
        vz = 0.62 + 0.12 * ((arc * 7) % 3) / 2.0
        for bd in range(10):
            u = (bd / 10.0 + p + arc * 0.09) % 1.0
            rr = vr * 1.2 * u
            zz = zt + vz * u * 1.2 - 1.15 * (u * 1.2) ** 2 * 0.5 * 1.0
            rr += 0.0
            if zz < TIERS[1]["zw"] + 0.02:
                continue
            pos = rad * rr + np.array((0, 0, zz))
            drops.append((pos, 0.011 + 0.006 * (1 - u), 0.85 * (1 - 0.5 * u)))
            if bd % 3 == 0:
                drops.append((pos + np.array((0, 0, 0.02)), 0.045 + 0.04 * u, 0.12 * (1 - u)))
    for bd in range(14):                 # central plume
        u = (bd / 14.0 + p * 1.0) % 1.0
        zz = zt + 0.5 * (1 - (1 - u) ** 2)
        drops.append((np.array((0.012 * math.sin(7 * u), 0.012 * math.cos(5 * u), zz)), 0.014 * (1 - 0.6 * u), 0.8))
        drops.append((np.array((0, 0, zz)), 0.05 * (0.4 + u), 0.10 * (1 - u)))
    # particles as camera-facing quads
    for pos, rad_, al in drops:
        base = len(V)
        for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(pos + (CAM_R * sx + CAM_U * sy) * rad_)
            A.append(al)
        F.append((base, base + 1, base + 2, base + 3))
    ob = mesh_from("sheets", np.array(V), F, mats["spray"], attr=A)
    for pl in ob.data.polygons:
        pl.use_smooth = True
    objs.append(ob)
    return objs


# --------------------------------------------------------------------------------------------------------------
# Render and pack
# --------------------------------------------------------------------------------------------------------------
def shadow_sprite(scene, stone, tmp):
    TL = R.TO_LIGHT
    pts = R.corners(LO, HI)
    sh = []
    for (x, y, z) in pts:
        tt = z / max(TL.z, 1e-3)
        sh.append((x - TL.x * tt, y - TL.y * tt, 0.0))
    win = R.win_of(pts + sh)
    x0, y0 = (win[0] - 16) // 2 * 2, (win[1] - 16) // 2 * 2
    win = [x0, y0, (win[0] + win[2] + 16 - x0 + 1) // 2 * 2, (win[1] + win[3] + 16 - y0 + 1) // 2 * 2]
    scene.render.resolution_percentage = 50
    R.RIG["ground"].hide_render, R.RIG["bounce"].hide_render = False, True
    R.window(scene, win)
    R.set_mode(scene, "day", [], [])
    vl = scene.view_layers[0]
    vl.material_override = R.SH["white"]
    s0 = scene.cycles.samples
    scene.cycles.samples = 40
    for o in stone:
        o.visible_camera = False
    i1, _ = R.rnd(scene, tmp, seed=3, tag="sh1")
    for o in stone:
        o.hide_render = True
    i0, _ = R.rnd(scene, tmp, seed=3, tag="sh0")
    for o in stone:
        o.hide_render, o.visible_camera = False, True
    vl.material_override = None
    scene.cycles.samples = s0
    scene.render.resolution_percentage = 100
    R.RIG["ground"].hide_render, R.RIG["bounce"].hide_render = True, False
    half = [win[0] // 2, win[1] // 2, win[2] // 2, win[3] // 2]
    f0 = np.clip(R.lin(i1[..., :3]) / np.maximum(R.lin(i0[..., :3]), 1e-4), 0, 1)
    f0 = np.power(f0, 1 / 2.2)
    f = np.where(i0[..., 3:4] > 0.5, f0, 1.0)
    a = 1.0 - f.min(-1)
    a = R.feather(np.clip((a - 0.025) / 0.975, 0, 1), 6)
    a = np.where(a < 2 / 255, 0.0, a)
    rgb = np.where(a[..., None] > 0, 1.0 - (1.0 - f) / np.maximum(1.0 - f.min(-1, keepdims=True), 1e-6), 1.0)
    img = np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1).astype(np.float32)
    return R.trim(img, half, thr=1.5 / 255)


def pack(items, W=1400):
    """Shelf-pack [(name, img, anchor)] -> (page, {name: rect})."""
    items = sorted(items, key=lambda t: -t[1].shape[0])
    x = y = rowh = 0
    pos = {}
    for nm, im, _a in items:
        h, w = im.shape[:2]
        if x + w + 2 > W:
            x, y, rowh = 0, y + rowh + 2, 0
        pos[nm] = (x, y, w, h)
        x += w + 2
        rowh = max(rowh, h)
    page = np.zeros((y + rowh + 2, W, 4), np.float32)
    for nm, im, _a in items:
        px, py, w, h = pos[nm]
        page[py:py + h, px:px + w] = im
    return page, pos


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    os.makedirs(out, exist_ok=True)
    samples = int(opts.get("samples", 24))
    nf = int(opts.get("frames", NF))
    scene = R.setup(samples)
    scene.render.film_transparent = True
    tmp = os.path.join(out, "_t.png")
    T = {}
    t0 = time.time()
    stone = build_stone()
    T["build"] = round(time.time() - t0, 1)
    win = R.win_of(R.corners(LO, HI))
    # ---- stone sprite
    for o in stone:
        if o.type == "MESH" and o.name.startswith(("n", "Cube")):
            o.hide_render = True
    stone = [o for o in stone if not o.hide_render]
    R.RIG["bounce"].location.z = R.RIG["ground"].location.z = 0.0
    R.set_mode(scene, "day", [], [])
    R.RIG["ground"].hide_render, R.RIG["bounce"].hide_render = True, False
    R.window(scene, win)
    t0 = time.time()
    img, _ = R.rnd(scene, tmp, seed=7, tag="stone")
    T["stone"] = round(time.time() - t0, 1)
    st = R.trim(img, win)
    print("stone", st[0].shape, T, flush=True)
    t0 = time.time()
    sh = shadow_sprite(scene, stone, tmp)
    T["shadow"] = round(time.time() - t0, 1)
    # ---- water frames (stone as holdout)
    for o in stone:
        o.is_holdout = True
    mats = {"water": water_mat("water"), "spray": spray_mat("spray")}
    frames = []
    tw = []
    for k in range(nf):
        t0 = time.time()
        objs = water_frame(k, mats)
        R.window(scene, win)
        im, _ = R.rnd(scene, tmp, seed=11 + k, tag="w")
        tr = R.trim(im, win, thr=0.01)
        frames.append(tr)
        for o in objs:
            drop(o)
        tw.append(round(time.time() - t0, 1))
        print("water", k, tr[0].shape, tw[-1], flush=True)
    T["water"] = tw
    for o in stone:
        o.is_holdout = False
    # ---- pack (water frames tight; shadow premultiplied for a multiply blend in game)
    shp = sh[0].copy()
    shp[..., :3] = shp[..., :3] * shp[..., 3:4]      # premultiplied: Godot's MUL blend is dst * rgb + dst * (1 - a)
    items = [("stone", st[0], st[1]), ("shadow", shp, sh[1])] + [(f"w{k}", frames[k][0], frames[k][1]) for k in range(len(frames))]
    page, pos = pack(items)
    C.save_rgba(page, os.path.join(out, "fountain4.png"))
    pos = {k: [int(x) for x in v] for k, v in pos.items()}
    fix = lambda a: [int(a[0]), int(a[1])]  # noqa: E731
    st, sh = (st[0], fix(st[1])), (sh[0], fix(sh[1]))
    frames = [(f[0], fix(f[1])) for f in frames]
    js = {"scale": 2.0, "fps": 11, "frames": len(frames),
          "stone": {"rect": pos["stone"], "anchor": st[1]},
          "shadow": {"rect": pos["shadow"], "anchor": sh[1], "scale": 1.0, "blend": "multiply, premultiplied (CanvasItemMaterial BLEND_MODE_MUL)"},
          "water": [{"rect": pos[f"w{k}"], "anchor": frames[k][1]} for k in range(len(frames))],
          "footprint": [4, 4], "origin": "footprint centre at ground level"}
    json.dump(js, open(os.path.join(out, "fountain4.json"), "w"), indent=1)
    json.dump({"times": T, "page": list(page.shape[:2][::-1])}, open(os.path.join(out, "stats.json"), "w"))
    print("saved", page.shape, T, flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


main()
