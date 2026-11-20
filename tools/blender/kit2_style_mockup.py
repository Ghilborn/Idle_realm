"""Kit v2 style mock-up: the SAME small common-district house in 5 candidate styles (tier-1 stills).

  blender -b --python tools/blender/kit2_style_mockup.py -- --style=1..5 [--half=left|right] [--scale=1|2]
  blender -b --python tools/blender/kit2_style_mockup.py -- --montage      (styles_montage.png + seam_test.png + sizes)

Styles: 1 voxel chunky 1x (voxel = 3 sheet px), 2 voxel 2x (rendered at 2x display size), 3 smooth painterly,
4 pixel-art post-process of 3 (palette, no AA, 1 px outline), 5 cel/toon with inverted-hull ink outlines.
Order: run 3 (whole, left, right) before 4; 5 stands alone. --half renders a kit-piece-like half (cut by
the screen-vertical plane x+y=0) for the seam test. Output: build/mockups/kit2/.
"""
import math
import os
import sys
import time

import bmesh
import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

OUT = "A:/IdleRealm/build/mockups/kit2"
W, H, BASE = 320, 330, 80  # game-size canvas; world origin at (W/2, H-BASE)

# --- house dimensions (world units; 1 unit = 45.25 px along a grid axis, 39.2 px vertically) ---
ZR, HW, RISE = 3.9, 1.45, 1.8      # ridge height, roof half-width, rise
SL = RISE / HW
T = 0.22                            # roof thickness (vertical), also the gap the wall stops below it
PLINTH = 0.22


def Hs(y):
    return ZR - np.abs(y) * SL


# =====================================================================================================
# Voxel field
# =====================================================================================================
def lin(c):
    return np.power(np.clip(np.asarray(c, dtype=np.float32), 0, 1), 2.2)


def hsh(a, b=0.0):
    return np.modf(np.sin(a * 12.9898 + b * 78.233) * 43758.5453)[0] % 1.0


def build_field(v, half, detail=1.0):
    xs = np.arange(-2.3, 2.3, v, dtype=np.float32) + v / 2
    ys = np.arange(-2.3, 1.7, v, dtype=np.float32) + v / 2
    zs = np.arange(0, 4.7, v, dtype=np.float32) + v / 2
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    occ = np.zeros(X.shape, bool)
    col = np.zeros(X.shape + (3,), np.float32)
    em = np.zeros(X.shape, np.float32)
    mw = max(0.026, v * 0.55)  # thinnest line we draw

    def put(mask, rgb, e=0.0):
        nonlocal occ
        occ |= mask
        col[mask] = rgb[mask] if isinstance(rgb, np.ndarray) and rgb.ndim == 4 else rgb
        em[mask] = e

    def varc(base, amt, key):
        n = (hsh(key) - 0.5) * 2 * amt
        return np.clip(np.asarray(base, np.float32)[None] * (1 + n[:, None]), 0, 1)

    def pc(mask, base, amt, key, e=0.0):
        """paint with per-voxel varied colour"""
        k = key[mask]
        c = varc(base, amt, k)
        occ[mask] = True
        col[mask] = c
        em[mask] = e

    def ab(a):
        return np.abs(a)

    vx = np.floor(X / v)
    vy = np.floor(Y / v)
    vz = np.floor(Z / v)
    voxkey = vx * 1.37 + vy * 3.11 + vz * 5.73
    # plinth
    pl = (ab(X) <= 1.62) & (ab(Y) <= 1.1) & (Z < PLINTH)
    row = np.floor(Z / 0.11)
    u = X + Y + (row % 2) * 0.17
    sid = np.floor(u / 0.34) + row * 17
    bl = hsh(sid)
    base = 0.5 + 0.3 * bl
    mortar = (np.abs(((u / 0.34) % 1) - 0.0) < (0.05 / 0.34)) | (((Z / 0.11) % 1) < 0.12)
    stone = np.stack([base * 0.74, base * 0.70, base * 0.62], -1) * np.where(mortar, 0.6, 1.0)[..., None]
    stone *= (1 + (hsh(voxkey) - 0.5) * 0.12)[..., None]
    occ[pl] = True
    col[pl] = stone[pl]
    # walls (plaster) incl. gable triangles
    wall = (ab(X) <= 1.5) & (ab(Y) <= 1.0) & (Z >= PLINTH) & (Z <= Hs(Y) - T)
    pc(wall, (0.86, 0.79, 0.64), 0.05, voxkey)
    blot = hsh(np.floor(X / 0.3) + np.floor(Z / 0.3) * 9 + np.floor(Y / 0.3) * 4)
    col[wall] *= (0.93 + 0.1 * blot[wall])[:, None]
    ztop = Hs(1.0) - T
    timber = np.array((0.30, 0.18, 0.10), np.float32)
    # frame on -y face (y in [-1.07,-1.0]) and +x face
    fy = (Y < -1.0) & (Y >= -1.07) & (ab(X) <= 1.57) & (Z >= PLINTH) & (Z <= ztop + 0.02)
    posts = np.zeros_like(fy)
    for px in (-1.5, -0.5, 0.5, 1.5):
        posts |= ab(X - px) < 0.07
    rails = (Z < 0.34) | (ab(Z - 1.2) < 0.05) | (Z > ztop - 0.12)
    br = np.zeros_like(fy)
    for sgn in (-1, 1):  # end-bay braces: from low outer corner up toward the middle
        x0 = sgn * 1.45
        dx, dz = -sgn * 0.9, 0.85
        d = np.abs((X - x0) * dz - (Z - 0.34) * dx) / math.hypot(dx, dz)
        t = ((X - x0) * dx + (Z - 0.34) * dz) / (dx * dx + dz * dz)
        br |= (d < 0.045) & (t > 0) & (t < 1)
    pc(fy & (posts | rails | br), timber, 0.18, voxkey)
    if detail >= 1.5:  # timber pegs on the posts and braces
        pg = fy & posts & (np.abs(((Z - 0.5) % 0.42) - 0.0) < max(mw, 0.035)) & (Y < -1.04)
        col[pg] = (0.1, 0.07, 0.05)
    fx = (X > 1.5) & (X <= 1.57) & (ab(Y) <= 1.07) & (Z >= PLINTH) & (Z <= Hs(Y) - T + 0.02)
    posts = np.zeros_like(fx)
    for py in (-1.0, 0.0, 1.0):
        posts |= ab(Y - py) < 0.07
    rails = (Z < 0.34) | (ab(Z - 1.2) < 0.05) | (ab(Z - ztop) < 0.06)
    pc(fx & (posts | rails), timber, 0.18, voxkey)
    # windows (-y bays 1 and 3, +x gable)
    glowc = np.array((1.0, 0.74, 0.32), np.float32)
    dark = np.array((0.12, 0.09, 0.07), np.float32)

    def window_y(xc, z0, z1):
        ring = (Y < -1.0) & (Y >= -1.07) & (ab(X - xc) <= 0.25) & (Z >= z0 - 0.07) & (Z <= z1 + 0.07)
        pc(ring, np.array((0.36, 0.22, 0.12), np.float32), 0.15, voxkey)
        gl = (Y >= -1.07) & (Y < -0.95) & (ab(X - xc) <= 0.18) & (Z >= z0) & (Z <= z1)
        occ[gl] = True
        col[gl] = glowc * (0.85 + 0.3 * hsh(vz[gl]))[:, None]
        em[gl] = 1.0
        mu = gl & ((ab(X - xc) < mw) | (ab(Z - (z0 + z1) / 2) < mw))
        col[mu] = dark
        em[mu] = 0.0
        if detail >= 2:  # finer mullions: 3x4 panes
            mu2 = gl & ((ab(X - xc - 0.09) < mw * 0.8) | (ab(X - xc + 0.09) < mw * 0.8) |
                        (ab(Z - z0 - 0.23) < mw * 0.8) | (ab(Z - z0 - 0.47) < mw * 0.8))
            col[mu2] = dark
            em[mu2] = 0.0

    window_y(-1.0, 1.05, 1.75)
    window_y(1.0, 1.05, 1.75)
    ring = (X > 1.5) & (X <= 1.57) & (ab(Y) <= 0.25) & (Z >= 0.98) & (Z <= 1.82)
    pc(ring, np.array((0.36, 0.22, 0.12), np.float32), 0.15, voxkey)
    gl = (X > 1.47) & (X <= 1.57) & (ab(Y) <= 0.18) & (Z >= 1.05) & (Z <= 1.75)
    occ[gl] = True
    col[gl] = glowc
    em[gl] = 1.0
    mu = gl & ((ab(Y) < mw) | (ab(Z - 1.4) < mw))
    col[mu] = dark
    em[mu] = 0.0
    # door
    door = (ab(X) <= 0.3) & (Y < -0.95) & (Y >= -1.07) & (Z >= PLINTH) & (Z <= 2.12)
    pl_c = np.stack([0.42 + 0.0 * X, 0.26 + 0.0 * X, 0.13 + 0.0 * X], -1)
    pc(door, np.array((0.42, 0.26, 0.13), np.float32), 0.1, np.floor(X / 0.1) * 3.7 + hsh(vz) * 0.3)
    col[door & (np.abs(((X / 0.1) % 1) - 0.0) < 0.08)] *= 0.55
    hnd = door & (ab(X - 0.2) < 0.04) & (ab(Z - 1.0) < 0.05)
    col[hnd] = (0.8, 0.7, 0.3)
    jamb = (Y < -1.0) & (Y >= -1.08) & (((ab(X) > 0.3) & (ab(X) <= 0.4) & (Z <= 2.24)) |
                                        ((ab(X) <= 0.4) & (Z > 2.12) & (Z <= 2.24))) & (Z >= PLINTH)
    pc(jamb, timber, 0.15, voxkey)
    stp = (ab(X) <= 0.45) & (Y < -1.1) & (Y >= -1.3) & (Z < 0.12)
    pc(stp, np.array((0.5, 0.47, 0.42), np.float32), 0.12, voxkey)
    # flower box under left window
    fb = (ab(X + 1.0) <= 0.3) & (Y < -1.0) & (Y >= -1.24) & (Z >= 0.8) & (Z < 0.96)
    pc(fb, np.array((0.40, 0.24, 0.12), np.float32), 0.12, voxkey)
    pl2 = (ab(X + 1.0) <= 0.28) & (Y < -1.02) & (Y >= -1.22) & (Z >= 0.96) & (Z < 1.12 + 0.05 * hsh(vx + vy))
    hh = hsh(vx * 2.3 + vy * 1.1)
    gc = np.where((hh > 0.78)[..., None], np.array((0.85, 0.2, 0.22), np.float32),
                  np.array((0.22, 0.5, 0.2), np.float32) * (0.8 + 0.4 * hsh(voxkey))[..., None])
    occ[pl2] = True
    col[pl2] = gc[pl2]
    # roof (clay tiles)
    d = ab(Y) * math.sqrt(1 + SL * SL)
    rrow = np.floor(d / 0.2)
    uu = X + (rrow % 2) * 0.14
    tid = np.floor(uu / 0.28)
    hv = hsh(tid * 1.7 + rrow * 0.37, (Y > 0) * 5.0)
    roofc = np.stack([0.62 + 0.0 * hv, 0.23 + 0.0 * hv, 0.13 + 0.0 * hv], -1)
    roofc = np.where((hv > 0.82)[..., None], np.array((0.80, 0.37, 0.16), np.float32), roofc)
    roofc = np.where((hv < 0.14)[..., None], np.array((0.42, 0.20, 0.15), np.float32), roofc)
    light = 0.82 + 0.35 * hv
    edge = ((d / 0.2) % 1) > 0.78
    roofc = roofc * (light * np.where(edge, 0.72, 1.0))[..., None]
    if detail >= 1.5:  # shingle joints: dark gaps between rows and tiles
        gp = (((d / 0.2) % 1) < 0.07) | (((uu / 0.28) % 1) < 0.045)
        roofc = roofc * np.where(gp, 0.62, 1.0)[..., None]
    roofm = (ab(X) <= 1.9) & (ab(Y) <= HW) & (Z <= Hs(Y)) & (Z >= Hs(Y) - T)
    occ[roofm] = True
    col[roofm] = roofc[roofm]
    em[roofm] = 0
    barge = roofm & (ab(X) > 1.84)
    pc(barge, np.array((0.28, 0.16, 0.09), np.float32), 0.1, voxkey)
    ridge = (ab(Y) <= 0.13) & (ab(X) <= 1.95) & (Z <= ZR + 0.07) & (Z >= Hs(Y) - T)
    pc(ridge, np.array((0.5, 0.18, 0.11), np.float32), 0.15, voxkey)
    # dormer (front gable, over the door)
    ZD = 3.05
    dbody = (ab(X) <= 0.38) & (Y >= -1.2) & (Y <= -0.5) & (Z >= Hs(Y) - T) & (Z <= ZD)
    pc(dbody, (0.86, 0.79, 0.64), 0.05, voxkey)
    Hd = ZD + 0.38 - ab(X) * (0.38 / 0.48)
    dgab = (ab(X) <= 0.38) & (Y >= -1.2) & (Y <= -0.5) & (Z > ZD) & (Z <= Hd - T)
    pc(dgab, (0.86, 0.79, 0.64), 0.05, voxkey)
    dtim = (Y >= -1.27) & (Y < -1.2) & (ab(X) <= 0.43) & (((ab(X) > 0.33) & (Z <= ZD)) | (ab(Z - ZD) < 0.04))
    dtim &= (Z >= Hs(Y) - T)
    pc(dtim, timber, 0.15, voxkey)
    dw = (Y >= -1.27) & (Y < -1.1) & (ab(X) <= 0.17) & (Z >= ZD - 0.5) & (Z <= ZD - 0.1)
    occ[dw] = True
    col[dw] = glowc
    em[dw] = 1.0
    dmu = dw & ((ab(X) < mw) | (ab(Z - (ZD - 0.3)) < mw))
    col[dmu] = dark
    em[dmu] = 0.0
    droof = (ab(X) <= 0.48) & (Y >= -1.32) & (Y <= -0.4) & (Z <= Hd) & (Z >= Hd - T)
    dd = ab(X) * 1.28
    dtile = np.floor((dd) / 0.2)
    dh = hsh(np.floor((Y + (dtile % 2) * 0.14) / 0.28) * 1.9 + dtile * 0.7, 9.0)
    dc = np.stack([0.62 + 0 * dh, 0.23 + 0 * dh, 0.13 + 0 * dh], -1) * (0.82 + 0.35 * dh)[..., None]
    dc = np.where((dh > 0.82)[..., None], np.array((0.8, 0.37, 0.16), np.float32) * 0.9, dc)
    occ[droof] = True
    col[droof] = dc[droof]
    em[droof] = 0
    # chimney
    ch = (ab(X + 1.0) <= 0.2) & (Y >= 0.15) & (Y <= 0.5) & (Z >= Hs(Y) - T) & (Z <= 4.5)
    crow = np.floor(Z / 0.12)
    pc(ch, np.array((0.55, 0.52, 0.47), np.float32), 0.14, hsh(np.floor((X + Y + (crow % 2) * 0.1) / 0.2), crow))
    cap = (ab(X + 1.0) <= 0.25) & (Y >= 0.1) & (Y <= 0.55) & (Z > 4.5) & (Z <= 4.6)
    pc(cap, np.array((0.36, 0.34, 0.31), np.float32), 0.1, voxkey)
    hole = (ab(X + 1.0) <= 0.12) & (Y >= 0.22) & (Y <= 0.42) & (Z > 4.55) & (Z <= 4.6)
    col[hole] = (0.06, 0.05, 0.05)
    # barrels
    for bx, by, r0, hh_ in ((1.15, -1.4, 0.2, 0.52), (1.62, -1.45, 0.17, 0.42)):
        rr = r0 + 0.03 * np.sin(np.pi * np.clip(Z / hh_, 0, 1))
        bm = (np.hypot(X - bx, Y - by) <= rr) & (Z >= 0.04) & (Z <= hh_)
        stave = np.floor(np.arctan2(Y - by, X - bx) * 5.0)
        pc(bm, np.array((0.5, 0.33, 0.17), np.float32), 0.14, stave * 3.1 + hsh(vz) * 0.4)
        hoop = bm & ((ab(Z - hh_ * 0.2) < 0.025) | (ab(Z - hh_ * 0.8) < 0.025))
        col[hoop] = (0.17, 0.15, 0.14)
        top = bm & (Z > hh_ - v * 1.2)
        col[top] = (0.36, 0.24, 0.12)
    # cobble apron
    ap = (ab(X) <= 1.9) & (Y >= -2.1) & (Y < -1.1) & (Z < 0.05)
    cx = np.floor(X / 0.2)
    cy = np.floor((Y + (cx % 2) * 0.1) / 0.2)
    cg = hsh(cx * 1.9, cy * 0.77)
    cobc = np.stack([0.50 + 0 * cg, 0.47 + 0 * cg, 0.42 + 0 * cg], -1) * (0.7 + 0.5 * cg)[..., None]
    gap = (((X / 0.2) % 1) < 0.1) | ((((Y + (cx % 2) * 0.1) / 0.2) % 1) < 0.1)
    cobc *= np.where(gap, 0.55, 1.0)[..., None]
    occ[ap & ~occ] = True
    sel = ap & (col.sum(-1) == 0)
    col[sel] = cobc[sel]
    if half:
        keep = (X + Y) < 0 if half == "left" else (X + Y) >= 0
        occ &= keep
    return occ, col, em, v


