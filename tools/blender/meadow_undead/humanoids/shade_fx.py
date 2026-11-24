"""Shade `swing` Attack — 3D Voxel-Sculpted Purple Magic FX (Frames F0..F3).

Builds 4 multi-tone voxel Blender meshes parented directly to Shade's armature
root in canonical local rig space (-Y forward, +X left, +Z up, Z_local = Z_canvas - k_min):
    - F0 (wind-up): Swirling violet magic rings & gathering sparks around raised claws
    - F1 (peak strike): Bold sweeping crescent wave of glowing purple magic slashing
      forward from outstretched claws (lavender-white core #e8c6ff, electric violet
      mid #a64dff, deep arcane purple outer wisps #5a189a) + flying spark motes
    - F2 (follow-through): Widening, fracturing purple crescent shards & trailing wisps
    - F3 (recover): Fading residual wisps & drifting violet embers around claws

Because all 4 FX objects are parented to `arm_obj`, they rotate automatically
across all 8 directions (W..SW) with zero extra setup and cast real Cycles
purple bounce light onto Shade's dark tattered robe!
"""

from __future__ import annotations

import math
import numpy as np

from meadow_undead.humanoids.undead_common import (
    VoxelCanvas,
    VOX_SIZE,
    MAT_RAG,
    MAT_GLOW,
    hex_to_lin,
    smin,
    sd_sphere,
    sd_tapered_capsule,
    value_noise_3d,
    mottled_fill,
)
from hero_v6.render_engine import _FACE_DEFS


def _add_voxel_spark(canvas: VoxelCanvas, cx: float, cy: float, cz: float, r: float, col_hex: str, mat: int = MAT_GLOW):
    sl, x, y, z = canvas.bbox_slice(cx - r - 1.5, cx + r + 1.5, cy - r - 1.5, cy + r + 1.5, cz - r - 1.5, cz + r + 1.5)
    if sl is None:
        return
    m = sd_sphere(x, y, z, cx, cy, cz, r) <= 0.0
    canvas.fill_mask(sl, m, color=hex_to_lin(col_hex), mat=mat, part=50)


def _add_energy_ribbon(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    radii: list[float],
    seed: int = 100,
    noise_amp: float = 0.75,
    core_ratio: float = 0.42,
    bright_core: bool = True,
):
    """Add a sculpted 3-layer purple arcane ribbon (deep outer mist -> electric violet -> lavender core)."""
    arr = np.asarray(pts, dtype=np.float32)
    rmax = float(max(radii)) + noise_amp + 2.0
    lo = arr.min(axis=0) - rmax
    hi = arr.max(axis=0) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    d = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    d_mid = np.full_like(d, np.float32(1e4))
    d_core = np.full_like(d, np.float32(1e4))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ra, rb = float(radii[i]), float(radii[i + 1])
        d = smin(d, sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra, rb), k=0.8)
        d_mid = smin(d_mid, sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra * 0.72, rb * 0.72), k=0.6)
        d_core = smin(d_core, sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra * core_ratio, rb * core_ratio), k=0.5)

    n = value_noise_3d(x, y, z, scale=(2.4, 2.4, 2.8), seed=seed) - np.float32(0.5)
    n_cut = value_noise_3d(x, y, z, scale=(2.0, 2.0, 2.4), seed=seed + 37)
    outer_m = ((d + n * np.float32(noise_amp * 2.0)) <= 0.0) & (n_cut > np.float32(0.20))
    mid_m = outer_m & ((d_mid + n * np.float32(noise_amp * 1.1)) <= 0.0)
    core_m = mid_m & ((d_core + n * np.float32(noise_amp * 0.6)) <= 0.0)

    # Outer deep arcane purple wisps (non-emissive matte dark purple + deep glow accent)
    mottled_fill(canvas, sl, x, y, z, outer_m & (~mid_m), ["#3c0d73", "#5a189a", "#7222c4"], mat=MAT_RAG, part=50, scale=(2.5, 2.5, 2.5), seed=seed)
    # Vivid electric violet mid glow
    mottled_fill(canvas, sl, x, y, z, mid_m & (~core_m), ["#7b2cbf", "#9d4edd", "#a64dff"], mat=MAT_GLOW, part=50, scale=(2.5, 2.5, 2.5), seed=seed + 7)
    # Bright lavender-white core
    core_pal = ["#d299ff", "#e8c6ff", "#f6e5ff"] if bright_core else ["#9d4edd", "#be7dff", "#d9a8ff"]
    mottled_fill(canvas, sl, x, y, z, core_m, core_pal, mat=MAT_GLOW, part=50, scale=(2.2, 2.2, 2.2), seed=seed + 13)


