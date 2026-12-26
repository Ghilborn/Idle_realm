#!/usr/bin/env python3
"""Blender 5.3 + Cycles sculpted cavern rock kit & seamless 1024x1024 PBR rock/floor generator (S5-10 / S5-11).

Run from repo root:
  # 1. Generate seamless 1024x1024 sculpted cavern rock & gravelly earth PBR maps:
  python tools/world3d/pieces/mine.py --textures

  # 2. Sculpt high-detail cavern cliff columns, jagged broken front rims, 60/30/10 boulder piles,
  #    scattered 3D floor scree, and ribbed stalagmite spires in Blender, bake Cycles AO into vertex colors,
  #    save tools/world3d/pieces/mine_rocks.blend, and export phone-light GLBs to assets/world3d/pieces/:
  blender -b --python tools/world3d/pieces/mine.py -- --rocks [--spp=32]
"""
import math
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT_DIR = os.path.join(ROOT, "assets", "world3d", "pieces")
BLEND_PATH = os.path.join(ROOT, "tools", "world3d", "pieces", "mine_rocks.blend")


# ============================================================================================================
# PART 1: Seamless 1024x1024 Physically-Sculpted Cavern Rock & Gravelly Earth PBR Texture Generator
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


def _fft_noise(n: int, seed: int, freq: float, power: float = 1.6, sx: float = 1.0, sy: float = 1.0) -> np.ndarray:
    """100% periodic seamless band-limited FFT noise normalized roughly to [-1, 1]."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n, 1.0 / n)
    k = np.hypot(f[None, :] * sx, f[:, None] * sy)
    spec = np.fft.fft2(rng.standard_normal((n, n)))
    filt = np.where((k > 0.0) & (k < freq * 7.0), np.maximum(k, freq) ** (-power) * np.exp(-((k / (freq * 2.8)) ** 2)), 0.0)
    a = np.fft.ifft2(spec * filt).real
    std = float(a.std())
    return a / max(std * 2.2, 1e-6)


def _gauss_blur_periodic(a: np.ndarray, sigma: float) -> np.ndarray:
    """Exact periodic Gaussian blur via FFT (zero edge seams!)."""
    n = a.shape[0]
    f = np.fft.fftfreq(n)
    k2 = f[None, :] ** 2 + f[:, None] ** 2
    g = np.exp(-2.0 * (math.pi ** 2) * (sigma ** 2) * k2)
    return np.fft.ifft2(np.fft.fft2(a) * g).real


def _periodic_voronoi(n: int, count: int, seed: int, aniso_x: float = 1.0, aniso_y: float = 1.0, warp_u: np.ndarray = None, warp_v: np.ndarray = None):
    """Exact periodic Worley/Voronoi on [0, 1)^2 with optional periodic domain warp.
    Returns (d1, d2_minus_d1, cell_id_01, vec_to_center_x, vec_to_center_y).
    """
    rng = np.random.default_rng(seed)
    # Stratified jittered grid so rock slabs pack tightly without empty gaps or overlapping clumps
    gx = max(2, int(round(math.sqrt(count * aniso_x / aniso_y))))
    gy = max(2, int(round(count / gx)))
    pts_x = (np.repeat(np.arange(gx), gy) + rng.uniform(0.12, 0.88, gx * gy)) / gx
    pts_y = (np.tile(np.arange(gy), gx) + rng.uniform(0.12, 0.88, gx * gy)) / gy
    cell_vals = rng.uniform(0.0, 1.0, gx * gy)

    yy, xx = np.mgrid[0:n, 0:n] / float(n)
    if warp_u is not None:
        xx = (xx + warp_u) % 1.0
    if warp_v is not None:
        yy = (yy + warp_v) % 1.0

    # Evaluate in chunks to stay super fast and light on RAM
    d1 = np.full((n, n), 1e9, np.float32)
    d2 = np.full((n, n), 1e9, np.float32)
    cid = np.zeros((n, n), np.float32)
    vx = np.zeros((n, n), np.float32)
    vy = np.zeros((n, n), np.float32)

    for idx in range(len(pts_x)):
        dx = ((xx - pts_x[idx] + 0.5) % 1.0 - 0.5) * aniso_x
        dy = ((yy - pts_y[idx] + 0.5) % 1.0 - 0.5) * aniso_y
        dist = np.hypot(dx, dy).astype(np.float32)
        m1 = dist < d1
        m2 = (~m1) & (dist < d2)
        d2 = np.where(m1, d1, np.where(m2, dist, d2))
        d1 = np.where(m1, dist, d1)
        cid = np.where(m1, cell_vals[idx], cid)
        vx = np.where(m1, dx, vx)
        vy = np.where(m1, dy, vy)

    return d1, np.maximum(d2 - d1, 0.0), cid, vx, vy


def _smoothstep(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _bake_height_to_pbr(h: np.ndarray, base_rgb: np.ndarray, rough: np.ndarray, normal_strength: float, ao_strength: float, edge_wear: float):
    """Converts a periodic heightfield + base albedo + roughness into (albedo_u8, nrm_rough_ao_u8)."""
    # Exact central differences (periodic wrap!)
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -gx * normal_strength
    ny = gy * normal_strength  # Godot tangent space Y
    nz = np.ones_like(h)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_l
    ny *= inv_l
    nz *= inv_l

    # Multi-scale horizon/cavity AO (fine cracks + medium rock crevices + broad cliff recesses)
    c_fine = np.clip((_gauss_blur_periodic(h, 3.0) - h) * 14.0, 0.0, 1.0)
    c_mid = np.clip((_gauss_blur_periodic(h, 11.0) - h) * 7.5, 0.0, 1.0)
    c_broad = np.clip((_gauss_blur_periodic(h, 28.0) - h) * 3.8, 0.0, 1.0)
    cav_dark = np.clip(c_fine * 0.65 + c_mid * 0.55 + c_broad * 0.35, 0.0, 1.0)
    ao = np.clip(1.0 - cav_dark * ao_strength, 0.14, 1.0)

    # Crisp chipped edge highlights (convex rock ridges catch subtle mineral wear like ref images!)
    convex = np.clip((h - _gauss_blur_periodic(h, 5.5)) * 12.0, 0.0, 1.0)
    alb = base_rgb * (0.28 + 0.72 * ao[:, :, None])
    alb = alb + (1.0 - alb) * (convex * edge_wear)[:, :, None] * np.array([0.92, 0.90, 0.86])[None, None, :]

    rg = np.clip(rough + (1.0 - ao) * 0.14 - convex * 0.08, 0.18, 0.98)
    alb_u8 = np.clip(alb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    nrm_u8 = np.clip(
        np.dstack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, rg, ao]) * 255.0 + 0.5,
        0,
        255,
    ).astype(np.uint8)
    return alb_u8, nrm_u8


def generate_textures() -> None:
    n = 1024
    print("Generating 1024x1024 seamless photorealistic fractured cavern rock PBR maps...", flush=True)

    # --- 1. CAVERN ROCK WALL (overlapping cleaved rock fracture planes, crisp strata chips, granular stone pores!) ---
    # ZERO black Voronoi web outlines! Uses 420 overlapping slanted cleavage planes (lowest/highest wins) +
    # crisp directional rock ledges + fine hairline geological fractures + weathered charcoal-grey stone & ochre crevices.
    rng = np.random.default_rng(205)
    h_rock = np.full((n, n), 0.18, np.float32)
    plane_tone = np.zeros((n, n), np.float32)

    # Stamp 420 overlapping slanted rock cleavage planes (exact quarry-fracture relief like ref Image 1 & 2!)
    for _ in range(420):
        cx = int(rng.integers(0, n))
        cy = int(rng.integers(0, n))
        rx = int(rng.integers(38, 115))
        ry = int(rng.integers(55, 165))  # slightly vertical quarry cleavage bias
        ang = rng.normal(0.0, 0.42)
        ca, sa = math.cos(ang), math.sin(ang)
        k = max(rx, ry) + 2
        ix = np.arange(cx - k, cx + k + 1)
        iy = np.arange(cy - k, cy + k + 1)
        dx, dy = np.meshgrid(ix - cx, iy - cy)
        lx = (dx * ca + dy * sa) / float(rx)
        ly = (-dx * sa + dy * ca) / float(ry)
        r2 = lx * lx + ly * ly
        if r2.min() > 1.0:
            continue
        # Slanted flat fractured rock face with steep chipped edge falloff
        plane_h = rng.uniform(-0.14, 0.12) + rng.normal(0.0, 0.085) * lx + rng.normal(0.0, 0.070) * ly + 0.24 * (r2 ** 2.2)
        idx_g = np.ix_(iy % n, ix % n)
        take = plane_h < h_rock[idx_g]
        h_rock[idx_g] = np.where(take, plane_h, h_rock[idx_g])
        plane_tone[idx_g] = np.where(take, rng.normal(0.0, 0.10), plane_tone[idx_g])

    # Layer sharp terraced rock strata + crisp multi-scale granular stone roughness & pores
    strata_macro = _fft_noise(n, 210, 4.5, 1.5, sx=0.35, sy=2.0)
    strata_step = np.tanh(strata_macro * 2.2) * 0.048
    crag_mid = _fft_noise(n, 211, 14.0, 1.35) * 0.044
    grit_fine = _fft_noise(n, 212, 46.0, 1.05) * 0.022
    pores = _fft_noise(n, 213, 125.0, 0.85) * 0.011

    # Sharp angular quarry fracture chips (straight jagged rock cleavage scars — ZERO wiggly topo loops!)
    cracks = np.zeros((n, n), np.float32)
    for _ in range(95):
        cx = int(rng.integers(0, n))
        cy = int(rng.integers(0, n))
        length = int(rng.integers(26, 92))
        ang = rng.choice([0.0, math.pi * 0.5]) + rng.normal(0.0, 0.34)
        ca, sa = math.cos(ang), math.sin(ang)
        k = length // 2 + 4
        ix = np.arange(cx - k, cx + k + 1)
        iy = np.arange(cy - k, cy + k + 1)
        dx, dy = np.meshgrid(ix - cx, iy - cy)
        along = dx * ca + dy * sa
        across = -dx * sa + dy * ca + np.sin(along * 0.14 + rng.uniform(0, 6.28)) * 2.4
        w_half = rng.uniform(1.1, 2.2)
        end_t = np.clip(1.0 - np.abs(along) / (length * 0.5), 0.0, 1.0)
        line_m = _smoothstep(w_half, 0.0, np.abs(across)) * (end_t ** 0.55)
        idx_g = np.ix_(iy % n, ix % n)
        cracks[idx_g] = np.maximum(cracks[idx_g], line_m * rng.uniform(0.45, 0.95))

    h_rock = h_rock + strata_step + crag_mid + grit_fine + pores - cracks * 0.055

    # Authentic weathered cool charcoal-grey limestone/basalt albedo + subtle ochre mineral & dust (Image 1 & 2!)
    mottle = _fft_noise(n, 220, 3.2, 1.5) * 0.5 + 0.5
    warm_vein = _smoothstep(0.48, 0.88, _fft_noise(n, 221, 5.0, 1.4) * 0.5 + 0.5)
    cool_slate = np.array([0.39, 0.40, 0.41])[None, None, :]
    warm_stone = np.array([0.46, 0.41, 0.35])[None, None, :]
    mineral_ochre = np.array([0.41, 0.31, 0.21])[None, None, :]

    tone = np.clip(0.92 + plane_tone * 1.15 + crag_mid * 4.4 + grit_fine * 6.8 + pores * 8.5, 0.46, 1.40)
    rock_col = (cool_slate * (1.0 - mottle[:, :, None] * 0.48) + warm_stone * (mottle[:, :, None] * 0.48)) * tone[:, :, None]
    rock_col = rock_col * (1.0 - warm_vein[:, :, None] * 0.34) + mineral_ochre * (warm_vein[:, :, None] * 0.34)
    rock_col *= (1.0 - cracks[:, :, None] * 0.42)

    rough_rock = np.clip(0.84 - 0.14 * mottle - 0.10 * np.clip(plane_tone * 3.0, -0.5, 0.5) + 0.10 * cracks, 0.46, 0.96)
    alb_r, nrm_r = _bake_height_to_pbr(h_rock, rock_col, rough_rock, normal_strength=24.0, ao_strength=0.90, edge_wear=0.28)
    _write_png(os.path.join(OUT_DIR, "mi_cave_rock_albedo.png"), alb_r)
    _write_png(os.path.join(OUT_DIR, "mi_cave_rock_nrm.png"), nrm_r)
    print("  saved mi_cave_rock_{albedo,nrm}.png", flush=True)

    # --- 2. CAVERN FLOOR (gritty compacted dark earth + cracked bedrock + dense multi-scale cobbles & sharp gravel!) ---
    print("Generating 1024x1024 seamless photorealistic cavern floor + multi-scale cobble/gravel PBR maps...", flush=True)
    h_dirt = (
        _fft_noise(n, 301, 3.0, 1.65) * 0.044
        + _fft_noise(n, 302, 11.0, 1.35) * 0.026
        + _fft_noise(n, 303, 38.0, 1.05) * 0.016
        + _fft_noise(n, 304, 120.0, 0.80) * 0.009
    )
    # Blend in worn textured bedrock patches (from h_rock's cleavage planes!) peeking organically through cave dirt
    bed_mask = _smoothstep(0.40, 0.74, _fft_noise(n, 309, 3.2, 1.50) * 0.5 + 0.5)
    h_floor = h_dirt * (1.0 - bed_mask * 0.58) + (h_rock * 0.36 + 0.016) * (bed_mask * 0.58)

    # Rich gritty dark cool-dusty cave earth + weathered exposed bedrock (exact Image 1 & 2 desaturated palette!)
    dirt_var = _fft_noise(n, 310, 3.5, 1.5) * 0.5 + 0.5
    dirt_mid = _fft_noise(n, 311, 22.0, 1.08) * 0.5 + 0.5
    dirt_grain = _fft_noise(n, 312, 105.0, 0.78) * 0.5 + 0.5
    earth_dark = np.array([0.20, 0.19, 0.18])[None, None, :]
    earth_warm = np.array([0.33, 0.28, 0.24])[None, None, :]
    floor_col = (earth_dark * (1.0 - dirt_var[:, :, None]) + earth_warm * dirt_var[:, :, None])
    floor_col *= (0.68 + 0.46 * dirt_mid + 0.28 * (dirt_grain - 0.5))[:, :, None]
    # Blend weathered dusty rock color where bedrock peeks through
    floor_col = floor_col * (1.0 - bed_mask[:, :, None] * 0.58) + (rock_col * 0.80) * (bed_mask[:, :, None] * 0.58)
    rough_floor = np.clip(0.88 - 0.14 * bed_mask + 0.10 * (dirt_grain - 0.5), 0.50, 0.96).astype(np.float32)

    # Stamp ~5,400 crisp multi-scale embedded angular cobbles, crushed gravel & mineral grit (kills soft airbrushed dirt!)
    prng = np.random.default_rng(333)
    cluster_field = _fft_noise(n, 320, 4.2, 1.40) * 0.5 + 0.5
    peb_tex = 0.70 + 0.58 * dirt_grain

    stone_tiers = [
        (160, 11, 22, 0.044),  # mid-scale worn embedded flat bedrock cobbles (clustered in beds!)
        (950, 5, 12, 0.038),   # angular crushed gravel stones seated in dirt
        (4300, 2, 5, 0.025),   # dense crisp fine cavern grit & sand-pebbles
    ]
    for count, r_min, r_max, height_scale in stone_tiers:
        for _ in range(count):
            cx = int(prng.integers(0, n))
            cy = int(prng.integers(0, n))
            if prng.random() > (0.20 + 0.80 * cluster_field[cy, cx]):
                continue
            rad = int(prng.integers(r_min, r_max + 1))
            asp = prng.uniform(0.54, 1.0)
            ang = prng.uniform(0.0, math.tau)
            ca, sa = math.cos(ang), math.sin(ang)
            k = rad + 2
            ix = np.arange(cx - k, cx + k + 1)
            iy = np.arange(cy - k, cy + k + 1)
            dx, dy = np.meshgrid(ix - cx, iy - cy)
            lx = (dx * ca + dy * sa) / float(rad)
            ly = (-dx * sa + dy * ca) / float(rad * asp)
            sides = int(prng.integers(5, 8))
            ph0 = prng.uniform(0.0, math.tau)
            poly_r = np.zeros_like(lx)
            for s in range(sides):
                sa_ang = ph0 + math.tau * s / sides + prng.uniform(-0.20, 0.20)
                proj = lx * math.cos(sa_ang) + ly * math.sin(sa_ang)
                poly_r = np.maximum(poly_r, proj / prng.uniform(0.75, 1.08))
            mask = _smoothstep(1.02, 0.58, poly_r)
            if mask.max() < 0.05:
                continue
            dome = np.clip(1.0 - poly_r * poly_r * 0.72, 0.0, 1.0) ** 0.55
            tilt = (prng.uniform(-0.32, 0.32) * lx + prng.uniform(-0.32, 0.32) * ly) * 0.28
            sh = (dome + tilt) * height_scale * prng.uniform(0.65, 1.28)
            idx_grid = np.ix_(iy % n, ix % n)
            base_h = float(h_floor[cy, cx])
            target_h = base_h + sh
            blend = np.where(target_h > h_floor[idx_grid], mask, 0.0)
            h_floor[idx_grid] = h_floor[idx_grid] * (1.0 - blend) + target_h * blend
            # Dusty earthy-grey gravel/cobble color harmonizing cleanly with cave dirt
            st_luma = prng.uniform(0.24, 0.44)
            st_col = np.array([st_luma * 1.06, st_luma * 0.99, st_luma * 0.91])[None, None, :] * peb_tex[idx_grid][:, :, None]
            floor_col[idx_grid] = floor_col[idx_grid] * (1.0 - blend[:, :, None] * 0.80) + st_col * (blend[:, :, None] * 0.80)
            rough_floor[idx_grid] = rough_floor[idx_grid] * (1.0 - blend * 0.45) + 0.76 * (blend * 0.45)

    alb_f, nrm_f = _bake_height_to_pbr(h_floor, floor_col, rough_floor, normal_strength=44.0, ao_strength=0.94, edge_wear=0.26)
    _write_png(os.path.join(OUT_DIR, "mi_cave_floor_albedo.png"), alb_f)
    _write_png(os.path.join(OUT_DIR, "mi_cave_floor_nrm.png"), nrm_f)
    print("  saved mi_cave_floor_{albedo,nrm}.png", flush=True)


# ============================================================================================================
# PART 2: Blender 5.3 High-Detail Sculpted Cavern Rock Kit + Cycles AO Baking -> Phone GLBs
# ============================================================================================================

def _clear_scene():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    S.cycles.device = "CPU"
    S.cycles.use_denoising = False
    if S.world is None:
        S.world = bpy.data.worlds.new("CavernBakeWorld")
    S.world.use_nodes = True
    bg = S.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs[1].default_value = 1.0


def _make_fractured_rock_chunk(name: str, loc, scale, seed: int, cuts: int = 11, subdiv: int = 4, sharp: float = 30.0, strata_amp: float = 0.06, crack_amp: float = 0.09):
    """Creates ONE organic, fractured natural cavern rock mass (v17 silhouette): high-detail subdivided vertical crag
    with horizontal geological strata shelves, vertical fracture grooves, and chipped stone relief."""
    import bpy
    import bmesh
    from mathutils import Vector, noise

    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)

    planes = []
    n_sides = max(5, cuts - 4)
    for i in range(n_sides):
        ang = math.tau * (i + rng.uniform(-0.32, 0.32)) / n_sides
        tilt = rng.uniform(-0.18, 0.34)
        n = Vector((math.cos(ang), math.sin(ang), tilt)).normalized()
        planes.append((n, float(rng.uniform(0.56, 0.86))))
    for _ in range(3):
        n = Vector((rng.uniform(-0.75, 0.75), rng.uniform(-0.75, 0.75), rng.uniform(0.50, 1.0))).normalized()
        planes.append((n, float(rng.uniform(0.54, 0.84))))
    planes.append((Vector((0.0, 0.0, -1.0)), 0.82))

    off = Vector((rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(-50, 50)))

    for v in bm.verts:
        d = v.co.normalized()
        acc = 0.0
        for pn, pd in planes:
            dot_v = max(pn.dot(d), 0.015)
            acc += math.exp(-sharp * min(pd / dot_v, 3.0))
        r = -math.log(max(acc, 1e-12)) / sharp

        p_noise = d * 1.85 + off
        bed = math.sin(d.z * r * 11.0 + noise.noise(p_noise * 0.75) * 3.2)
        shelf = max(-1.0, min(1.0, bed * 1.6)) * strata_amp * (1.0 - abs(d.z))
        fiss = max(0.0, 1.0 - abs(noise.noise(Vector((d.x * 2.4, d.y * 2.4, d.z * 0.65)) + off)) * 6.5)
        chip = noise.noise(d * 4.2 + off * 1.3) * 0.045 + noise.noise(d * 8.5 + off * 0.7) * 0.018
        r = max(0.14, r + shelf - fiss * crack_amp * (1.0 - abs(d.z)) + chip)
        v.co = Vector((d.x * r * scale[0], d.y * r * scale[1], d.z * r * scale[2]))

    min_z = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= min_z
        v.co += Vector(loc)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _make_stalagmite_spire(name: str, loc, rad: float, height: float, seed: int):
    """Creates one sharply fluted, fractured limestone stalagmite spire."""
    import bpy
    import bmesh
    from mathutils import Vector, noise

    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    sides = 12
    rings = 14
    off = Vector((rng.uniform(-40, 40), rng.uniform(-40, 40), rng.uniform(-40, 40)))
    lean_x = rng.uniform(-0.08, 0.08) * height
    lean_y = rng.uniform(-0.08, 0.08) * height
    ring_verts = []

    for ri in range(rings):
        t = ri / float(rings - 1)
        z = t * height
        r_prof = rad * ((1.0 - t * 0.94) ** 1.15) * (1.0 + 0.14 * math.sin(t * 15.0 + seed))
        row = []
        for si in range(sides):
            a = math.tau * si / sides
            flute = 1.0 + 0.22 * math.sin(si * 3.0 + t * 2.5 + seed)
            n = noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, t * 3.0)) + off) * 0.16
            r = max(0.012, r_prof * flute * (1.0 + n))
            vx = loc[0] + lean_x * t + math.cos(a) * r
            vy = loc[1] + lean_y * t + math.sin(a) * r
            row.append(bm.verts.new((vx, vy, loc[2] + z)))
        ring_verts.append(row)

    for ri in range(rings - 1):
        for si in range(sides):
            sj = (si + 1) % sides
            bm.faces.new((ring_verts[ri][si], ring_verts[ri][sj], ring_verts[ri + 1][sj], ring_verts[ri + 1][si]))
    tip = bm.verts.new((loc[0] + lean_x, loc[1] + lean_y, loc[2] + height + 0.03))
    for si in range(sides):
        sj = (si + 1) % sides
        bm.faces.new((ring_verts[-1][si], ring_verts[-1][sj], tip))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _join_and_bake_piece(name: str, objs: list, target_tris: int, floor_obj, spp: int, fade_mode: str, ref_h: float):
    """Joins sculpted high-res organic rock chunks, decimates cleanly to target_tris, bakes Cycles Ambient Occlusion
    into vertex colors (with floor plane underneath for heavy grounded contact AO!), and exports to assets/world3d/pieces/."""
    import bpy

    S = bpy.context.scene
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    tri_now = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tri_now > target_tris:
        mod = ob.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.03, float(target_tris) / float(tri_now))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    to_del = [f for f in bm.faces if f.normal.z < -0.82 and all(v.co.z < 0.04 for v in f.verts)]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()

    me = ob.data
    for p in me.polygons:
        p.use_smooth = True

    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    me.color_attributes.active_color = ca
    S.cycles.samples = spp
    S.render.bake.target = "VERTEX_COLORS"
    S.render.bake.use_pass_direct = False
    S.render.bake.use_pass_indirect = False

    for other in S.objects:
        if other.type == "MESH":
            other.hide_render = (other != ob and other != floor_obj)

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO")

    n_loops = len(me.loops)
    raw_col = np.empty(n_loops * 4, np.float32)
    ca.data.foreach_get("color", raw_col)
    raw_col = raw_col.reshape(-1, 4)

    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    vi = np.empty(n_loops, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    l_co = co[vi]

    ao = np.clip(raw_col[:, 0], 0.0, 1.0)
    ao = np.clip((ao ** 1.25) * 0.94 + 0.10, 0.12, 1.0)
    foot_t = np.clip(l_co[:, 2] / 0.20, 0.0, 1.0)
    ao *= (0.38 + 0.62 * foot_t)

    bf = np.zeros(n_loops, np.float32)
    if fade_mode == "cliff":
        back_t = _smoothstep(0.12, 0.44, l_co[:, 1])
        high_t = _smoothstep(ref_h * 0.62, ref_h * 0.92, l_co[:, 2])
        bf = np.clip(back_t * high_t, 0.0, 1.0)
    elif fade_mode == "rim":
        bf = _smoothstep(0.10, 0.40, l_co[:, 1])

    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv_layer = me.uv_layers.active.data
    uv_arr = np.empty((n_loops, 2), np.float32)
    uv_arr[:, 0] = np.clip(l_co[:, 2] / 1.56, 0.0, 1.0)
    uv_arr[:, 1] = 0.5
    uv_layer.foreach_set("uv", uv_arr.ravel())

    out_col = np.empty((n_loops, 4), np.float32)
    out_col[:, 0] = ao
    out_col[:, 1] = bf
    out_col[:, 2] = 0.5
    out_col[:, 3] = 0.5
    ca.data.foreach_set("color", out_col.ravel())

    me.materials.clear()
    os.makedirs(OUT_DIR, exist_ok=True)
    glb_path = os.path.join(OUT_DIR, name + ".glb")
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_materials="NONE",
        export_vertex_color="ACTIVE",
        export_normals=True,
        export_texcoords=True,
        export_animations=False,
    )
    tri_final = sum(len(p.vertices) - 2 for p in me.polygons)
    print(f"BAKED {name}.glb  tris={tri_final}  ao=[{ao.min():.2f}..{ao.max():.2f}]", flush=True)
    return ob


def generate_rocks(spp: int = 32) -> None:
    import bpy

    _clear_scene()
    S = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.002))
    floor_obj = bpy.context.object
    floor_obj.name = "_bake_floor"

    all_pieces = []

    # --- 1. THREE MONUMENTAL ORGANIC FRACTURED CLIFF COLUMN MODULES (v17 walls!) ---
    cliff_specs = [
        ("mi_rock_cliff_a", 1001, [
            ((-0.34, 0.06, -0.06), (0.56, 0.48, 1.05), 11, 0.06),
            ((0.28, 0.04, -0.06), (0.58, 0.50, 1.12), 12, 0.07),
            ((0.00, 0.14, -0.06), (0.64, 0.46, 1.02), 11, 0.06),
            ((-0.26, -0.04, 0.72), (0.48, 0.38, 0.52), 10, 0.05),
            ((0.22, -0.02, 0.80), (0.52, 0.40, 0.50), 10, 0.06),
            ((-0.38, -0.14, -0.05), (0.42, 0.32, 0.38), 10, 0.04),
            ((0.30, -0.16, -0.05), (0.44, 0.34, 0.44), 10, 0.04),
        ]),
        ("mi_rock_cliff_b", 1029, [
            ((-0.30, 0.08, -0.06), (0.62, 0.50, 1.16), 12, 0.07),
            ((0.32, 0.02, -0.06), (0.54, 0.46, 0.98), 11, 0.06),
            ((0.02, -0.02, -0.06), (0.48, 0.42, 0.88), 11, 0.06),
            ((0.08, 0.12, 0.68), (0.62, 0.44, 0.56), 11, 0.06),
            ((-0.36, -0.06, 0.58), (0.44, 0.36, 0.56), 10, 0.05),
            ((0.04, -0.18, -0.05), (0.48, 0.32, 0.34), 10, 0.04),
            ((-0.34, -0.16, -0.05), (0.38, 0.30, 0.42), 10, 0.04),
        ]),
        ("mi_rock_cliff_c", 1063, [
            ((0.00, 0.02, -0.06), (0.64, 0.50, 1.14), 12, 0.07),
            ((-0.40, 0.10, -0.06), (0.52, 0.48, 1.00), 11, 0.06),
            ((0.40, 0.08, -0.06), (0.52, 0.46, 1.04), 11, 0.06),
            ((-0.18, -0.06, 0.62), (0.50, 0.38, 0.58), 11, 0.06),
            ((0.26, -0.04, 0.76), (0.46, 0.38, 0.48), 10, 0.05),
            ((-0.10, -0.18, -0.05), (0.46, 0.32, 0.40), 10, 0.04),
            ((0.34, -0.14, -0.05), (0.40, 0.30, 0.34), 10, 0.04),
        ]),
    ]
    for name, seed0, chunks in cliff_specs:
        obs = []
        for idx, (loc, sc, ncuts, s_amp) in enumerate(chunks):
            obs.append(_make_fractured_rock_chunk(f"{name}_{idx}", loc, sc, seed0 + idx * 17, cuts=ncuts, subdiv=4, sharp=30.0, strata_amp=s_amp, crack_amp=0.09))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=720, floor_obj=floor_obj, spp=spp, fade_mode="cliff", ref_h=1.65))

    # --- 2. THREE JAGGED BROKEN LOW FRONT-RIM MODULES (mi_rock_rim_a/b/c) ---
    rim_specs = [
        ("mi_rock_rim_a", 2001, [
            ((-0.42, 0.02, -0.04), (0.44, 0.34, 0.38)),
            ((-0.04, -0.04, -0.04), (0.48, 0.36, 0.54)),
            ((0.38, 0.04, -0.04), (0.44, 0.34, 0.32)),
            ((0.18, -0.10, -0.04), (0.30, 0.24, 0.24)),
        ]),
        ("mi_rock_rim_b", 2041, [
            ((-0.38, -0.02, -0.04), (0.48, 0.36, 0.52)),
            ((0.06, 0.04, -0.04), (0.42, 0.34, 0.30)),
            ((0.42, -0.02, -0.04), (0.44, 0.34, 0.46)),
            ((-0.16, -0.12, -0.04), (0.28, 0.22, 0.22)),
        ]),
        ("mi_rock_rim_c", 2089, [
            ((-0.40, 0.04, -0.04), (0.42, 0.32, 0.34)),
            ((-0.08, -0.02, -0.04), (0.46, 0.36, 0.44)),
            ((0.24, -0.04, -0.04), (0.48, 0.36, 0.58)),
            ((0.46, 0.06, -0.04), (0.36, 0.30, 0.30)),
        ]),
    ]
    for name, seed0, chunks in rim_specs:
        obs = []
        for idx, (loc, sc) in enumerate(chunks):
            obs.append(_make_fractured_rock_chunk(f"{name}_{idx}", loc, sc, seed0 + idx * 19, cuts=11, subdiv=4, sharp=32.0, strata_amp=0.03, crack_amp=0.07))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=420, floor_obj=floor_obj, spp=spp, fade_mode="rim", ref_h=0.55))

    # --- 3. THREE HEAVY 60/30/10 ANGULAR WALL-FOOT BOULDER & RUBBLE PILES (mi_rock_boulder_a/b/c) ---
    boulder_specs = [
        ("mi_rock_boulder_a", 3001, [
            ((0.00, 0.00, -0.04), (0.38, 0.32, 0.34)),
            ((-0.28, -0.14, -0.03), (0.22, 0.19, 0.19)),
            ((0.26, -0.12, -0.03), (0.20, 0.18, 0.16)),
            ((-0.12, -0.28, -0.02), (0.12, 0.11, 0.09)),
            ((0.14, -0.26, -0.02), (0.10, 0.09, 0.08)),
            ((0.36, 0.08, -0.02), (0.11, 0.10, 0.08)),
        ]),
        ("mi_rock_boulder_b", 3053, [
            ((-0.10, 0.02, -0.04), (0.34, 0.28, 0.26)),
            ((0.22, -0.06, -0.04), (0.28, 0.24, 0.22)),
            ((-0.34, -0.10, -0.03), (0.16, 0.14, 0.13)),
            ((0.04, -0.24, -0.02), (0.14, 0.12, 0.10)),
            ((0.34, -0.20, -0.02), (0.10, 0.09, 0.07)),
        ]),
        ("mi_rock_boulder_c", 3109, [
            ((0.04, 0.04, -0.04), (0.42, 0.34, 0.28)),
            ((-0.28, -0.08, -0.03), (0.24, 0.20, 0.18)),
            ((0.28, -0.16, -0.03), (0.16, 0.14, 0.12)),
            ((-0.06, -0.28, -0.02), (0.12, 0.11, 0.08)),
            ((-0.38, 0.10, -0.02), (0.11, 0.10, 0.08)),
        ]),
    ]
    for name, seed0, chunks in boulder_specs:
        obs = []
        for idx, (loc, sc) in enumerate(chunks):
            obs.append(_make_fractured_rock_chunk(f"{name}_{idx}", loc, sc, seed0 + idx * 23, cuts=10, subdiv=3, sharp=30.0, strata_amp=0.02, crack_amp=0.05))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=340, floor_obj=floor_obj, spp=spp, fade_mode="none", ref_h=0.45))

    # --- 4. TWO SCATTERED 3D ANGULAR FLOOR SCREE / COBBLE SPREADS (mi_rock_scree_a/b) ---
    for idx_s, (name, seed0) in enumerate([("mi_rock_scree_a", 4001), ("mi_rock_scree_b", 4099)]):
        rng = np.random.default_rng(seed0)
        obs = []
        for k in range(11):
            ang = rng.uniform(0.0, math.tau)
            dist = rng.uniform(0.08, 0.56)
            r = rng.uniform(0.09, 0.15) if k < 3 else rng.uniform(0.045, 0.09)
            h = r * rng.uniform(0.42, 0.72)
            obs.append(_make_fractured_rock_chunk(
                f"{name}_{k}",
                (math.cos(ang) * dist, math.sin(ang) * dist, -0.015),
                (r * rng.uniform(0.85, 1.3), r * rng.uniform(0.85, 1.3), h),
                seed0 + k * 13, cuts=8, subdiv=2, sharp=26.0, strata_amp=0.01, crack_amp=0.03
            ))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=200, floor_obj=floor_obj, spp=spp, fade_mode="none", ref_h=0.20))

    # --- 5. TWO MULTI-TIERED FRACTURED STALAGMITE SPIRES (mi_rock_stalag_a/b) ---
    stalag_specs = [
        ("mi_rock_stalag_a", 5001, [
            ((0.00, 0.00, -0.04), 0.24, 1.05),
            ((0.18, -0.08, -0.04), 0.16, 0.62),
            ((-0.18, -0.06, -0.04), 0.14, 0.44),
            ((0.04, -0.20, -0.03), 0.11, 0.26),
        ]),
        ("mi_rock_stalag_b", 5077, [
            ((0.00, 0.00, -0.04), 0.22, 0.88),
            ((-0.16, -0.10, -0.04), 0.16, 0.56),
            ((0.16, -0.10, -0.04), 0.13, 0.36),
            ((-0.06, -0.22, -0.03), 0.10, 0.22),
        ]),
    ]
    for name, seed0, spires in stalag_specs:
        obs = []
        for idx, (loc, rad, h) in enumerate(spires):
            obs.append(_make_stalagmite_spire(f"{name}_{idx}", loc, rad, h, seed0 + idx * 31))
        obs.append(_make_fractured_rock_chunk(f"{name}_b0", (-0.18, -0.18, -0.03), (0.16, 0.14, 0.14), seed0 + 91, cuts=9, subdiv=3, sharp=28.0, strata_amp=0.02, crack_amp=0.04))
        obs.append(_make_fractured_rock_chunk(f"{name}_b1", (0.20, -0.16, -0.03), (0.14, 0.13, 0.12), seed0 + 97, cuts=9, subdiv=3, sharp=28.0, strata_amp=0.02, crack_amp=0.04))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=420, floor_obj=floor_obj, spp=spp, fade_mode="none", ref_h=1.10))

    # Arrange pieces neatly in the saved .blend so the owner can inspect every rock cleanly in Blender!
    floor_obj.hide_render = True
    for i, ob in enumerate(all_pieces):
        ob.hide_render = False
        ob.location = ((i % 5) * 2.5, (i // 5) * 2.5, 0.0)
    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("SAVED REPRODUCIBLE BLEND:", BLEND_PATH, flush=True)


def export_owner_torch() -> None:
    """Exports the owner's finished TRELLIS torch_wall from tools/world3d/models_light/all.blend as mi_torch_wall.glb
    using the exact models_in texture-array vertex-color encoding (COLOR.a = (layer + 0.5) / 64.0) used by SetLibrary.
    """
    import bpy
    all_blend = os.path.join(ROOT, "tools", "world3d", "models_light", "all.blend")
    _clear_scene()
    with bpy.data.libraries.load(all_blend) as (there, here):
        if "torch_wall" not in there.objects:
            raise KeyError("torch_wall not found in " + all_blend)
        here.objects = ["torch_wall"]
    ob = here.objects[0]
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    # Center X/Y and inspect bounds so the wall-mount bracket faces cleanly into the wall (-Y in Blender = +Z in Godot!)
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    bmin, bmax = v.min(axis=0), v.max(axis=0)
    print(f"TORCH_WALL RAW BBOX: x=[{bmin[0]:.3f}..{bmax[0]:.3f}] y=[{bmin[1]:.3f}..{bmax[1]:.3f}] z=[{bmin[2]:.3f}..{bmax[2]:.3f}]", flush=True)
    # In all.blend, torch_wall's wall-mount bracket lies along X or Y; rotate +90 around Z if wider in Y than X, or align bracket to +Y (Godot -Z)
    if (bmax[0] - bmin[0]) > (bmax[1] - bmin[1]) * 1.15:
        ob.rotation_euler = (0.0, 0.0, math.pi * 0.5)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        me.vertices.foreach_get("co", v.ravel())
        bmin, bmax = v.min(axis=0), v.max(axis=0)
        print(f"TORCH_WALL ROTATED BBOX: x=[{bmin[0]:.3f}..{bmax[0]:.3f}] y=[{bmin[1]:.3f}..{bmax[1]:.3f}] z=[{bmin[2]:.3f}..{bmax[2]:.3f}]", flush=True)
    layer = int(me.materials[0].get("layer", 0)) if me.materials else 0
    ca = me.color_attributes.active_color or me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    me.color_attributes.active_color = ca
    n_loops = len(me.loops)
    col = np.empty((n_loops, 4), np.float32)
    # Deep hammered charcoal forged-iron tint so the sconce reads as crisp dark wrought iron (wall_torch_reference.jpg!)
    col[:, 0] = 0.11
    col[:, 1] = 0.10
    col[:, 2] = 0.10
    col[:, 3] = (layer + 0.5) / 64.0
    ca.data.foreach_set("color", col.ravel())
    me.materials.clear()
    os.makedirs(OUT_DIR, exist_ok=True)
    glb_path = os.path.join(OUT_DIR, "mi_torch_wall.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_materials="PLACEHOLDER",
        export_vertex_color="ACTIVE",
        export_normals=True,
        export_texcoords=True,
        export_animations=False,
    )
    print(f"EXPORTED OWNER MODEL mi_torch_wall.glb  layer={layer}  tris={sum(len(p.vertices)-2 for p in me.polygons)}", flush=True)


# ============================================================================================================
# PART 3: S5-11 Owner TRELLIS Mine Exports + Sculpted Cycles-AO-Baked Mine Props & mine.json Catalogue
# ============================================================================================================

PROPS_BLEND_PATH = os.path.join(ROOT, "tools", "world3d", "pieces", "mine_props.blend")
MINE_JSON_PATH = os.path.join(ROOT, "data", "world3d", "pieces", "mine.json")

OWNER_MINE_EXPORTS = [
    ("mine_beam",     "mi_mine_beam",     "models_out", (0.40, 0.34, 0.27)),
    ("mine_cart",     "mi_mine_cart",     "models_out", (0.46, 0.42, 0.38)),
    ("rail_straight", "mi_rail_straight", "models_out", (0.44, 0.44, 0.46)),
    ("rail_turn",     "mi_rail_turn",     "models_out", (0.44, 0.44, 0.46)),
    ("rock_debris",   "mi_rock_debris",   "models_out", (0.52, 0.52, 0.54)),
    ("chest",         "mi_chest",         "models_in",  (0.56, 0.52, 0.46)),
    ("st_smelter",    "mi_smelter",       "models_in",  (0.54, 0.50, 0.46)),
    ("lantern_wall",  "mi_lantern_wall",  "models_in",  (0.46, 0.44, 0.42)),
]


def export_owner_mine_models() -> dict:
    """Exports the owner's finished TRELLIS mine models from tools/world3d/models_light/all.blend into
    assets/world3d/pieces/mi_*.glb preserving exact models_in/models_out texture-array layers in COLOR.a."""
    import bpy
    all_blend = os.path.join(ROOT, "tools", "world3d", "models_light", "all.blend")
    meta = {}
    for src_name, out_id, arr_name, tint in OWNER_MINE_EXPORTS:
        _clear_scene()
        with bpy.data.libraries.load(all_blend) as (there, here):
            if src_name not in there.objects:
                print(f"WARN: {src_name} not found in all.blend", flush=True)
                continue
            here.objects = [src_name]
        ob = here.objects[0]
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        me = ob.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        # Center X/Y and seat bottom cleanly at Z=0
        cx = 0.5 * (float(v[:, 0].min()) + float(v[:, 0].max()))
        cy = 0.5 * (float(v[:, 1].min()) + float(v[:, 1].max()))
        mz = float(v[:, 2].min())
        v[:, 0] -= cx
        v[:, 1] -= cy
        v[:, 2] -= mz
        me.vertices.foreach_set("co", v.ravel())
        me.update()
        sz = [round(float(v[:, 0].max() - v[:, 0].min()), 2),
              round(float(v[:, 2].max() - v[:, 2].min()), 2),
              round(float(v[:, 1].max() - v[:, 1].min()), 2)]
        layer = int(me.materials[0].get("layer", 0)) if me.materials else 0
        ca = me.color_attributes.active_color or me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        me.color_attributes.active_color = ca
        n_loops = len(me.loops)
        col = np.empty((n_loops, 4), np.float32)
        col[:, 0] = tint[0]
        col[:, 1] = tint[1]
        col[:, 2] = tint[2]
        col[:, 3] = (layer + 0.5) / 64.0
        ca.data.foreach_set("color", col.ravel())
        me.materials.clear()
        os.makedirs(OUT_DIR, exist_ok=True)
        glb_path = os.path.join(OUT_DIR, out_id + ".glb")
        bpy.ops.export_scene.gltf(
            filepath=glb_path, use_selection=True, export_format="GLB", export_yup=True,
            export_materials="PLACEHOLDER", export_vertex_color="ACTIVE",
            export_normals=True, export_texcoords=True, export_animations=False,
        )
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        meta[out_id] = {"size": sz, "array": arr_name, "source": src_name, "tris": tris}
        print(f"EXPORTED OWNER {out_id}.glb  arr={arr_name} lay={layer} tris={tris} sz={sz}", flush=True)
    return meta


def _prop_beam(bm, p0, p1, w: float, d: float, col: tuple, mat_tag: float, sag: float = 0.014, seed: int = 1, segs: int = 4, bevel: float = 0.012):
    """Creates one weathered, slightly bent chamfered timber beam or iron bar from p0 to p1 with per-face color/mat_tag."""
    import bmesh
    from mathutils import Vector, Matrix
    rng = np.random.default_rng(seed)
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    length = axis.length
    if length < 1e-4:
        return
    z_dir = axis / length
    up_ref = Vector((0, 0, 1)) if abs(z_dir.z) < 0.92 else Vector((1, 0, 0))
    x_dir = up_ref.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    sub = bmesh.new()
    rings = []
    for i in range(segs + 1):
        t = float(i) / float(segs)
        arch = math.sin(t * math.pi)
        mid = a.lerp(b, t) - Vector((0, 0, sag * arch))
        jit_x = rng.uniform(-0.006, 0.006) * arch
        jit_y = rng.uniform(-0.006, 0.006) * arch
        hw = w * 0.5 * (1.0 + rng.uniform(-0.04, 0.04))
        hd = d * 0.5 * (1.0 + rng.uniform(-0.04, 0.04))
        pts = [
            mid + x_dir * (-hw + jit_x) + y_dir * (-hd + jit_y),
            mid + x_dir * ( hw + jit_x) + y_dir * (-hd + jit_y),
            mid + x_dir * ( hw + jit_x) + y_dir * ( hd + jit_y),
            mid + x_dir * (-hw + jit_x) + y_dir * ( hd + jit_y),
        ]
        rings.append([sub.verts.new(p) for p in pts])
    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])
    sub.faces.new(list(reversed(rings[0])))
    sub.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    if bevel > 0.0 and sub.edges:
        try:
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=min(bevel, w * 0.22, d * 0.22), segments=1, affect="EDGES", clamp_overlap=True)
        except Exception:
            pass
    _merge_sub_colored(bm, sub, col, mat_tag, rng)
    sub.free()


def _prop_cyl(bm, p0, p1, r0: float, r1: float, sides: int, col: tuple, mat_tag: float, seed: int = 1, cap: bool = True):
    """Creates a tapered faceted cylinder/lathe segment between p0 and p1."""
    import bmesh
    from mathutils import Vector
    rng = np.random.default_rng(seed)
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-4:
        return
    z_dir = axis.normalized()
    up_ref = Vector((0, 0, 1)) if abs(z_dir.z) < 0.92 else Vector((1, 0, 0))
    x_dir = up_ref.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    sub = bmesh.new()
    bot, top = [], []
    for i in range(sides):
        ang = math.tau * i / sides
        ca, sa = math.cos(ang), math.sin(ang)
        bot.append(sub.verts.new(a + (x_dir * ca + y_dir * sa) * r0))
        top.append(sub.verts.new(b + (x_dir * ca + y_dir * sa) * r1))
    for i in range(sides):
        j = (i + 1) % sides
        sub.faces.new([bot[i], bot[j], top[j], top[i]])
    if cap:
        sub.faces.new(list(reversed(bot)))
        sub.faces.new(top)
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub_colored(bm, sub, col, mat_tag, rng)
    sub.free()


def _prop_crystal_prism(bm, base_pos, direction, radius: float, length: float, col: tuple, tip_col: tuple, mat_tag: float, seed: int = 1):
    """Sculpts a sharp 6-sided hexagonal quartz crystal shaft with faceted pyramidal termination."""
    import bmesh
    from mathutils import Vector
    rng = np.random.default_rng(seed)
    a = Vector(base_pos)
    z_dir = Vector(direction).normalized()
    up_ref = Vector((0, 0, 1)) if abs(z_dir.z) < 0.92 else Vector((1, 0, 0))
    x_dir = up_ref.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    sub = bmesh.new()
    sides = 6
    b_ring, m_ring = [], []
    shoulder = a + z_dir * (length * 0.72)
    tip = sub.verts.new(a + z_dir * length)
    for i in range(sides):
        ang = math.tau * i / sides + rng.uniform(-0.08, 0.08)
        r_j = radius * rng.uniform(0.86, 1.14)
        ca, sa = math.cos(ang), math.sin(ang)
        b_ring.append(sub.verts.new(a + (x_dir * ca + y_dir * sa) * r_j))
        m_ring.append(sub.verts.new(shoulder + (x_dir * ca + y_dir * sa) * (r_j * 0.82)))
    for i in range(sides):
        j = (i + 1) % sides
        sub.faces.new([b_ring[i], b_ring[j], m_ring[j], m_ring[i]])
        sub.faces.new([m_ring[i], m_ring[j], tip])
    sub.faces.new(list(reversed(b_ring)))
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_sub_colored(bm, sub, col, mat_tag, rng, tip_col=tip_col, tip_origin=a, tip_axis=z_dir, tip_len=length)
    sub.free()


def _merge_sub_colored(dst_bm, src_bm, col: tuple, mat_tag: float, rng, tip_col=None, tip_origin=None, tip_axis=None, tip_len: float = 1.0):
    """Copies src_bm into dst_bm storing per-loop base RGB + material tag in Col attribute."""
    import bmesh
    bmesh.ops.triangulate(src_bm, faces=src_bm.faces)
    col_layer = dst_bm.loops.layers.color.get("BaseCol") or dst_bm.loops.layers.color.new("BaseCol")
    vmap = {}
    for v in src_bm.verts:
        vmap[v] = dst_bm.verts.new(v.co)
    tone = float(rng.uniform(0.90, 1.10))
    for f in src_bm.faces:
        try:
            nf = dst_bm.faces.new([vmap[v] for v in f.verts])
        except ValueError:
            continue
        for lp in nf.loops:
            c = col
            if tip_col is not None and tip_origin is not None and tip_axis is not None:
                t = max(0.0, min(1.0, (lp.vert.co - tip_origin).dot(tip_axis) / max(tip_len, 1e-4)))
                c = (col[0] + (tip_col[0] - col[0]) * t,
                     col[1] + (tip_col[1] - col[1]) * t,
                     col[2] + (tip_col[2] - col[2]) * t)
            lp[col_layer] = (min(1.0, c[0] * tone), min(1.0, c[1] * tone), min(1.0, c[2] * tone), mat_tag)


def _bake_and_export_prop(name: str, bm, floor_obj, spp: int, split_deg: float = 42.0, ground: bool = True):
    """Finalizes a Blender-sculpted S5-11 mine prop, bakes Cycles AO into vertex colors multiplied by BaseCol,
    preserves material tag in COLOR.a, and exports assets/world3d/pieces/<name>.glb."""
    import bpy, bmesh
    S = bpy.context.scene
    if ground and bm.verts:
        mz = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            v.co.z -= mz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) >= math.radians(split_deg)]
    if sharp:
        bmesh.ops.split_edges(bm, edges=sharp)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)

    # Read BaseCol before Cycles AO bake
    base_ca = me.color_attributes.get("BaseCol")
    n_loops = len(me.loops)
    base_col = np.ones((n_loops, 4), np.float32)
    if base_ca:
        base_ca.data.foreach_get("color", base_col.ravel())

    ao_ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    me.color_attributes.active_color = ao_ca
    S.cycles.samples = spp
    S.render.bake.target = "VERTEX_COLORS"
    S.render.bake.use_pass_direct = False
    S.render.bake.use_pass_indirect = False
    for other in S.objects:
        if other.type == "MESH":
            other.hide_render = (other != ob and other != floor_obj)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO")

    ao_raw = np.empty((n_loops, 4), np.float32)
    ao_ca.data.foreach_get("color", ao_raw.ravel())
    ao = np.clip(ao_raw[:, 0] * 0.84 + 0.22, 0.22, 1.0)
    # Emissive glow C vertices (alpha >= 0.75) stay full brightness!
    is_glow = base_col[:, 3] >= 0.75
    ao = np.where(is_glow, 1.0, ao)
    out = np.empty((n_loops, 4), np.float32)
    out[:, 0] = np.clip(base_col[:, 0] * ao, 0.0, 1.0)
    out[:, 1] = np.clip(base_col[:, 1] * ao, 0.0, 1.0)
    out[:, 2] = np.clip(base_col[:, 2] * ao, 0.0, 1.0)
    out[:, 3] = base_col[:, 3]
    ao_ca.data.foreach_set("color", out.ravel())
    if base_ca:
        me.color_attributes.remove(base_ca)
    me.color_attributes.active_color = ao_ca

    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    sz = [round(float(v[:, 0].max() - v[:, 0].min()), 2),
          round(float(v[:, 2].max() - v[:, 2].min()), 2),
          round(float(v[:, 1].max() - v[:, 1].min()), 2)]
    me.materials.clear()
    os.makedirs(OUT_DIR, exist_ok=True)
    glb_path = os.path.join(OUT_DIR, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, use_selection=True, export_format="GLB", export_yup=True,
        export_materials="NONE", export_vertex_color="ACTIVE",
        export_normals=True, export_texcoords=True, export_animations=False,
    )
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print(f"BAKED PROP {name}.glb  tris={tris}  sz={sz}", flush=True)
    return ob, {"size": sz, "array": "cave_prop", "tris": tris}


def generate_mine_props(spp: int = 20) -> dict:
    """Sculpts & Cycles-AO-bakes all custom S5-11 mine props, saves mine_props.blend, and exports mi_*.glb."""
    import bpy, bmesh
    _clear_scene()
    S = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, -0.002))
    floor_obj = bpy.context.object
    floor_obj.name = "_prop_floor"

    WOOD_DARK = (0.28, 0.19, 0.12)
    WOOD_OAK  = (0.38, 0.26, 0.16)
    WOOD_WORN = (0.44, 0.33, 0.22)
    IRON      = (0.16, 0.16, 0.18)
    BRASS     = (0.64, 0.48, 0.18)
    ROPE      = (0.58, 0.46, 0.28)
    ORE_CU    = (0.88, 0.48, 0.16)
    ORE_AU    = (0.94, 0.76, 0.24)
    ROCK_DARK = (0.26, 0.26, 0.28)
    AMBER_GL  = (1.00, 0.72, 0.24)
    CRYS_BASE = (0.12, 0.42, 0.64)
    CRYS_TIP  = (0.42, 0.94, 1.00)
    CRYS2_B   = (0.34, 0.16, 0.58)
    CRYS2_T   = (0.80, 0.46, 1.00)

    built = []
    meta = {}

    # 1. mi_tunnel_mouth — heavy timber-framed walk-in mine portal with dark throat
    bm = bmesh.new()
    # Two massive rough-hewn oak posts + diagonal knee braces + iron straps + heavy lintel + plank roof lagging
    _prop_beam(bm, (-0.58, -0.18, 0.0), (-0.54, -0.14, 1.48), 0.20, 0.20, WOOD_DARK, 0.15, sag=0.0, seed=11)
    _prop_beam(bm, ( 0.58, -0.18, 0.0), ( 0.54, -0.14, 1.48), 0.20, 0.20, WOOD_DARK, 0.15, sag=0.0, seed=12)
    _prop_beam(bm, (-0.72, -0.16, 1.48), ( 0.72, -0.16, 1.48), 0.22, 0.24, WOOD_OAK, 0.15, sag=0.025, seed=13)
    _prop_beam(bm, (-0.52, -0.16, 1.08), (-0.22, -0.16, 1.44), 0.12, 0.13, WOOD_OAK, 0.15, sag=0.0, seed=14)
    _prop_beam(bm, ( 0.52, -0.16, 1.08), ( 0.22, -0.16, 1.44), 0.12, 0.13, WOOD_OAK, 0.15, sag=0.0, seed=15)
    # Recessed inner timber set + plank lagging
    _prop_beam(bm, (-0.54,  0.34, 0.0), (-0.50,  0.34, 1.42), 0.18, 0.18, WOOD_DARK, 0.15, sag=0.0, seed=16)
    _prop_beam(bm, ( 0.54,  0.34, 0.0), ( 0.50,  0.34, 1.42), 0.18, 0.18, WOOD_DARK, 0.15, sag=0.0, seed=17)
    _prop_beam(bm, (-0.62,  0.34, 1.42), ( 0.62,  0.34, 1.42), 0.19, 0.20, WOOD_DARK, 0.15, sag=0.02, seed=18)
    for k in range(5):
        lx = -0.48 + k * 0.24
        _prop_beam(bm, (lx, -0.22, 1.60), (lx, 0.42, 1.54), 0.16, 0.07, WOOD_WORN, 0.15, sag=0.01, seed=20 + k)
    # Iron corner bolt brackets
    for sx in (-0.52, 0.52):
        _prop_beam(bm, (sx, -0.25, 1.32), (sx, -0.25, 1.56), 0.07, 0.03, IRON, 0.48, sag=0.0, seed=30)
    # Pitch-black deep throat slab behind inner frame
    _prop_beam(bm, (-0.52, 0.46, 0.0), (0.52, 0.46, 0.0), 0.06, 0.06, (0.01, 0.01, 0.01), 0.05, sag=0.0, seed=31)
    _prop_beam(bm, (0.0, 0.48, 0.0), (0.0, 0.48, 1.42), 1.06, 0.10, (0.01, 0.01, 0.01), 0.05, sag=0.0, seed=32, bevel=0.0)
    ob, m = _bake_and_export_prop("mi_tunnel_mouth", bm, floor_obj, spp)
    built.append(ob); meta["mi_tunnel_mouth"] = m

    # 2. mi_decline — sloping timber-shored mine descent portal (NO stairs — earth ramp into dark throat!)
    bm = bmesh.new()
    for step_i, (yy, hh) in enumerate([(-0.34, 1.46), (0.14, 1.24), (0.56, 1.04)]):
        w0 = 0.56 - step_i * 0.04
        _prop_beam(bm, (-w0, yy, -step_i * 0.06), (-w0 + 0.04, yy, hh), 0.17, 0.17, WOOD_DARK, 0.15, sag=0.0, seed=40 + step_i)
        _prop_beam(bm, ( w0, yy, -step_i * 0.06), ( w0 - 0.04, yy, hh), 0.17, 0.17, WOOD_DARK, 0.15, sag=0.0, seed=45 + step_i)
        _prop_beam(bm, (-w0 - 0.10, yy, hh), (w0 + 0.10, yy, hh), 0.18, 0.20, WOOD_OAK, 0.15, sag=0.02, seed=50 + step_i)
        _prop_beam(bm, (-w0 + 0.04, yy, hh - 0.34), (-w0 + 0.26, yy, hh - 0.04), 0.10, 0.10, WOOD_OAK, 0.15, sag=0.0, seed=55 + step_i)
        _prop_beam(bm, ( w0 - 0.04, yy, hh - 0.34), ( w0 - 0.26, yy, hh - 0.04), 0.10, 0.10, WOOD_OAK, 0.15, sag=0.0, seed=60 + step_i)
    for k in range(4):
        lx = -0.39 + k * 0.26
        _prop_beam(bm, (lx, -0.38, 1.56), (lx, 0.62, 1.12), 0.18, 0.06, WOOD_WORN, 0.15, sag=0.01, seed=65 + k)
    _prop_beam(bm, (0.0, 0.64, -0.14), (0.0, 0.64, 1.06), 0.98, 0.09, (0.01, 0.01, 0.01), 0.05, sag=0.0, seed=70, bevel=0.0)
    ob, m = _bake_and_export_prop("mi_decline", bm, floor_obj, spp, ground=False)
    built.append(ob); meta["mi_decline"] = m

    # 3. mi_lantern_hook — wrought-iron timber bracket + glowing caged oil miner's lantern (glow C)
    bm = bmesh.new()
    _prop_beam(bm, (0.0, 0.18, 0.18), (0.0, 0.18, 0.56), 0.05, 0.03, IRON, 0.48, sag=0.0, seed=80)
    _prop_beam(bm, (0.0, 0.18, 0.52), (0.0, -0.14, 0.48), 0.035, 0.035, IRON, 0.48, sag=0.01, seed=81)
    _prop_beam(bm, (0.0, 0.18, 0.30), (0.0, -0.02, 0.49), 0.025, 0.025, IRON, 0.48, sag=0.0, seed=82)
    _prop_cyl(bm, (0.0, -0.14, 0.48), (0.0, -0.14, 0.39), 0.012, 0.012, 6, IRON, 0.48, seed=83)
    # Lantern cap, glowing warm amber glass core, base oil tank, and 4 protective iron cage bars
    _prop_cyl(bm, (0.0, -0.14, 0.39), (0.0, -0.14, 0.33), 0.03, 0.11, 8, IRON, 0.48, seed=84)
    _prop_cyl(bm, (0.0, -0.14, 0.14), (0.0, -0.14, 0.33), 0.072, 0.082, 8, AMBER_GL, 0.95, seed=85)
    _prop_cyl(bm, (0.0, -0.14, 0.06), (0.0, -0.14, 0.14), 0.105, 0.095, 8, BRASS, 0.48, seed=86)
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        px, py = math.cos(ang) * 0.092, -0.14 + math.sin(ang) * 0.092
        _prop_cyl(bm, (px, py, 0.13), (px, py, 0.34), 0.009, 0.009, 5, IRON, 0.48, seed=87 + k)
    ob, m = _bake_and_export_prop("mi_lantern_hook", bm, floor_obj, spp, ground=False)
    built.append(ob); meta["mi_lantern_hook"] = m

    # 4. mi_ore_crate — slatted oak mine ore box overflowing with fractured rock & glistening copper/gold ore
    bm = bmesh.new()
    cw, cd, ch = 0.56, 0.46, 0.42
    for sx in (-cw * 0.46, cw * 0.46):
        for sy in (-cd * 0.46, cd * 0.46):
            _prop_beam(bm, (sx, sy, 0.0), (sx, sy, ch), 0.055, 0.055, WOOD_DARK, 0.15, sag=0.0, seed=100)
    for row in range(3):
        zz = 0.07 + row * 0.135
        for sy in (-cd * 0.48, cd * 0.48):
            _prop_beam(bm, (-cw * 0.5, sy, zz), (cw * 0.5, sy, zz), 0.04, 0.105, WOOD_OAK, 0.15, sag=0.004, seed=105 + row)
        for sx in (-cw * 0.48, cw * 0.48):
            _prop_beam(bm, (sx, -cd * 0.5, zz), (sx, cd * 0.5, zz), 0.04, 0.105, WOOD_OAK, 0.15, sag=0.004, seed=110 + row)
    # Iron corner straps
    for sy in (-cd * 0.51, cd * 0.51):
        _prop_beam(bm, (-cw * 0.50, sy, 0.36), (cw * 0.50, sy, 0.36), 0.02, 0.032, IRON, 0.48, sag=0.0, seed=115)
    # Mound of jagged dark stone + glistening ore chunks heaped inside
    _prop_beam(bm, (0.0, 0.0, 0.06), (0.0, 0.0, 0.36), cw * 0.84, cd * 0.82, ROCK_DARK, 0.15, sag=0.0, seed=118)
    rng_o = np.random.default_rng(120)
    for k in range(14):
        ox = rng_o.uniform(-0.20, 0.20)
        oy = rng_o.uniform(-0.15, 0.15)
        oz = 0.34 + (0.12 if abs(ox) + abs(oy) < 0.16 else 0.04)
        is_ore = (k % 2 == 0)
        col = ORE_CU if (k % 4 == 0) else (ORE_AU if is_ore else ROCK_DARK)
        _prop_crystal_prism(bm, (ox, oy, oz - 0.04), (rng_o.uniform(-0.5, 0.5), rng_o.uniform(-0.5, 0.5), 1.0),
                            rng_o.uniform(0.045, 0.085), rng_o.uniform(0.08, 0.15), col, col, 0.68 if is_ore else 0.18, seed=121 + k)
    ob, m = _bake_and_export_prop("mi_ore_crate", bm, floor_obj, spp)
    built.append(ob); meta["mi_ore_crate"] = m

    # 5. mi_tools — leaning forged pickaxe, iron coal shovel, and heavy sledgehammer
    bm = bmesh.new()
    # Pickaxe
    _prop_cyl(bm, (-0.16, -0.08, 0.0), (-0.04, 0.14, 0.86), 0.022, 0.025, 7, WOOD_WORN, 0.15, seed=140)
    _prop_beam(bm, (-0.28, 0.12, 0.72), (0.20, 0.16, 0.84), 0.055, 0.045, IRON, 0.48, sag=-0.04, seed=141, segs=4)
    # Shovel
    _prop_cyl(bm, (0.14, -0.10, 0.16), (0.04, 0.12, 0.94), 0.020, 0.022, 7, WOOD_OAK, 0.15, seed=142)
    _prop_beam(bm, (0.14, -0.12, 0.0), (0.15, -0.06, 0.24), 0.18, 0.025, IRON, 0.48, sag=0.01, seed=143)
    _prop_beam(bm, (-0.02, 0.12, 0.94), (0.10, 0.12, 0.94), 0.025, 0.025, WOOD_OAK, 0.15, sag=0.0, seed=144)
    # Sledgehammer resting at base
    _prop_cyl(bm, (-0.28, -0.18, 0.04), (0.12, -0.24, 0.12), 0.020, 0.022, 7, WOOD_WORN, 0.15, seed=145)
    _prop_beam(bm, (0.08, -0.34, 0.07), (0.16, -0.14, 0.11), 0.09, 0.09, IRON, 0.48, sag=0.0, seed=146)
    ob, m = _bake_and_export_prop("mi_tools", bm, floor_obj, spp)
    built.append(ob); meta["mi_tools"] = m

    # 6. mi_winch — heavy timber A-frame mine hoist with rope drum & iron crank
    bm = bmesh.new()
    for sx in (-0.42, 0.42):
        _prop_beam(bm, (sx, -0.34, 0.0), (sx, 0.0, 0.92), 0.10, 0.10, WOOD_DARK, 0.15, sag=0.0, seed=150)
        _prop_beam(bm, (sx,  0.34, 0.0), (sx, 0.0, 0.92), 0.10, 0.10, WOOD_DARK, 0.15, sag=0.0, seed=151)
        _prop_beam(bm, (sx, -0.38, 0.05), (sx, 0.38, 0.05), 0.12, 0.09, WOOD_OAK, 0.15, sag=0.0, seed=152)
    _prop_beam(bm, (-0.46, 0.0, 0.94), (0.46, 0.0, 0.94), 0.11, 0.11, WOOD_OAK, 0.15, sag=0.01, seed=153)
    # Rope drum + iron shaft + coiled hemp rope + iron crank
    _prop_cyl(bm, (-0.36, 0.0, 0.62), (0.36, 0.0, 0.62), 0.16, 0.16, 12, ROPE, 0.15, seed=154)
    _prop_cyl(bm, (-0.50, 0.0, 0.62), (0.58, 0.0, 0.62), 0.035, 0.035, 8, IRON, 0.48, seed=155)
    _prop_beam(bm, (0.56, 0.0, 0.62), (0.56, 0.0, 0.86), 0.035, 0.035, IRON, 0.48, sag=0.0, seed=156)
    _prop_cyl(bm, (0.56, 0.0, 0.86), (0.72, 0.0, 0.86), 0.025, 0.025, 7, WOOD_WORN, 0.15, seed=157)
    _prop_cyl(bm, (0.0, -0.15, 0.62), (0.0, -0.15, 0.16), 0.020, 0.020, 6, ROPE, 0.15, seed=158)
    _prop_cyl(bm, (0.0, -0.15, 0.06), (0.0, -0.15, 0.16), 0.055, 0.028, 6, IRON, 0.48, seed=159)
    ob, m = _bake_and_export_prop("mi_winch", bm, floor_obj, spp)
    built.append(ob); meta["mi_winch"] = m

    # 7. mi_pump — cast-iron & oak mine dewatering hand pump with spout & trough
    bm = bmesh.new()
    _prop_beam(bm, (-0.24, -0.22, 0.04), (0.24, -0.22, 0.04), 0.48, 0.08, WOOD_DARK, 0.15, sag=0.0, seed=170)
    _prop_cyl(bm, (0.0, 0.04, 0.08), (0.0, 0.04, 0.94), 0.11, 0.095, 10, IRON, 0.48, seed=171)
    _prop_cyl(bm, (0.0, 0.04, 0.94), (0.0, 0.04, 1.08), 0.13, 0.07, 10, IRON, 0.48, seed=172)
    # Brass spout + angled lever handle
    _prop_cyl(bm, (0.0, -0.04, 0.66), (0.0, -0.32, 0.56), 0.045, 0.038, 8, BRASS, 0.48, seed=173)
    _prop_beam(bm, (0.0, 0.10, 0.88), (0.0, 0.48, 1.14), 0.04, 0.035, IRON, 0.48, sag=0.01, seed=174)
    # Wooden drainage trough underneath spout
    _prop_beam(bm, (-0.14, -0.44, 0.10), (-0.14, -0.10, 0.10), 0.04, 0.14, WOOD_OAK, 0.15, sag=0.0, seed=175)
    _prop_beam(bm, ( 0.14, -0.44, 0.10), ( 0.14, -0.10, 0.10), 0.04, 0.14, WOOD_OAK, 0.15, sag=0.0, seed=176)
    _prop_beam(bm, ( 0.00, -0.44, 0.05), ( 0.00, -0.10, 0.05), 0.28, 0.04, WOOD_DARK, 0.15, sag=0.0, seed=177)
    ob, m = _bake_and_export_prop("mi_pump", bm, floor_obj, spp)
    built.append(ob); meta["mi_pump"] = m

    # 8. mi_canary_cage — hanging domed brass miner's canary cage with tiny yellow canary
    bm = bmesh.new()
    _prop_cyl(bm, (0.0, 0.0, 0.0), (0.0, 0.0, 0.04), 0.14, 0.14, 10, WOOD_OAK, 0.15, seed=180)
    _prop_cyl(bm, (0.0, 0.0, 0.28), (0.0, 0.0, 0.36), 0.13, 0.04, 10, BRASS, 0.48, seed=181)
    _prop_cyl(bm, (0.0, 0.0, 0.36), (0.0, 0.0, 0.48), 0.012, 0.012, 6, IRON, 0.48, seed=182)
    for k in range(6):
        ang = math.tau * k / 6.0
        px, py = math.cos(ang) * 0.125, math.sin(ang) * 0.125
        _prop_cyl(bm, (px, py, 0.04), (px, py, 0.29), 0.008, 0.008, 4, BRASS, 0.48, seed=183 + k)
    # Perch + tiny warm yellow canary silhouette
    _prop_cyl(bm, (-0.11, 0.0, 0.11), (0.11, 0.0, 0.11), 0.01, 0.01, 5, WOOD_WORN, 0.15, seed=190)
    _prop_cyl(bm, (0.0, -0.02, 0.12), (0.0, 0.04, 0.19), 0.036, 0.028, 7, (0.98, 0.84, 0.16), 0.30, seed=191)
    ob, m = _bake_and_export_prop("mi_canary_cage", bm, floor_obj, spp, ground=False)
    built.append(ob); meta["mi_canary_cage"] = m

    # 9. mi_crystal_wall_a / b — rare wall-only hexagonal mineral crystal clusters (glow C; NEVER on floors!)
    for cname, bcol, tcol, seed0 in [
        ("mi_crystal_wall_a", CRYS_BASE, CRYS_TIP, 200),
        ("mi_crystal_wall_b", CRYS2_B,   CRYS2_T,  240),
    ]:
        bm = bmesh.new()
        # Sprout outward along -Y (Godot +Z, out from back rock wall!)
        specs = [
            (( 0.00, 0.04, 0.00), ( 0.05, -0.92,  0.34), 0.075, 0.52),
            ((-0.10, 0.06, 0.04), (-0.42, -0.82,  0.38), 0.058, 0.40),
            (( 0.11, 0.06, -0.02),( 0.46, -0.84,  0.22), 0.055, 0.36),
            ((-0.05, 0.05, -0.08),(-0.22, -0.90, -0.32), 0.045, 0.28),
            (( 0.06, 0.05,  0.10),( 0.24, -0.80,  0.54), 0.042, 0.30),
        ]
        for k, (bp, dr, rd, ln) in enumerate(specs):
            _prop_crystal_prism(bm, bp, dr, rd, ln, bcol, tcol, 0.94, seed=seed0 + k * 7)
        ob, m = _bake_and_export_prop(cname, bm, floor_obj, spp, split_deg=25.0, ground=False)
        built.append(ob); meta[cname] = m

    # 10. mi_crack_1 / 2 / 3 — progressive 3-stage mining crack overlays (mounted flush on mined rock face!)
    for stage in (1, 2, 3):
        bm = bmesh.new()
        rng_c = np.random.default_rng(300 + stage * 19)
        n_rays = 2 + stage * 2
        for k in range(n_rays):
            ang = math.tau * k / n_rays + rng_c.uniform(-0.25, 0.25)
            ln = 0.16 + stage * 0.11 + rng_c.uniform(0.0, 0.06)
            mid_ang = ang + rng_c.uniform(-0.28, 0.28)
            p1 = (math.cos(ang) * ln * 0.5, -0.02, math.sin(ang) * ln * 0.5)
            p2 = (math.cos(mid_ang) * ln, -0.01, math.sin(mid_ang) * ln)
            w = 0.016 + stage * 0.008
            _prop_beam(bm, (0.0, -0.025, 0.0), p1, w, 0.028, (0.03, 0.03, 0.04), 0.10, sag=0.0, seed=310 + k, segs=1, bevel=0.0)
            _prop_beam(bm, p1, p2, w * 0.65, 0.022, (0.03, 0.03, 0.04), 0.10, sag=0.0, seed=320 + k, segs=1, bevel=0.0)
            if stage >= 2 and k % 2 == 0:
                _prop_beam(bm, (0.0, -0.032, 0.0), p1, w * 0.45, 0.012, ORE_CU if stage == 2 else AMBER_GL, 0.92, sag=0.0, seed=330 + k, segs=1, bevel=0.0)
        ob, m = _bake_and_export_prop(f"mi_crack_{stage}", bm, floor_obj, spp, ground=False)
        built.append(ob); meta[f"mi_crack_{stage}"] = m

    # 11. mi_bat — articulated dark cavern bat (flutters overhead in dark cavern air!)
    bm = bmesh.new()
    BAT_COL = (0.14, 0.13, 0.16)
    _prop_cyl(bm, (0.0, -0.07, 0.0), (0.0, 0.08, 0.01), 0.035, 0.024, 6, BAT_COL, 0.15, seed=360)
    for sgn in (-1.0, 1.0):
        # Inner + outer arched leathery wing membranes
        _prop_beam(bm, (0.0, 0.0, 0.0), (sgn * 0.18, 0.02, 0.07), 0.11, 0.014, BAT_COL, 0.15, sag=-0.01, seed=361, segs=2, bevel=0.003)
        _prop_beam(bm, (sgn * 0.17, 0.02, 0.07), (sgn * 0.34, -0.04, 0.01), 0.09, 0.010, BAT_COL, 0.15, sag=-0.01, seed=362, segs=2, bevel=0.002)
    ob, m = _bake_and_export_prop("mi_bat", bm, floor_obj, spp, ground=False)
    built.append(ob); meta["mi_bat"] = m

    floor_obj.hide_render = True
    for i, ob in enumerate(built):
        ob.hide_render = False
        ob.location = ((i % 5) * 2.2, (i // 5) * 2.2, 0.0)
    os.makedirs(os.path.dirname(PROPS_BLEND_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=PROPS_BLEND_PATH)
    print("SAVED REPRODUCIBLE PROPS BLEND:", PROPS_BLEND_PATH, flush=True)
    return meta


def write_mine_catalogue(owner_meta: dict, prop_meta: dict) -> None:
    """Writes data/world3d/pieces/mine.json documenting every S5-10/S5-11 mi_* piece."""
    import json
    cat = {}
    if os.path.exists(MINE_JSON_PATH):
        try:
            cat = json.load(open(MINE_JSON_PATH, "r", encoding="utf-8"))
        except Exception:
            cat = {}
    for k, v in owner_meta.items():
        cat[k] = v
    for k, v in prop_meta.items():
        cat[k] = v
    # Also ensure rock kit + torch_wall are catalogued
    for r_id, r_sz in [
        ("mi_torch_wall",    [0.15, 0.70, 0.16]),
        ("mi_rock_cliff_a",  [1.60, 1.72, 1.32]),
        ("mi_rock_cliff_b",  [1.62, 1.74, 1.32]),
        ("mi_rock_cliff_c",  [1.62, 1.70, 1.32]),
        ("mi_rock_rim_a",    [1.46, 0.56, 0.92]),
        ("mi_rock_rim_b",    [1.46, 0.56, 0.92]),
        ("mi_rock_rim_c",    [1.46, 0.58, 0.92]),
        ("mi_rock_boulder_a",[1.08, 0.44, 0.88]),
        ("mi_rock_boulder_b",[1.04, 0.42, 0.84]),
        ("mi_rock_boulder_c",[1.10, 0.44, 0.88]),
        ("mi_rock_scree_a",  [1.18, 0.22, 1.18]),
        ("mi_rock_scree_b",  [1.18, 0.22, 1.18]),
        ("mi_rock_stalag_a", [0.84, 1.05, 0.80]),
        ("mi_rock_stalag_b", [0.80, 0.92, 0.78]),
    ]:
        if r_id not in cat:
            cat[r_id] = {"size": r_sz, "array": "models_in" if r_id == "mi_torch_wall" else "cave_rock"}
    os.makedirs(os.path.dirname(MINE_JSON_PATH), exist_ok=True)
    with open(MINE_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(cat.items())), f, indent=2)
    print("WROTE CATALOGUE:", MINE_JSON_PATH, f"({len(cat)} entries)", flush=True)


def bake_sculpted_rock_map(spp: int = 24) -> None:
    """Sculpts a genuine high-poly 3D interlocking jagged limestone/basalt cliff relief in Blender 5.3
    (periodically tiled 3x3 so edges are 100% seamless!) and bakes TRUE Cycles raytraced Tangent Normal,
    Ambient Occlusion, and weathered charcoal-slate + ochre-crevice Albedo to 1024x1024
    assets/world3d/pieces/mi_cave_rock_{albedo,nrm}.png!"""
    import bpy, bmesh
    from mathutils import Vector, Matrix, noise

    _clear_scene()
    S = bpy.context.scene
    tile = 1024
    span = 2.0  # 2x2m periodic tile

    # Build ~95 sharp jagged vertical/angled fractured rock ledges & stratified slabs (tiled 3x3 for 100% periodicity!)
    rng = np.random.default_rng(707)
    base_bm = bmesh.new()

    # Solid undulating bedrock backing plate
    gx, gy = 64, 64
    verts = []
    for iy in range(gy + 1):
        row = []
        y = -span * 0.5 + (iy / gy) * span
        for ix in range(gx + 1):
            x = -span * 0.5 + (ix / gx) * span
            # Periodic trigonometric + ridged bedrock undulation
            ax, ay = x * math.tau / span, y * math.tau / span
            z = (0.04 * math.sin(ax * 2.0 + ay) + 0.03 * math.cos(ay * 3.0 - ax * 2.0)
                 + 0.02 * math.sin(ax * 5.0 + ay * 4.0))
            row.append(base_bm.verts.new((x, y, z)))
        verts.append(row)
    for iy in range(gy):
        for ix in range(gx):
            base_bm.faces.new([verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]])

    # Stamp 90 sharp fractured angular quarry shale/limestone ledges (copied across 3x3 periodic offsets!)
    slab_defs = []
    for i in range(90):
        cx = rng.uniform(-span * 0.5, span * 0.5)
        cy = rng.uniform(-span * 0.5, span * 0.5)
        # Tall vertical-diagonal crags + horizontal stepped rock shelves (exact Ref 2 584b0f55.jpg fracture rhythm!)
        if i % 3 == 0:
            sx = rng.uniform(0.18, 0.42)
            sy = rng.uniform(0.10, 0.24)
        else:
            sx = rng.uniform(0.10, 0.24)
            sy = rng.uniform(0.20, 0.48)
        sz = rng.uniform(0.08, 0.22)
        rot_z = rng.normal(0.0, 0.30)
        tilt_x = rng.uniform(-0.32, 0.32)
        tilt_y = rng.uniform(-0.32, 0.32)
        z_off = rng.uniform(-0.02, 0.08)
        slab_defs.append((cx, cy, z_off, sx, sy, sz, rot_z, tilt_x, tilt_y, 5000 + i * 17))

    def _add_jagged_rock(dst, cx, cy, cz, sx, sy, sz, rz, tx, ty, sd):
        r2 = np.random.default_rng(sd)
        sub = bmesh.new()
        bmesh.ops.create_icosphere(sub, subdivisions=2, radius=1.0)
        # Sculpt into sharp angular cleaved rock wedge (NOT a smooth blob!)
        pl = []
        for k in range(8):
            ang = math.tau * (k + r2.uniform(-0.25, 0.25)) / 8.0
            pl.append((Vector((math.cos(ang), math.sin(ang), r2.uniform(-0.35, 0.55))).normalized(), float(r2.uniform(0.58, 0.90))))
        pl.append((Vector((r2.uniform(-0.28, 0.28), r2.uniform(-0.28, 0.28), 1.0)).normalized(), float(r2.uniform(0.55, 0.82))))
        off_n = Vector((r2.uniform(-30, 30), r2.uniform(-30, 30), r2.uniform(-30, 30)))
        mat_r = Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tx, 4, 'X') @ Matrix.Rotation(ty, 4, 'Y')
        vmap = {}
        for v in sub.verts:
            d = v.co.normalized()
            # Sharp planar minimum (k=55 = crisp fractured stone ridges!)
            acc = 0.0
            for pn, pd in pl:
                dv = max(pn.dot(d), 0.01)
                acc += math.exp(-55.0 * min(pd / dv, 2.5))
            rr = -math.log(max(acc, 1e-12)) / 55.0
            ch = noise.noise(d * 3.8 + off_n) * 0.075
            p = Vector((d.x * (rr + ch) * sx, d.y * (rr + ch) * sy, d.z * (rr + ch) * sz))
            p = (mat_r @ p) + Vector((cx, cy, cz))
            vmap[v] = dst.verts.new(p)
        for f in sub.faces:
            try:
                dst.faces.new([vmap[v] for v in f.verts])
            except ValueError:
                pass
        sub.free()

    for cx, cy, cz, sx, sy, sz, rz, tx, ty, sd in slab_defs:
        # Tile periodically wherever slab approaches a border
        oxs = [0.0]
        oys = [0.0]
        if cx - max(sx, sy) < -span * 0.5: oxs.append(span)
        if cx + max(sx, sy) >  span * 0.5: oxs.append(-span)
        if cy - max(sx, sy) < -span * 0.5: oys.append(span)
        if cy + max(sx, sy) >  span * 0.5: oys.append(-span)
        for ox in oxs:
            for oy in oys:
                _add_jagged_rock(base_bm, cx + ox, cy + oy, cz, sx, sy, sz, rz, tx, ty, sd)

    bmesh.ops.recalc_face_normals(base_bm, faces=base_bm.faces)
    sharp = [e for e in base_bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) >= math.radians(38.0)]
    if sharp:
        bmesh.ops.split_edges(base_bm, edges=sharp)
    hi_me = bpy.data.meshes.new("hi_rock_wall")
    base_bm.to_mesh(hi_me)
    base_bm.free()
    for p in hi_me.polygons:
        p.use_smooth = True
    hi_ob = bpy.data.objects.new("hi_rock_wall", hi_me)
    S.collection.objects.link(hi_ob)
    print(f"SCULPTED HI-POLY ROCK RELIEF: {sum(len(p.vertices)-2 for p in hi_me.polygons)} tris", flush=True)

    # Create orthographic target bake plane cleanly covering [-span/2 .. +span/2]^2 above the relief
    lo_bm = bmesh.new()
    v0 = lo_bm.verts.new((-span * 0.5, -span * 0.5, 0.42))
    v1 = lo_bm.verts.new(( span * 0.5, -span * 0.5, 0.42))
    v2 = lo_bm.verts.new(( span * 0.5,  span * 0.5, 0.42))
    v3 = lo_bm.verts.new((-span * 0.5,  span * 0.5, 0.42))
    f = lo_bm.faces.new([v0, v1, v2, v3])
    uv_l = lo_bm.loops.layers.uv.new("UVMap")
    uvs_c = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for lp, uv in zip(f.loops, uvs_c):
        lp[uv_l].uv = uv
    lo_me = bpy.data.meshes.new("lo_rock_plane")
    lo_bm.to_mesh(lo_me)
    lo_bm.free()
    lo_ob = bpy.data.objects.new("lo_rock_plane", lo_me)
    S.collection.objects.link(lo_ob)

    mat = bpy.data.materials.new("bake_mat")
    mat.use_nodes = True
    img_node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.nodes.active = img_node
    lo_me.materials.append(mat)

    S.render.bake.use_selected_to_active = True
    S.render.bake.cage_extrusion = 0.02
    S.render.bake.max_ray_distance = 0.80
    S.render.bake.margin = 0
    S.render.bake.target = "IMAGE_TEXTURES"

    def _run_bake(btype: str, samples: int):
        im = bpy.data.images.new(btype, tile, tile, alpha=False, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        img_node.image = im
        S.cycles.samples = samples
        bpy.ops.object.select_all(action="DESELECT")
        hi_ob.select_set(True)
        lo_ob.select_set(True)
        bpy.context.view_layer.objects.active = lo_ob
        bpy.ops.object.bake(type=btype)
        px = np.empty(tile * tile * 4, np.float32)
        im.pixels.foreach_get(px)
        return px.reshape(tile, tile, 4)[::-1]  # flip Y to PNG top-down

    nrm_px = _run_bake("NORMAL", max(8, spp // 2))
    ao_px = _run_bake("AO", spp)

    # Combine true Cycles baked 3D rock normal + AO with fine high-frequency granular stone pores & weathered slate/ochre albedo!
    nx = nrm_px[:, :, 0] * 2.0 - 1.0
    ny = -(nrm_px[:, :, 1] * 2.0 - 1.0)  # Godot tangent Y
    nz = np.maximum(nrm_px[:, :, 2] * 2.0 - 1.0, 0.15)
    # Add crisp fine micro-grain normal relief so even close-up pixels look like real weathered rock grain!
    micro_h = _fft_noise(tile, 751, 32.0, 1.1) * 0.024 + _fft_noise(tile, 752, 110.0, 0.85) * 0.011
    gx_m = (np.roll(micro_h, -1, axis=1) - np.roll(micro_h, 1, axis=1)) * 0.5
    gy_m = (np.roll(micro_h, -1, axis=0) - np.roll(micro_h, 1, axis=0)) * 0.5
    nx = nx - gx_m * 18.0
    ny = ny + gy_m * 18.0
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_l; ny *= inv_l; nz *= inv_l

    ao = np.clip(ao_px[:, :, 0], 0.0, 1.0)
    ao = np.clip((ao ** 1.35) * 0.92 + 0.10, 0.10, 1.0)
    # Convex chipped edge highlights where Cycles normal bends sharply and AO is high!
    edge_hi = np.clip((ao - _gauss_blur_periodic(ao, 5.0)) * 3.5, 0.0, 1.0)

    # Rich dark charcoal-slate limestone with subtle dusty warm ochre crevices (Ref 1 & 2 palette!)
    mottle = _fft_noise(tile, 760, 3.0, 1.5) * 0.5 + 0.5
    grain = _fft_noise(tile, 761, 45.0, 1.0) * 0.5 + 0.5
    cool_slate = np.array([0.34, 0.36, 0.39])[None, None, :]
    warm_stone = np.array([0.42, 0.37, 0.31])[None, None, :]
    ochre_crev = np.array([0.34, 0.25, 0.17])[None, None, :]
    base_rgb = (cool_slate * (1.0 - mottle[:, :, None] * 0.45) + warm_stone * (mottle[:, :, None] * 0.45))
    base_rgb *= (0.78 + 0.44 * grain)[:, :, None]
    crev_m = np.clip((1.0 - ao) * 1.4, 0.0, 0.75)
    base_rgb = base_rgb * (1.0 - crev_m[:, :, None] * 0.48) + ochre_crev * (crev_m[:, :, None] * 0.48)
    alb = base_rgb * (0.24 + 0.76 * ao[:, :, None])
    alb = alb + (1.0 - alb) * (edge_hi * 0.24)[:, :, None] * np.array([0.92, 0.90, 0.86])[None, None, :]
    rough = np.clip(0.86 - 0.16 * edge_hi + 0.10 * (1.0 - ao), 0.44, 0.96)

    alb_u8 = np.clip(alb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    nrm_u8 = np.clip(np.dstack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, rough, ao]) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    _write_png(os.path.join(OUT_DIR, "mi_cave_rock_albedo.png"), alb_u8)
    _write_png(os.path.join(OUT_DIR, "mi_cave_rock_nrm.png"), nrm_u8)
    print(f"BAKED CYCLES 3D SCULPTED ROCK MAP -> mi_cave_rock_{{albedo,nrm}}.png  ao=[{ao.min():.2f}..{ao.max():.2f}]", flush=True)


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if "--textures" in args or not args:
        generate_textures()
    if "--sculpt-rock-map" in args:
        spp = 24
        for a in args:
            if a.startswith("--spp="):
                spp = int(a.split("=", 1)[1])
        bake_sculpted_rock_map(spp=spp)
    if "--rocks" in args:
        spp = 32
        for a in args:
            if a.startswith("--spp="):
                spp = int(a.split("=", 1)[1])
        generate_rocks(spp=spp)
    if "--torch" in args:
        export_owner_torch()
    owner_m, prop_m = {}, {}
    if "--owner-mine" in args or "--all-mine" in args:
        owner_m = export_owner_mine_models()
    if "--props" in args or "--all-mine" in args:
        spp = 20
        for a in args:
            if a.startswith("--spp="):
                spp = int(a.split("=", 1)[1])
        prop_m = generate_mine_props(spp=spp)
    if owner_m or prop_m:
        write_mine_catalogue(owner_m, prop_m)


if __name__ == "__main__":
    main()