def voxel_mesh(occ, col, em, v):
    xs0, ys0, zs0 = -2.3, -2.3, 0.0
    quads, cols, ems = [], [], []
    shape = occ.shape
    pad = np.pad(occ, 1)
    # (axis, sign, corner offsets of the quad on the face)
    faces = []
    for ax in range(3):
        for sg in (-1, 1):
            nb = np.roll(pad, -sg, axis=ax)[1:-1, 1:-1, 1:-1]
            if ax == 2 and sg == -1:
                continue
            e = occ & ~nb
            idx = np.argwhere(e)
            if not len(idx):
                continue
            c = (idx + 0.5) * v + np.array((xs0, ys0, zs0))
            o = [0, 1, 2]
            o.remove(ax)
            a, b = o
            q = np.zeros((len(idx), 4, 3), np.float32)
            for k, (da, db) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
                q[:, k] = c
                q[:, k, ax] += sg * v / 2
                q[:, k, a] += da * v / 2
                q[:, k, b] += db * v / 2
            if (sg > 0) != (ax == 1):  # keep winding outward-ish (normals are recomputed anyway)
                q = q[:, ::-1]
            quads.append(q)
            cols.append(col[tuple(idx.T)])
            ems.append(em[tuple(idx.T)])
    q = np.concatenate(quads)
    cl = np.concatenate(cols)
    ee = np.concatenate(ems)
    n = len(q)
    mesh = bpy.data.meshes.new("house")
    mesh.vertices.add(4 * n)
    mesh.vertices.foreach_set("co", q.reshape(-1))
    mesh.loops.add(4 * n)
    mesh.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
    mesh.polygons.add(n)
    mesh.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * 4)
    mesh.update()
    ca = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    lc = np.repeat(lin(cl), 4, axis=0)
    ca.data.foreach_set("color", np.concatenate([lc, np.ones((4 * n, 1), np.float32)], 1).reshape(-1))
    ea = mesh.attributes.new("Em", "FLOAT", "CORNER")
    ea.data.foreach_set("value", np.repeat(ee, 4))
    ob = bpy.data.objects.new("house", mesh)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("vox")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    a1 = nt.nodes.new("ShaderNodeAttribute")
    a1.attribute_name = "Col"
    a2 = nt.nodes.new("ShaderNodeAttribute")
    a2.attribute_name = "Em"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 3.0
    bs.inputs["Roughness"].default_value = 0.9
    nt.links.new(a1.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(a1.outputs["Color"], bs.inputs["Emission Color"])
    nt.links.new(a2.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs[0], bs.inputs["Emission Strength"])
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    ob.data.materials.append(mat)
    return ob


# =====================================================================================================
# Smooth model (styles 3, 4, 5)
# =====================================================================================================
def tex_mat(name, kind, c1, c2, toon=False, scale=1.0, bump=0.3):
    c1, c2 = lin(c1).tolist(), lin(c2).tolist()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Roughness"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 7.0 / scale
    nz.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    colsock = None
    bumpsock = nz.outputs["Fac"]
    if kind in ("tiles", "stone", "cobble"):
        br = nt.nodes.new("ShaderNodeTexBrick")
        w, h_, mw_ = {"tiles": (0.28, 0.2, 0.012), "stone": (0.34, 0.14, 0.02), "cobble": (0.2, 0.2, 0.025)}[kind]
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value = w
        br.inputs["Row Height"].default_value = h_
        br.inputs["Mortar Size"].default_value = mw_
        br.inputs["Mortar Smooth"].default_value = 0.0 if toon else 0.2
        br.inputs["Bias"].default_value = 0.0
        br.offset = 0.5
        br.inputs["Color1"].default_value = (*c1, 1)
        br.inputs["Color2"].default_value = (*c2, 1)
        br.inputs["Mortar"].default_value = (*[x * 0.4 for x in c1], 1)
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
        colsock = br.outputs["Color"]
        bumpsock = br.outputs["Fac"]
        # painterly variation over the tile colours
        if not toon:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.5
            g = nt.nodes.new("ShaderNodeValToRGB")
            g.color_ramp.elements[0].color = (0.65, 0.6, 0.55, 1)
            g.color_ramp.elements[1].color = (1.1, 1.05, 1.0, 1)
            nt.links.new(nz.outputs["Fac"], g.inputs["Fac"])
            nt.links.new(br.outputs["Color"], mix.inputs["A"])
            nt.links.new(g.outputs["Color"], mix.inputs["B"])
            colsock = mix.outputs["Result"]
    elif kind == "planks":
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.inputs["Scale"].default_value = 9.0
        wv.inputs["Distortion"].default_value = 2.0
        wv.wave_profile = "SAW"
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
        colsock = ramp.outputs["Color"]
        bumpsock = wv.outputs["Fac"]
    else:  # plaster, timber, flat variants
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        colsock = ramp.outputs["Color"]
    nt.links.new(colsock, bs.inputs["Base Color"])
    if bump > 0 and not toon:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(bumpsock, bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return m


def glow_mat():
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*lin((1.0, 0.72, 0.3)).tolist(), 1)
    em.inputs["Strength"].default_value = 3.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def ink_mat():
    """Inverted-hull ink: only back faces show, black."""
    m = bpy.data.materials.new("ink")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    g = nt.nodes.new("ShaderNodeNewGeometry")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.03, 0.02, 0.02, 1)
    em.inputs["Strength"].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g.outputs["Backfacing"], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])  # hull faces turned toward the camera (near side): clear
    nt.links.new(em.outputs[0], mx.inputs[2])  # hull faces turned away (far side, peeking out around the model): ink
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def clear_mat():
    m = bpy.data.materials.new("clear")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(tr.outputs[0], out.inputs["Surface"])
    return m