def _add_crescent_wave(
    canvas: VoxelCanvas,
    center: tuple[float, float, float],
    r_inner: float,
    r_outer: float,
    ang_min_deg: float,
    ang_max_deg: float,
    tilt_roll_deg: float = 14.0,
    tilt_pitch_deg: float = 8.0,
    thickness: float = 2.6,
    fracture: float = 0.0,
    seed: int = 200,
):
    """Sculpt a dramatic curved crescent blade/wave of layered purple voxel magic slashing forward (-Y).

    Angle = 0 points straight forward (-Y); positive angle sweeps toward +X (left), negative toward -X (right).
    """
    cx, cy, cz = center
    pad = r_outer + 8.0
    sl, x, y, z = canvas.bbox_slice(cx - pad, cx + pad, cy - pad, cy + 10.0, cz - 26.0, cz + 26.0)
    if sl is None:
        return

    dx = x - np.float32(cx)
    dy = y - np.float32(cy)
    dz = z - np.float32(cz)

    # Rotate into tilted slash plane (roll around Y, pitch around X)
    rr = math.radians(-tilt_roll_deg)
    cr, sr = np.float32(math.cos(rr)), np.float32(math.sin(rr))
    lx = dx * cr - dz * sr
    lz0 = dx * sr + dz * cr

    pr = math.radians(-tilt_pitch_deg)
    cp, sp = np.float32(math.cos(pr)), np.float32(math.sin(pr))
    ly = dy * cp - lz0 * sp
    lz = dy * sp + lz0 * cp

    # Polar coords in slash plane where angle=0 is forward (-ly)
    rad = np.sqrt(lx * lx + ly * ly)
    ang = np.arctan2(lx, -ly)  # radians in [-pi, pi], 0 = forward (-Y)

    a0 = math.radians(ang_min_deg)
    a1 = math.radians(ang_max_deg)
    a_mid = 0.5 * (a0 + a1)
    a_half = max(0.5 * (a1 - a0), 1e-4)

    # Normalized angular distance from crescent center [0 at peak, 1 at tapered horns]
    u_ang = np.abs(ang - np.float32(a_mid)) / np.float32(a_half)
    in_ang = u_ang <= np.float32(1.0)
    # Smooth crescent taper: thick & wide at center (u=0), razor-pointed horns at u=1
    taper = np.sqrt(np.maximum(np.float32(0.0), np.float32(1.0) - u_ang * u_ang))

    # Outer radius bows smoothly forward; inner radius retreats smoothly to meet outer at horns
    n_arc = value_noise_3d(x, y, z, scale=(3.2, 3.2, 3.2), seed=seed) - np.float32(0.5)
    n_trail = value_noise_3d(x, y, z, scale=(2.2, 2.2, 2.6), seed=seed + 51)

    r_out_local = np.float32(r_outer) - (np.float32(1.0) - taper) * np.float32(6.5) + n_arc * np.float32(1.8)
    band_w = np.float32(r_outer - r_inner) * (np.float32(0.18) + np.float32(0.82) * taper)
    r_in_local = r_out_local - band_w + n_arc * np.float32(3.6)

    # Slight vertical wave flare along thickness (thinner at leading edge, wispy at trailing edge)
    r_frac = np.clip((rad - r_in_local) / np.maximum(r_out_local - r_in_local, np.float32(1.0)), 0.0, 1.0)
    half_z = np.float32(thickness) * (np.float32(0.45) + np.float32(0.65) * taper) * (np.float32(0.65) + np.float32(0.35) * r_frac)

    in_crescent = in_ang & (rad >= r_in_local) & (rad <= r_out_local) & (np.abs(lz) <= half_z)

    # Trailing jagged wispy cutouts on back half (r_frac < 0.45) so arc looks like crackling magic, not plastic!
    trail_eat = (r_frac < np.float32(0.42)) & (n_trail < np.float32(0.44 - r_frac * 0.55))
    in_crescent &= (~trail_eat)

    # Optional F2 fracturing into jagged flying arc shards!
    if fracture > 0.0:
        # Carve angular gaps + noise shatter
        shard_wave = np.sin(ang * np.float32(7.5) + np.float32(0.6))
        shatter = (shard_wave < np.float32(-0.15 + fracture * 0.25)) | (n_trail < np.float32(0.28 + fracture * 0.14))
        in_crescent &= (~shatter)

    if not np.any(in_crescent):
        return

    # 3 crisp color/material layers from trailing wake -> electric violet body -> blazing lavender-white leading edge!
    lead_core = in_crescent & (r_frac >= np.float32(0.76)) & (np.abs(lz) <= half_z * np.float32(0.62))
    mid_glow  = in_crescent & (~lead_core) & (r_frac >= np.float32(0.30))
    outer_wsp = in_crescent & (~lead_core) & (~mid_glow)

    # Layer 1: Deep arcane purple trailing wisps (#5a189a / #3f0e78)
    mottled_fill(
        canvas, sl, x, y, z, outer_wsp,
        ["#3a0ca3", "#5a189a", "#7209b7"],
        mat=MAT_RAG, part=50, scale=(2.6, 2.6, 2.6), seed=seed + 3,
    )
    # Layer 2: Vivid electric violet mid wave (#a64dff / #8a2be2)
    mottled_fill(
        canvas, sl, x, y, z, mid_glow,
        ["#6a1bc9", "#8c33f0", "#a64dff", "#be74ff"],
        mat=MAT_GLOW, part=50, scale=(2.8, 2.8, 2.8), seed=seed + 9,
    )
    # Layer 3: Blazing lavender-white leading edge (#e8c6ff -> #ffffff-tinted lavender)
    core_stops = ["#cf96ff", "#e8c6ff", "#f7e8ff"] if fracture < 0.2 else ["#b46eff", "#d9adff", "#ecd4ff"]
    mottled_fill(
        canvas, sl, x, y, z, lead_core,
        core_stops,
        mat=MAT_GLOW, part=50, scale=(2.2, 2.2, 2.2), seed=seed + 17,
    )


