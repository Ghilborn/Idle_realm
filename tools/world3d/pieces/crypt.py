#!/usr/bin/env python3
"""Blender 5.3 + Cycles gothic crypt & tomb architecture, furniture, owner TRELLIS exports & 1024px flagstone PBR maps (S5-12).

Matches the owner's crypt reference art (real bevelled staggered stone masonry courses, gothic wall arches,
bone burial niches, iron portcullis grilles, carved effigy sarcophagi with glowing melted wax candle clusters,
central gothic star floor medallions, recessed floor grates, boss thrones, and broken cutaway front rims).

Run from repo root:
  python tools/world3d/pieces/crypt.py --textures
  blender -b --python tools/world3d/pieces/crypt.py -- --owner-crypt --arch [--spp=24]
"""
import json
import math
import os
import random
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT_DIR = os.path.join(ROOT, "assets", "world3d", "pieces")
BLEND_PATH = os.path.join(ROOT, "tools", "world3d", "pieces", "crypt.blend")
CAT_PATH = os.path.join(ROOT, "data", "world3d", "pieces", "crypt.json")


# ============================================================================================================
# PART 1: Seamless 1024x1024 Weathered Gothic Flagstone Floor & Chiseled Limestone PBR Maps (blood-free!)
# ============================================================================================================

def _write_png(path: str, arr: np.ndarray) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h, w, k = arr.shape
    raw = arr.reshape(h, w * k).astype(np.uint8)
    filt = np.empty((h, w * k + 1), np.uint8)
    filt[:, 0] = 1
    filt[:, 1:1 + k] = raw[:, :k]
    filt[:, 1 + k:] = raw[:, k:] - raw[:, :-k]
    part = lambda tag, body: struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))
    color_type = {3: 2, 4: 6}[k]
    with open(path, "wb") as f:
        f.write(
            b"\x89PNG\r\n\x1a\n"
            + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0))
            + part(b"IDAT", zlib.compress(filt.tobytes(), 6))
            + part(b"IEND", b"")
        )


def _fft_noise(n: int, seed: int, freq: float, power: float = 1.6) -> np.ndarray:
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n, 1.0 / n)
    k = np.hypot(f[None, :], f[:, None])
    spec = np.fft.fft2(rng.standard_normal((n, n)))
    filt = np.where((k > 0.0) & (k < freq * 7.0), np.maximum(k, freq) ** (-power) * np.exp(-((k / (freq * 2.8)) ** 2)), 0.0)
    a = np.fft.ifft2(spec * filt).real
    return a / max(float(a.std()) * 2.2, 1e-6)


def _height_to_nrm(h: np.ndarray, strength: float, rough: np.ndarray, cav: np.ndarray) -> np.ndarray:
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(gx * gx + gy * gy + nz * nz)
    nx = np.clip((-gx * inv) * 0.5 + 0.5, 0.0, 1.0)
    ny = np.clip((-gy * inv) * 0.5 + 0.5, 0.0, 1.0)
    out = np.stack([nx, ny, np.clip(rough, 0.0, 1.0), np.clip(cav, 0.0, 1.0)], axis=-1)
    return (out * 255.0).round().astype(np.uint8)


def generate_textures() -> None:
    """Builds 1024x1024 weathered gothic crypt flagstone floor + aged chiseled limestone ashlar maps."""
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n] / float(n)

    # 1. Weathered Irregular Gothic Crypt Flagstones (large 3x4 mixed-width ancient ashlar slabs + heavy organic
    #    dust/dirt drift & cracked corners -> ZERO grid tiling / repeat artifacts, 100% blood-free!)
    rows = 4
    cols = 3
    w_u = _fft_noise(n, 4101, 3.0, 1.7) * 0.011
    w_v = _fft_noise(n, 4102, 3.0, 1.7) * 0.011
    u = (xx + w_u) % 1.0
    v = (yy + w_v) % 1.0

    # Non-uniform row heights & staggered variable-width stone courses so no two rows repeat!
    row_edges = np.array([0.0, 0.27, 0.51, 0.78, 1.0], dtype=np.float32)
    row_i = np.clip(np.searchsorted(row_edges, v, side="right") - 1, 0, rows - 1)
    r_lo = row_edges[row_i]
    r_hi = row_edges[row_i + 1]
    fv = (v - r_lo) / np.maximum(r_hi - r_lo, 1e-4)

    row_shifts = np.array([0.0, 0.37, 0.68, 0.19], dtype=np.float32)
    u_st = (u + row_shifts[row_i]) % 1.0
    col_edges = np.array([0.0, 0.38, 0.71, 1.0], dtype=np.float32)
    col_i = np.clip(np.searchsorted(col_edges, u_st, side="right") - 1, 0, cols - 1)
    c_lo = col_edges[col_i]
    c_hi = col_edges[col_i + 1]
    fu = (u_st - c_lo) / np.maximum(c_hi - c_lo, 1e-4)

    # Strong deterministic per-slab tonal, height & weathering variation
    slab_h_lut = np.random.default_rng(4201).uniform(-0.14, 0.15, (rows, cols))
    slab_c_lut = np.random.default_rng(4202).uniform(0.74, 1.24, (rows, cols))
    slab_w_lut = np.random.default_rng(4203).uniform(-0.055, 0.060, (rows, cols))
    sh = slab_h_lut[row_i, col_i]
    sc = slab_c_lut[row_i, col_i]
    sw = slab_w_lut[row_i, col_i]

    # Distance to nearest mortar seam (softened bevel + chipped irregular edges + dusty silt pockets!)
    chip = _fft_noise(n, 4105, 14.0, 1.4) * 0.022
    du = np.minimum(fu, 1.0 - fu) * (c_hi - c_lo) * 3.2 + chip
    dv = np.minimum(fv, 1.0 - fv) * (r_hi - r_lo) * 3.8 + chip
    edge_d = np.minimum(du, dv)
    bevel = np.clip((edge_d - 0.022) / 0.095, 0.0, 1.0)
    bevel = bevel * bevel * (3.0 - 2.0 * bevel)

    # Organic worn dust & ancient grit patches breaking up mortar lines across the crypt floor
    macro_dust = np.clip(0.5 + 0.5 * _fft_noise(n, 4114, 2.0, 1.8), 0.0, 1.0)
    dust_drift = np.clip((macro_dust - 0.36) * 1.9, 0.0, 0.72)
    crack_n = np.abs(_fft_noise(n, 4109, 6.0, 1.5))
    crack = np.clip((0.032 - crack_n) / 0.032, 0.0, 1.0) * bevel

    grain_m = _fft_noise(n, 4111, 11.0, 1.5)
    grain_f = _fft_noise(n, 4112, 42.0, 1.3)
    h = bevel * (0.72 + sh + grain_m * 0.11 + grain_f * 0.04) - crack * 0.26 + (1.0 - bevel) * (0.20 + grain_f * 0.06)
    h = np.clip(h * (1.0 - dust_drift * 0.35) + (0.46 + grain_f * 0.08) * (dust_drift * 0.35), 0.0, 1.0)

    # Desaturated cold limestone-slate flagstones with organic dusty earth drift (zero blood, low repeat!)
    base_r = (0.37 + sw + grain_m * 0.06 + grain_f * 0.03) * sc
    base_g = (0.36 + sw * 0.5 + grain_m * 0.055 + grain_f * 0.028) * sc
    base_b = (0.37 - sw * 0.6 + grain_m * 0.055 + grain_f * 0.028) * sc
    mortar_r, mortar_g, mortar_b = 0.17, 0.16, 0.15
    moss = (1.0 - bevel) * np.clip((_fft_noise(n, 4118, 5.0, 1.5) - 0.12) * 1.8, 0.0, 0.65)
    ar = base_r * bevel + mortar_r * (1.0 - bevel)
    ag = base_g * bevel + mortar_g * (1.0 - bevel)
    ab = base_b * bevel + mortar_b * (1.0 - bevel)
    ar = ar * (1.0 - crack * 0.40) * (1.0 - moss * 0.35) + moss * 0.09
    ag = ag * (1.0 - crack * 0.40) * (1.0 - moss * 0.12) + moss * 0.13
    ab = ab * (1.0 - crack * 0.40) * (1.0 - moss * 0.40) + moss * 0.06
    # Blend broad dusty silt sweeps across slabs so macro-scale tone varies naturally across the entire hall
    ar = np.clip(ar * (1.0 - dust_drift * 0.32) + (0.27 + grain_f * 0.04) * (dust_drift * 0.32), 0.0, 1.0)
    ag = np.clip(ag * (1.0 - dust_drift * 0.32) + (0.25 + grain_f * 0.03) * (dust_drift * 0.32), 0.0, 1.0)
    ab = np.clip(ab * (1.0 - dust_drift * 0.32) + (0.24 + grain_f * 0.03) * (dust_drift * 0.32), 0.0, 1.0)

    alb = (np.stack([ar, ag, ab], axis=-1) * 255.0).round().astype(np.uint8)
    rough = np.clip(0.70 + (1.0 - bevel) * 0.22 + dust_drift * 0.10 + grain_f * 0.08, 0.48, 0.96)
    cav = np.clip(0.32 + bevel * 0.64 - crack * 0.38 + grain_f * 0.05, 0.18, 1.0)
    nrm = _height_to_nrm(h, 9.2, rough, cav)

    _write_png(os.path.join(OUT_DIR, "cr_floor_albedo.png"), alb)
    _write_png(os.path.join(OUT_DIR, "cr_floor_nrm.png"), nrm)

    # 2. Chiseled Aged Gothic Limestone Ashlar (micro-grain, tool marks, weathered limestone pits for bevelled blocks)
    gm = _fft_noise(n, 4301, 8.0, 1.5)
    gf = _fft_noise(n, 4302, 28.0, 1.4)
    gxf = _fft_noise(n, 4303, 72.0, 1.2)
    pits = np.clip((-_fft_noise(n, 4304, 22.0, 1.3) - 0.35) * 1.8, 0.0, 1.0)
    sh2 = np.clip(0.55 + gm * 0.18 + gf * 0.11 + gxf * 0.05 - pits * 0.22, 0.0, 1.0)
    sr = np.clip(0.46 + gm * 0.07 + gf * 0.04 - pits * 0.14, 0.0, 1.0)
    sg = np.clip(0.45 + gm * 0.065 + gf * 0.038 - pits * 0.14, 0.0, 1.0)
    sb = np.clip(0.44 + gm * 0.06 + gf * 0.038 - pits * 0.12, 0.0, 1.0)
    salb = (np.stack([sr, sg, sb], axis=-1) * 255.0).round().astype(np.uint8)
    srough = np.clip(0.74 - gm * 0.10 + pits * 0.18 + gxf * 0.08, 0.48, 0.96)
    scav = np.clip(0.84 + gm * 0.12 - pits * 0.42 + gf * 0.06, 0.22, 1.0)
    snrm = _height_to_nrm(sh2, 8.5, srough, scav)

    _write_png(os.path.join(OUT_DIR, "cr_stone_albedo.png"), salb)
    _write_png(os.path.join(OUT_DIR, "cr_stone_nrm.png"), snrm)
    print("Generated cr_floor_{albedo,nrm}.png & cr_stone_{albedo,nrm}.png (1024x1024).")