class Smooth:
    def __init__(self, toon, half):
        self.toon = toon
        self.half = half
        self.objs = []
        t = toon
        self.m = dict(
            stone=tex_mat("stone", "stone", (0.52, 0.49, 0.43), (0.66, 0.62, 0.55), t, bump=0.5),
            plaster=tex_mat("plaster", "plaster", (0.80, 0.73, 0.58), (0.90, 0.84, 0.70), t, bump=0.15),
            timber=tex_mat("timber", "planks", (0.20, 0.11, 0.06), (0.36, 0.21, 0.11), t, bump=0.2),
            door=tex_mat("door", "planks", (0.34, 0.20, 0.10), (0.5, 0.32, 0.16), t, bump=0.3),
            tiles=tex_mat("tiles", "tiles", (0.62, 0.22, 0.12), (0.80, 0.37, 0.16), t, bump=0.9),
            cobble=tex_mat("cobble", "cobble", (0.42, 0.40, 0.36), (0.62, 0.58, 0.52), t, bump=0.6),
            barrel=tex_mat("barrel", "planks", (0.42, 0.27, 0.14), (0.6, 0.4, 0.2), t, bump=0.2),
            hoop=tex_mat("hoop", "plaster", (0.14, 0.13, 0.12), (0.2, 0.18, 0.17), t, bump=0),
            green=tex_mat("green", "plaster", (0.18, 0.44, 0.16), (0.3, 0.58, 0.22), t, bump=0),
            red=tex_mat("red", "plaster", (0.8, 0.18, 0.2), (0.9, 0.3, 0.25), t, bump=0),
            glass=glow_mat(),
            ink=ink_mat(),
        )
        self.cutter = None
        if half:
            n = 1 if half == "right" else -1
            bpy.ops.mesh.primitive_cube_add(size=1)
            c = bpy.context.active_object
            c.scale = (10, 10, 24)
            c.rotation_euler = (0, 0, math.radians(45))
            c.location = (n * 5 * 0.7071, n * 5 * 0.7071, 2)
            c.hide_render = True
            c.display_type = "WIRE"
            self.cutter = c

    def finish(self, ob, mat, bevel):
        ob.data.materials.append(self.m[mat])
        for p in ob.data.polygons:
            p.use_smooth = False
        if bevel > 0:
            bm = ob.modifiers.new("bev", "BEVEL")
            bm.width = bevel
            bm.segments = 2 if not self.toon else 1
            bm.limit_method = "ANGLE"
        if self.cutter:
            bo = ob.modifiers.new("cut", "BOOLEAN")
            bo.operation = "INTERSECT"
            bo.solver = "EXACT"
            bo.object = self.cutter
        if self.toon:  # ink: a separate hull object, seen by the camera only (so it never shades or shadows anything)
            hull = ob.copy()
            hull.data = ob.data.copy()
            hull.data.materials.clear()
            hull.data.materials.append(self.m["ink"])
            bpy.context.scene.collection.objects.link(hull)
            so = hull.modifiers.new("hull", "DISPLACE")  # grow along the normals; back faces then show as the outline
            so.direction = "NORMAL"
            so.strength = 0.026
            so.mid_level = 0.0
            for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
                setattr(hull, attr, False)
        self.objs.append(ob)
        return ob

    def mesh_obj(self, name, verts, faces):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def box(self, name, center, size, mat, rot=(0, 0, 0), bevel=0.02):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        rm = mathutils.Euler(rot).to_matrix().to_4x4()
        for v in bm.verts:
            v.co = rm @ mathutils.Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
            v.co += mathutils.Vector(center)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return self.finish(ob, mat, bevel)

    def cyl(self, name, center, r, depth, mat, seg=16, bevel=0.012):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth)
        for v in bm.verts:
            v.co += mathutils.Vector(center)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return self.finish(ob, mat, bevel)

    def sphere(self, name, center, r, mat):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        for v in bm.verts:
            v.co += mathutils.Vector(center)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return self.finish(ob, mat, 0)

    def prism_yz(self, name, pts, x0, x1, mat):
        n = len(pts)
        v = [(x0, y, z) for y, z in pts] + [(x1, y, z) for y, z in pts]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return self.finish(self.mesh_obj(name, v, f), mat, 0.012)

    def prism_xz(self, name, pts, y0, y1, mat):
        n = len(pts)
        v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return self.finish(self.mesh_obj(name, v, f), mat, 0.012)

    def build(self):
        B = self.box
        wallz = Hs(1.0) - T
        B("plinth", (0, 0, PLINTH / 2), (3.24, 2.2, PLINTH), "stone", bevel=0.03)
        B("apron", (0, -1.6, 0.02), (3.8, 1.0, 0.04), "cobble", bevel=0.012)
        B("step", (0, -1.2, 0.06), (0.9, 0.2, 0.12), "stone", bevel=0.02)
        self.prism_yz("wall", [(-1, PLINTH), (1, PLINTH), (1, wallz), (0, ZR - T), (-1, wallz)], -1.5, 1.5, "plaster")
        # timber frame, -y face
        zc = (PLINTH + wallz) / 2
        zl = wallz - PLINTH
        for px in (-1.5, -0.5, 0.5, 1.5):
            B("post", (px, -1.035, zc), (0.14, 0.07, zl), "timber", bevel=0.012)
        for zr_, th in ((0.28, 0.12), (1.2, 0.1), (wallz - 0.06, 0.12)):
            B("rail", (0, -1.035, zr_), (3.14, 0.07, th), "timber", bevel=0.012)
        for sgn in (-1, 1):
            dx, dz = 0.9, 0.85
            ang = math.atan2(dz, dx)
            B("brace", (sgn * 1.0, -1.035, 0.34 + dz / 2), (math.hypot(dx, dz), 0.06, 0.09), "timber",
              rot=(0, -ang * -sgn * -1 if False else (-ang if sgn < 0 else ang), 0), bevel=0.01)
        # +x face
        for py in (-1.0, 0.0, 1.0):
            B("post", (1.535, py, zc), (0.07, 0.14, zl), "timber", bevel=0.012)
        B("post", (1.535, 0, (wallz + ZR - T) / 2), (0.07, 0.14, ZR - T - wallz), "timber", bevel=0.012)
        for zr_, th in ((0.28, 0.12), (1.2, 0.1), (wallz, 0.1)):
            B("rail", (1.535, 0, zr_), (0.07, 2.14, th), "timber", bevel=0.012)
        # door
        B("door", (0, -1.0, (PLINTH + 2.12) / 2), (0.6, 0.07, 2.12 - PLINTH), "door", bevel=0.015)
        B("lintel", (0, -1.04, 2.18), (0.9, 0.09, 0.12), "timber", bevel=0.012)
        for sx in (-0.35, 0.35):
            B("jamb", (sx, -1.04, 1.2), (0.1, 0.09, 2.0), "timber", bevel=0.012)
        self.sphere("knob", (0.2, -1.05, 1.0), 0.03, "hoop")
        # windows

        def win_y(xc):
            B("glass", (xc, -1.0, 1.4), (0.36, 0.04, 0.7), "glass", bevel=0)
            for dz, (sx, sz) in ((0.38, (0.52, 0.07)), (-0.38, (0.52, 0.07))):
                B("wf", (xc, -1.04, 1.4 + dz), (sx, 0.07, sz), "timber", bevel=0.01)
            for dx in (-0.25, 0.25):
                B("wf", (xc + dx, -1.04, 1.4), (0.07, 0.07, 0.76), "timber", bevel=0.01)
            B("mu", (xc, -1.045, 1.4), (0.03, 0.04, 0.7), "hoop", bevel=0)
            B("mu", (xc, -1.045, 1.4), (0.36, 0.04, 0.03), "hoop", bevel=0)

        win_y(-1.0)
        win_y(1.0)
        B("glass", (1.5, 0, 1.4), (0.04, 0.36, 0.7), "glass", bevel=0)
        for dz in (0.38, -0.38):
            B("wf", (1.54, 0, 1.4 + dz), (0.07, 0.52, 0.07), "timber", bevel=0.01)
        for dy in (-0.25, 0.25):
            B("wf", (1.54, dy, 1.4), (0.07, 0.07, 0.76), "timber", bevel=0.01)
        B("mu", (1.545, 0, 1.4), (0.04, 0.03, 0.7), "hoop", bevel=0)
        B("mu", (1.545, 0, 1.4), (0.04, 0.36, 0.03), "hoop", bevel=0)
        # flower box
        B("fbox", (-1.0, -1.12, 0.88), (0.6, 0.24, 0.16), "timber", bevel=0.015)
        rng = np.random.RandomState(4)
        for i in range(9):
            self.sphere("bush", (-1.0 + (i - 4) * 0.065, -1.12 + rng.uniform(-0.05, 0.05), 1.0 + rng.uniform(0, 0.06)),
                        0.07, "red" if i % 4 == 2 else "green")
        # roof slabs
        phi = math.atan2(RISE, HW)
        L = math.hypot(HW, RISE) + 0.12
        th = 0.12
        for sgn in (-1, 1):
            nrm = mathutils.Vector((0, sgn * RISE, HW)).normalized()
            mid = mathutils.Vector((0, sgn * HW / 2, ZR - RISE / 2)) - nrm * th / 2
            B("roof", tuple(mid), (3.8, L, th), "tiles", rot=(sgn * -1 * -phi if False else (phi if sgn < 0 else -phi), 0, 0),
              bevel=0.025)
        B("ridge", (0, 0, ZR + 0.01), (3.9, 0.2, 0.14), "tiles", rot=(math.radians(45), 0, 0), bevel=0.02)
        for sgn in (-1, 1):
            B("barge", (sgn * 1.91, 0, ZR - RISE / 2 - 0.1), (0.05, 0.1, 0.1), "timber", bevel=0)
        # dormer
        ZD = 3.05
        B("dbody", (0, -0.85, (2.3 + ZD) / 2), (0.76, 0.7, ZD - 2.3), "plaster", bevel=0.012)
        self.prism_xz("dgable", [(-0.38, ZD - 0.02), (0.38, ZD - 0.02), (0.0, ZD + 0.34 - T * 0.45)], -1.2, -0.5, "plaster")
        B("dglass", (0, -1.2, ZD - 0.3), (0.34, 0.04, 0.4), "glass", bevel=0)
        for dx in (-0.2, 0.2):
            B("dfr", (dx, -1.23, ZD - 0.3), (0.06, 0.06, 0.46), "timber", bevel=0.01)
        B("dfr", (0, -1.23, ZD - 0.08), (0.46, 0.06, 0.06), "timber", bevel=0.01)
        B("dfr", (0, -1.23, ZD - 0.52), (0.46, 0.06, 0.06), "timber", bevel=0.01)
        dphi = math.atan2(0.38, 0.48)
        DL = math.hypot(0.48, 0.38) + 0.08
        for sgn in (-1, 1):
            nrm = mathutils.Vector((sgn * 0.38, 0, 0.48)).normalized()
            mid = mathutils.Vector((sgn * 0.24, -0.86, ZD + 0.19)) - nrm * 0.045
            B("droof", tuple(mid), (DL, 0.95, 0.09), "tiles", rot=(0, (-dphi if sgn < 0 else dphi), 0), bevel=0.02)
        # chimney
        B("chim", (-1.0, 0.32, (3.0 + 4.5) / 2), (0.4, 0.35, 1.5), "stone", bevel=0.02)
        B("ccap", (-1.0, 0.32, 4.55), (0.5, 0.45, 0.1), "stone", bevel=0.02)
        # barrels
        for bx, by, r0, hh_ in ((1.15, -1.4, 0.2, 0.52), (1.62, -1.45, 0.17, 0.42)):
            self.cyl("barrel", (bx, by, hh_ / 2 + 0.04), r0, hh_, "barrel", seg=14)
            for f in (0.2, 0.8):
                self.cyl("hoop", (bx, by, 0.04 + hh_ * f), r0 + 0.012, 0.05, "hoop", seg=14, bevel=0)