def build_shade_swing_fx_canvas(frame: int) -> VoxelCanvas:
    """Build sculpted 3D voxel purple magic FX canvas in Shade local mesh coords (Z_local = Z_canvas - 15)."""
    canvas = VoxelCanvas(nx=144, ny=144, nz=144)

    if frame == 0:
        # F0 (Wind-up): Swirling purple arcane rings & gathering wisps around BOTH raised claws!
        # In F0, Shade leans back and raises claws wide-high around (+-35, -20, 92)
        for side in (-1, 1):
            s = float(side)
            hx, hy, hz = s * 34.0, -18.0, 92.0
            # Orbiting spiral ring around raised hand
            ring_pts = []
            ring_r = []
            for k in range(9):
                ang = k * (math.tau / 8.0) + (0.4 if side > 0 else 2.2)
                rr = 10.5 - k * 0.45
                px = hx + math.cos(ang) * rr * 0.85
                py = hy + math.sin(ang) * rr * 0.90
                pz = hz + math.sin(ang * 1.5) * 6.0 + (k - 4) * 0.8
                ring_pts.append((px, py, pz))
                ring_r.append(1.85 if 1 <= k <= 6 else 1.0)
            _add_energy_ribbon(canvas, ring_pts, ring_r, seed=110 + side * 7, noise_amp=0.65, core_ratio=0.45)

            # Secondary inner arcane wisp curling up from wrist
            _add_energy_ribbon(
                canvas,
                [
                    (hx - s * 4.0, hy + 4.0, hz - 9.0),
                    (hx + s * 4.5, hy - 6.0, hz - 1.0),
                    (hx + s * 2.0, hy - 9.0, hz + 9.0),
                    (hx - s * 3.0, hy - 3.0, hz + 15.0),
                ],
                [1.4, 1.8, 1.5, 0.7],
                seed=130 + side * 9,
                noise_amp=0.55,
            )

            # Tiny gathering arcane sparks orbiting each claw
            for sx, sy, sz, sr, col in (
                (hx + s * 11.0, hy - 8.0,  hz + 8.0,  1.25, "#e8c6ff"),
                (hx + s * 13.0, hy + 3.0,  hz - 4.0,  1.10, "#a64dff"),
                (hx - s * 5.0,  hy - 12.0, hz + 13.0, 1.05, "#e8c6ff"),
                (hx + s * 6.0,  hy - 13.0, hz - 9.0,  1.15, "#a64dff"),
                (hx - s * 8.0,  hy - 7.0,  hz + 3.0,  0.95, "#7b2cbf"),
            ):
                _add_voxel_spark(canvas, sx, sy, sz, sr, col)

    elif frame == 1:
        # F1 (PEAK STRIKE): Bold sweeping crescent wave of glowing purple magic slashing forward!
        # Main primary sweeping crescent wave in front of Shade's outstretched claws (-Y)
        _add_crescent_wave(
            canvas,
            center=(0.0, -8.0, 74.0),
            r_inner=30.0,
            r_outer=49.0,
            ang_min_deg=-68.0,
            ang_max_deg= 68.0,
            tilt_roll_deg=15.0,
            tilt_pitch_deg=7.0,
            thickness=2.7,
            fracture=0.0,
            seed=201,
        )
        # Secondary upper thinner razor-arc echoing the double-claw lash!
        _add_crescent_wave(
            canvas,
            center=(2.0, -10.0, 84.5),
            r_inner=34.0,
            r_outer=44.5,
            ang_min_deg=-52.0,
            ang_max_deg= 58.0,
            tilt_roll_deg=19.0,
            tilt_pitch_deg=5.0,
            thickness=1.6,
            fracture=0.0,
            seed=211,
        )
        # Twin arcane claw-stream ribbons erupting from Shade's lunging hands into the crescent wave!
        for side in (-1, 1):
            s = float(side)
            _add_energy_ribbon(
                canvas,
                [
                    (s * 18.0, -24.0, 70.0 + s * 2.5),
                    (s * 24.0, -34.0, 73.0 + s * 4.5),
                    (s * 28.0, -44.0, 75.5 + s * 6.0),
                    (s * 16.0, -52.0, 76.0 + s * 3.0),
                ],
                [2.2, 2.5, 2.1, 1.1],
                seed=220 + side * 7,
                noise_amp=0.75,
                core_ratio=0.45,
            )

        # Scattered flying voxel spark motes bursting ahead & around the slash arc!
        sparks_f1 = [
            (  0.0, -57.0, 77.0, 1.45, "#f4e0ff"),
            (-14.0, -55.0, 72.0, 1.35, "#e8c6ff"),
            ( 15.0, -54.0, 82.0, 1.35, "#e8c6ff"),
            (-28.0, -48.0, 67.0, 1.25, "#a64dff"),
            ( 30.0, -47.0, 86.0, 1.25, "#a64dff"),
            (-39.0, -36.0, 63.0, 1.20, "#a64dff"),
            ( 41.0, -34.0, 89.0, 1.20, "#e8c6ff"),
            ( -7.0, -52.0, 89.0, 1.15, "#e8c6ff"),
            (  9.0, -51.0, 63.0, 1.15, "#a64dff"),
            (-22.0, -44.0, 88.0, 1.10, "#9d4edd"),
            ( 23.0, -45.0, 66.0, 1.10, "#9d4edd"),
            (-45.0, -23.0, 60.0, 1.10, "#7b2cbf"),
            ( 46.0, -22.0, 91.0, 1.10, "#7b2cbf"),
            (  4.0, -47.0, 93.0, 1.05, "#e8c6ff"),
            ( -5.0, -58.0, 68.0, 1.05, "#a64dff"),
            ( 20.0, -56.0, 74.0, 1.00, "#e8c6ff"),
            (-34.0, -42.0, 78.0, 1.05, "#e8c6ff"),
            ( 35.0, -39.0, 73.0, 1.00, "#a64dff"),
        ]
        for sx, sy, sz, sr, col in sparks_f1:
            _add_voxel_spark(canvas, sx, sy, sz, sr, col)

    elif frame == 2:
        # F2 (Follow-through): Widening, fracturing purple magic wave & peeling wisps!
        _add_crescent_wave(
            canvas,
            center=(0.0, -10.0, 70.0),
            r_inner=38.0,
            r_outer=54.0,
            ang_min_deg=-76.0,
            ang_max_deg= 76.0,
            tilt_roll_deg=12.0,
            tilt_pitch_deg=10.0,
            thickness=2.2,
            fracture=0.55,
            seed=301,
        )
        # Trailing fractured arcane wisps peeling off the widening slash arc
        for pts, rads, sd in (
            ([(-38.0, -34.0, 60.0), (-45.0, -22.0, 66.0), (-42.0, -10.0, 74.0)], [2.0, 1.6, 0.8], 311),
            ([( 39.0, -32.0, 80.0), ( 46.0, -20.0, 85.0), ( 43.0,  -8.0, 91.0)], [2.0, 1.6, 0.8], 312),
            ([(-12.0, -55.0, 66.0), (  2.0, -58.0, 71.0), ( 16.0, -53.0, 76.0)], [1.7, 1.5, 0.9], 313),
            ([( 22.0, -44.0, 62.0), ( 32.0, -38.0, 68.0), ( 38.0, -28.0, 74.0)], [1.5, 1.3, 0.7], 314),
        ):
            _add_energy_ribbon(canvas, pts, rads, seed=sd, noise_amp=0.85, core_ratio=0.36, bright_core=False)

        sparks_f2 = [
            ( -4.0, -61.0, 74.0, 1.30, "#e8c6ff"),
            (-22.0, -56.0, 65.0, 1.25, "#a64dff"),
            ( 24.0, -55.0, 81.0, 1.25, "#a64dff"),
            (-42.0, -41.0, 61.0, 1.20, "#a64dff"),
            ( 44.0, -38.0, 86.0, 1.20, "#e8c6ff"),
            (-50.0, -24.0, 70.0, 1.15, "#7b2cbf"),
            ( 50.0, -20.0, 82.0, 1.15, "#7b2cbf"),
            ( 12.0, -57.0, 62.0, 1.10, "#9d4edd"),
            (-16.0, -52.0, 83.0, 1.10, "#e8c6ff"),
            (-32.0, -46.0, 76.0, 1.05, "#a64dff"),
            ( 33.0, -44.0, 68.0, 1.05, "#a64dff"),
            (  0.0, -48.0, 88.0, 1.00, "#7b2cbf"),
            (-47.0,  -9.0, 78.0, 1.00, "#a64dff"),
            ( 47.0,  -6.0, 93.0, 1.00, "#a64dff"),
        ]
        for sx, sy, sz, sr, col in sparks_f2:
            _add_voxel_spark(canvas, sx, sy, sz, sr, col)

    else:
        # F3 (Recover): Fading residual purple wisps & curling embers drifting back around claws!
        for side in (-1, 1):
            s = float(side)
            _add_energy_ribbon(
                canvas,
                [
                    (s * 28.0, -22.0, 64.0),
                    (s * 35.0, -27.0, 73.0),
                    (s * 31.0, -21.0, 84.0),
                    (s * 34.0, -14.0, 94.0),
                ],
                [1.45, 1.35, 1.05, 0.55],
                seed=410 + side * 7,
                noise_amp=0.65,
                core_ratio=0.35,
                bright_core=False,
            )
            for sx, sy, sz, sr, col in (
                (s * 38.0, -28.0, 78.0, 1.10, "#a64dff"),
                (s * 24.0, -34.0, 68.0, 1.00, "#7b2cbf"),
                (s * 36.0, -18.0, 92.0, 0.95, "#e8c6ff"),
                (s * 42.0, -20.0, 65.0, 0.90, "#5a189a"),
                (s * 16.0, -40.0, 74.0, 0.95, "#9d4edd"),
            ):
                _add_voxel_spark(canvas, sx, sy, sz, sr, col)

    return canvas


