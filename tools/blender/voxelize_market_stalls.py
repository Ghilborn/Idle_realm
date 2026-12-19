"""Voxelize Market Stall 1, Market Stall 2, and all 19 Stall Items at 1/168 u resolution.

Uses IdleRealm's VoxelCanvas + hero_v6.render_engine.build_blender_mesh pipeline.

Run:
  A:/Tools/blender/blender.exe -b --python tools/blender/voxelize_market_stalls.py -- items
  A:/Tools/blender/blender.exe -b --python tools/blender/voxelize_market_stalls.py -- stalls
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

from hero_v6.sdf_core import VoxelCanvas, MAT_CLOTH, MAT_LEATHER, MAT_STEEL, MAT_GOLD
from hero_v6.render_engine import build_blender_mesh

SRC_DIR = os.path.join(REPO, "assets", "models", "market")
WORK_DIR = os.path.join(REPO, "build", "market_stalls_vox")
VOX = 1.0 / 168.0

# 19 clean items from Market Stall - Items.glb (name, wx0, wx1, wy0, wy1, style)
ITEM_BBOXES = [
    ("helmet",      -0.333, -0.216, -0.038,  0.058, "metal"),
    ("potion_rack", -0.305, -0.203, -0.274, -0.094, "potion"),
    ("shield",      -0.279, -0.145,  0.231,  0.462, "metal"),
    ("armor",       -0.267, -0.109,  0.061,  0.206, "metal"),
    ("jar_a",       -0.244, -0.173, -0.381, -0.320, "clay"),
    ("book",        -0.188, -0.066, -0.028,  0.056, "leather"),
    ("potion_blue", -0.135, -0.063, -0.368, -0.302, "potion"),
    ("bread",       -0.132, -0.063, -0.295, -0.241, "food"),
    ("bow",         -0.129,  0.178,  0.376,  0.472, "wood"),
    ("bottles",     -0.124, -0.063, -0.229, -0.112, "potion"),
    ("weapons",     -0.076,  0.203,  0.063,  0.338, "metal"),
    ("jars_b",      -0.048,  0.074, -0.368, -0.305, "clay"),
    ("potions_c",   -0.046,  0.071, -0.160, -0.099, "potion"),
    ("fish_plate",  -0.046,  0.056, -0.289, -0.234, "food"),
    ("rolls",       -0.030,  0.079, -0.223, -0.175, "food"),
    ("axe",         -0.008,  0.223, -0.076,  0.046, "metal"),
    ("scrolls",      0.084,  0.234, -0.355, -0.236, "cloth"),
    ("cloth_roll",   0.104,  0.218, -0.216, -0.163, "cloth"),
    ("gauntlet",     0.109,  0.231, -0.132, -0.053, "metal"),
]


def setup_studio(res=256):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "BLENDER_EEVEE_NEXT") else "BLENDER_EEVEE"
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"

    w = bpy.data.worlds.new("W")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.95, 0.95, 0.98, 1.0)
        bg.inputs[1].default_value = 0.35

    # Key sun (front-top-right)
    l1 = bpy.data.lights.new("KeySun", "SUN")
    l1.energy = 1.75
    l1.color = (1.0, 0.96, 0.90)
    o1 = bpy.data.objects.new("KeySun", l1)
    scene.collection.objects.link(o1)
    o1.rotation_euler = (math.radians(48), math.radians(10), math.radians(32))

    # Cool fill sun (opposite side so shadows show detail)
    l2 = bpy.data.lights.new("FillSun", "SUN")
    l2.energy = 0.50
    l2.color = (0.82, 0.90, 1.0)
    o2 = bpy.data.objects.new("FillSun", l2)
    scene.collection.objects.link(o2)
    o2.rotation_euler = (math.radians(60), 0, math.radians(-135))

    # Subtle rim sun from behind
    l3 = bpy.data.lights.new("RimSun", "SUN")
    l3.energy = 0.45
    l3.color = (1.0, 0.98, 0.94)
    o3 = bpy.data.objects.new("RimSun", l3)
    scene.collection.objects.link(o3)
    o3.rotation_euler = (math.radians(35), 0, math.radians(150))

    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    co = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    return scene, co, cd


def enhance_colors(rgb, lift_gamma=0.78, gain=1.18, sat_boost=1.24):
    """Lift dark Colab AO shadows and boost saturation so voxel detail pops."""
    c = np.clip(rgb, 0.0, 1.0)
    # Gamma lift + gentle gain
    c = np.power(c, lift_gamma) * gain
    c = np.clip(c, 0.0, 1.0)
    # Saturation boost around luminance
    lum = (0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2])[..., None]
    c = lum + (c - lum) * sat_boost
    return np.clip(c, 0.0, 1.0).astype(np.float32)


_TEX_CACHE = {}


def _get_tex(img):
    key = (img.name, img.size[0], img.size[1])
    if key not in _TEX_CACHE:
        W, H = img.size
        buf = np.empty(W * H * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        _TEX_CACHE[key] = buf.reshape(H, W, 4)[:, :, :3]
    return _TEX_CACHE[key]


def sample_mesh_to_canvas(objs, world_scale, style="wood", samples_per_area=18.0,
                          lift_gamma=0.78, gain=1.18, sat_boost=1.24):
    """Sample textured GLB meshes onto a 1/168 u VoxelCanvas."""
    rng = np.random.default_rng(42)
    pts_all, col_all = [], []
    hv = world_scale / VOX  # voxels per original GLB unit

    for o in objs:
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
        tex = _get_tex(img)

        A = vco[tv[:, 0]] * hv
        B = vco[tv[:, 1]] * hv
        C = vco[tv[:, 2]] * hv
        area = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
        ns = np.maximum(1, np.ceil(area * samples_per_area).astype(int))
        ti = np.repeat(np.arange(nt), ns)
        r1 = np.sqrt(rng.random(len(ti))).astype(np.float32)
        r2 = rng.random(len(ti)).astype(np.float32)
        w0, w1, w2 = 1.0 - r1, r1 * (1.0 - r2), r1 * r2

        P = A[ti] * w0[:, None] + B[ti] * w1[:, None] + C[ti] * w2[:, None]
        UV = uvl[tl[ti, 0]] * w0[:, None] + uvl[tl[ti, 1]] * w1[:, None] + uvl[tl[ti, 2]] * w2[:, None]

        # Include corners + edge midpoints so thin edges never drop
        Pc = np.r_[A, B, C, (A + B) * 0.5, (B + C) * 0.5, (C + A) * 0.5]
        UVc = np.r_[
            uvl[tl[:, 0]], uvl[tl[:, 1]], uvl[tl[:, 2]],
            (uvl[tl[:, 0]] + uvl[tl[:, 1]]) * 0.5,
            (uvl[tl[:, 1]] + uvl[tl[:, 2]]) * 0.5,
            (uvl[tl[:, 2]] + uvl[tl[:, 0]]) * 0.5,
        ]
        P = np.r_[P, Pc]
        UV = np.r_[UV, UVc]

        u_idx = np.clip((UV[:, 0] * W).astype(int), 0, W - 1)
        v_idx = np.clip((UV[:, 1] * H).astype(int), 0, H - 1)
        col = tex[v_idx, u_idx]
        pts_all.append(P)
        col_all.append(col)

    P = np.concatenate(pts_all, axis=0)
    COL = np.concatenate(col_all, axis=0)

    lo = np.floor(P.min(0)) - 1
    hi = np.ceil(P.max(0)) + 1
    shape = (hi - lo).astype(int) + 1
    idx = np.floor(P - lo).astype(int)
    flat = np.ravel_multi_index(idx.T, shape)
    n = int(np.prod(shape))
    cnt = np.bincount(flat, minlength=n).astype(np.float32)
    rgb = np.stack([np.bincount(flat, COL[:, k], minlength=n) for k in range(3)], 1) / np.maximum(cnt, 1.0)[:, None]

    occ = (cnt > 0).reshape(shape)
    rgb = rgb.reshape(tuple(shape) + (3,))
    rgb = enhance_colors(rgb, lift_gamma=lift_gamma, gain=gain, sat_boost=sat_boost)

    # Assign material IDs based on style + pixel saturation
    mat = np.zeros(shape, dtype=np.uint8)
    sat = rgb.max(-1) - rgb.min(-1)
    if style == "metal":
        # Darken bright steel slightly so ortho specular never clips to white
        is_steel = occ & (sat < 0.22)
        rgb[is_steel] *= 0.68
        mat[occ] = MAT_LEATHER
        mat[is_steel] = MAT_STEEL
    elif style == "potion":
        # Bright saturated glass gets glossy gold/glass finish, rest leather/wood
        is_glass = occ & (sat > 0.22)
        mat[occ] = MAT_LEATHER
        mat[is_glass] = MAT_GOLD
    elif style == "cloth":
        mat[occ] = MAT_CLOTH
    else:
        mat[occ] = MAT_LEATHER

    cv = VoxelCanvas(nx=shape[0], ny=shape[1], nz=shape[2],
                     x0=float(lo[0]) + 0.5, y0=float(lo[1]) + 0.5, z0=float(lo[2]) + 0.5)
    cv.occ[:] = occ
    cv.rgb[:] = rgb
    cv.mat[:] = mat
    return cv


def voxelize_and_render_items():
    os.makedirs(WORK_DIR, exist_ok=True)
    _TEX_CACHE.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC_DIR, "Market Stall - Items.glb"))
    obj = [o for o in bpy.data.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")

    parts = []
    for o in bpy.data.objects:
        if o.type != "MESH" or len(o.data.vertices) == 0:
            continue
        verts = [o.matrix_world @ v.co for v in o.data.vertices]
        cx = sum(v.x for v in verts) / len(verts)
        cy = sum(v.y for v in verts) / len(verts)
        parts.append((o, cx, cy))

    # Extract VoxelCanvas for each of the 19 items at 1/168 u (world_scale=2.8u across the sheet -> ~60-140 voxels per item)
    canvases = []
    for idx, (name, x0, x1, y0, y1, style) in enumerate(ITEM_BBOXES):
        grp = [o for o, cx, cy in parts if (x0 - 0.01 <= cx <= x1 + 0.01) and (y0 - 0.01 <= cy <= y1 + 0.01)]
        if not grp:
            continue
        cv = sample_mesh_to_canvas(grp, world_scale=2.8, style=style, samples_per_area=20.0,
                                   lift_gamma=1.0, gain=0.86, sat_boost=1.25)
        hv, _, _ = cv.height_voxels()
        print(f"Voxelized item {idx:02d} ({name}): {int(cv.occ.sum())} voxels, shape={cv.occ.shape}, h={hv}v")
        canvases.append((idx, name, cv))

    # Render each voxelized item in a fresh studio scene
    for idx, name, cv in canvases:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene, co, cd = setup_studio(res=256)
        hv, _, _ = cv.height_voxels()
        root, objs, vs, quads = build_blender_mesh(cv, target_world_height=hv * VOX, canonical_height=hv)
        pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
        xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
        center = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
        span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 0.15)
        cd.ortho_scale = span * 1.42
        cam_dir = Vector((2.0, -2.0, 1.65)).normalized()
        co.location = center + cam_dir * 3.0
        co.rotation_euler = (center - co.location).to_track_quat("-Z", "Y").to_euler()
        out_p = os.path.join(WORK_DIR, f"vox_item_{idx:02d}_{name}.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    print("Finished rendering all 19 voxelized items!")


def voxelize_and_render_stalls():
    os.makedirs(WORK_DIR, exist_ok=True)
    for tag, fname, world_scale, split_axis_val in [
        ("stall1", "Market Stall - Empty.glb", 2.45, -0.05),
        ("stall2", "Market Stall 2 - Empty.glb", 2.45, -0.05),
    ]:
        _TEX_CACHE.clear()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(SRC_DIR, fname))
        objs = [o for o in bpy.data.objects if o.type == "MESH"]
        cv = sample_mesh_to_canvas(objs, world_scale=world_scale, style="wood", samples_per_area=8.0,
                                   lift_gamma=1.0, gain=0.92, sat_boost=1.18)
        hv, _, _ = cv.height_voxels()
        print(f"Voxelized {tag}: {int(cv.occ.sum())} voxels, shape={cv.occ.shape}, h={hv}v")

        # Build coordinate grids in voxel space for front/back split:
        # Camera is at (+2, -2, +1.65), so camera-depth is (x - y).
        nx, ny, nz = cv.occ.shape
        gx = np.arange(nx, dtype=np.float32) + cv.origin[0]
        gy = np.arange(ny, dtype=np.float32) + cv.origin[1]
        depth = np.broadcast_to((gx[:, None, None] - gy[None, :, None]) * 0.7071, cv.occ.shape)
        mid_depth = float(np.median(depth[cv.occ])) + split_axis_val * (world_scale / VOX)

        for layer_name, mask in [
            ("full", cv.occ),
            ("back", cv.occ & (depth <= mid_depth)),
            ("front", cv.occ & (depth > mid_depth)),
        ]:
            sub = VoxelCanvas(nx=nx, ny=ny, nz=nz, x0=cv.origin[0], y0=cv.origin[1], z0=cv.origin[2])
            sub.occ[:] = mask
            sub.rgb[:] = cv.rgb
            sub.mat[:] = cv.mat
            bpy.ops.wm.read_factory_settings(use_empty=True)
            scene, co, cd = setup_studio(res=384)
            root, mobjs, vs, quads = build_blender_mesh(sub, target_world_height=hv * VOX, canonical_height=hv)
            # Keep exact same camera framing across full, back, and front!
            cd.ortho_scale = world_scale * 1.35
            center = Vector((0.0, 0.0, hv * VOX * 0.45))
            cam_dir = Vector((2.0, -2.0, 1.65)).normalized()
            co.location = center + cam_dir * 4.0
            co.rotation_euler = (center - co.location).to_track_quat("-Z", "Y").to_euler()
            out_p = os.path.join(WORK_DIR, f"vox_{tag}_{layer_name}.png")
            scene.render.filepath = out_p
            bpy.ops.render.render(write_still=True)
    print("Finished rendering voxelized stalls (full, back, front)!")


if __name__ == "__main__":
    mode = sys.argv[-1] if "--" in sys.argv else "all"
    if mode in ("items", "all"):
        voxelize_and_render_items()
    if mode in ("stalls", "all"):
        voxelize_and_render_stalls()
