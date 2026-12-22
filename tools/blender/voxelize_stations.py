"""Voxelize the 12 updated station GLBs from A:/IdleRealm-stations/assets/models/stations/
at IdleRealm's 1/168 world-unit standard (VoxelCanvas + hero_v6.render_engine.build_blender_mesh),
and render all 4 isometric facings (S, E, N, W) matching kit3_render.py projection at scale 4.0.

Usage:
  A:/Tools/blender/blender.exe -b --python tools/blender/voxelize_stations.py
  A:/Tools/blender/blender.exe -b --python tools/blender/voxelize_stations.py -- --only=forge,smelter
"""
import json
import math
import os
import sys

import bpy
import mathutils
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import common as C  # noqa: E402
from hero_v6.sdf_core import VoxelCanvas, MAT_CLOTH, MAT_LEATHER, MAT_STEEL, MAT_GOLD  # noqa: E402
from hero_v6.render_engine import build_blender_mesh  # noqa: E402

SRC_DIR = r"A:\IdleRealm-stations\assets\models\stations"
OUT_DIR = os.path.join(REPO, "build", "stations_vox168")
VOX = 1.0 / 168.0

# Exact kit3_render.py isometric projection at scale 4.0 (256 px per cell wide)
SCALE = 4.0
PX = 64.0 / math.sqrt(2.0) * SCALE
RX = 32.0 * SCALE
RY = 16.0 * SCALE
RZ = 64.0 / math.sqrt(2.0) * math.cos(math.radians(30.0)) * SCALE
ROT = mathutils.Euler((math.pi / 2.0 - C.ELEVATION, 0.0, math.radians(45.0)), "XYZ")
MARGIN = 8

FACINGS = [
    ("S", 0.0),
    ("E", math.radians(90.0)),
    ("N", math.radians(180.0)),
    ("W", math.radians(270.0)),
]