# ============================================================================================================
# PART 2: Owner TRELLIS Crypt Exports + Sculpted Bevelled-Masonry Gothic Architecture & Furniture (Blender 5.3)
# ============================================================================================================

def _export_glb(obj, path: str) -> int:
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_materials="PLACEHOLDER",
        export_vertex_color="ACTIVE",
        export_texcoords=True,
        export_normals=True,
        export_yup=True,
        export_apply=True,
        export_animations=False,
    )
    tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    return tris


def export_owner_crypt_models() -> dict:
    """Exports owner's finished TRELLIS crypt models from tools/world3d/models_light/all.blend."""
    import bpy
    all_blend = os.path.join(ROOT, "tools", "world3d", "models_light", "all.blend")
    wanted = [
        ("torch_wall",    "cr_torch_wall",    "models_in",  (0.30, 0.30, 0.32)),
        ("lantern_wall",  "cr_lantern_wall",  "models_in",  (0.46, 0.44, 0.42)),
        ("shackles",      "cr_shackles",      "models_in",  (0.36, 0.36, 0.38)),
        ("chest",         "cr_chest",         "models_in",  (0.56, 0.50, 0.42)),
        ("floor_light",   "cr_floor_light",   "models_in",  (0.48, 0.45, 0.40)),
        ("skull_mounted", "cr_skull_mounted", "models_in",  (0.56, 0.53, 0.48)),
        ("cage",          "cr_cage",          "models_out", (0.38, 0.38, 0.40)),
    ]

    exported = {}
    for src_id, dst_id, arr_name, tint in wanted:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(all_blend) as (there, here):
            if src_id not in there.objects:
                print(f"WARN: {src_id} not found in all.blend")
                continue
            here.objects = [src_id]
        ob = here.objects[0]
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        me = ob.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        v[:, 0] -= 0.5 * (float(v[:, 0].min()) + float(v[:, 0].max()))
        v[:, 1] -= 0.5 * (float(v[:, 1].min()) + float(v[:, 1].max()))
        v[:, 2] -= float(v[:, 2].min())
        me.vertices.foreach_set("co", v.ravel())
        me.update()
        sz = [round(float(v[:, 0].max() - v[:, 0].min()), 3),
              round(float(v[:, 2].max() - v[:, 2].min()), 3),
              round(float(v[:, 1].max() - v[:, 1].min()), 3)]
        lay_idx = int(me.materials[0].get("layer", 0)) if me.materials else 0
        ca = me.color_attributes.active_color or me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        me.color_attributes.active_color = ca
        col = np.empty((len(me.loops), 4), np.float32)
        col[:, 0] = tint[0]
        col[:, 1] = tint[1]
        col[:, 2] = tint[2]
        col[:, 3] = (lay_idx + 0.5) / 64.0
        ca.data.foreach_set("color", col.ravel())
        me.materials.clear()
        out_p = os.path.join(OUT_DIR, f"{dst_id}.glb")
        tris = _export_glb(ob, out_p)
        exported[dst_id] = {
            "source": f"owner:{src_id}",
            "array": arr_name,
            "layer": lay_idx,
            "tris": tris,
            "size": sz,
        }
        print(f"Exported owner TRELLIS {dst_id}.glb ({tris} tris, {arr_name}[{lay_idx}])")
    return exported


def _setup_cycles_ao(spp: int = 24) -> None:
    import bpy
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = spp
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs[1].default_value = 1.0