def _make_fx_material(name: str, emissive: bool, emission_strength: float = 1.45):
    import bpy

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    attr_n = nt.nodes.new("ShaderNodeAttribute")
    attr_n.attribute_name = "Col"

    nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Base Color"])
    if emissive:
        bsdf.inputs["Roughness"].default_value = 0.25
        if "Emission Color" in bsdf.inputs:
            nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = float(emission_strength)
    else:
        # Deep arcane smoke wisps: subtle dark-purple soft glow so they read crisp in shadow too!
        bsdf.inputs["Roughness"].default_value = 0.85
        if "Emission Color" in bsdf.inputs:
            nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.42

    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    return mat


def _build_fx_mesh_for_frame(frame: int, arm_obj, emission_strength: float = 1.45) -> list:
    """Convert one Shade swing FX VoxelCanvas into culled-quad Blender mesh objects parented to `arm_obj`."""
    import bpy

    canvas = build_shade_swing_fx_canvas(frame)
    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    gx0, gy0, _gz0 = canvas.origin
    vs32 = np.float32(VOX_SIZE)

    if not np.any(occ):
        return []

    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    objs = []
    for mat_id, suffix, is_em in (
        (MAT_GLOW, "Glow", True),
        (MAT_RAG,  "Mist", False),
    ):
        mat_mask = occ & (mats == mat_id)
        if not np.any(mat_mask):
            continue

        verts_list = []
        cols_list = []
        n_quads = 0

        for (dx, dy, dz), corners in _FACE_DEFS:
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if not np.any(vis):
                continue

            ii, jj, kk = np.where(vis)
            m = len(ii)

            vx = ii.astype(np.float32) + np.float32(gx0)
            vy = jj.astype(np.float32) + np.float32(gy0)
            vz = kk.astype(np.float32) + np.float32(0.5)

            centers = np.stack([vx * vs32, vy * vs32, vz * vs32], axis=1)
            c_arr = np.array(corners, dtype=np.float32) * vs32
            verts_list.append((centers[:, None, :] + c_arr[None, :, :]).reshape(-1, 3))

            col_rgb = rgb[ii, jj, kk]
            rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            cols_list.append(np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4))
            n_quads += m

        if n_quads == 0:
            continue

        all_verts = np.ascontiguousarray(np.concatenate(verts_list, axis=0), dtype=np.float32)
        all_cols = np.ascontiguousarray(np.concatenate(cols_list, axis=0), dtype=np.float32)

        mesh = bpy.data.meshes.new(f"Shade_SwingFX_F{frame}_{suffix}_Mesh")
        mesh.vertices.add(len(all_verts))
        mesh.vertices.foreach_set("co", all_verts.ravel())

        n_loops = n_quads * 4
        mesh.loops.add(n_loops)
        mesh.loops.foreach_set("vertex_index", np.arange(n_loops, dtype=np.int32))

        mesh.polygons.add(n_quads)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n_loops, 4, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
        mesh.update()

        col_attr = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        col_attr.data.foreach_set("color", all_cols.ravel())

        mat = _make_fx_material(f"Shade_MagicFX_{suffix}_F{frame}", emissive=is_em, emission_strength=emission_strength)
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(f"Shade_SwingFX_F{frame}_{suffix}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj
        # FX magic does NOT cast harsh black ground shadows (casts luminous purple glow instead!)
        obj.visible_shadow = False
        obj.hide_render = True
        obj.hide_viewport = True
        objs.append(obj)

    return objs


def attach_shade_swing_fx(arm_obj, emission_strength: float = 1.45) -> dict[int, list]:
    """Attach sculpted 3D purple magic FX meshes for Shade swing frames 0..3 to `arm_obj`."""
    return {fi: _build_fx_mesh_for_frame(fi, arm_obj, emission_strength=emission_strength) for fi in range(4)}


def set_shade_fx_frame(fx_map: dict[int, list] | None, anim: str, frame: int) -> None:
    """Enable only the matching Shade swing FX frame (hides all FX on non-swing animations)."""
    if not fx_map:
        return
    active_f = (frame % 4) if anim == "swing" else -1
    for fi, objs in fx_map.items():
        hide = (fi != active_f)
        for obj in objs:
            obj.hide_render = hide
            obj.hide_viewport = hide