# Station specs:
#   tag: furniture.json tag
#   glb: filename in SRC_DIR
#   cells: [along_wall, deep]
#   rot_z_deg: Z rotation applied to raw GLB so front faces -Y (game S) and width runs along X
#   target_x: target width along X in world cells (aspect ratio preserved across X/Y/Z)
#   max_y: optional cap on depth along Y (scales uniformly if needed)
#   max_z: optional cap on height along Z (scales uniformly if needed)
#   center_xy: (cx, cy) in S-facing cell space where (0,0) is anchor cell center
#              For [2,1] pieces: x spans [-0.5, +1.5] -> cx = +0.50; back wall at y = +0.50
#              For [2,2] smelter: cells (0,0),(1,0),(0,-1),(1,-1) in map -> Blender (0,0),(1,0),(0,1),(1,1) -> cx=+0.5, cy=+0.5
#   style: material hint for VoxelCanvas
#   floor_cut: None or (z_frac, max_lum) to strip dark flat floor polygons near z_min
STATIONS = [
    dict(tag="forge",           glb="Forge - 2x1.glb",
         cells=[2, 1], rot_z_deg=-90, target_x=1.88, max_y=0.98, max_z=2.35,
         center_xy=(0.50, 0.04), style="wood", floor_cut=None),
    dict(tag="smelter",         glb="Smelter - 2x1.glb",
         cells=[2, 2], rot_z_deg=0,   target_x=1.42, max_y=1.42, max_z=1.55,
         center_xy=(0.50, 0.62), style="wood", floor_cut=(0.055, 0.25)),
    dict(tag="fletching_bench", glb="Fletchers Station - 2x1.glb",
         cells=[2, 1], rot_z_deg=0,   target_x=1.88, max_y=0.96, max_z=1.30,
         center_xy=(0.50, 0.04), style="wood", floor_cut=None),
    dict(tag="loom",            glb="Loom Station - 2x1.glb",
         cells=[2, 1], rot_z_deg=0,   target_x=2.32, max_y=1.40, max_z=1.70,
         center_xy=(0.50, 0.02), style="cloth", floor_cut=None),
    dict(tag="spinning_wheel",  glb="Spinning Wheel Station - 1x1.glb",
         cells=[1, 1], rot_z_deg=-90, target_x=1.42, max_y=1.05, max_z=1.55,
         center_xy=(0.00, 0.08), style="wood", floor_cut=None),
    dict(tag="cooking_pot",     glb="Cooking Pot (Clean up floor) - 1x1.glb",
         cells=[1, 1], rot_z_deg=0,   target_x=1.22, max_y=1.25, max_z=1.32,
         center_xy=(0.00, 0.00), style="metal", floor_cut=(0.055, 0.25)),
    dict(tag="cauldron",        glb="Cauldron Station - 1x1.glb",
         cells=[1, 1], rot_z_deg=-90, target_x=1.68, max_y=1.15, max_z=1.62,
         center_xy=(0.00, 0.00), style="potion", floor_cut=None),
    dict(tag="alchemist_table", glb="Alchemist Station (Clean up floor) - 2x1.glb",
         cells=[2, 1], rot_z_deg=0,   target_x=1.88, max_y=0.98, max_z=1.35,
         center_xy=(0.50, 0.04), style="potion", floor_cut=(0.065, 0.25)),
    dict(tag="enchanter_table", glb="Enchanters Station - 2x1.glb",
         cells=[2, 1], rot_z_deg=-90, target_x=1.88, max_y=0.98, max_z=1.40,
         center_xy=(0.50, 0.04), style="potion", floor_cut=None),
    dict(tag="scribe_table",    glb="Scribes Station - 2x1.glb",
         cells=[2, 1], rot_z_deg=-90, target_x=1.88, max_y=0.98, max_z=1.40,
         center_xy=(0.50, 0.04), style="wood", floor_cut=None),
    dict(tag="training_dummy",  glb="Training Dummy - 1x1.glb",
         cells=[1, 1], rot_z_deg=0,   target_x=1.32, max_y=0.80, max_z=1.22,
         center_xy=(0.00, 0.00), style="wood", floor_cut=None),
    dict(tag="target",          glb="Archery Target Station - 1x1.glb",
         cells=[1, 1], rot_z_deg=0,   target_x=0.94, max_y=0.90, max_z=1.22,
         center_xy=(0.00, 0.04), style="wood", floor_cut=(0.055, 0.25)),
]


def proj(x, y, z):
    return RX * (x + y), -(RY * (y - x) + RZ * z)


def corners_of(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def win_of(pts, pad=MARGIN):
    xs, ys = zip(*(proj(*p) for p in pts))
    x0, y0 = math.floor(min(xs)) - pad, math.floor(min(ys)) - pad
    x1, y1 = math.ceil(max(xs)) + pad, math.ceil(max(ys)) + pad
    return (x0, y0, max(2, x1 - x0), max(2, y1 - y0))


def setup_eevee_iso():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "BLENDER_EEVEE_NEXT") else "BLENDER_EEVEE"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.filter_size = 0.8

    w = bpy.data.worlds.new("W")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.88, 0.90, 0.96, 1.0)
        bg.inputs[1].default_value = 0.30

    # Key sun matching kit3_render direction (upper-left-front)
    to_light = (ROT.to_matrix() @ Vector((-0.75, 0.55, 0.55))).normalized()
    l1 = bpy.data.lights.new("KeySun", "SUN")
    l1.energy = 1.70
    l1.color = (1.0, 0.95, 0.88)
    o1 = bpy.data.objects.new("KeySun", l1)
    scene.collection.objects.link(o1)
    o1.rotation_euler = (-to_light).to_track_quat("-Z", "Y").to_euler()

    # Soft cool fill from opposite side so shadowed sides stay readable
    l2 = bpy.data.lights.new("FillSun", "SUN")
    l2.energy = 0.42
    l2.color = (0.82, 0.88, 1.0)
    o2 = bpy.data.objects.new("FillSun", l2)
    scene.collection.objects.link(o2)
    o2.rotation_euler = (to_light * Vector((1, 1, -0.5))).to_track_quat("-Z", "Y").to_euler()

    # Subtle rim sun
    l3 = bpy.data.lights.new("RimSun", "SUN")
    l3.energy = 0.32
    l3.color = (1.0, 0.97, 0.92)
    o3 = bpy.data.objects.new("RimSun", l3)
    scene.collection.objects.link(o3)
    o3.rotation_euler = (math.radians(35), 0, math.radians(150))

    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.clip_start, cd.clip_end = 0.1, 300.0
    co = bpy.data.objects.new("Cam", cd)
    co.rotation_euler = ROT
    co.location = ROT.to_matrix() @ Vector((0.0, 0.0, 100.0))
    scene.collection.objects.link(co)
    scene.camera = co
    return scene, co, cd


