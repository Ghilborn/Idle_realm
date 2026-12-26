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


def _make_quarry_slab(name: str, loc, scale, seed: int, n_cuts: int = 11, bevel_w: float = 0.016, flat_top: bool = True, rough_amp: float = 0.025):
    """Creates ONE razor-crisp, flat-cleaved angular quarry rock block using TRUE Blender bmesh planar bisection
    (bmesh.ops.bisect_plane) — ZERO rounded potatoes, ZERO spheres! Every face is an authentic chiseled geological
    fracture plane meeting neighbors at crisp rock ridges (matching Image 1 & 2 AAA reference cliffs!).
    """
    import bpy
    import bmesh
    from mathutils import Vector, noise

    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)

    # Slice the cube with tilted angular geological cleavage planes (steep quarry sides + jagged chiseled top)
    planes = []
    n_sides = max(5, n_cuts - 3)
    for i in range(n_sides):
        ang = math.tau * (i + rng.uniform(-0.28, 0.28)) / n_sides
        tilt = rng.uniform(-0.22, 0.28)
        n = Vector((math.cos(ang), math.sin(ang), tilt)).normalized()
        d = float(rng.uniform(0.62, 0.90))
        planes.append((n, d))
    if flat_top:
        # Flat-chiseled slightly tilted top plateau + 2-3 chipped upper shoulder bevels (Image 1 & 2 lip!)
        planes.append((Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 1.0)).normalized(), float(rng.uniform(0.76, 0.92))))
        for _ in range(3):
            n = Vector((rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.uniform(0.45, 0.88))).normalized()
            planes.append((n, float(rng.uniform(0.66, 0.88))))
    else:
        for _ in range(4):
            n = Vector((rng.uniform(-0.90, 0.90), rng.uniform(-0.90, 0.90), rng.uniform(0.32, 0.95))).normalized()
            planes.append((n, float(rng.uniform(0.58, 0.86))))
    # Flat anchored bottom plane
    planes.append((Vector((0.0, 0.0, -1.0)), 0.85))

    for pn, pd in planes:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(
            bm, geom=geom,
            plane_co=pn * pd, plane_no=pn,
            clear_outer=True, clear_inner=False,
        )
        cut_edges = [g for g in res["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if cut_edges:
            bmesh.ops.contextual_create(bm, geom=cut_edges)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Generous worn rock bevel on major ridges so torchlight wraps smoothly across chiseled granite (ZERO razor triangles!)
    if bevel_w > 0.0 and bm.edges:
        try:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
        except Exception:
            pass
    # Fine multi-pass subdivision + organic terraced strata shelves, gentle vertical flutes, and chipped rock relief
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for max_len in (0.36, 0.22):
        long_edges = [e for e in bm.edges if e.calc_length() > max_len]
        if long_edges:
            bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=1, use_grid_fill=False)
            bmesh.ops.triangulate(bm, faces=bm.faces)

    off = Vector((rng.uniform(-40, 40), rng.uniform(-40, 40), rng.uniform(-40, 40)))
    for v in bm.verts:
        p = v.co
        # Organic horizontal terraced strata + weathered quarry undulations (zero spiky sharp-triangle artifacts!)
        bed = math.sin(p.z * 6.8 + noise.noise(p * 1.3 + off) * 2.2)
        shelf = max(-1.0, min(1.0, bed * 1.55)) * rough_amp * 1.25
        fiss = max(0.0, 1.0 - abs(noise.noise(Vector((p.x * 2.1, p.y * 2.1, p.z * 0.60)) + off)) * 5.2)
        n1 = noise.noise(p * 2.2 + off) * rough_amp * 1.20
        n2 = noise.noise(p * 4.6 + off * 1.4) * (rough_amp * 0.55)
        radial_disp = shelf - fiss * rough_amp * 1.45 + n1
        horiz_len = max(math.hypot(p.x, p.y), 1e-4)
        v.co = Vector((
            (p.x + (p.x / horiz_len) * radial_disp + n2) * scale[0],
            (p.y + (p.y / horiz_len) * radial_disp + n2) * scale[1],
            (p.z + n2 * 0.72) * scale[2],
        ))

    # Ground bottom cleanly to Z = 0, then translate to loc
    if bm.verts:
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


def _make_fractured_spire(name: str, loc, rad: float, height: float, seed: int):
    """Creates ONE chunky, stepped angular fractured rock spire (stacked cleaved rock prisms, NOT a thin cartoon needle!)."""
    import bpy
    import bmesh
    from mathutils import Vector

    rng = np.random.default_rng(seed)
    parts = []
    tiers = [
        (0.00, 0.42, 1.00),
        (0.28, 0.44, 0.72),
        (0.56, 0.44, 0.42),
    ]
    lean_x = rng.uniform(-0.04, 0.04) * height
    lean_y = rng.uniform(-0.04, 0.04) * height
    for ti, (z0, hz, r_m) in enumerate(tiers):
        ox = loc[0] + lean_x * z0 + rng.uniform(-0.03, 0.03) * rad
        oy = loc[1] + lean_y * z0 + rng.uniform(-0.03, 0.03) * rad
        oz = loc[2] + z0 * height
        sx = rad * r_m * rng.uniform(0.90, 1.18)
        sy = rad * r_m * rng.uniform(0.90, 1.18)
        sz = height * hz * 0.62
        parts.append(_make_quarry_slab(f"{name}_t{ti}", (ox, oy, oz), (sx, sy, sz), seed + ti * 19, n_cuts=9, bevel_w=0.015, flat_top=(ti < 2), rough_amp=0.03))
    return parts


def _join_and_bake_piece(name: str, objs: list, target_tris: int, floor_obj, spp: int, fade_mode: str, ref_h: float):
    """Joins sculpted high-res rock chunks, decimates cleanly to target_tris while preserving crisp angular rock facets,
    bakes real Cycles Ambient Occlusion into vertex colors (with floor plane underneath for heavy grounded contact AO!),
    and exports to assets/world3d/pieces/<name>.glb.
    Vertex color layout matches cave.gdshader:
      R = Cycles-baked AO (0.14..1.0)
      G = black_fade (0.0 on visible rock faces, smoothly -> 1.0 on tall back-crown / rim rear)
      B = 0.5 (sculpted rock)
      A = subtle per-piece tone variation
    """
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

    # Decimate high-detail sculpt cleanly to phone triangle budget while preserving sharp fractured edges
    tri_now = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tri_now > target_tris:
        mod = ob.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.03, float(target_tris) / float(tri_now))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    # Remove buried bottom faces facing straight down at Z <= 0.02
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

    # Split ONLY true sharp quarry fracture corners (>= 62 deg) so rock flows with weathered multi-frequency relief
    # instead of breaking into razor-flat low-poly triangular shards and pitch-black shadow holes!
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) >= math.radians(62.0)]
    if sharp_edges:
        bmesh.ops.split_edges(bm, edges=sharp_edges)
    bm.to_mesh(ob.data)
    bm.free()

    me = ob.data
    for p in me.polygons:
        p.use_smooth = True

    # Bake true Cycles Ambient Occlusion into vertex colors with the floor plane active underneath!
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    me.color_attributes.active_color = ca
    S.cycles.samples = spp
    S.render.bake.target = "VERTEX_COLORS"
    S.render.bake.use_pass_direct = False
    S.render.bake.use_pass_indirect = False

    # Hide all other meshes except this rock and the grounding floor plane during Cycles AO bake
    for other in S.objects:
        if other.type == "MESH":
            other.hide_render = (other != ob and other != floor_obj)

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO")

    # Pack Cycles AO into R, compute top/back black fade into G, rock kind=0.5 into B, rock_var into A
    # Also write UV.x = normalized height (0..1) so cave.gdshader foot_ao, strata, ore, and top_dark work identically!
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

    # Per-loop polygon normal for clean top/back fade detection
    p_nrm = np.empty(len(me.polygons) * 3, np.float32)
    me.polygons.foreach_get("normal", p_nrm)
    p_nrm = p_nrm.reshape(-1, 3)
    l_nrm = np.empty((n_loops, 3), np.float32)
    for pi, p in enumerate(me.polygons):
        l_nrm[p.loop_start:p.loop_start + p.loop_total] = p_nrm[pi]

    # Rich natural Cycles AO without crushing internal crevices into pitch-black triangle cutouts!
    ao = np.clip(raw_col[:, 0], 0.0, 1.0)
    ao = np.clip((ao ** 1.12) * 0.90 + 0.16, 0.16, 1.0)
    # Heavy foot-contact grounding AO right at Z = 0..0.24 so ZERO bright pixel leaks occur along wall bases!
    foot_t = np.clip(l_co[:, 2] / 0.24, 0.0, 1.0)
    ao *= (0.34 + 0.66 * (foot_t ** 0.72))

    # Fade back-crown into pitch-black void cleanly (Blender -Y is front toward cavern, +Y is back into rock!)
    bf = np.zeros(n_loops, np.float32)
    if fade_mode == "cliff":
        # Keep a THICK, meaty ~0.42u stepped rock cutaway crown lit (Refs 1 & 2!), fade behind Y > 0.34 into pure black!
        back_t = _smoothstep(0.32, 0.66, l_co[:, 1])
        high_t = _smoothstep(ref_h * 0.58, ref_h * 0.90, l_co[:, 2])
        bf = np.clip(back_t * high_t, 0.0, 1.0)
    elif fade_mode == "rim":
        # Front rim: chunky broken rock lip stays 100% lit; rear (+Y > 0.22) fades smoothly to black!
        bf = _smoothstep(0.20, 0.52, l_co[:, 1])

    # UV: x = normalized height (0..1 relative to 1.56u cliff height), y = 0.5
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

    # --- 1. THREE MEATY STRATIFIED QUARRY CLIFF WALL MODULES (mi_rock_cliff_a/b/c, ~1.58-1.80u tall) ---
    # Deep solid backing + thick stepped ~0.42u upper cutaway crown (Refs 1 & 2!) + continuous flared basal talus skirt!
    cliff_specs = [
        ("mi_rock_cliff_a", 1001, [
            # Deep solid bedrock mass anchoring the entire height & thick upper cutaway crown (zero thin paper rims!)
            ((0.00, 0.22, -0.10), (0.86, 0.68, 0.92), 11, True),
            # Stepped horizontal & angled front quarry strata ledges fused seamlessly across width
            ((-0.30, -0.02, -0.10), (0.64, 0.48, 0.44), 10, True),
            ((0.34, 0.00, -0.10), (0.62, 0.46, 0.38), 10, True),
            ((0.04, 0.02, 0.38), (0.82, 0.50, 0.44), 11, True),
            ((-0.38, 0.06, 0.56), (0.58, 0.48, 0.48), 10, True),
            ((0.38, 0.06, 0.52), (0.58, 0.48, 0.46), 10, True),
            # Thick stepped upper rock cutaway brow (0.42u deep top shelf!)
            ((-0.24, 0.14, 0.96), (0.66, 0.54, 0.44), 11, True),
            ((0.30, 0.14, 0.92), (0.64, 0.54, 0.44), 11, True),
        ]),
        ("mi_rock_cliff_b", 1029, [
            ((0.00, 0.22, -0.10), (0.88, 0.68, 0.94), 11, True),
            ((0.24, -0.02, -0.10), (0.68, 0.48, 0.46), 10, True),
            ((-0.36, 0.00, -0.10), (0.60, 0.46, 0.40), 10, True),
            ((-0.14, 0.02, 0.40), (0.80, 0.50, 0.46), 11, True),
            ((0.38, 0.06, 0.48), (0.58, 0.48, 0.48), 10, True),
            ((0.08, 0.16, 0.98), (0.76, 0.56, 0.44), 11, True),
            ((-0.38, 0.12, 0.88), (0.56, 0.52, 0.44), 10, True),
        ]),
        ("mi_rock_cliff_c", 1063, [
            ((0.00, 0.22, -0.10), (0.88, 0.68, 0.90), 11, True),
            ((-0.06, -0.02, -0.10), (0.84, 0.50, 0.42), 11, True),
            ((-0.34, 0.04, 0.38), (0.66, 0.48, 0.46), 11, True),
            ((0.32, 0.04, 0.34), (0.68, 0.50, 0.44), 11, True),
            ((-0.24, 0.16, 0.94), (0.64, 0.54, 0.46), 11, True),
            ((0.28, 0.14, 0.90), (0.66, 0.54, 0.44), 11, True),
        ]),
    ]
    for name, seed0, chunks in cliff_specs:
        obs = []
        for idx, (loc, sc, ncuts, ftop) in enumerate(chunks):
            obs.append(_make_quarry_slab(f"{name}_{idx}", loc, sc, seed0 + idx * 17, n_cuts=ncuts, bevel_w=0.028, flat_top=ftop, rough_amp=0.036))
        # Continuous wide flared basal talus skirt sealing the entire bottom of every cliff flush into cave earth!
        obs.append(_make_quarry_slab(f"{name}_skirt_l", (-0.38, -0.18, -0.12), (0.60, 0.38, 0.26), seed0 + 211, n_cuts=9, bevel_w=0.024, flat_top=True, rough_amp=0.028))
        obs.append(_make_quarry_slab(f"{name}_skirt_m", (0.00, -0.22, -0.12), (0.50, 0.34, 0.22), seed0 + 217, n_cuts=9, bevel_w=0.022, flat_top=True, rough_amp=0.026))
        obs.append(_make_quarry_slab(f"{name}_skirt_r", (0.38, -0.18, -0.12), (0.60, 0.38, 0.24), seed0 + 223, n_cuts=9, bevel_w=0.024, flat_top=True, rough_amp=0.028))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=1020, floor_obj=floor_obj, spp=spp, fade_mode="cliff", ref_h=1.72))

    # --- 2. THREE JAGGED BROKEN QUARRY FRONT-RIM MODULES (mi_rock_rim_a/b/c, exact Image 2 angular lower rim!) ---
    rim_specs = [
        ("mi_rock_rim_a", 2001, [
            ((-0.44, 0.08, -0.08), (0.52, 0.44, 0.28)),
            ((-0.02, 0.04, -0.08), (0.56, 0.46, 0.38)),
            ((0.44, 0.08, -0.08), (0.52, 0.44, 0.26)),
            ((0.20, -0.10, -0.06), (0.36, 0.28, 0.18)),
            ((-0.24, -0.08, -0.06), (0.34, 0.26, 0.20)),
        ]),
        ("mi_rock_rim_b", 2041, [
            ((-0.42, 0.06, -0.08), (0.54, 0.44, 0.36)),
            ((0.06, 0.08, -0.08), (0.50, 0.44, 0.26)),
            ((0.44, 0.06, -0.08), (0.52, 0.44, 0.34)),
            ((-0.16, -0.12, -0.06), (0.34, 0.26, 0.18)),
            ((0.26, -0.10, -0.06), (0.30, 0.24, 0.16)),
        ]),
        ("mi_rock_rim_c", 2089, [
            ((-0.44, 0.08, -0.08), (0.50, 0.42, 0.28)),
            ((-0.08, 0.06, -0.08), (0.54, 0.44, 0.34)),
            ((0.28, 0.04, -0.08), (0.54, 0.46, 0.40)),
            ((0.50, 0.10, -0.08), (0.42, 0.38, 0.24)),
        ]),
    ]
    for name, seed0, chunks in rim_specs:
        obs = []
        for idx, (loc, sc) in enumerate(chunks):
            obs.append(_make_quarry_slab(f"{name}_{idx}", loc, sc, seed0 + idx * 19, n_cuts=10, bevel_w=0.024, flat_top=True, rough_amp=0.020))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=360, floor_obj=floor_obj, spp=spp, fade_mode="rim", ref_h=0.58))

    # --- 3. THREE HEAVY 60/30/10 CHISELED ANGULAR TALUS & WALL-FOOT RUBBLE PILES (mi_rock_boulder_a/b/c) ---
    boulder_specs = [
        ("mi_rock_boulder_a", 3001, [
            ((0.00, 0.00, -0.06), (0.42, 0.34, 0.24)),
            ((-0.30, -0.14, -0.05), (0.26, 0.22, 0.16)),
            ((0.28, -0.12, -0.05), (0.24, 0.20, 0.14)),
            ((-0.14, -0.32, -0.03), (0.16, 0.14, 0.09)),
            ((0.16, -0.28, -0.03), (0.14, 0.13, 0.08)),
            ((0.38, 0.06, -0.03), (0.15, 0.13, 0.08)),
        ]),
        ("mi_rock_boulder_b", 3053, [
            ((-0.10, 0.02, -0.06), (0.38, 0.30, 0.20)),
            ((0.24, -0.06, -0.05), (0.32, 0.26, 0.17)),
            ((-0.36, -0.12, -0.04), (0.20, 0.17, 0.12)),
            ((0.04, -0.28, -0.03), (0.16, 0.14, 0.09)),
            ((0.36, -0.22, -0.03), (0.13, 0.12, 0.07)),
        ]),
        ("mi_rock_boulder_c", 3109, [
            ((0.04, 0.04, -0.06), (0.44, 0.36, 0.22)),
            ((-0.30, -0.08, -0.05), (0.28, 0.22, 0.15)),
            ((0.30, -0.18, -0.04), (0.20, 0.17, 0.11)),
            ((-0.06, -0.32, -0.03), (0.15, 0.14, 0.08)),
            ((-0.40, 0.08, -0.03), (0.14, 0.13, 0.08)),
        ]),
    ]
    for name, seed0, chunks in boulder_specs:
        obs = []
        for idx, (loc, sc) in enumerate(chunks):
            obs.append(_make_quarry_slab(f"{name}_{idx}", loc, sc, seed0 + idx * 23, n_cuts=9, bevel_w=0.022, flat_top=True, rough_amp=0.020))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=280, floor_obj=floor_obj, spp=spp, fade_mode="none", ref_h=0.45))

    # --- 4. TWO MID-SCALE EMBEDDED COBBLE & SCREE RUBBLE CLUSTERS (mi_rock_scree_a/b — 60/30/10 floor bridge!) ---
    for idx_s, (name, seed0) in enumerate([("mi_rock_scree_a", 4001), ("mi_rock_scree_b", 4099)]):
        rng = np.random.default_rng(seed0)
        obs = []
        for k in range(13):
            ang = rng.uniform(0.0, math.tau)
            dist = rng.uniform(0.04, 0.56)
            r = rng.uniform(0.11, 0.18) if k < 4 else rng.uniform(0.055, 0.10)
            h = r * rng.uniform(0.38, 0.58)
            obs.append(_make_quarry_slab(
                f"{name}_{k}",
                (math.cos(ang) * dist, math.sin(ang) * dist, -0.025),
                (r * rng.uniform(0.85, 1.32), r * rng.uniform(0.85, 1.32), h),
                seed0 + k * 13, n_cuts=8, bevel_w=0.014, flat_top=True, rough_amp=0.015
            ))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=180, floor_obj=floor_obj, spp=spp, fade_mode="none", ref_h=0.22))

    # --- 5. TWO CHUNKY STEPPED FRACTURED ROCK SPIRES (mi_rock_stalag_a/b — matches quarry cliffs, NO thin needles!) ---
    stalag_specs = [
        ("mi_rock_stalag_a", 5001, [
            ((0.00, 0.00, -0.06), 0.24, 0.92),
            ((0.20, -0.08, -0.05), 0.18, 0.56),
            ((-0.20, -0.06, -0.05), 0.16, 0.42),
        ]),
        ("mi_rock_stalag_b", 5077, [
            ((0.00, 0.00, -0.06), 0.22, 0.80),
            ((-0.18, -0.10, -0.05), 0.17, 0.50),
            ((0.18, -0.10, -0.05), 0.15, 0.36),
        ]),
    ]
    for name, seed0, spires in stalag_specs:
        obs = []
        for idx, (loc, rad, h) in enumerate(spires):
            obs.extend(_make_fractured_spire(f"{name}_{idx}", loc, rad, h, seed0 + idx * 31))
        obs.append(_make_quarry_slab(f"{name}_b0", (-0.18, -0.20, -0.04), (0.18, 0.15, 0.10), seed0 + 91, n_cuts=9, bevel_w=0.018, flat_top=True))
        obs.append(_make_quarry_slab(f"{name}_b1", (0.20, -0.18, -0.04), (0.16, 0.14, 0.09), seed0 + 97, n_cuts=9, bevel_w=0.018, flat_top=True))
        all_pieces.append(_join_and_bake_piece(name, obs, target_tris=340, floor_obj=floor_obj, spp=spp, fade_mode="none", ref_h=1.05))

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


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if "--textures" in args or not args:
        generate_textures()
    if "--rocks" in args:
        spp = 32
        for a in args:
            if a.startswith("--spp="):
                spp = int(a.split("=", 1)[1])
        generate_rocks(spp=spp)
    if "--torch" in args:
        export_owner_torch()


if __name__ == "__main__":
    main()