# =====================================================================================================
# Post-processing
# =====================================================================================================
def kmeans_palette(px, k=28, seed=3):
    a = px[..., 3] > 0.5
    pts = px[a][:, :3]
    rs = np.random.RandomState(seed)
    samp = pts[rs.choice(len(pts), min(len(pts), 6000), replace=False)]
    cen = samp[rs.choice(len(samp), k, replace=False)].copy()
    for _ in range(10):
        d = ((samp[:, None] - cen[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for i in range(k):
            sel = samp[lab == i]
            if len(sel):
                cen[i] = sel.mean(0)
    return cen


def pixelise(raw2x, pal):
    """nearest-sample 2x render to game size, hard alpha, palette, 1 px outline outside the silhouette"""
    px = raw2x[::2, ::2].copy()
    a = px[..., 3] > 0.5
    rgb = px[..., :3]
    d = ((rgb[:, :, None] - pal[None, None]) ** 2).sum(-1)
    q = pal[d.argmin(-1)]
    out = np.zeros_like(px)
    out[..., :3] = np.where(a[..., None], q, 0)
    out[..., 3] = a.astype(np.float32)
    n = np.zeros_like(a)
    n[1:] |= a[:-1]
    n[:-1] |= a[1:]
    n[:, 1:] |= a[:, :-1]
    n[:, :-1] |= a[:, 1:]
    ol = n & ~a
    out[ol, :3] = (0.09, 0.06, 0.06)
    out[ol, 3] = 1.0
    return out


def toonify(px2x):
    """posterise brightness into 4 bands, then average 2x down (keeps the ink lines anti-aliased)"""
    rgb = px2x[..., :3]
    lum = rgb @ np.array((0.3, 0.55, 0.15), np.float32)
    bands = np.array((0.0, 0.22, 0.42, 0.66, 0.9), np.float32)
    idx = np.clip(np.searchsorted(bands, lum) - 1, 0, 3)
    tgt = np.array((0.16, 0.36, 0.6, 0.85), np.float32)[idx]
    glow = rgb.max(-1) > 0.97
    k = np.where(lum > 1e-4, tgt / np.maximum(lum, 1e-4), 1.0)
    k = np.minimum(k, 8.0)
    o = px2x.copy()
    o[..., :3] = np.where(glow[..., None], rgb, np.clip(rgb * k[..., None], 0, 1))
    o[..., :3] = np.power(o[..., :3], 1.0 / 1.0)
    return C.downsample(o, 2)


# =====================================================================================================
# Tiny bitmap font + montage
# =====================================================================================================
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110", "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001", "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100", "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 01010 01010 00100", "X": "10001 01010 00100 00100 00100 01010 10001",
    "W": "10001 10001 10001 10101 10101 11011 10001", "G": "01110 10001 10000 10111 10001 10001 01110",
    "B": "11110 10001 10001 11110 10001 10001 11110", "K": "10001 10010 10100 11000 10100 10010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
    "J": "00111 00010 00010 00010 00010 10010 01100", "Q": "01110 10001 10001 10001 10101 10010 01101",
    "1": "00100 01100 00100 00100 00100 00100 01110", "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110", "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110", "0": "01110 10001 10011 10101 11001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000", "+": "00000 00100 00100 11111 00100 00100 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000", "X ": "",
}


def text(img, s, x, y, sc=2, color=(0.95, 0.9, 0.75)):
    for ch in s.upper():
        g = FONT.get(ch, FONT[" "]).split()
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    img[y + r * sc:y + (r + 1) * sc, x + c * sc:x + (c + 1) * sc, :3] = color
        x += 6 * sc


def blank(w, h, bg=(0.14, 0.13, 0.11)):
    im = np.zeros((h, w, 4), np.float32)
    im[..., :3] = bg
    im[..., 3] = 1.0
    return im


def paste(dst, src, x, y):
    h, w = src.shape[:2]
    h = min(h, dst.shape[0] - y)
    w = min(w, dst.shape[1] - x)
    s = src[:h, :w]
    a = s[..., 3:4]
    dst[y:y + h, x:x + w, :3] = s[..., :3] * a + dst[y:y + h, x:x + w, :3] * (1 - a)


def bbox_crop(px):
    a = px[..., 3] > 0.05
    ys, xs = np.where(a)
    return px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def ld(n):
    return C.load_rgba(f"{OUT}/{n}.png")


def over(top, bot):
    a = top[..., 3:4]
    o = np.zeros_like(top)
    o[..., :3] = top[..., :3] * a + bot[..., :3] * bot[..., 3:4] * (1 - a)
    o[..., 3:4] = a + bot[..., 3:4] * (1 - a)
    o[..., :3] = o[..., :3] / np.maximum(o[..., 3:4], 1e-5)
    return o


def phones():
    """Three portrait phone frames (720x1280, shown at half size) at world scale 1x / 1.5x / 2x."""
    sheet = C.load_rgba("A:/IdleRealm/assets/rendered/characters/clothes.png")
    head = C.load_rgba("A:/IdleRealm/assets/rendered/characters/male_head1.png")
    fr = lambda im: im[5 * 128:6 * 128, 0:128]  # row 5 = SE, first column
    hero = over(fr(head), fr(sheet))
    frames, houses = [], {}
    for ws, name in ((1.0, "style1"), (1.5, "ws_house_1.5"), (2.0, "ws_house_2.0")):
        hs = ld(name)
        houses[ws] = hs
        FW, FH = 720, 1280
        fimg = np.zeros((FH, FW, 4), np.float32)
        ox, oy = 360, 800
        yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
        u = (xx - ox) / (32 * ws)
        v = (yy - oy) / (16 * ws)
        a, b = (u + v) / 2 + 0.5, (v - u) / 2 + 0.5
        ia, ib = np.floor(a), np.floor(b)
        h = hsh(ia * 1.3, ib * 0.9)
        g = np.stack([0.30 + 0.07 * h, 0.46 + 0.09 * h, 0.22 + 0.05 * h], -1)
        line = ((a - ia) < 0.035 / ws * 1.5) | ((b - ib) < 0.035 / ws * 1.5)
        g = g * np.where(line, 0.78, 1.0)[..., None]
        fimg[..., :3] = g
        fimg[..., 3] = 1
        hx, hy = int(ox + 32 * ws * (-0.5 - 2.4)), int(oy + 16 * ws * (-2.4 + 0.5) * -1)  # hero feet (world -0.5,-2.4)
        # house sprite: origin at (w/2, h - BASE*ws)
        hh, hw = hs.shape[:2]
        paste(fimg, hs, int(ox - hw / 2), int(oy - (hh - BASE * ws)))
        n = int(round(128 * ws))
        idx = (np.arange(n) / ws).astype(int)
        hs_ = hero[idx][:, idx]
        paste(fimg, hs_, int(hx - 64 * ws), int(hy - 98 * ws))
        frames.append(fimg)
    gap, lab = 20, 70
    out = blank(3 * 360 + 4 * gap, 640 + lab + gap)
    info = {1.0: ("1X", "11.3", "8.3", "16", "1.3"), 1.5: ("1.5X", "7.5", "18.7", "36", "2.9"), 2.0: ("2X", "5.6", "33", "64", "5.2")}
    for i, (ws, fimg) in enumerate(zip((1.0, 1.5, 2.0), frames)):
        x = gap + i * (360 + gap)
        t = info[ws]
        text(out, f"SCALE {t[0]}  TILES {t[1]}", x, 6, 2)
        text(out, f"APK MB  BUILDINGS {t[2]}  CHAR {t[3]}  TERRAIN {t[4]}", x, 26, 1, (0.8, 0.8, 0.7))
        paste(out, C.downsample(fimg, 2), x, lab)
    C.save_rgba(out, f"{OUT}/scale_phone.png")
    h1, h2 = houses[1.0], houses[2.0]
    cr = blank(h1.shape[1] + h2.shape[1] + 30, h2.shape[0] + 30)
    paste(cr, h1, 10, 10 + h2.shape[0] - h1.shape[0])
    paste(cr, h2, 20 + h1.shape[1], 10)
    C.save_rgba(cr, f"{OUT}/scale_crop100.png")
    print("saved phones", out.shape, cr.shape)


def montage():
    cw, chh, lab = 400, 360, 22
    m = blank(cw * 4, chh * 2)
    cells = []
    s1, s2, s2x, s3, s4, s5 = ld("style1"), ld("style2_game"), ld("style2_2x"), ld("style3"), ld("style4"), ld("style5")
    crop2x = s2x[190:530, 60:460]
    v1 = C.load_rgba("A:/IdleRealm/docs/mockups/art/kit_shop.png")
    v1m = v1.copy()
    v1m[..., 3] = (v1[..., :3].max(-1) > 0.04).astype(np.float32)  # opaque dark backdrop -> transparent, for size stats
    print("v1 size", v1.shape[:2])
    ref = C.load_rgba(f"{OUT}/_b.png")
    cells = [("1 VOXEL 1X", s1), ("2 VOXEL 2X GAME SIZE", s2), ("2 VOXEL 2X CROP", crop2x), ("3 SMOOTH PAINTERLY", s3),
             ("4 PIXEL ART", s4), ("5 TOON INK", s5), ("V1 CURRENT", v1), ("REF STYLE B", ref)]
    for i, (name, im) in enumerate(cells):
        ox, oy = (i % 4) * cw, (i // 4) * chh
        text(m, name, ox + 8, oy + 5, 2)
        if im.shape[0] > chh - lab or im.shape[1] > cw:
            im = bbox_crop(im)
            im = im[:chh - lab, :cw]
        paste(m, im, ox + (cw - im.shape[1]) // 2, oy + lab + (chh - lab - im.shape[0]) // 2)
    C.save_rgba(m, f"{OUT}/styles_montage.png")
    print("saved montage", m.shape)
    # seam test
    rows = []
    sm = blank(W * 3 + 8, (H + 20) * 3)
    specs = [("3 SMOOTH", "raw3_2x", lambda r: C.downsample(r, 2)), ("4 PIXEL", "raw3_2x", None), ("5 TOON", "raw5_2x", None)]
    pal = np.load(f"{OUT}/palette.npy")
    for i, (name, base, fn) in enumerate(specs):
        whole = ld(base)
        l, r = ld(base + "_left"), ld(base + "_right")
        if i == 0:
            f = lambda p: C.downsample(p, 2)
        elif i == 1:
            f = lambda p: pixelise(p, pal)
        else:
            f = toonify
        w, l, r = f(whole), f(l), f(r)
        comp = over(r, l)
        diff = np.abs(w[..., :3] - comp[..., :3]) * np.maximum(w[..., 3:4], comp[..., 3:4])
        dm = diff.max(-1) > 0.04
        near = dm[:, 155:166].sum()
        print(f"   {name}: differing px near the seam (cols 155-165) {int(near)}, elsewhere {int(dm.sum() - near)}")
        print(f"seam {name}: {int(dm.sum())} px differ (> 4%), {dm.sum() / max(1, (w[..., 3] > .5).sum()) * 100:.2f}% of opaque; "
              f"columns with diffs: {sorted(set(np.where(dm)[1].tolist()))[:12]}")
        dimg = blank(W, H)
        dimg[..., :3] = np.clip(diff * 5, 0, 1)
        y = i * (H + 20)
        text(sm, name + " WHOLE", 4, y + 3, 2)
        text(sm, "COMPOSITE", W + 8, y + 3, 2)
        text(sm, "DIFF X5", 2 * W + 12, y + 3, 2)
        paste(sm, w, 0, y + 20)
        paste(sm, comp, W + 4, y + 20)
        paste(sm, dimg, 2 * W + 8, y + 20)
        if i == 2:  # zoomed seam strip for the toon
            pass
        C.save_rgba(w, f"{OUT}/_w{i}.png")
        C.save_rgba(comp, f"{OUT}/_c{i}.png")
    C.save_rgba(sm, f"{OUT}/seam_test.png")
    # sizes: bytes per opaque pixel, PNG and lossy WebP
    sc = bpy.context.scene
    for name, im in (("v1", v1), ("style1", s1), ("style2_1x", s2), ("style2_2x", s2x), ("style3", s3), ("style4", s4), ("style5", s5)):
        im = bbox_crop(v1m if name == "v1" else im)
        opaque = int((im[..., 3] > 0.5).sum())
        res = []
        for ext, ff in (("png", "PNG"), ("webp", "WEBP")):
            try:
                o = bpy.data.images.new("o", im.shape[1], im.shape[0], alpha=True)
                o.pixels = np.ascontiguousarray(im[::-1]).ravel()
                o.filepath_raw = f"{OUT}/_s.{ext}"
                o.file_format = ff
                if ff == "WEBP":
                    sc.render.image_settings.quality = 80
                    o.save_render(f"{OUT}/_s.{ext}", scene=sc) if False else o.save()
                else:
                    o.save()
                res.append(f"{ext} {os.path.getsize(f'{OUT}/_s.{ext}') / max(1, opaque):.3f} B/px")
                bpy.data.images.remove(o)
            except Exception as e:
                res.append(f"{ext} fail {e}")
        print("size", name, "opaque", opaque, *res)


# =====================================================================================================
# =====================================================================================================
# Gate G3: one still per district built with kit2_pieces (voxel 0.045, palette triples, 1.5x scale)
# =====================================================================================================
import kit2_pieces as K  # noqa: E402

GLASS = ("#4a5a6e", "#384758", "#2a3644")
IRON = ("#4a4545", "#2e2b2b", "#242224")
CLOTH = ("#b8433c", "#962f2f", "#7a2a30")


def _std(S):
    M = S.m
    return dict(glass=S.rgb("glass", GLASS), dark=S.rgb("dglass", ("#2c3340", "#222833", "#1b2029")),
                iron=S.rgb("iron", IRON), cloth=S.rgb("cloth", CLOTH),
                moss=M("shared", "foliage_3"), leaf=[M("shared", "foliage_1"), M("shared", "foliage_2"), M("shared", "foliage_3")],
                cob=[M("shared", "cobble_1"), M("shared", "cobble_2")],
                fl=[M("shared", "flower_red"), M("shared", "flower_gold"), M("shared", "flower_rose"), M("shared", "flower_lavender")])


def cobbles(S, x0, x1, y0, y1, mats, z=0.06, seed=1):
    s = S.sub(x0, x1, y0, y1, 0, z)
    cx = np.floor(s.X / 0.2)
    cy = np.floor((s.Y + (cx % 2) * 0.1) / 0.2)
    hv = hsh(cx * 1.9, cy * 0.77 + seed)
    mm = np.where(hv > 0.5, mats[0], mats[1])
    gap = (((s.X / 0.2) % 1) < 0.14) | ((((s.Y + (cx % 2) * 0.1) / 0.2) % 1) < 0.14)
    S.put(s, np.ones(s.shape, bool), mm, 0.1, jit=(hv - 0.5) * 0.2 - gap * 0.1)


def barrel(S, cx, cy, mat, iron, r=0.22, h=0.55, z0=0.02):
    v = S.v
    zz = lambda Z: r + 0.035 * np.sin(np.pi * np.clip((Z - z0) / h, 0, 1))
    s = K.cyl(S, cx, cy, r + 0.04, z0, z0 + h, mat, rfn=zz)
    hoop = (np.abs(s.Z - (z0 + h * 0.2)) < v * 0.8) | (np.abs(s.Z - (z0 + h * 0.8)) < v * 0.8)
    m = hoop & (np.hypot(s.X - cx, s.Y - cy) <= zz(s.Z)) & (np.hypot(s.X - cx, s.Y - cy) > zz(s.Z) - v * 1.3)
    S.put(s, m, iron, 0.05)


def d_common():
    S = K.Scene(-2.3, 2.4, -3.4, 1.7, 5.7)
    c = "common"
    M = S.m
    D = _std(S)
    wall, tim, trim = M(c, "wall"), M(c, "timber"), M(c, "trim_door")
    pa, pb = M(c, "plinth_light"), M(c, "plinth_dark")
    K.roofs(S, [K.gable(-1.95, 1.95, -1.35, 1.35, 2.4, 1.4, "x", T=0.2, style="tile", pal=c, seed=4, sag=0.04),
                K.gable(-0.05, 1.95, -2.35, 0.2, 2.4, 1.4, "y", T=0.2, style="tile", pal=c, seed=8)])
    K.fill_under(S, -1.6, 1.6, -1.0, 1.0, 0.0, 5.0, wall, T=0.2, crack=M(c, "wall", -0.1))
    K.fill_under(S, 0.3, 1.6, -2.0, -1.0, 0.0, 5.0, wall, T=0.2, crack=M(c, "wall", -0.1))
    K.plinth(S, -1.7, 1.7, -1.1, 1.1, 0.3, pa, pb, D["moss"])
    K.plinth(S, 0.2, 1.7, -2.1, -0.9, 0.3, pa, pb, D["moss"], seed=6)
    zt = 2.45
    K.frame(S, "-y", -1.0, -1.6, 0.3, 0.3, zt, [-1.6, -0.65, 0.3], [0.45, 1.35, 2.35], tim, peg=trim,
            braces=[(-1.6, 0.5, -0.72, 1.3), (0.3, 0.5, -0.58, 1.3)])
    K.frame(S, "-y", -2.0, 0.3, 1.6, 0.3, zt, [0.3, 0.95, 1.6], [0.45, 1.35, 2.35], tim, peg=trim)
    K.frame(S, "-y", -2.0, 0.3, 1.6, 2.4, 3.6, [0.95], [2.4], tim, ztop=3.5)
    K.frame(S, "+x", 1.6, -2.0, 1.0, 0.3, zt, [-2.0, -1.0, 0.0, 1.0], [0.45, 1.35, 2.35], tim, peg=trim,
            braces=[(-1.0, 0.5, -0.1, 1.3), (1.0, 0.5, 0.1, 1.3)])
    K.frame(S, "+x", 1.6, -1.0, 1.0, 2.4, 4.0, [0.0], [2.4], tim, ztop=4.0)
    for u in (-1.125, -0.175):
        K.window(S, "-y", -1.0, u, 1.35, 0.5, 0.75, tim, D["glass"], sill_mat=pa)
    K.flower_box(S, "-y", -1.0, -1.125, 0.78, 0.7, trim, D["leaf"], D["fl"], seed=2)
    K.door(S, "-y", -2.0, 0.95, 0.7, 1.7, trim, tim, D["iron"], z0=0.3, step_mat=pa)
    K.window(S, "-y", -2.0, 0.95, 3.0, 0.4, 0.55, tim, D["glass"], sill_mat=pa)
    for y in (-1.5, 0.3):
        K.window(S, "+x", 1.6, y, 1.35, 0.5, 0.75, tim, D["glass"], sill_mat=pa)
    K.window(S, "+x", 1.6, 0.0, 3.1, 0.4, 0.55, tim, D["glass"])
    K.paint_roofs(S)
    K.chimney(S, -1.0, 0.35, 0.55, 0.5, 3.2, 5.0, pa, pb, tim)
    K.ivy(S, "+x", 1.6, -0.9, 0.7, 2.3, D["leaf"], seed=3, strands=5, z0=0.3)
    K.ivy(S, "-y", -1.0, -1.6, -1.2, 2.2, D["leaf"], seed=5, strands=2, spread=0.1, z0=0.3)
    cobbles(S, -0.9, 2.3, -3.2, -2.0, D["cob"])
    barrel(S, 0.3, -2.4, trim, D["iron"])
    barrel(S, 1.75, -2.45, trim, D["iron"], r=0.19, h=0.45)
    K.blob(S, -1.5, -1.3, 0.3, 0.3, 0.28, 0.3, D["leaf"], seed=2, flowers=D["fl"], fprob=0.25)
    S.pools = [(0.95, -2.55, 0.85), (-1.1, -1.5, 0.6), (-0.2, -1.5, 0.6), (2.1, -1.4, 0.6), (2.1, 0.4, 0.6)]
    return S


def d_slum():
    S = K.Scene(-1.9, 2.7, -2.7, 1.7, 3.9)
    P = "slums"
    M = S.m
    D = _std(S)
    wall, tim, trim, acc, patch = M(P, "wall"), M(P, "timber"), M(P, "trim_door"), M(P, "accent"), M(P, "patch")
    pa, pb = M(P, "plinth_light"), M(P, "plinth_dark")
    mud = S.rgb("mud", ("#6b5a44", "#54463a", "#443a30"))
    K.roofs(S, [K.gable(-1.6, 1.3, -1.3, 1.3, 1.5, 1.25, "x", T=0.34, style="thatch", pal=P, seed=7, sag=0.08,
                        thatch_pal="slums", thatch_slots=("thatch_base", "thatch_dark", "thatch_pale"), warm_slot="thatch_warm",
                        fresh_slot="thatch_fresh", round=0.16, mid=0.07, dips=0.06, moss_heavy=True, ridge_style="wrap",
                        moss_spots=[(-0.55, 0.45, 0.6)]),
                K.shed(0.9, 2.3, -0.9, 0.7, 1.1, 1.9, high="-x", T=0.3, style="thatch", pal=P, seed=9,
                       thatch_pal="slums", thatch_slots=("thatch_base", "thatch_dark", "thatch_pale"), warm_slot="thatch_warm",
                       fresh_slot="thatch_fresh", round=0.14, mid=0.04, dips=0.04, moss_heavy=True)])
    K.fill_under(S, -1.2, 0.9, -0.9, 0.9, 0.0, 4.0, wall, T=0.34, crack=tim)
    K.fill_under(S, 0.9, 2.1, -0.7, 0.5, 0.0, 4.0, wall, T=0.3, crack=tim, seed=5)
    K.plinth(S, -1.3, 1.0, -1.0, 1.0, 0.22, pa, pb, D["moss"], seed=4)
    K.plinth(S, 0.8, 2.2, -0.8, 0.6, 0.2, pa, pb, D["moss"], seed=5)
    planks = [x * 0.17 - 1.2 for x in range(0, 13)]
    K.frame(S, "-y", -0.9, -1.2, 0.9, 0.22, 1.55, planks, [], tim, th=1, depth=1, ztop=1.55)
    K.frame(S, "-y", -0.9, -1.2, 0.9, 0.22, 1.6, [-1.2, 0.0, 0.9], [0.35, 1.5], tim, th=3, depth=2, ztop=1.62)
    K.frame(S, "+x", 2.1, -0.7, 0.5, 0.2, 1.4, [-0.7, 0.5], [0.3, 1.2], tim, th=3, depth=2, ztop=1.4)
    K.door(S, "-y", -0.9, -0.55, 0.55, 1.35, trim, tim, D["iron"], z0=0.22)
    K.window(S, "-y", -0.9, 0.4, 1.0, 0.36, 0.36, tim, D["glass"], panes=(2, 2), shutter_mat=trim)
    K.window(S, "+x", 2.1, -0.1, 0.8, 0.3, 0.3, tim, D["glass"], panes=(2, 2))
    K.paint_roofs(S)
    K.chimney(S, -0.55, 0.45, 0.42, 0.42, 2.7, 3.6, pa, pb, tim)
    # rag awning over the window, laundry line, logs, mud
    K.box(S, 0.05, 0.75, -1.2, -0.9, 1.3, 1.37, D["cloth"])
    for i in range(7):
        K.box(S, 0.08 + i * 0.1, 0.14 + i * 0.1, -1.2, -1.17, 1.15 + 0.05 * (i % 2), 1.3, D["cloth"] if i % 2 else acc)
    for x in (-1.7, 0.2):
        K.box(S, x, x + 0.07, -1.95, -1.88, 0.0, 1.5, tim)
    for i, cm in enumerate((acc, D["cloth"], wall, patch)):
        K.box(S, -1.55 + i * 0.42, -1.25 + i * 0.42, -1.95, -1.93, 0.95 - 0.1 * (i % 2), 1.45, cm)
    K.box(S, -1.7, 0.27, -1.95, -1.9, 1.46, 1.5, D["iron"])
    for k in range(3):
        for j in range(3 - k):
            K.cyl(S, 1.0 + j * 0.2 + k * 0.1, -1.1, 0.09, 0.02 + k * 0.17, 0.2 + k * 0.17, trim)
    barrel(S, 1.75, -1.25, trim, D["iron"], r=0.2, h=0.5)
    s = S.sub(-1.8, 2.5, -2.5, -1.0, 0, 0.04)
    hv = hsh(np.floor(s.X / 0.25) * 1.7, np.floor(s.Y / 0.25) * 0.9)
    S.put(s, hv > -1, np.where(hv > 0.6, mud, S.m(P, "plinth_dark")), 0.1)
    K.blob(S, -0.5, -2.1, 0.02, 0.45, 0.28, 0.04, [M("shared", "water")], seed=3, rough=0.1)
    K.ivy(S, "+x", 2.1, -0.5, 0.3, 1.3, D["leaf"], seed=8, strands=2, spread=0.08, z0=0.2)
    return S


def d_wealthy():
    S = K.Scene(-2.6, 2.7, -3.5, 1.8, 6.0)
    P = "wealthy"
    M = S.m
    D = _std(S)
    wall, tim, trim = M(P, "wall"), M(P, "timber"), M(P, "trim_door")
    pa, pb, path = M(P, "plinth_light"), M(P, "plinth_dark"), M(P, "garden_path")
    specs = [K.gable(-2.2, 2.2, -1.55, 1.55, 2.9, 1.4, "x", T=0.2, style="slate", pal=P, seed=2)]
    for xc, sd in ((-0.9, 3), (0.9, 4)):
        specs.append(K.gable(xc - 0.5, xc + 0.5, -1.5, -0.5, 3.95, 1.3, "y", T=0.18, style="slate", pal=P, seed=sd))
    K.roofs(S, specs)
    K.fill_under(S, -1.8, 1.8, -1.15, 1.15, 0.0, 5.2, wall, T=0.2)
    K.stone_block(S, -1.8, 1.8, -1.15, 1.15, 0.0, 1.45, pa, pb, rowh=0.15, blockw=0.3, seed=3)
    K.plinth(S, -1.9, 1.9, -1.25, 1.25, 0.25, pa, pb, D["moss"], seed=2)
    K.frame(S, "-y", -1.15, -1.8, 1.8, 1.45, 2.95, [-1.8, -0.6, 0.6, 1.8], [1.5, 2.85], tim, peg=trim,
            braces=[(-1.8, 1.55, -0.65, 2.4), (1.8, 1.55, 0.65, 2.4)])
    K.frame(S, "+x", 1.8, -1.15, 1.15, 1.45, 2.95, [-1.15, 0.0, 1.15], [1.5, 2.85], tim, peg=trim)
    K.frame(S, "+x", 1.8, -1.0, 1.0, 2.9, 4.3, [0.0], [2.9], tim, ztop=4.3)
    for u in (-1.25, 1.25):
        K.window(S, "-y", -1.15, u, 0.95, 0.5, 0.85, tim, D["glass"], sill_mat=pa, arch=True)
        K.window(S, "-y", -1.15, u, 2.25, 0.5, 0.7, tim, D["glass"], sill_mat=pa, shutter_mat=D["moss"])
        K.flower_box(S, "-y", -1.15, u, 1.78, 0.68, trim, D["leaf"], D["fl"], seed=int(u * 10) % 7 + 1)
    K.window(S, "-y", -1.15, 0.0, 2.25, 0.5, 0.7, tim, D["glass"], sill_mat=pa, shutter_mat=D["moss"])
    K.door(S, "-y", -1.15, 0.0, 0.8, 1.55, trim, pb, D["iron"], z0=0.25, arch=True, step_mat=pa)
    K.window(S, "+x", 1.8, 0.0, 0.95, 0.5, 0.85, tim, D["glass"], sill_mat=pa, arch=True)
    K.window(S, "+x", 1.8, 0.0, 2.25, 0.5, 0.7, tim, D["glass"], sill_mat=pa)
    K.window(S, "+x", 1.8, 0.0, 3.6, 0.36, 0.5, tim, D["glass"], arch=True)
    for xc in (-0.9, 0.9):
        K.plaster(S, xc - 0.4, xc + 0.4, -1.4, -0.6, 3.0, 4.8, wall, under=S.roofh, T=0.18)
        K.window(S, "-y", -1.4, xc, 3.45, 0.4, 0.55, tim, D["glass"], sill_mat=pa)
        K.frame(S, "-y", -1.4, xc - 0.4, xc + 0.4, 3.0, 4.0, [xc - 0.4, xc + 0.4], [3.05], tim, th=2, ztop=3.95)
    K.paint_roofs(S)
    K.chimney(S, 1.45, 0.5, 0.6, 0.5, 4.0, 5.6, pa, pb, tim)
    K.chimney(S, -1.45, 0.5, 0.5, 0.45, 4.0, 5.5, pa, pb, tim)
    K.ivy(S, "+x", 1.8, -1.05, -0.35, 2.7, D["leaf"], seed=2, strands=4, z0=0.25)
    # garden: pale path, beds, shrubs, lantern
    s = S.sub(-0.45, 0.45, -3.3, -1.3, 0, 0.06)
    fl = hsh(np.floor(s.X / 0.3), np.floor(s.Y / 0.3))
    gap = (((s.X + 0.45) / 0.3) % 1 < 0.1) | (((s.Y + 3.3) / 0.3) % 1 < 0.1)
    S.put(s, np.ones(s.shape, bool), path, 0.08, jit=(fl - 0.5) * 0.12 - gap * 0.09)
    for sx in (-1, 1):
        for i, x in enumerate(np.arange(0.7, 2.2, 0.38)):
            K.blob(S, sx * x, -1.62, 0.28, 0.24, 0.22, 0.26, D["leaf"], seed=i + 3 * (sx > 0), flowers=D["fl"], fprob=0.35)
        K.blob(S, sx * 1.55, -2.45, 0.3, 0.55, 0.4, 0.38, D["leaf"], seed=9 + (sx > 0), flowers=D["fl"], fprob=0.18)
        K.blob(S, sx * 2.1, -1.4, 0.42, 0.34, 0.34, 0.42, D["leaf"], seed=21 + (sx > 0))
        K.box(S, sx * 1.1 - 0.5, sx * 1.1 + 0.5, -3.15, -3.0, 0.0, 0.18, M("shared", "foliage_2"))
    lamp = S.rgb("lamp", ("#ffe08a", "#f8b95a", "#e8923f"))
    K.box(S, 0.62, 0.7, -3.0, -2.92, 0.0, 0.95, D["iron"])
    K.box(S, 0.57, 0.75, -3.05, -2.87, 0.95, 1.13, lamp, glow=True)
    K.box(S, 0.55, 0.77, -3.07, -2.85, 1.13, 1.19, D["iron"])
    return S


def d_civic():
    S = K.Scene(-2.7, 2.8, -3.0, 2.0, 8.2)
    P = "civic"
    M = S.m
    D = _std(S)
    wall, quoin, tim, trim = M(P, "wall"), M(P, "quoin"), M(P, "timber"), M(P, "trim_door")
    pa, pb = M(P, "plinth_light"), M(P, "plinth_dark")
    acc = M(P, "accent")
    K.roofs(S, [K.gable(-2.45, 2.45, -1.7, 1.7, 3.0, 1.4, "x", T=0.22, style="slate", pal=P, seed=5),
                K.cone(-1.2, 0.0, 0.8, 6.1, 1.6, T=0.16, style="slate", pal=P, seed=6)])
    K.stone_block(S, -2.0, 2.0, -1.3, 1.3, 0.0, 5.4, wall, M(P, "wall", -0.06), rowh=0.2, blockw=0.4, seed=7, under=True, T=0.22)
    v = S.v
    for cx in (-2.0, 2.0):
        s = S.sub(cx - 0.32, cx + 0.32, -1.3, -1.3 + 3 * v, 0.3, 2.9)
        row = np.floor(s.Z / 0.2)
        m = ((row % 2 == 0) | (np.abs(s.X - cx) < 0.16)) & (np.abs(s.X - cx) <= np.where(row % 2 == 0, 0.32, 0.16))
        S.put(s, m & S.occ[s.sl], quoin, 0.05)
    s = S.sub(2.0 - 3 * v, 2.0, -1.62, -0.98, 0.3, 2.9)
    row = np.floor(s.Z / 0.2)
    S.put(s, (((row % 2) == 0) | (np.abs(s.Y + 1.3) < 0.16)) & S.occ[s.sl], quoin, 0.05)
    K.plinth(S, -2.1, 2.1, -1.4, 1.4, 0.4, pa, pb, D["moss"], seed=2)
    for bx in (-1.0, 1.0):
        K.stone_block(S, bx - 0.2, bx + 0.2, -1.62, -1.28, 0.0, 1.6, pa, pb, rowh=0.2, blockw=0.4, seed=4)
        K.stone_block(S, bx - 0.2, bx + 0.2, -1.45, -1.28, 1.6, 2.5, pa, pb, rowh=0.2, blockw=0.4, seed=5)
        K.box(S, bx - 0.22, bx + 0.22, -1.64, -1.26, 1.58, 1.66, pb)
    K.frame(S, "-y", -1.3, -2.0, 2.0, 2.65, 2.9, [], [2.8], pb, th=3, depth=3)
    K.door(S, "-y", -1.3, 0.0, 0.9, 1.9, trim, pa, D["iron"], z0=0.4, arch=True, step_mat=pa)
    for u in (-1.6, 1.6):
        K.window(S, "-y", -1.3, u, 1.6, 0.5, 1.2, pa, D["glass"], sill_mat=pa, arch=True)
    for y in (-0.7, 0.7):
        K.window(S, "+x", 2.0, y, 1.6, 0.5, 1.2, pa, D["glass"], sill_mat=pa, arch=True)
    K.window(S, "+x", 2.0, 0.0, 3.5, 0.4, 0.6, pa, D["glass"], arch=True)
    K.stone_block(S, -1.6, -0.8, -0.4, 0.4, 4.0, 6.1, wall, M(P, "wall", -0.06), rowh=0.18, blockw=0.4, seed=9)
    K.box(S, -1.66, -0.74, -0.46, 0.46, 5.95, 6.12, pa)
    K.window(S, "-y", -0.4, -1.2, 5.15, 0.42, 0.85, pa, D["dark"], arch=True, glow=False)
    K.window(S, "+x", -0.8, 0.0, 5.15, 0.42, 0.85, pa, D["dark"], arch=True, glow=False)
    K.cyl(S, -1.2, 0.0, 0.1, 4.8, 5.25, D["iron"], rfn=lambda Z: 0.06 + 0.1 * np.clip((5.25 - Z) / 0.45, 0, 1))
    K.paint_roofs(S)
    K.box(S, -1.23, -1.17, -0.03, 0.03, 7.65, 8.15, D["iron"])
    K.box(S, -1.17, -0.75, -0.015, 0.015, 7.95, 8.15, acc)
    for bx in (-1.0, 1.0):
        s = S.sub(bx - 0.15, bx + 0.15, -1.7, -1.64, 0.75, 2.2)
        notch = (s.Z < 0.95) & (np.abs(s.X - bx) < (0.95 - s.Z) * 0.6 + 0.01)
        S.put(s, ~notch, acc if bx > 0 else D["cloth"], 0.06)
        K.box(S, bx - 0.19, bx + 0.19, -1.72, -1.64, 2.2, 2.26, D["iron"])
    K.ivy(S, "+x", 2.0, -1.2, -0.3, 2.9, D["leaf"], seed=4, strands=3, z0=0.4)
    cobbles(S, -1.6, 1.6, -2.9, -1.7, D["cob"], z=0.1)
    return S


def d_castle():
    S = K.Scene(-3.8, 3.3, -2.3, 1.9, 8.0)
    P = "castle"
    M = S.m
    D = _std(S)
    wall, wall2, tim, trim = M(P, "wall"), M(P, "wall", -0.07), M(P, "timber"), M(P, "trim_door")
    pa, pb, acc = M(P, "plinth_light"), M(P, "plinth_dark"), M(P, "accent")
    K.roofs(S, [K.cone(0, 0, 1.7, 4.0, 2.8, T=0.22, style="tile", pal=P, seed=3)])
    s = S.sub(-1.5, 1.5, -1.5, 1.5, 0, 4.9)
    rad = np.hypot(s.X, s.Y)
    rr = np.where(s.Z < 3.5, 1.2, np.where(s.Z < 3.75, 1.3, 1.38))
    row = np.floor(s.Z / 0.17)
    ang = np.arctan2(s.Y, s.X)
    n = np.round(2 * math.pi * rad / 0.34)
    bid = np.floor((ang + math.pi) / (2 * math.pi) * n + (row % 2) * 0.5) + row * 7
    mm = np.where(hsh(bid, 3) > 0.45, wall, wall2)
    mort = (((s.Z / 0.17) % 1) < 0.2) | ((((ang + math.pi) / (2 * math.pi) * n + (row % 2) * 0.5) % 1) < 0.1)
    mm = np.where(mort, wall2, mm)
    S.put(s, rad <= rr, mm, 0.07, jit=(hsh(bid, 4) - 0.5) * 0.16 - mort * 0.07)
    base = (rad <= 1.32) & (s.Z < 0.4)
    S.put(s, base, np.where(hsh(bid, 8) > 0.5, pa, pb), 0.1)
    for ang0 in (-0.9, 0.9):
        xc = 1.25 * math.cos(-math.pi / 2 + ang0)
        sl = (np.abs(s.X - xc) < 0.045) & (s.Y < 0) & (rad > 1.1) & (s.Z > 2.1) & (s.Z < 2.9)
        S.put(s, sl & S.occ[s.sl], D["dark"], 0.0)
    gl = (np.abs(s.X) < 0.2) & (s.Y < 0) & (rad > 1.12) & (s.Z > 3.0) & (s.Z < 3.5) & (rad <= 1.2)
    S.put(s, gl & S.occ[s.sl], D["glass"], 0.05, glow=True)
    K.stone_block(S, -0.6, 0.6, -1.5, -0.9, 0.0, 2.0, pa, pb, rowh=0.17, blockw=0.34, seed=2)
    K.plinth(S, -0.75, 0.75, -1.62, -0.9, 0.22, pa, pb, D["moss"], seed=3)
    K.door(S, "-y", -1.5, 0.0, 0.7, 1.5, trim, pa, D["iron"], z0=0.22, arch=True, step_mat=pa)
    for x0, x1, sd in ((-3.4, -1.0, 11), (1.0, 2.9, 12)):
        K.stone_block(S, x0, x1, -0.55, 0.55, 0.0, 3.0, wall, wall2, rowh=0.17, blockw=0.36, seed=sd)
        K.stone_block(S, x0, x1, -0.62, -0.55, 0.0, 2.9, wall, wall2, rowh=0.17, blockw=0.36, seed=sd)
        s2 = S.sub(x0, x1, -0.62, -0.3, 3.0, 3.42)
        mer = ((s2.X / 0.7) % 1 < 0.56) & (s2.Z < 3.42)
        S.put(s2, mer, pa, 0.08)
        K.plinth(S, x0 - 0.05, x1 + 0.05, -0.7, 0.6, 0.3, pa, pb, D["moss"], seed=sd)
        K.box(S, x0, x1, -0.3, 0.55, 2.96, 3.04, pb)
    K.window(S, "-y", -0.62, -2.2, 1.9, 0.12, 0.5, pa, D["dark"], glow=False)
    K.window(S, "-y", -0.62, 1.9, 1.9, 0.12, 0.5, pa, D["dark"], glow=False)
    K.paint_roofs(S)
    K.box(S, -0.03, 0.03, -0.03, 0.03, 6.75, 7.6, D["iron"])
    K.box(S, 0.03, 0.55, -0.015, 0.015, 7.25, 7.55, acc)
    for bx in (-2.6, 2.3):
        s3 = S.sub(bx - 0.2, bx + 0.2, -0.68, -0.62, 1.0, 2.7)
        notch = (s3.Z < 1.3) & (np.abs(s3.X - bx) < (1.3 - s3.Z) * 0.6 + 0.01)
        S.put(s3, ~notch, acc, 0.06)
    K.ivy(S, "-y", -0.62, -3.3, -2.5, 2.8, D["leaf"], seed=6, strands=4, z0=0.3)
    K.ivy(S, "-y", -0.62, 1.2, 1.8, 2.4, D["leaf"], seed=2, strands=3, z0=0.3)
    cobbles(S, -3.5, 3.0, -2.2, -0.9, [M("shared", "cobble_2"), M("shared", "cobble_1")], z=0.05)
    return S


def d_farm():
    S = K.Scene(-3.2, 3.3, -4.1, 1.9, 5.0)
    P = "village"
    M = S.m
    D = _std(S)
    wall, tim, trim, fence = M(P, "wall"), M(P, "timber"), M(P, "trim_door"), M(P, "fence")
    pa, pb, hay, wheat, dirt = M(P, "plinth_light"), M(P, "plinth_dark"), M(P, "thatch_weathered"), M(P, "wheat"), M(P, "dirt_path")
    K.roofs(S, [K.gable(-2.95, -0.35, -1.25, 1.25, 1.9, 1.35, "x", T=0.2, style="tile", pal=P, seed=3,
                         slots=("tile_light", "roof_mid", "roof_dark")),
                K.gable(-0.15, 3.05, -1.8, 1.8, 1.9, 1.2, "x", T=0.42, style="thatch", pal=P, seed=5, sag=0.03, round=0.22, mid=0.03, ridge_style="block",
                        thatch_pal="village", thatch_slots=("thatch_weathered", "thatch_dark", "thatch_pale"), warm_slot="thatch_warm")])
    K.fill_under(S, -2.6, -0.7, -0.9, 0.9, 0.0, 4.0, wall, T=0.2, crack=M(P, "wall", -0.1))
    K.fill_under(S, 0.2, 2.7, -1.4, 1.4, 0.0, 4.5, fence, T=0.42)
    K.plinth(S, -2.7, -0.6, -1.0, 1.0, 0.3, pa, pb, D["moss"], seed=2)
    K.plinth(S, 0.1, 2.8, -1.5, 1.5, 0.3, pa, pb, D["moss"], seed=3)
    K.frame(S, "-y", -0.9, -2.6, -0.7, 0.3, 1.8, [-2.6, -1.65, -0.7], [0.45, 1.3, 1.75], tim, peg=trim,
            braces=[(-2.6, 0.5, -2.0, 1.2)])
    K.frame(S, "+x", -0.7, -0.9, 0.9, 0.3, 1.8, [-0.9, 0.0, 0.9], [0.45, 1.3, 1.75], tim, peg=trim)
    planks = [0.2 + 0.2 * i for i in range(13)]
    K.frame(S, "-y", -1.4, 0.2, 2.7, 0.3, 2.9, planks, [], M(P, "fence", -0.08), th=1, depth=1, ztop=1.9)
    K.frame(S, "-y", -1.4, 0.2, 2.7, 0.3, 4.2, [0.2, 0.75, 2.15, 2.7], [0.5, 1.9], tim, th=3, depth=2, ztop=2.2)
    K.frame(S, "+x", 2.7, -1.4, 1.4, 0.3, 2.9, [-1.4, -0.45, 0.45, 1.4], [0.5, 1.9], tim, th=3, depth=2, ztop=2.2)
    K.window(S, "-y", -0.9, -2.1, 1.05, 0.5, 0.7, tim, D["glass"], sill_mat=pa)
    K.flower_box(S, "-y", -0.9, -2.1, 0.72, 0.66, trim, D["leaf"], D["fl"], seed=3)
    K.door(S, "-y", -0.9, -1.2, 0.65, 1.5, trim, tim, D["iron"], z0=0.3, step_mat=pa)
    K.window(S, "+x", -0.7, 0.0, 1.05, 0.5, 0.7, tim, D["glass"], sill_mat=pa)
    K.door(S, "-y", -1.4, 1.45, 1.3, 1.7, M(P, "trim_door", -0.05), tim, D["iron"], z0=0.3)
    K.window(S, "+x", 2.7, 0.0, 1.5, 0.4, 0.5, tim, D["glass"])
    K.paint_roofs(S)
    K.chimney(S, -2.2, 0.3, 0.45, 0.45, 2.9, 4.1, pa, pb, tim)
    K.ivy(S, "+x", -0.7, 0.2, 0.8, 1.7, D["leaf"], seed=4, strands=2, z0=0.3)
    K.ivy(S, "-y", -0.9, -2.6, -2.35, 1.6, D["leaf"], seed=7, strands=2, spread=0.08, z0=0.3)
    for (x0, y0, z0) in ((0.25, -2.0, 0.0), (0.8, -2.0, 0.0), (0.5, -1.95, 0.4)):
        s = K.box(S, x0, x0 + 0.5, y0, y0 + 0.5, z0, z0 + 0.4, hay)
        S.put(s, (np.abs(((s.Z - z0) / 0.1) % 2 - 1) < 0.15), M(P, "thatch_dark"), 0.05)
    K.blob(S, 2.15, -1.9, 0.0, 0.55, 0.5, 0.7, [hay, M(P, "thatch_pale"), M(P, "thatch_dark")], seed=4, rough=0.2)
    s = S.sub(-0.4, 2.5, -2.3, -1.5, 0, 0.04)
    S.put(s, np.ones(s.shape, bool), dirt, 0.12)
    for x in np.arange(-3.0, 3.3, 0.75):
        K.box(S, x, x + 0.08, -2.4, -2.32, 0.0, 0.62, fence)
    K.box(S, -3.0, 3.3, -2.4, -2.33, 0.45, 0.52, fence)
    K.box(S, -3.0, 3.3, -2.4, -2.33, 0.22, 0.29, fence)
    s = S.sub(-3.0, 3.3, -3.95, -2.5, 0, 0.5)
    row = ((s.Y / 0.24) % 1)
    stalk = (np.abs(row - 0.5) < 0.2) & (hsh(np.floor(s.X / 0.045) * 1.3, np.floor(s.Y / 0.24)) < 0.72)
    hgt = 0.22 + 0.16 * hsh(np.floor(s.X / 0.09) * 3.1, np.floor(s.Y / 0.24) * 1.7)
    head = (s.Z > hgt - 0.09)
    wm = np.where(head, M(P, "wheat"), M(P, "wheat", -0.1))
    soil = np.where(hsh(np.floor(s.X / 0.1), np.floor(s.Y / 0.1)) > 0.5, M(P, "dirt_path", -0.2), M(P, "plinth_dark"))
    S.put(s, (stalk & (s.Z < hgt)) | (s.Z < 0.05), np.where(s.Z < 0.05, soil, wm), 0.1)
    return S


BUILDERS = dict(slum=d_slum, common=d_common, wealthy=d_wealthy, civic=d_civic, castle=d_castle, farm=d_farm)
REFS = dict(slum="Blacksmith Building/Blacksmith Example 1.jfif", common="building style - Nonsquare example 3.jfif",
            wealthy="Building Style C.png", civic="Temple Example.jfif", castle="Castle Example 2.jfif",
            farm="farm example 2.jfif")


def g3_render(name, ws=1.5):
    t0 = time.time()
    S = BUILDERS[name]()
    t1 = time.time()
    idx = np.where(S.occ.any((1, 2)))[0], np.where(S.occ.any((0, 2)))[0], np.where(S.occ.any((0, 1)))[0]
    lo = np.array([idx[0][0], idx[1][0], idx[2][0]]) * S.v + S.org
    hi = (np.array([idx[0][-1], idx[1][-1], idx[2][-1]]) + 1) * S.v + S.org
    sx, up = [], []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                sx.append(32 * (x + y))
                up.append(16 * (y - x) + 39.19 * z)
    sxc = (min(sx) + max(sx)) / 2
    Wp = int((max(sx) - min(sx)) * ws) + 24
    Hp = int((max(up) - min(up)) * ws) + 24
    base = int(-min(up) * ws) + 12
    scene = C.reset()
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.filter_size = 0.6
    cam = C.camera(Wp, Hp, base, ss=1)
    big = max(Wp, Hp)
    cam.data.ortho_scale = big / (C.PX_PER_UNIT * ws)
    cam.data.shift_x = sxc * ws / big
    cam.data.shift_y = (Hp / 2.0 - base) / big
    ob = S.build_mesh("day", bpy)
    t2 = time.time()
    C.render(f"{OUT}/g3_{name}.png")
    t3 = time.time()
    bpy.data.objects.remove(ob)
    ng = int((S.occ & S.glow).sum())
    pools = getattr(S, "pools", None)
    if pools:  # soft ground pools: gaussian ellipses at the world positions, projected with the same camera
        yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
        pl = np.zeros((Hp, Wp), np.float32)
        for (px, py, r) in pools:
            cx = Wp / 2 + (32 * (px + py) - sxc) * ws
            cy = Hp - base - 16 * (py - px) * ws
            rx, ry = r * 45.25 * ws, r * 22.6 * ws
            pl += np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) * 2.2)
        pl = np.clip(pl, 0, 1) * 0.55
        o = np.zeros((Hp, Wp, 4), np.float32)
        o[..., 0], o[..., 1], o[..., 2], o[..., 3] = 1.0, 0.72, 0.34, pl
        C.save_rgba(o, f"{OUT}/g3_{name}_pool.png")
    if ng:
        S.build_mesh("glow", bpy, occ=S.occ & S.glow, emit=1.0, ao=False, colour_fn=K.glow_colour)
        C.render(f"{OUT}/g3_{name}_glow.png")
    print(f"saved g3_{name}: voxels {S.count()} glow {ng} canvas {Wp}x{Hp} build {t1 - t0:.1f}s mesh {t2 - t1:.1f}s "
          f"render {t3 - t2:.1f}s Time total {time.time() - t0:.1f}s", flush=True)


def blur(a, r):
    out = a.astype(np.float32)
    for ax in (0, 1):
        for _ in range(3):
            pw = [(r + 1, r) if i == ax else (0, 0) for i in range(out.ndim)]
            c = np.cumsum(np.pad(out, pw, mode="edge"), axis=ax)
            n = 2 * r + 1
            hi = [slice(None)] * out.ndim
            lo = [slice(None)] * out.ndim
            hi[ax] = slice(n, n + out.shape[ax])
            lo[ax] = slice(0, out.shape[ax])
            out = (c[tuple(hi)] - c[tuple(lo)]) / n
    return out


def shift(a, dx, dy):
    o = np.zeros_like(a)
    h, w = a.shape[:2]
    o[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return o


def night_old(day, glow):
    a = day[..., 3:4]
    tint = np.array((0.30, 0.38, 0.62), np.float32)
    dim = np.clip(day[..., :3] * tint * 0.9 + 0.012, 0, 1)
    g = glow[..., :3] * glow[..., 3:4]
    bloom = blur(g, 4) * 1.4 + blur(g, 12) * 1.1
    pool = shift(blur(g, 20), -16, 30) * 0.9
    light = g + bloom + pool
    rgb = dim * a + light
    al = np.clip(np.maximum(a, light.max(-1, keepdims=True)), 0, 1)
    out = np.zeros_like(day)
    out[..., :3] = np.clip(rgb / np.maximum(al, 1e-4), 0, 1)
    out[..., 3:4] = al
    return out


def night(day, glow, pool=None):
    """Real overlay: crisp emissive panes (mullions stay dark), a faint spill on the frame/sill (2 px, only on the
    building), and a soft ground pool. No blur over the facade."""
    a = day[..., 3:4]
    tint = np.array((0.30, 0.38, 0.62), np.float32)
    dim = np.clip(day[..., :3] * tint * 0.9 + 0.012, 0, 1)
    g = glow[..., :3] * glow[..., 3:4]
    spill = np.clip(blur(g, 2) - g, 0, 1) * 0.35 * a
    rgb = dim * a + g + spill
    al = np.maximum(a, glow[..., 3:4])
    if pool is not None:
        pa = pool[..., 3:4]
        rgb = rgb + pool[..., :3] * pa * (1 - 0.6 * a) * (1 - g.max(-1, keepdims=True))
        al = np.maximum(al, pa * (1 - a))
    out = np.zeros_like(day)
    out[..., :3] = np.clip(rgb / np.maximum(al, 1e-4), 0, 1)
    out[..., 3:4] = np.clip(al, 0, 1)
    return out


def g3_thatch():
    def crop2(im, f):
        h, w = im.shape[:2]
        c = im[int(f[1] * h):int(f[3] * h), int(f[0] * w):int(f[2] * w)]
        return np.repeat(np.repeat(c, 2, 0), 2, 1)
    items = []
    for n, f in (("slum", (0.12, 0.05, 0.85, 0.5)), ("farm", (0.25, 0.05, 0.88, 0.55))):
        b, a_ = bbox_crop(ld(f"g3_{n}_thatch_before")), bbox_crop(ld(f"g3_{n}"))
        items.append((n.upper() + "  1.5X", b, a_))
        items.append((n.upper() + "  ROOF 2X CROP", crop2(b, f), crop2(a_, f)))
    gap = 16
    W = max(it[1].shape[1] + it[2].shape[1] + 3 * gap for it in items)
    Hs = [max(it[1].shape[0], it[2].shape[0]) + 26 for it in items]
    m = blank(W, sum(Hs), (0.12, 0.11, 0.10))
    y = 0
    for (name, b, a_), h in zip(items, Hs):
        text(m, name + "  BEFORE", gap, y + 4, 2)
        text(m, "AFTER", 2 * gap + b.shape[1], y + 4, 2)
        paste(m, b, gap, y + 26)
        paste(m, a_, 2 * gap + b.shape[1], y + 26)
        y += h
    C.save_rgba(m, f"{OUT}/g3_thatch.png")
    print("saved g3_thatch", m.shape)


def g3_fixes():
    rows = []
    for n in ("slum", "farm"):
        rows.append((n.upper(), bbox_crop(ld(f"g3_{n}_before")), bbox_crop(ld(f"g3_{n}"))))
    bd, bg = ld("g3_common_before_day"), ld("g3_common_before_glow")
    rows.append(("COMMON NIGHT", bbox_crop(night_old(bd, bg)),
                 bbox_crop(night(ld("g3_common"), ld("g3_common_glow"), ld("g3_common_pool")))))
    gap = 16
    W = max(r[1].shape[1] + r[2].shape[1] + 3 * gap for r in rows)
    Hs = [max(r[1].shape[0], r[2].shape[0]) + 26 for r in rows]
    m = blank(W, sum(Hs), (0.12, 0.11, 0.10))
    y = 0
    for (name, b, a_), h in zip(rows, Hs):
        text(m, name + "  BEFORE", gap, y + 4, 2)
        text(m, "AFTER", 2 * gap + b.shape[1], y + 4, 2)
        paste(m, b, gap, y + 26)
        paste(m, a_, 2 * gap + b.shape[1], y + 26)
        y += h
    C.save_rgba(m, f"{OUT}/g3_fixes.png")
    print("saved g3_fixes", m.shape)


def fit(img, mx=300):
    h, w = img.shape[:2]
    f = int(math.ceil(max(h, w) / mx))
    if f > 1:
        img = C.downsample(np.concatenate([img[..., :3], np.ones_like(img[..., :1])], -1), f)
    return img


def g3_montage():
    order = ["slum", "common", "wealthy", "civic", "castle", "farm"]
    panels = []
    for n in order:
        b = bbox_crop(ld(f"g3_{n}"))
        r = fit(C.load_rgba("A:/IdleRealm/reference_art/cities/" + REFS[n]))
        panels.append((n.upper(), b, r))
    day, gl = ld("g3_common"), ld("g3_common_glow")
    panels.append(("COMMON AT NIGHT  GLOW OVERLAY", bbox_crop(night(day, gl, ld("g3_common_pool"))), None))
    gap, lab = 14, 20
    rows, cur, curw = [], [], 0
    for p in panels:
        w = p[1].shape[1] + (p[2].shape[1] + gap if p[2] is not None else 0) + gap
        if cur and curw + w > 1600:
            rows.append(cur)
            cur, curw = [], 0
        cur.append(p)
        curw += w
    rows.append(cur)
    pw = lambda p: p[1].shape[1] + (p[2].shape[1] + gap if p[2] is not None else 0) + gap
    heights = [max(max(p[1].shape[0], p[2].shape[0] if p[2] is not None else 0) for p in r) + lab + gap for r in rows]
    Wt = max(sum(pw(p) for p in r) for r in rows)
    m = blank(Wt, sum(heights), (0.12, 0.11, 0.10))
    y = 0
    for r, hrow in zip(rows, heights):
        x = gap // 2
        for name, b, ref in r:
            text(m, name, x, y + 4, 2)
            paste(m, b, x, y + hrow - gap - b.shape[0])
            x += b.shape[1] + gap
            if ref is not None:
                paste(m, ref, x - gap // 2 + 4, y + lab)
                x += ref.shape[1] + gap
        y += hrow
    C.save_rgba(m, f"{OUT}/g3_districts.png")
    print("saved g3_districts", m.shape, [[p[0] for p in r] for r in rows])


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    opt = {a.split("=")[0].lstrip("-"): (a.split("=")[1] if "=" in a else "1") for a in argv}
    os.makedirs(OUT, exist_ok=True)
    if "district" in opt:
        g3_render(opt["district"])
        return
    if "g3thatch" in opt:
        g3_thatch()
        return
    if "g3fixes" in opt:
        g3_fixes()
        return
    if "g3montage" in opt:
        g3_montage()
        return
    if "phones" in opt:
        phones()
        return
    if "montage" in opt:
        montage()
        return
    style = int(opt["style"])
    half = opt.get("half")
    scale = int(opt.get("scale", "2" if style in (2, 3, 4, 5) else "1"))
    suffix = f"_{half}" if half else ""
    t0 = time.time()
    if style == 4:  # pure post-process of the smooth 2x render
        raw = C.load_rgba(f"{OUT}/raw3_2x{suffix}.png")
        if not half:
            pal = kmeans_palette(raw[::2, ::2], 28)
            np.save(f"{OUT}/palette.npy", pal)
        else:
            pal = np.load(f"{OUT}/palette.npy")
        C.save_rgba(pixelise(raw, pal), f"{OUT}/style4{suffix}.png")
        print("saved style4", f"Time {time.time() - t0:.1f}s")
        return
    scene = C.reset()
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    ss = 2 if style in (2, 3, 5) else 1
    if style == 5:
        scene.render.filter_size = 0.8
    C.camera(W, H, BASE, ss=ss)
    C.lights()
    ws = float(opt.get("world-scale", "1"))
    if ws != 1.0:  # world scale: same 3 px voxels on a bigger canvas, so more voxels
        cam = bpy.context.scene.camera
        scene.render.resolution_x, scene.render.resolution_y = int(W * ws), int(H * ws)
        cam.data.ortho_scale = max(W * ws, H * ws) / C.PX_PER_UNIT / ws
        cam.data.shift_y = (H * ws / 2.0 - BASE * ws) / max(W * ws, H * ws)
        cam.data.ortho_scale = max(W * ws, H * ws) / (C.PX_PER_UNIT * ws)
    if style in (1, 2):
        v = (3.0 if style == 1 else 1.5) / (C.PX_PER_UNIT * ws)
        occ, col, em, v = build_field(v, half, ws)
        ob = voxel_mesh(occ, col, em, v)
        print("voxels", int(occ.sum()), "faces", len(ob.data.polygons), f"build {time.time() - t0:.1f}s", flush=True)
    else:
        Smooth(style == 5, half).build()
    t1 = time.time()
    path = f"{OUT}/" + {1: "style1" if ws == 1.0 else f"ws_house_{ws}", 2: "style2_2x", 3: "raw3_2x", 5: "raw5_2x"}[style] + suffix + ".png"
    C.render(path)
    print(f"saved {path} Time render {time.time() - t1:.1f}s total {time.time() - t0:.1f}s", flush=True)
    px = C.load_rgba(path)
    if style == 2:
        C.save_rgba(C.downsample(px, 2), f"{OUT}/style2_game{suffix}.png")
    elif style == 3:
        C.save_rgba(C.downsample(px, 2), f"{OUT}/style3{suffix}.png")
    elif style == 5:
        C.save_rgba(toonify(px), f"{OUT}/style5{suffix}.png")


main()