def set_window(scene, win):
    x0, y0, w, h = win
    big = max(w, h)
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    cd = scene.camera.data
    cd.ortho_scale = big / PX
    cd.shift_x = (x0 + w / 2.0) / big
    cd.shift_y = -(y0 + h / 2.0) / big


def enhance_colors(rgb, lift_gamma=0.95, gain=0.96, sat_boost=1.22):
    c = np.clip(rgb, 0.0, 1.0)
    c = np.power(c, lift_gamma) * gain
    c = np.clip(c, 0.0, 1.0)
    lum = (0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2])[..., None]
    c = lum + (c - lum) * sat_boost
    return np.clip(c, 0.0, 1.0).astype(np.float32)


def sample_glb_to_canvas(spec):
    """Import GLB, orient to S-facing, strip floor plane if specified, fit to target world cells,
    and voxelize at exact 1/168 world-unit resolution."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    glb_path = os.path.join(SRC_DIR, spec["glb"])
    bpy.ops.import_scene.gltf(filepath=glb_path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]

    rng = np.random.default_rng(42)
    rot_m = np.array(mathutils.Matrix.Rotation(math.radians(spec["rot_z_deg"]), 3, "Z"), dtype=np.float32)

    tri_A, tri_B, tri_C = [], [], []
    tri_UV0, tri_UV1, tri_UV2 = [], [], []
    tex_list = []

    for o in meshes:
        me = o.data
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        if nt == 0:
            continue
        mw = np.array(o.matrix_world, dtype=np.float32)
        vco = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", vco)
        vco = vco.reshape(-1, 3)
        vco = (np.c_[vco, np.ones(len(vco), np.float32)] @ mw.T)[:, :3]
        vco = vco @ rot_m.T

        uvl = np.zeros(len(me.loops) * 2, np.float32)
        me.uv_layers.active.data.foreach_get("uv", uvl)
        uvl = uvl.reshape(-1, 2)

        tl = np.zeros(nt * 3, np.int32)
        me.loop_triangles.foreach_get("loops", tl)
        tl = tl.reshape(-1, 3)
        tv = np.zeros(nt * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tv)
        tv = tv.reshape(-1, 3)

        img = None
        for m in me.materials:
            if m and m.use_nodes:
                for nd in m.node_tree.nodes:
                    if nd.type == "TEX_IMAGE" and nd.image is not None:
                        img = nd.image
                        break
            if img:
                break
        if img is None:
            continue
        W, H = img.size
        buf = np.empty(W * H * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        tex = buf.reshape(H, W, 4)[:, :, :3]

        A = vco[tv[:, 0]]
        B = vco[tv[:, 1]]
        C_ = vco[tv[:, 2]]
        UV0 = uvl[tl[:, 0]]
        UV1 = uvl[tl[:, 1]]
        UV2 = uvl[tl[:, 2]]

        tri_A.append(A); tri_B.append(B); tri_C.append(C_)
        tri_UV0.append(UV0); tri_UV1.append(UV1); tri_UV2.append(UV2)
        tex_list.append((tex, W, H, len(A)))

    A_all = np.concatenate(tri_A, axis=0)
    B_all = np.concatenate(tri_B, axis=0)
    C_all = np.concatenate(tri_C, axis=0)
    UV0_all = np.concatenate(tri_UV0, axis=0)
    UV1_all = np.concatenate(tri_UV1, axis=0)
    UV2_all = np.concatenate(tri_UV2, axis=0)

    # Single texture per GLB (all 12 GLBs are single-mesh single-texture)
    tex, W, H, _ = tex_list[0]

    # Strip flat dark floor triangles if requested
    if spec["floor_cut"] is not None:
        z_frac, max_lum = spec["floor_cut"]
        all_z = np.concatenate([A_all[:, 2], B_all[:, 2], C_all[:, 2]])
        z_min, z_max = float(all_z.min()), float(all_z.max())
        z_cut = z_min + (z_max - z_min) * z_frac

        tri_z_max = np.maximum(np.maximum(A_all[:, 2], B_all[:, 2]), C_all[:, 2])
        tri_uv_mid = (UV0_all + UV1_all + UV2_all) / 3.0
        u_m = np.clip((tri_uv_mid[:, 0] * W).astype(int), 0, W - 1)
        v_m = np.clip((tri_uv_mid[:, 1] * H).astype(int), 0, H - 1)
        c_m = tex[v_m, u_m]
        lum = 0.299 * c_m[:, 0] + 0.587 * c_m[:, 1] + 0.114 * c_m[:, 2]

        # Normal flatness
        nrm = np.cross(B_all - A_all, C_all - A_all)
        nlen = np.linalg.norm(nrm, axis=1) + 1e-8
        nz = np.abs(nrm[:, 2]) / nlen

        # Remove any triangle sitting inside the thin bottom floor slab (z <= z_cut)
        # that is either dark, flat, or extends outside the upper body's XY footprint
        upper_mask = tri_z_max > z_cut
        u_pts = np.concatenate([A_all[upper_mask], B_all[upper_mask], C_all[upper_mask]], axis=0)
        ux0, uy0 = float(u_pts[:, 0].min()) - 0.02, float(u_pts[:, 1].min()) - 0.02
        ux1, uy1 = float(u_pts[:, 0].max()) + 0.02, float(u_pts[:, 1].max()) + 0.02
        tri_mid = (A_all + B_all + C_all) / 3.0
        outside_body = (tri_mid[:, 0] < ux0) | (tri_mid[:, 0] > ux1) | (tri_mid[:, 1] < uy0) | (tri_mid[:, 1] > uy1)

        is_floor = (tri_z_max <= z_cut) & ((lum <= max_lum) | (nz >= 0.70) | outside_body)
        keep = ~is_floor
        removed = int(is_floor.sum())
        A_all, B_all, C_all = A_all[keep], B_all[keep], C_all[keep]
        UV0_all, UV1_all, UV2_all = UV0_all[keep], UV1_all[keep], UV2_all[keep]
        print(f"  [{spec['tag']}] floor cleanup removed {removed}/{len(keep)} triangles")

    # Compute cleaned bbox and uniform world scale
    verts_clean = np.concatenate([A_all, B_all, C_all], axis=0)
    lo = verts_clean.min(axis=0)
    hi = verts_clean.max(axis=0)
    sz = hi - lo

    scale = spec["target_x"] / max(float(sz[0]), 1e-4)
    if spec.get("max_y") and sz[1] * scale > spec["max_y"]:
        scale = spec["max_y"] / float(sz[1])
    if spec.get("max_z") and sz[2] * scale > spec["max_z"]:
        scale = spec["max_z"] / float(sz[2])

    cx_raw = (lo[0] + hi[0]) * 0.5
    cy_raw = (lo[1] + hi[1]) * 0.5
    z0_raw = lo[2]
    cx_tgt, cy_tgt = spec["center_xy"]

    def to_world(P):
        out = np.empty_like(P)
        out[:, 0] = (P[:, 0] - cx_raw) * scale + cx_tgt
        out[:, 1] = (P[:, 1] - cy_raw) * scale + cy_tgt
        out[:, 2] = (P[:, 2] - z0_raw) * scale
        return out

    Aw = to_world(A_all)
    Bw = to_world(B_all)
    Cw = to_world(C_all)

    world_lo = np.minimum(np.minimum(Aw.min(0), Bw.min(0)), Cw.min(0))
    world_hi = np.maximum(np.maximum(Aw.max(0), Bw.max(0)), Cw.max(0))
    wsz = world_hi - world_lo
    print(f"  [{spec['tag']}] world size=({wsz[0]:.2f}, {wsz[1]:.2f}, {wsz[2]:.2f}) center=({cx_tgt:.2f},{cy_tgt:.2f})")

    # Convert to 1/168 voxel coordinates
    inv_v = 1.0 / VOX
    Av, Bv, Cv = Aw * inv_v, Bw * inv_v, Cw * inv_v
    area = 0.5 * np.linalg.norm(np.cross(Bv - Av, Cv - Av), axis=1)
    ns = np.maximum(1, np.ceil(area * 10.0).astype(int))
    ti = np.repeat(np.arange(len(Av)), ns)
    r1 = np.sqrt(rng.random(len(ti))).astype(np.float32)
    r2 = rng.random(len(ti)).astype(np.float32)
    w0, w1, w2 = 1.0 - r1, r1 * (1.0 - r2), r1 * r2

    P = Av[ti] * w0[:, None] + Bv[ti] * w1[:, None] + Cv[ti] * w2[:, None]
    UV = UV0_all[ti] * w0[:, None] + UV1_all[ti] * w1[:, None] + UV2_all[ti] * w2[:, None]

    # Include corners + edge midpoints so thin edges never drop
    Pc = np.r_[Av, Bv, Cv, (Av + Bv) * 0.5, (Bv + Cv) * 0.5, (Cv + Av) * 0.5]
    UVc = np.r_[UV0_all, UV1_all, UV2_all, (UV0_all + UV1_all) * 0.5, (UV1_all + UV2_all) * 0.5, (UV2_all + UV0_all) * 0.5]
    P = np.r_[P, Pc]
    UV = np.r_[UV, UVc]

    u_idx = np.clip((UV[:, 0] * W).astype(int), 0, W - 1)
    v_idx = np.clip((UV[:, 1] * H).astype(int), 0, H - 1)
    COL = tex[v_idx, u_idx]

    vlo = np.floor(P.min(0)) - 1
    vhi = np.ceil(P.max(0)) + 1
    shape = (vhi - vlo).astype(int) + 1
    idx = np.floor(P - vlo).astype(int)
    flat = np.ravel_multi_index(idx.T, shape)
    n = int(np.prod(shape))
    cnt = np.bincount(flat, minlength=n).astype(np.float32)
    rgb = np.stack([np.bincount(flat, COL[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1.0)[:, None]

    occ = (cnt > 0).reshape(shape)
    rgb = rgb.reshape(tuple(shape) + (3,))
    rgb = enhance_colors(rgb)

    style = spec["style"]
    mat = np.zeros(shape, dtype=np.uint8)
    sat = rgb.max(-1) - rgb.min(-1)
    if style == "metal":
        is_steel = occ & (sat < 0.22)
        rgb[is_steel] *= 0.78
        mat[occ] = MAT_LEATHER
        mat[is_steel] = MAT_STEEL
    elif style == "potion":
        is_glass = occ & (sat > 0.24)
        mat[occ] = MAT_LEATHER
        mat[is_glass] = MAT_GOLD
    elif style == "cloth":
        mat[occ] = MAT_CLOTH
    else:
        mat[occ] = MAT_LEATHER

    cv = VoxelCanvas(nx=shape[0], ny=shape[1], nz=shape[2],
                     x0=float(vlo[0]) + 0.5, y0=float(vlo[1]) + 0.5, z0=float(vlo[2]) + 0.5)
    cv.occ[:] = occ
    cv.rgb[:] = rgb
    cv.mat[:] = mat
    print(f"  [{spec['tag']}] voxelized 1/168: {int(occ.sum())} voxels, grid={shape.tolist()}")
    return cv, world_lo, world_hi


def build_and_render_station(spec):
    cv, world_lo, world_hi = sample_glb_to_canvas(spec)
    hv, _, _ = cv.height_voxels()
    tag = spec["tag"]

    scene, co, cd = setup_eevee_iso()
    root, objs, vs, quads = build_blender_mesh(cv, target_world_height=hv * VOX, canonical_height=hv)

    # Align built voxel mesh exactly to world_lo..world_hi (build_blender_mesh centers XY at 0 and puts Z_min at 0)
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
    by0, by1 = min(p.y for p in pts), max(p.y for p in pts)
    bz0 = min(p.z for p in pts)
    dx = (world_lo[0] + world_hi[0]) * 0.5 - (bx0 + bx1) * 0.5
    dy = (world_lo[1] + world_hi[1]) * 0.5 - (by0 + by1) * 0.5
    dz = -bz0
    # Move mesh objects under a pivot at (0, 0, 0) so Z rotation orbits cell (0,0) center
    pivot = bpy.data.objects.new(f"Pivot_{tag}", None)
    scene.collection.objects.link(pivot)
    pivot.location = (0.0, 0.0, 0.0)
    root.parent = pivot
    root.location = (dx, dy, dz)
    bpy.context.view_layer.update()

    # Compute exact S-facing world bbox after alignment
    pts_s = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    s_lo = (min(p.x for p in pts_s), min(p.y for p in pts_s), min(p.z for p in pts_s))
    s_hi = (max(p.x for p in pts_s), max(p.y for p in pts_s), max(p.z for p in pts_s))

    meta_out = {}
    for fname, ang in FACINGS:
        pivot.rotation_euler = (0.0, 0.0, ang)
        bpy.context.view_layer.update()
        # Rotate bbox corners by ang around Z to compute tight projection window
        ca, sa = math.cos(ang), math.sin(ang)
        rcorners = [(x * ca - y * sa, x * sa + y * ca, z) for (x, y, z) in corners_of(s_lo, s_hi)]
        win = win_of(rcorners, pad=MARGIN)
        set_window(scene, win)
        pid = f"{tag}_{fname}"
        out_png = os.path.join(OUT_DIR, f"{pid}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        meta_out[pid] = {
            "tag": tag,
            "facing": fname,
            "cells": spec["cells"],
            "scale": SCALE,
            "anchor": [-win[0], -win[1]],
            "size": [win[2], win[3]],
            "file": out_png,
        }
        print(f"  Rendered {pid}: {win[2]}x{win[3]} anchor={[-win[0], -win[1]]}", flush=True)
    return meta_out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    only = None
    for a in sys.argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))

    meta_path = os.path.join(OUT_DIR, "stations_meta.json")
    all_meta = {}
    if os.path.exists(meta_path):
        try:
            all_meta = json.load(open(meta_path, encoding="utf-8"))
        except Exception:
            all_meta = {}

    for spec in STATIONS:
        if only is not None and spec["tag"] not in only:
            continue
        print(f"=== Processing {spec['tag']} ({spec['glb']}) ===", flush=True)
        m = build_and_render_station(spec)
        all_meta.update(m)
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(all_meta, fh, indent=2, sort_keys=True)

    print("DONE! Wrote", meta_path, flush=True)


if __name__ == "__main__":
    main()