def _bake_ao_into_vcol(obj, multiply_rgb: bool = True) -> None:
    """Bakes real Cycles AO into vertex colors while keeping each face's material tag in alpha."""
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    mesh = obj.data
    col_attr = mesh.color_attributes.get("Color")
    if col_attr is None:
        return
    saved = [tuple(c.color) for c in col_attr.data]

    ao_attr = mesh.color_attributes.new(name="_ao_tmp", type="FLOAT_COLOR", domain="CORNER")
    mesh.color_attributes.active_color = ao_attr
    mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(ao_attr)

    bpy.context.scene.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.bake(type="AO")

    for i, c in enumerate(col_attr.data):
        ao = max(0.24, min(1.0, float(ao_attr.data[i].color[0])))
        r, g, b, a = saved[i]
        if a >= 0.74:
            # Emissive wax flames / glowing runes stay bright
            c.color = (r, g, b, a)
        elif multiply_rgb:
            shade = 0.34 + 0.66 * (ao ** 0.85)
            c.color = (r * shade, g * shade, b * shade, a)
        else:
            c.color = (ao, r, g, a)

    mesh.color_attributes.remove(ao_attr)
    mesh.color_attributes.active_color = col_attr
    mesh.color_attributes.render_color_index = list(mesh.color_attributes).index(col_attr)


class _MeshBuilder:
    """Fast bmesh builder creating bevelled ashlar stones, gothic arches, pillars, ironwork & wax candles."""
    def __init__(self, name: str, seed: int = 1):
        import bmesh
        self.name = name
        self.rng = random.Random(seed)
        self.bm = bmesh.new()
        self.col_layer = self.bm.loops.layers.color.new("Color")
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")

    def add_box(self, center, size, color, bevel: float = 0.016, jitter: float = 0.0, rot_xyz=(0.0, 0.0, 0.0)):
        import bmesh
        from mathutils import Matrix, Euler
        sx, sy, sz = size
        cx, cy, cz = center
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret["verts"]
        for v in verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
            if jitter > 0.0:
                v.co.x += self.rng.uniform(-jitter, jitter)
                v.co.y += self.rng.uniform(-jitter, jitter)
                v.co.z += self.rng.uniform(-jitter, jitter)
        if bevel > 0.0:
            edges = list({e for v in verts for e in v.link_edges})
            res = bmesh.ops.bevel(self.bm, geom=edges, offset=min(bevel, min(sx, sy, sz) * 0.28),
                                  segments=1, affect="EDGES", clamp_overlap=True)
            seed_v = list(res.get("verts", []))
            seen = set(seed_v)
            stack = list(seed_v)
            while stack:
                cur = stack.pop()
                for e in cur.link_edges:
                    o = e.other_vert(cur)
                    if o not in seen:
                        seen.add(o)
                        stack.append(o)
            verts = list(seen)
        if any(abs(a) > 1e-5 for a in rot_xyz):
            mat = Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(self.bm, matrix=mat, verts=verts)
        bmesh.ops.translate(self.bm, vec=(cx, cy, cz), verts=verts)
        self._paint_verts(verts, color)

    def add_cyl(self, center, radius_bot, radius_top, height, segs, color, rot_xyz=(0.0, 0.0, 0.0)):
        import bmesh
        from mathutils import Euler
        ret = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=radius_bot, radius2=radius_top, depth=height
        )
        verts = ret["verts"]
        if any(abs(a) > 1e-5 for a in rot_xyz):
            bmesh.ops.transform(self.bm, matrix=Euler(rot_xyz, "XYZ").to_matrix().to_4x4(), verts=verts)
        bmesh.ops.translate(self.bm, vec=center, verts=verts)
        self._paint_verts(verts, color)

    def add_sphere(self, center, radii, color, segs=8, rings=6):
        import bmesh
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=1.0)
        verts = ret["verts"]
        rx, ry, rz = radii
        for v in verts:
            v.co.x *= rx
            v.co.y *= ry
            v.co.z *= rz
        bmesh.ops.translate(self.bm, vec=center, verts=verts)
        self._paint_verts(verts, color)

    def add_stone_wall_courses(self, x0, x1, y_mid, thickness, z0, z1, courses: int, seed_tint: float = 0.0,
                               skip_fn=None, broken_top: bool = False):
        """Builds real staggered bevelled ashlar stone masonry blocks (GUIDE 6.2 — ZERO painted brick boxes!)."""
        dz = (z1 - z0) / float(courses)
        for row in range(courses):
            cz = z0 + (row + 0.5) * dz
            n_blocks = 3 if (row % 2 == 0) else 4
            span = x1 - x0
            # Running bond staggered splits
            splits = [x0]
            for b in range(1, n_blocks):
                base_x = x0 + span * (float(b) / n_blocks) + ((0.06 if row % 2 else -0.05) * span)
                splits.append(max(x0 + 0.06, min(x1 - 0.06, base_x + self.rng.uniform(-0.04, 0.04) * span)))
            splits.append(x1)
            splits.sort()
            for bi in range(len(splits) - 1):
                bx0, bx1 = splits[bi], splits[bi + 1]
                bw = bx1 - bx0
                if bw < 0.07:
                    continue
                bcx = 0.5 * (bx0 + bx1)
                if skip_fn is not None and skip_fn(bcx, cz, row, bi):
                    continue
                if broken_top and row == courses - 1 and self.rng.random() < 0.42:
                    continue
                if broken_top and row == courses - 2 and self.rng.random() < 0.16:
                    continue
                # Slight per-stone protrusion & tonal variation (aged medieval gothic stone!)
                b_th = thickness + self.rng.uniform(-0.022, 0.030)
                y_off = y_mid + self.rng.uniform(-0.014, 0.018)
                v = 0.34 + self.rng.uniform(-0.05, 0.06) + seed_tint
                warm = self.rng.uniform(-0.015, 0.018)
                col = (v + warm, v + warm * 0.4, v - warm * 0.5 + 0.015, 0.18)
                self.add_box(
                    (bcx, y_off, cz),
                    (bw - 0.014, b_th, dz - 0.014),
                    col, bevel=0.018, jitter=0.005
                )

    def add_candle(self, pos, height=0.14, rad=0.022):
        cx, cy, cz = pos
        # Melted ivory tallow wax pillar (matte)
        self.add_cyl((cx, cy, cz + height * 0.5), rad * 1.08, rad * 0.90, height, 7, (0.76, 0.69, 0.54, 0.20))
        # Melted wax puddle at base
        self.add_cyl((cx, cy, cz + 0.008), rad * 1.45, rad * 1.15, 0.016, 7, (0.68, 0.61, 0.48, 0.20))
        # Glowing golden-amber candle flame teardrop (tag >= 0.75 glow C!)
        self.add_cyl((cx, cy, cz + height + 0.026), rad * 0.68, 0.003, 0.056, 6, (1.0, 0.66, 0.20, 0.92))

    def _paint_verts(self, verts, color):
        vset = set(verts)
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                for loop in f.loops:
                    loop[self.col_layer] = color
                    co = loop.vert.co
                    loop[self.uv_layer].uv = (co.x + co.y, co.z)

    def finish(self):
        import bpy
        import bmesh
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        # Keep crisp bevelled stone normals
        for p in mesh.polygons:
            p.use_smooth = False
        return obj


def build_crypt_kit(spp: int = 24) -> dict:
    """Sculpts & Cycles-AO-bakes all bespoke S5-12 gothic crypt masonry & furniture into crypt.blend + cr_*.glb."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _setup_cycles_ao(spp)

    pieces = {}
    STONE_DARK = (0.30, 0.31, 0.35, 0.18)
    STONE_MID  = (0.39, 0.40, 0.43, 0.18)
    STONE_HI   = (0.48, 0.48, 0.50, 0.18)
    IRON_DARK  = (0.14, 0.15, 0.17, 0.44)
    GOLD_ACC   = (0.58, 0.44, 0.20, 0.66)
    BONE_COL   = (0.68, 0.63, 0.54, 0.22)
    CLOTH_RED  = (0.36, 0.10, 0.11, 0.20)
    WOOD_DARK  = (0.19, 0.13, 0.08, 0.16)
    RUNE_GLOW  = (0.88, 0.42, 0.18, 0.90)

    def make_and_export(name: str, bld: _MeshBuilder, bake: bool = True):
        obj = bld.finish()
        if bake:
            _bake_ao_into_vcol(obj)
        out_p = os.path.join(OUT_DIR, f"{name}.glb")
        tris = _export_glb(obj, out_p)
        bb = [v.co for v in obj.data.vertices]
        xs = [p.x for p in bb]; ys = [p.y for p in bb]; zs = [p.z for p in bb]
        pieces[name] = {
            "source": "script:crypt.py",
            "tris": tris,
            "size": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)],
        }
        print(f"Built & Cycles-AO baked {name}.glb ({tris} tris)")
        return obj

    # --- 1. TALL BACK WALLS (1.02u wide along X, 0.34u thick along Y, ~1.56u tall along Z, front faces +Y) ---
    # Note: Blender +Y -> Godot -Z, Blender +Z -> Godot +Y; we orient front face toward +Y (Godot -Z) or -Y (Godot +Z).
    # In Godot glTF import, Blender -Y becomes Godot +Z! So front faces -Y in Blender == +Z in Godot!
    for vi in range(1, 4):
        b = _MeshBuilder(f"cr_wall_plain_{vi}", seed=500 + vi * 17)
        # Chunky bevelled base plinth ledge
        b.add_box((0.0, 0.0, 0.08), (1.04, 0.40, 0.16), STONE_DARK, bevel=0.020, jitter=0.004)
        # 6 staggered bevelled ashlar stone courses up to 1.46u
        b.add_stone_wall_courses(-0.51, 0.51, 0.0, 0.34, 0.16, 1.44, courses=6, broken_top=(vi == 3))
        # Moulded cornice coping stones along top (broken/weathered on variant 2 & 3)
        if vi == 1:
            b.add_box((-0.26, 0.0, 1.50), (0.49, 0.40, 0.12), STONE_HI, bevel=0.020, jitter=0.005)
            b.add_box((0.26, 0.0, 1.50), (0.49, 0.40, 0.12), STONE_HI, bevel=0.020, jitter=0.005)
        elif vi == 2:
            b.add_box((-0.30, 0.0, 1.50), (0.42, 0.40, 0.12), STONE_HI, bevel=0.020, jitter=0.006)
            b.add_box((0.22, 0.0, 1.48), (0.38, 0.38, 0.10), STONE_MID, bevel=0.018, jitter=0.006)
        make_and_export(f"cr_wall_plain_{vi}", b)

    # --- 2. GOTHIC WALL ARCH (doorway / corridor frame with twin fluted pilasters & bevelled voussoir arch!) ---
    b = _MeshBuilder("cr_wall_arch", seed=520)
    # Left & right heavy stepped stone pilasters
    for sx in (-0.42, 0.42):
        b.add_box((sx, 0.0, 0.10), (0.24, 0.44, 0.20), STONE_DARK, bevel=0.020)
        b.add_stone_wall_courses(sx - 0.10, sx + 0.10, 0.0, 0.38, 0.20, 1.08, courses=4)
        b.add_box((sx, 0.0, 1.13), (0.26, 0.44, 0.10), STONE_HI, bevel=0.018)
    # Pointed/round gothic voussoir arch stones spanning top (leaving open walk-through!)
    for ai in range(7):
        ang = math.radians(15.0 + ai * 25.0)
        ax = -math.cos(ang) * 0.36
        az = 1.12 + math.sin(ang) * 0.34
        rot_y = (ang - math.pi * 0.5)
        b.add_box((ax, 0.0, az), (0.16, 0.40, 0.16), STONE_HI if ai == 3 else STONE_MID,
                  bevel=0.016, rot_xyz=(0.0, rot_y, 0.0))
    # Spandrel masonry top cap
    b.add_box((-0.36, 0.0, 1.48), (0.34, 0.36, 0.18), STONE_MID, bevel=0.016)
    b.add_box((0.36, 0.0, 1.48), (0.34, 0.36, 0.18), STONE_MID, bevel=0.016)
    b.add_box((0.0, 0.0, 1.56), (1.06, 0.42, 0.11), STONE_HI, bevel=0.020)
    make_and_export("cr_wall_arch", b)

    # --- 3. RECESSED WALL ALCOVE & CATACOMB BONE NICHE (crypt_ref_1 & crypt_ref_2!) ---
    for with_bones in (False, True):
        nm = "cr_wall_niche_bones" if with_bones else "cr_wall_alcove"
        b = _MeshBuilder(nm, seed=530 + int(with_bones) * 11)
        # Solid dark stone back wall recessed at +0.12 (so front -Y is deeply hollow!)
        b.add_box((0.0, 0.12, 0.76), (1.02, 0.14, 1.52), (0.20, 0.20, 0.22, 0.18), bevel=0.010)
        # Lower stone dado & stepped altar shelf inside niche
        b.add_box((0.0, -0.02, 0.16), (1.04, 0.42, 0.32), STONE_DARK, bevel=0.020)
        b.add_box((0.0, -0.06, 0.35), (0.74, 0.36, 0.07), STONE_HI, bevel=0.015)
        # Flanking carved stone piers + gothic arch hood
        for sx in (-0.42, 0.42):
            b.add_stone_wall_courses(sx - 0.10, sx + 0.10, -0.04, 0.36, 0.32, 1.14, courses=4)
            b.add_box((sx, -0.04, 1.18), (0.24, 0.40, 0.09), STONE_HI, bevel=0.016)
        for ai in range(7):
            ang = math.radians(16.0 + ai * 24.5)
            ax = -math.cos(ang) * 0.34
            az = 1.16 + math.sin(ang) * 0.28
            b.add_box((ax, -0.04, az), (0.15, 0.38, 0.15), STONE_HI if ai == 3 else STONE_MID,
                      bevel=0.014, rot_xyz=(0.0, ang - math.pi * 0.5, 0.0))
        b.add_box((0.0, 0.0, 1.52), (1.04, 0.40, 0.12), STONE_HI, bevel=0.018)
        if with_bones:
            # Middle catacomb ossuary stone shelf + stacked skulls & femurs!
            b.add_box((0.0, -0.01, 0.74), (0.64, 0.28, 0.06), STONE_MID, bevel=0.012)
            for sz in (0.42, 0.80):
                for bx in (-0.20, -0.06, 0.08, 0.21):
                    # Skull cranium + jaw
                    b.add_sphere((bx, -0.04 + b.rng.uniform(-0.02, 0.02), sz + 0.06), (0.052, 0.058, 0.056), BONE_COL, segs=7, rings=5)
                    b.add_box((bx, -0.07, sz + 0.02), (0.05, 0.04, 0.03), BONE_COL, bevel=0.006)
                # Crossed femurs underneath
                b.add_cyl((0.0, -0.09, sz + 0.015), 0.014, 0.014, 0.48, 6, BONE_COL, rot_xyz=(0.0, math.pi * 0.5, 0.08))
        else:
            # Glowing wax candle pair on alcove ledge (matches wall_alcove_lit / crypt_ref_1!)
            b.add_candle((-0.18, -0.10, 0.385), height=0.14, rad=0.022)
            b.add_candle((-0.11, -0.06, 0.385), height=0.09, rad=0.018)
            b.add_candle((0.17, -0.10, 0.385), height=0.12, rad=0.020)
        make_and_export(nm, b)

    # --- 4. IRON PORTCULLIS GRILLE ARCH (crypt_ref_2!) ---
    b = _MeshBuilder("cr_wall_grille", seed=545)
    for sx in (-0.42, 0.42):
        b.add_box((sx, 0.0, 0.10), (0.22, 0.42, 0.20), STONE_DARK, bevel=0.018)
        b.add_stone_wall_courses(sx - 0.10, sx + 0.10, 0.0, 0.36, 0.20, 1.12, courses=4)
    for ai in range(7):
        ang = math.radians(16.0 + ai * 24.5)
        b.add_box((-math.cos(ang) * 0.35, 0.0, 1.14 + math.sin(ang) * 0.30), (0.15, 0.38, 0.15),
                  STONE_MID, bevel=0.014, rot_xyz=(0.0, ang - math.pi * 0.5, 0.0))
    b.add_box((0.0, 0.0, 1.52), (1.04, 0.40, 0.12), STONE_HI, bevel=0.018)
    # Wrought-iron vertical portcullis bars + riveted horizontal crossbars
    for ix in (-0.24, -0.12, 0.0, 0.12, 0.24):
        b.add_cyl((ix, -0.02, 0.68), 0.018, 0.018, 1.32, 6, IRON_DARK)
    for iz in (0.28, 0.72, 1.10):
        b.add_box((0.0, -0.02, iz), (0.64, 0.04, 0.045), IRON_DARK, bevel=0.006)
    make_and_export("cr_wall_grille", b)

    # --- 5. BROKEN CRUMBLING WALL ---
    b = _MeshBuilder("cr_wall_broken", seed=555)
    b.add_box((0.0, 0.0, 0.08), (1.04, 0.40, 0.16), STONE_DARK, bevel=0.018)
    b.add_stone_wall_courses(-0.51, 0.51, 0.0, 0.34, 0.16, 1.36, courses=5,
                             skip_fn=lambda x, z, r, bi: (r >= 3 and x > 0.05) or (r == 4 and x > -0.25))
    make_and_export("cr_wall_broken", b)

    # --- 6. LOW CUTAWAY FRONT WALL RIMS (0.40..0.48u high — crypt_ref_1 foreground!) ---
    for vi in (1, 2):
        b = _MeshBuilder(f"cr_stub_{vi}", seed=560 + vi * 9)
        b.add_box((0.0, 0.0, 0.07), (1.04, 0.38, 0.14), STONE_DARK, bevel=0.018)
        b.add_stone_wall_courses(-0.51, 0.51, 0.0, 0.34, 0.14, 0.44, courses=2, broken_top=(vi == 2))
        make_and_export(f"cr_stub_{vi}", b)

    b = _MeshBuilder("cr_stub_rubble", seed=580)
    b.add_box((0.0, 0.0, 0.06), (1.02, 0.38, 0.12), STONE_DARK, bevel=0.016)
    b.add_stone_wall_courses(-0.50, 0.50, 0.0, 0.34, 0.12, 0.42, courses=2, broken_top=True)
    # Fallen bevelled stone blocks resting beside the broken rim
    for ri in range(5):
        rx = b.rng.uniform(-0.38, 0.38)
        ry = b.rng.uniform(-0.24, 0.18)
        rs = b.rng.uniform(0.12, 0.22)
        b.add_box((rx, ry, rs * 0.42), (rs * 1.2, rs, rs * 0.8), STONE_MID, bevel=0.016,
                  rot_xyz=(b.rng.uniform(-0.2, 0.2), b.rng.uniform(-0.2, 0.2), b.rng.uniform(0, 3.14)))
    make_and_export("cr_stub_rubble", b)

    # --- 7. CORNER PIERS (tall & low cutaway) ---
    for tall in (True, False):
        nm = "cr_corner_tall" if tall else "cr_corner_stub"
        h_top = 1.56 if tall else 0.48
        b = _MeshBuilder(nm, seed=590 + int(tall))
        b.add_box((0.0, 0.0, 0.09), (0.46, 0.46, 0.18), STONE_DARK, bevel=0.020)
        courses = 6 if tall else 2
        dz = (h_top - 0.18 - (0.12 if tall else 0.0)) / courses
        for r in range(courses):
            v = 0.34 + b.rng.uniform(-0.04, 0.05)
            b.add_box((0.0, 0.0, 0.18 + (r + 0.5) * dz), (0.40 + (0.02 if r % 2 else 0.0), 0.40 + (0.02 if r % 2 else 0.0), dz - 0.012),
                      (v, v, v + 0.01, 0.18), bevel=0.018, jitter=0.005)
        if tall:
            b.add_box((0.0, 0.0, h_top - 0.06), (0.48, 0.48, 0.12), STONE_HI, bevel=0.022)
        make_and_export(nm, b)

    # --- 8. GOTHIC CRYPT PILLARS (tall & broken — crypt_ref_1!) ---
    for broken in (False, True):
        nm = "cr_pillar_broken" if broken else "cr_pillar_tall"
        b = _MeshBuilder(nm, seed=600 + int(broken))
        # Stepped square base plinth
        b.add_box((0.0, 0.0, 0.09), (0.58, 0.58, 0.18), STONE_DARK, bevel=0.022)
        b.add_box((0.0, 0.0, 0.23), (0.48, 0.48, 0.12), STONE_MID, bevel=0.018)
        # Bevelled fluted shaft drums
        n_drums = 3 if broken else 5
        for di in range(n_drums):
            v = 0.36 + b.rng.uniform(-0.03, 0.04)
            b.add_box((0.0, 0.0, 0.29 + (di + 0.5) * 0.22), (0.38, 0.38, 0.21), (v, v, v + 0.01, 0.18), bevel=0.024)
            # Corner colonnette ribs
            for sx in (-0.17, 0.17):
                for sy in (-0.17, 0.17):
                    b.add_cyl((sx, sy, 0.29 + (di + 0.5) * 0.22), 0.042, 0.042, 0.21, 6, STONE_HI)
        if not broken:
            # Moulded gothic capital & abacus
            b.add_box((0.0, 0.0, 1.43), (0.48, 0.48, 0.09), STONE_MID, bevel=0.018)
            b.add_box((0.0, 0.0, 1.53), (0.58, 0.58, 0.12), STONE_HI, bevel=0.022)
        else:
            # Jagged broken drum top + fallen rubble at base
            b.add_box((-0.07, 0.05, 1.01), (0.20, 0.18, 0.13), STONE_HI, bevel=0.016, rot_xyz=(0.15, -0.2, 0.2))
            b.add_box((0.36, -0.26, 0.09), (0.24, 0.22, 0.18), STONE_MID, bevel=0.018, rot_xyz=(0.1, 0.12, 0.5))
        make_and_export(nm, b)

    # --- 9. CARVED EFFIGY SARCOPHAGUS & OPEN SARCOPHAGUS (crypt_ref_1 hero prop!) ---
    for is_open in (False, True):
        nm = "cr_sarcophagus_open" if is_open else "cr_sarcophagus"
        b = _MeshBuilder(nm, seed=610 + int(is_open))
        # Stepped stone tomb plinth
        b.add_box((0.0, 0.0, 0.07), (1.38, 0.80, 0.14), STONE_DARK, bevel=0.020)
        b.add_box((0.0, 0.0, 0.18), (1.26, 0.70, 0.10), STONE_MID, bevel=0.018)
        # Main carved stone coffin body with recessed gothic side pilasters
        if not is_open:
            b.add_box((0.0, 0.0, 0.44), (1.16, 0.62, 0.42), STONE_MID, bevel=0.020)
            for px in (-0.42, -0.14, 0.14, 0.42):
                b.add_box((px, -0.32, 0.44), (0.08, 0.05, 0.36), STONE_HI, bevel=0.010)
                b.add_box((px, 0.32, 0.44), (0.08, 0.05, 0.36), STONE_HI, bevel=0.010)
            # Heavy bevelled tomb lid + sculpted recumbent knight effigy relief!
            b.add_box((0.0, 0.0, 0.69), (1.24, 0.68, 0.10), STONE_HI, bevel=0.022)
            # Carved stone effigy (pillow, hooded head, shoulders, torso, folded hands holding sword, legs)
            b.add_box((-0.44, 0.0, 0.77), (0.22, 0.34, 0.06), STONE_MID, bevel=0.016)
            b.add_sphere((-0.42, 0.0, 0.84), (0.085, 0.075, 0.075), STONE_HI, segs=8, rings=6)
            b.add_box((-0.18, 0.0, 0.80), (0.36, 0.28, 0.10), STONE_HI, bevel=0.028)
            b.add_box((0.24, -0.07, 0.78), (0.44, 0.11, 0.08), STONE_HI, bevel=0.022)
            b.add_box((0.24, 0.07, 0.78), (0.44, 0.11, 0.08), STONE_HI, bevel=0.022)
            # Carved longsword resting down center of effigy
            b.add_box((0.08, 0.0, 0.86), (0.64, 0.04, 0.03), (0.50, 0.48, 0.44, 0.22), bevel=0.008)
            b.add_box((-0.18, 0.0, 0.86), (0.04, 0.18, 0.03), (0.50, 0.48, 0.44, 0.22), bevel=0.006)
            # Iconic glowing wax candle cluster tucked at corner of sarcophagus (crypt_ref_1!)
            b.add_candle((0.56, -0.34, 0.14), height=0.15, rad=0.024)
            b.add_candle((0.48, -0.37, 0.14), height=0.10, rad=0.020)
            b.add_candle((0.62, -0.28, 0.14), height=0.08, rad=0.018)
        else:
            # Hollow stone trough (4 walls + dark bottom) + bones inside + askew heavy lid!
            b.add_box((0.0, 0.0, 0.26), (1.14, 0.60, 0.08), (0.12, 0.12, 0.13, 0.18), bevel=0.010)
            b.add_box((0.0, -0.27, 0.44), (1.16, 0.08, 0.42), STONE_MID, bevel=0.014)
            b.add_box((0.0, 0.27, 0.44), (1.16, 0.08, 0.42), STONE_MID, bevel=0.014)
            b.add_box((-0.54, 0.0, 0.44), (0.08, 0.62, 0.42), STONE_MID, bevel=0.014)
            b.add_box((0.54, 0.0, 0.44), (0.08, 0.62, 0.42), STONE_MID, bevel=0.014)
            # Skull & ribs resting inside open tomb
            b.add_sphere((-0.34, 0.02, 0.36), (0.075, 0.068, 0.068), BONE_COL, segs=7, rings=5)
            b.add_cyl((0.06, -0.05, 0.33), 0.018, 0.018, 0.42, 6, BONE_COL, rot_xyz=(0.0, math.pi * 0.5, 0.18))
            b.add_cyl((0.12, 0.08, 0.33), 0.018, 0.018, 0.38, 6, BONE_COL, rot_xyz=(0.0, math.pi * 0.5, -0.22))
            # Shifted diagonal lid resting askew across the open tomb
            b.add_box((0.08, 0.14, 0.69), (1.22, 0.64, 0.09), STONE_HI, bevel=0.020, rot_xyz=(0.0, 0.0, 0.26))
        make_and_export(nm, b)

    # --- 10. WAX CANDLE CLUSTER (for steps, alcoves, pillars, tombs — crypt_ref_1!) ---
    b = _MeshBuilder("cr_candle_cluster", seed=620)
    b.add_candle((0.0, 0.0, 0.0), height=0.19, rad=0.028)
    b.add_candle((-0.07, -0.04, 0.0), height=0.13, rad=0.024)
    b.add_candle((0.07, -0.03, 0.0), height=0.15, rad=0.022)
    b.add_candle((0.02, 0.06, 0.0), height=0.10, rad=0.020)
    b.add_candle((-0.05, 0.05, 0.0), height=0.08, rad=0.018)
    make_and_export("cr_candle_cluster", b)

    # --- 11. GOTHIC CRYPT ALTAR (stepped dais + carved altar + red runner + twin candle clusters!) ---
    b = _MeshBuilder("cr_altar", seed=630)
    b.add_box((0.0, 0.0, 0.06), (1.36, 0.88, 0.12), STONE_DARK, bevel=0.018)
    b.add_box((0.0, 0.0, 0.38), (1.06, 0.56, 0.52), STONE_MID, bevel=0.020)
    b.add_box((0.0, 0.0, 0.69), (1.20, 0.68, 0.10), STONE_HI, bevel=0.022)
    # Draped dark crimson ceremonial runner hanging down front
    b.add_box((0.0, -0.35, 0.45), (0.34, 0.04, 0.46), CLOTH_RED, bevel=0.008)
    b.add_box((0.0, 0.0, 0.745), (0.34, 0.70, 0.02), CLOTH_RED, bevel=0.006)
    # Golden votive chalice + flanking candle clusters
    b.add_cyl((0.0, -0.02, 0.83), 0.04, 0.065, 0.16, 8, GOLD_ACC)
    b.add_candle((-0.42, -0.12, 0.74), height=0.18, rad=0.024)
    b.add_candle((-0.34, -0.16, 0.74), height=0.11, rad=0.020)
    b.add_candle((0.42, -0.12, 0.74), height=0.17, rad=0.024)
    b.add_candle((0.34, -0.16, 0.74), height=0.12, rad=0.020)
    make_and_export("cr_altar", b)

    # --- 12. BOSS THRONE (monumental gothic obsidian throne on stepped dais for Boss Halls!) ---
    b = _MeshBuilder("cr_throne", seed=640)
    # Grand 2-step circular/octagonal stone dais
    b.add_box((0.0, 0.0, 0.08), (1.72, 1.52, 0.16), STONE_DARK, bevel=0.024)
    b.add_box((0.0, -0.04, 0.22), (1.36, 1.18, 0.14), STONE_MID, bevel=0.020)
    # Dark obsidian/basalt throne base, seat & carved gothic armrests
    OBS = (0.18, 0.18, 0.22, 0.24)
    b.add_box((0.0, 0.06, 0.50), (0.86, 0.74, 0.42), OBS, bevel=0.020)
    b.add_box((0.0, 0.04, 0.74), (0.76, 0.66, 0.08), CLOTH_RED, bevel=0.016)
    for sx in (-0.42, 0.42):
        b.add_box((sx, 0.04, 0.86), (0.16, 0.76, 0.28), OBS, bevel=0.018)
        b.add_sphere((sx, -0.32, 1.00), (0.075, 0.075, 0.075), GOLD_ACC, segs=7, rings=5)
    # Towering pointed gothic throne back with flanking finials & glowing ember rune!
    b.add_box((0.0, 0.36, 1.32), (0.88, 0.18, 1.24), OBS, bevel=0.022)
    b.add_box((0.0, 0.36, 2.02), (0.56, 0.16, 0.32), OBS, bevel=0.020)
    b.add_box((0.0, 0.36, 2.26), (0.28, 0.14, 0.22), OBS, bevel=0.018)
    for sx in (-0.46, 0.46):
        b.add_cyl((sx, 0.36, 1.48), 0.07, 0.055, 1.48, 8, STONE_HI)
        b.add_cyl((sx, 0.36, 2.28), 0.065, 0.008, 0.20, 6, GOLD_ACC)
    # Glowing arcane/ember gothic sigil inset on throne backrest
    b.add_box((0.0, 0.26, 1.46), (0.14, 0.03, 0.46), RUNE_GLOW, bevel=0.006)
    b.add_box((0.0, 0.26, 1.54), (0.34, 0.03, 0.10), RUNE_GLOW, bevel=0.006)
    # Flanking dais candle clusters
    b.add_candle((-0.56, -0.46, 0.29), height=0.18, rad=0.026)
    b.add_candle((0.56, -0.46, 0.29), height=0.18, rad=0.026)
    make_and_export("cr_throne", b)

    # --- 13. STONE STAIRS UP & DOWN (chunky bevelled stone steps with cheek walls & candles — crypt_ref_1!) ---
    for going_up in (True, False):
        nm = "cr_stairs_up" if going_up else "cr_stairs_down"
        b = _MeshBuilder(nm, seed=650 + int(going_up))
        n_steps = 6
        for si in range(n_steps):
            t = float(si) / float(n_steps)
            sy = -0.48 + (si + 0.5) * (0.96 / n_steps)
            if going_up:
                sh = 0.14 + si * 0.18
                b.add_box((0.0, sy, sh * 0.5), (0.86, 0.18, sh), STONE_MID if si % 2 else STONE_HI, bevel=0.016)
            else:
                # Descending stone stairwell framed by stone curb into black pit!
                sh = max(0.06, 0.32 - si * 0.06)
                b.add_box((0.0, sy, -0.02 - si * 0.10), (0.82, 0.18, 0.14), STONE_DARK, bevel=0.014)
        # Flanking bevelled stone cheek walls
        for sx in (-0.48, 0.48):
            ch = 0.88 if going_up else 0.34
            b.add_box((sx, 0.0, ch * 0.5), (0.16, 1.06, ch), STONE_DARK, bevel=0.018)
        if not going_up:
            # Deep black stair well void pit
            b.add_box((0.0, 0.18, -0.35), (0.82, 0.72, 0.04), (0.0, 0.0, 0.0, 0.18), bevel=0.0)
        b.add_candle((-0.48, -0.42, 0.88 if going_up else 0.34), height=0.15, rad=0.022)
        b.add_candle((0.48, -0.42, 0.88 if going_up else 0.34), height=0.13, rad=0.020)
        make_and_export(nm, b)

    # --- 14. WROUGHT-IRON RAILING, URNS, BONES, RUBBLE, COBWEB, FALLEN CHANDELIER ---
    b = _MeshBuilder("cr_iron_rail", seed=660)
    for sx in (-0.45, 0.45):
        b.add_box((sx, 0.0, 0.38), (0.16, 0.16, 0.76), STONE_MID, bevel=0.016)
        b.add_box((sx, 0.0, 0.79), (0.20, 0.20, 0.08), STONE_HI, bevel=0.014)
    for bx in (-0.30, -0.18, -0.06, 0.06, 0.18, 0.30):
        b.add_cyl((bx, 0.0, 0.38), 0.014, 0.014, 0.68, 6, IRON_DARK)
        b.add_cyl((bx, 0.0, 0.76), 0.024, 0.003, 0.09, 4, IRON_DARK)
    b.add_box((0.0, 0.0, 0.16), (0.84, 0.035, 0.035), IRON_DARK, bevel=0.005)
    b.add_box((0.0, 0.0, 0.68), (0.84, 0.035, 0.035), IRON_DARK, bevel=0.005)
    make_and_export("cr_iron_rail", b)

    b = _MeshBuilder("cr_urns", seed=670)
    URN_C = (0.36, 0.28, 0.23, 0.20)
    for ux, uy, uh, ur in [(-0.14, 0.02, 0.44, 0.14), (0.14, -0.08, 0.34, 0.11), (0.04, 0.16, 0.28, 0.09)]:
        b.add_cyl((ux, uy, uh * 0.22), ur * 0.62, ur, uh * 0.44, 9, URN_C)
        b.add_cyl((ux, uy, uh * 0.64), ur, ur * 0.56, uh * 0.40, 9, URN_C)
        b.add_cyl((ux, uy, uh * 0.90), ur * 0.68, ur * 0.74, uh * 0.14, 9, STONE_HI)
    make_and_export("cr_urns", b)

    b = _MeshBuilder("cr_bones", seed=680)
    b.add_sphere((-0.12, -0.06, 0.075), (0.072, 0.068, 0.068), BONE_COL, segs=7, rings=5)
    b.add_sphere((0.18, 0.10, 0.065), (0.062, 0.058, 0.058), BONE_COL, segs=7, rings=5)
    for i in range(6):
        ang = b.rng.uniform(0.0, math.tau)
        b.add_cyl((b.rng.uniform(-0.22, 0.22), b.rng.uniform(-0.22, 0.22), 0.022),
                  0.015, 0.015, b.rng.uniform(0.24, 0.38), 6, BONE_COL, rot_xyz=(0.0, math.pi * 0.5, ang))
    make_and_export("cr_bones", b)

    b = _MeshBuilder("cr_rubble", seed=690)
    for i in range(8):
        rx = b.rng.uniform(-0.32, 0.32)
        ry = b.rng.uniform(-0.32, 0.32)
        rs = b.rng.uniform(0.09, 0.22)
        v = 0.32 + b.rng.uniform(-0.05, 0.08)
        b.add_box((rx, ry, rs * 0.38), (rs * 1.25, rs, rs * 0.75), (v, v, v + 0.01, 0.18),
                  bevel=0.014, rot_xyz=(b.rng.uniform(-0.25, 0.25), b.rng.uniform(-0.25, 0.25), b.rng.uniform(0, 3.14)))
    make_and_export("cr_rubble", b)

    b = _MeshBuilder("cr_cobweb", seed=700)
    WEB_C = (0.52, 0.53, 0.56, 0.22)
    # Delicate gossamer corner radial & concentric web filaments (sits high in back wall corner!)
    for i in range(6):
        ang = math.radians(10.0 + i * 15.0)
        b.add_cyl((-0.38 + math.cos(ang) * 0.28, -0.38 + math.sin(ang) * 0.28, 1.24 - i * 0.04),
                  0.005, 0.005, 0.56, 4, WEB_C, rot_xyz=(0.35, 0.35, ang))
    make_and_export("cr_cobweb", b, bake=False)

    b = _MeshBuilder("cr_chandelier_fallen", seed=710)
    # Crashed medieval iron wheel chandelier lying tilted on the flagstones with bent arms & unlit/lit candles
    for si in range(12):
        a0 = si * math.tau / 12.0
        a1 = (si + 1) * math.tau / 12.0
        mx, my = math.cos(0.5 * (a0 + a1)) * 0.44, math.sin(0.5 * (a0 + a1)) * 0.44
        b.add_box((mx, my, 0.08 + mx * 0.18), (0.24, 0.05, 0.06), IRON_DARK, bevel=0.008, rot_xyz=(0.0, -0.18, 0.5 * (a0 + a1) + math.pi * 0.5))
        if si % 2 == 0:
            b.add_cyl((mx * 0.5, my * 0.5, 0.08 + mx * 0.09), 0.014, 0.014, 0.44, 5, IRON_DARK, rot_xyz=(0.0, math.pi * 0.5, 0.5 * (a0 + a1)))
            if si in (0, 4):
                b.add_candle((mx, my, 0.11 + mx * 0.18), height=0.10, rad=0.020)
    b.add_cyl((0.0, 0.0, 0.12), 0.09, 0.06, 0.22, 8, IRON_DARK, rot_xyz=(0.2, 0.15, 0.0))
    make_and_export("cr_chandelier_fallen", b)

    # --- 15. RECESSED IRON FLOOR GRATE & CARVED GOTHIC STAR MEDALLION (crypt_ref_1 & crypt_ref_2!) ---
    b = _MeshBuilder("cr_floor_grate", seed=720)
    # Raised bevelled stone curb framing a dark pit + wrought-iron grid bars + subtle warm ember below!
    for sx in (-0.42, 0.42):
        b.add_box((sx, 0.0, 0.025), (0.14, 0.96, 0.05), STONE_HI, bevel=0.012)
    for sy in (-0.42, 0.42):
        b.add_box((0.0, sy, 0.025), (0.82, 0.14, 0.05), STONE_HI, bevel=0.012)
    b.add_box((0.0, 0.0, 0.004), (0.76, 0.76, 0.008), (0.04, 0.03, 0.03, 0.18), bevel=0.0)
    for gi in (-0.28, -0.14, 0.0, 0.14, 0.28):
        b.add_box((gi, 0.0, 0.032), (0.028, 0.74, 0.024), IRON_DARK, bevel=0.004)
        b.add_box((0.0, gi, 0.032), (0.74, 0.028, 0.024), IRON_DARK, bevel=0.004)
    make_and_export("cr_floor_grate", b)

    b = _MeshBuilder("cr_floor_medallion", seed=730)
    # Carved weathered limestone 8-point interlaced gothic star floor medallion (crypt_ref_1 center!)
    # 16 segmented bevelled outer curb stones forming a worn circular ring
    for si in range(16):
        ang = si * math.tau / 16.0
        v = 0.42 + b.rng.uniform(-0.05, 0.06)
        b.add_box((math.cos(ang) * 0.88, math.sin(ang) * 0.88, 0.018), (0.14, 0.32, 0.036),
                  (v, v, v + 0.01, 0.18), bevel=0.014, rot_xyz=(0.0, 0.0, ang))
    # Recessed dark carved basin
    b.add_cyl((0.0, 0.0, 0.008), 0.82, 0.82, 0.016, 24, (0.22, 0.21, 0.22, 0.18))
    # Two interlaced rotated bevelled stone squares (classic medieval gothic octagram!)
    for rot_off in (0.0, math.pi * 0.25):
        for side in range(4):
            a = rot_off + side * math.pi * 0.5
            r_mid = 0.50
            b.add_box((math.cos(a) * r_mid, math.sin(a) * r_mid, 0.024), (0.085, 1.04, 0.032),
                      STONE_HI, bevel=0.012, rot_xyz=(0.0, 0.0, a))
    # Inner carved bevelled stone rosette ring + central octagonal keystone
    for si in range(8):
        ang = si * math.tau / 8.0
        b.add_box((math.cos(ang) * 0.30, math.sin(ang) * 0.30, 0.028), (0.07, 0.22, 0.034),
                  STONE_MID, bevel=0.010, rot_xyz=(0.0, 0.0, ang))
    b.add_cyl((0.0, 0.0, 0.026), 0.18, 0.16, 0.032, 8, STONE_HI)
    make_and_export("cr_floor_medallion", b)

    # --- 16. SMOOTH SCULPTED HOODED GOTHIC ANGEL STATUE ON STEPPED PLINTH (crypt_ref_1!) ---
    b = _MeshBuilder("cr_angel_statue", seed=740)
    b.add_box((0.0, 0.0, 0.08), (0.72, 0.72, 0.16), STONE_DARK, bevel=0.022)
    b.add_box((0.0, 0.0, 0.24), (0.56, 0.56, 0.18), STONE_MID, bevel=0.020)
    b.add_box((0.0, 0.0, 0.36), (0.62, 0.62, 0.08), STONE_HI, bevel=0.018)
    # Smooth fluted gothic drapery robe & gracefully sculpted shoulders, arms, bowed hood & arched feathered wings!
    b.add_cyl((0.0, 0.0, 0.78), 0.22, 0.14, 0.80, 16, STONE_MID)
    for fi in range(8):
        ang = fi * math.tau / 8.0
        b.add_cyl((math.cos(ang) * 0.14, math.sin(ang) * 0.14, 0.76), 0.044, 0.028, 0.76, 8, STONE_HI)
    b.add_sphere((0.0, 0.0, 1.18), (0.20, 0.13, 0.12), STONE_HI, segs=12, rings=8)
    for sx in (-1.0, 1.0):
        b.add_cyl((sx * 0.15, -0.06, 1.04), 0.052, 0.042, 0.26, 10, STONE_MID, rot_xyz=(0.45, 0.0, sx * 0.35))
    b.add_sphere((0.0, -0.14, 0.96), (0.07, 0.055, 0.055), STONE_HI, segs=10, rings=7)  # clasped praying hands
    b.add_sphere((0.0, -0.02, 1.38), (0.125, 0.135, 0.145), STONE_HI, segs=14, rings=10)
    b.add_sphere((0.0, -0.07, 1.36), (0.072, 0.072, 0.082), STONE_DARK, segs=10, rings=8)
    # Multi-feathered swept gothic angel wings
    for sx in (-1.0, 1.0):
        for fi in range(5):
            ft = fi / 4.0
            wx = sx * (0.18 + 0.14 * math.sin(ft * 2.2))
            wy = 0.11 + ft * 0.04
            wz = 1.38 - ft * 0.62
            b.add_cyl((wx, wy, wz), 0.055 - ft * 0.014, 0.024, 0.34, 8, STONE_HI if fi < 2 else STONE_MID,
                      rot_xyz=(0.12, sx * (-0.34 + ft * 0.26), sx * 0.25))
    b.add_candle((-0.26, -0.32, 0.16), height=0.14, rad=0.022)
    b.add_candle((-0.19, -0.35, 0.16), height=0.09, rad=0.018)
    b.add_candle((0.26, -0.32, 0.16), height=0.12, rad=0.020)
    angel_obj = make_and_export("cr_angel_statue", b)
    for p in angel_obj.data.polygons:
        p.use_smooth = True
    _export_glb(angel_obj, os.path.join(OUT_DIR, "cr_angel_statue.glb"))

    # Save reproducible crypt.blend!
    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved {BLEND_PATH}")
    return pieces


def main() -> None:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = argv[1:]
    do_tex = "--textures" in argv
    do_owner = "--owner-crypt" in argv
    do_arch = "--arch" in argv
    spp = 24
    for a in argv:
        if a.startswith("--spp="):
            spp = int(a.split("=", 1)[1])

    if do_tex:
        generate_textures()

    cat = {}
    if os.path.exists(CAT_PATH):
        with open(CAT_PATH, "r", encoding="utf-8") as f:
            cat = json.load(f)

    if do_owner:
        cat.update(export_owner_crypt_models())
    if do_arch:
        cat.update(build_crypt_kit(spp=spp))

    if do_owner or do_arch:
        os.makedirs(os.path.dirname(CAT_PATH), exist_ok=True)
        with open(CAT_PATH, "w", encoding="utf-8") as f:
            json.dump(cat, f, indent=2, sort_keys=True)
        print(f"Wrote {CAT_PATH} ({len(cat)} entries).")


if __name__ == "__main__":
    main()
