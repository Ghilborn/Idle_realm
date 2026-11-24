"""3D Voxel-Sculpted White Claw-Swipe FX for the 3x Undead Wolf Boss `swing` Attack.

Builds 4 dedicated culled-quad voxel FX Blender mesh objects (F0..F3) parented
directly in local rig space (`arm_obj`), so they rotate accurately across all 8
IdleRealm isometric directions (`W..SW`) and cast real subtle Cycles light onto
the boss's skull & forepaws while staying strictly inside the 512x512 frame
(>= 20 px margin in every direction!).

Frame Choreography:
  - F0 (coil/wind-up): Crisp pure-white star-glints & rising sparks on raised forepaw claws.
  - F1 (peak strike):  3 parallel razor-sharp curved 3D white claw-swipe crescent ribbons
                       tearing diagonally forward across the lunging forepaws & snapping jaws
                       (blazing pure-white leading edge #ffffff, cool pale silver-white
                       translucent trailing fade #c8d6e8, fragmented claw-rend streaks & sparks).
  - F2 (follow-through): Extended, thinning triple white claw streaks fracturing into trailing
                         scratch wisps & flying impact spark motes.
  - F3 (recover):      Faint dissipating translucent silver-white vapor wisps curling near
                       the settling forepaws.
"""

from __future__ import annotations

import math
import numpy as np

from hero_v6.sdf_core import VoxelCanvas, hex_to_lin, sd_sphere, sd_tapered_capsule
from hero_v6.render_engine import _FACE_DEFS
from meadow_neon_v2.animals.voxel_sculpt import value_noise_3d

# Finer voxel size than boss body (0.024u) so curved claw ribbons read razor-thin & sleek!
FX_VOX_SIZE = 0.018

# FX Material IDs
FX_MAT_CORE = 1   # Blazing pure-white razor leading edge & bright impact sparks
FX_MAT_TRAIL = 2  # Cool pale silver-white translucent trailing ribbon & rend streaks
FX_MAT_MIST = 3   # Gossamer dissipating vapor wisps (F2/F3 fade)


def _make_fx_material(mat_id: int):
    """Create Cycles FX material combining crisp Emission with glossy/translucent contrast."""
    import bpy

    if mat_id == FX_MAT_CORE:
        mat = bpy.data.materials.new("UndeadWolf_SwingFX_Core")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Col"
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.12
        if "Emission Color" in bsdf.inputs:
            nt.links.new(attr.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 4.2
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
        return mat

    # Semi-translucent silver-white trailing ribbon & vapor mist (keeps crisp voxel craft without solid bricks!)
    name = "UndeadWolf_SwingFX_Trail" if mat_id == FX_MAT_TRAIL else "UndeadWolf_SwingFX_Mist"
    opacity = 0.62 if mat_id == FX_MAT_TRAIL else 0.36
    em_strength = 1.75 if mat_id == FX_MAT_TRAIL else 1.15

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_n = nt.nodes.new("ShaderNodeMixShader")
    trans_n = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"

    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.18
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.75
    if "Emission Color" in bsdf.inputs:
        nt.links.new(attr.outputs["Color"], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = em_strength

    mix_n.inputs["Fac"].default_value = opacity
    nt.links.new(trans_n.outputs["BSDF"], mix_n.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_n.inputs[2])
    nt.links.new(mix_n.outputs["Shader"], out_n.inputs["Surface"])
    return mat


def _to_vox(pt_world: tuple[float, float, float]) -> tuple[float, float, float]:
    inv = 1.0 / FX_VOX_SIZE
    return (pt_world[0] * inv, pt_world[1] * inv, pt_world[2] * inv)


def _stamp_spark(c: VoxelCanvas, pt_world: tuple[float, float, float], r_world: float, col, mat: int, cross: bool = False):
    """Stamp a crisp voxel spark mote or 3D star-glint at `pt_world`."""
    vx, vy, vz = _to_vox(pt_world)
    rv = r_world / FX_VOX_SIZE
    pad = rv * (2.6 if cross else 1.4) + 1.5
    sl, x, y, z = c.bbox_slice(vx - pad, vx + pad, vy - pad, vy + pad, vz - pad, vz + pad, pad=1.0)
    if sl is None:
        return
    d = sd_sphere(x, y, z, vx, vy, vz, rv)
    if cross:
        arm = rv * 2.4
        arm_r = max(0.55, rv * 0.42)
        d = np.minimum(d, sd_tapered_capsule(x, y, z, vx - arm, vy, vz, vx + arm, vy, vz, arm_r, arm_r))
        d = np.minimum(d, sd_tapered_capsule(x, y, z, vx, vy - arm, vz, vx, vy + arm, vz, arm_r, arm_r))
        d = np.minimum(d, sd_tapered_capsule(x, y, z, vx, vy, vz - arm, vx, vy, vz + arm, arm_r, arm_r))
    c.fill_mask(sl, d <= np.float32(0.0), color=col, mat=mat, part=1, overwrite=True)


def _eval_claw_arc(
    u: float,
    claw_idx: int,
    phase_shift: float = 0.0,
    radius_scale: float = 1.0,
    y_center: float = -1.36,
    z_center: float = 1.24,
    claw_spacing: float = 0.30,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Evaluate 3D curved vertical-forward claw-swipe centerline (readable from ALL 8 isometric angles!).

    Sweeps steeply downward and boldly forward (-Y) like an apex direwolf forepaw rake:
      - High above snout (Z ~ 2.25u) -> arcs boldly forward (-Y ~ -2.35u) in front of snapping jaws
        & lunging forepaws -> slices cleanly down to Z ~ 0.25u!
      - Gentle natural diagonal slant (X sweeps +0.34u -> -0.34u) keeps SE and SW symmetric and
        guarantees ZERO edge-on collapse from ANY of the 8 directions (W, E, SE, SW, S, NW, NE, N).
      - The 3 parallel claws separate cleanly across X (paw width), Z (staggered claw heights),
        and Y (center claw slightly leading) so all 3 tracks stay crisp & separated in EVERY view!
    """
    ang = math.radians(-68.0 + u * 136.0 + phase_shift)
    s_arc = -math.sin(ang)     # +0.93 at top start -> -0.93 at bottom finish
    f_arc = math.cos(ang)      # peaks at 1.0 at mid-strike (furthest forward in -Y)

    rad_x = 0.36 * radius_scale
    rad_y = 0.94 * radius_scale
    rad_z = 1.08 * radius_scale

    px = s_arc * rad_x
    py = y_center - f_arc * rad_y
    pz = z_center + s_arc * rad_z

    # Clean 3-axis claw offset: wide across X (S/SE/SW separation), staggered in Z & Y (W/E separation!)
    dx = claw_idx * claw_spacing
    dz = claw_idx * 0.17
    dy = abs(claw_idx) * 0.11 - 0.05  # Center claw leads slightly further forward (-Y)
    p = np.array([px + dx, py + dy, pz + dz], dtype=np.float32)

    # Outward radial direction (pointing forward-outward toward leading cutting edge)
    out_dir = np.array([s_arc * 0.20, -f_arc, s_arc * 0.72], dtype=np.float32)
    out_dir /= max(float(np.linalg.norm(out_dir)), 1e-5)

    sep = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    return p, out_dir, sep


def _sculpt_claw_ribbon(
    c: VoxelCanvas,
    claw_idx: int,
    u_start: float,
    u_end: float,
    phase_shift: float,
    width_max: float,
    thick_world: float,
    core_frac: float,
    radius_scale: float = 1.0,
    claw_spacing: float = 0.23,
    fragment_thresh: float = 0.0,
    trail_mat: int = FX_MAT_TRAIL,
    core_mat: int = FX_MAT_CORE,
    seed: int = 17,
) -> None:
    """Sculpt one razor-thin, tapered 3D curved voxel claw-swipe crescent ribbon."""
    col_white = hex_to_lin("#ffffff")
    col_silver_hi = hex_to_lin("#dce7f5")
    col_silver_lo = hex_to_lin("#a8bdd6")

    steps = 36
    us = np.linspace(u_start, u_end, steps)
    pts = []
    outs = []
    for u in us:
        p, out_d, _ = _eval_claw_arc(
            float(u), claw_idx, phase_shift=phase_shift,
            radius_scale=radius_scale, claw_spacing=claw_spacing,
        )
        pts.append(p)
        outs.append(out_d)

    # Build ribbon by sweeping tapered razor slices along arc:
    # Leading edge at `p`, trailing tail swept inward along `-out_d` (and slightly backward in arc)
    for k in range(steps - 1):
        u0 = (k) / max(steps - 1, 1)
        u1 = (k + 1) / max(steps - 1, 1)
        um = 0.5 * (u0 + u1)

        # Crescent width profile: needle-sharp at start (u=0), boldest near leading strike (u~0.68), razor point at tip (u=1)
        env = math.sin(um * math.pi) ** 0.75 * (0.45 + 0.75 * um)
        if env < 0.08:
            continue

        w_trail = width_max * env
        r_core = max(0.017, thick_world * (0.65 + 0.45 * env))
        r_trail = max(0.015, thick_world * (0.55 + 0.35 * env))

        pA, pB = pts[k], pts[k + 1]
        oA, oB = outs[k], outs[k + 1]

        # Trailing silver-white crescent body (swept inward behind the pure-white leading edge)
        n_strips = 4
        for si in range(1, n_strips + 1):
            frac = si / float(n_strips)
            # Slight backward drag along arc as trail falls behind leading edge
            back_idx = max(0, k - si)
            tA = pA - oA * (w_trail * frac) + (pts[back_idx] - pA) * (0.28 * frac)
            tB = pB - oB * (w_trail * frac) + (pts[min(steps - 1, back_idx + 1)] - pB) * (0.28 * frac)

            va, vb = _to_vox(tA), _to_vox(tB)
            rv = (r_trail * (1.0 - 0.35 * frac)) / FX_VOX_SIZE
            pad = rv + 2.0
            lo = np.minimum(va, vb) - pad
            hi = np.maximum(va, vb) + pad
            sl, x, y, z = c.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=0.5)
            if sl is None:
                continue
            d = sd_tapered_capsule(x, y, z, va[0], va[1], va[2], vb[0], vb[1], vb[2], rv, rv)
            mask = d <= np.float32(0.0)

            # Organic claw-rend fragmentation on outer/rear trailing strips!
            frag_cut = fragment_thresh + max(0.0, frac - 0.35) * 0.55
            if frag_cut > 0.02:
                n_val = value_noise_3d(x, y, z, scale=(2.8, 3.6, 2.8), seed=seed + claw_idx * 31 + si * 7)
                mask = mask & (n_val > np.float32(frag_cut))

            col_t = col_silver_hi * np.float32(1.0 - frac * 0.65) + col_silver_lo * np.float32(frac * 0.65)
            mat_t = FX_MAT_MIST if (frac > 0.72 and trail_mat == FX_MAT_TRAIL) else trail_mat
            c.fill_mask(sl, mask, color=col_t, mat=mat_t, part=2, overwrite=False)

        # Razor-sharp blazing pure-white leading cutting edge (only on front portion of crescent!)
        if um >= (1.0 - core_frac):
            va, vb = _to_vox(pA), _to_vox(pB)
            rv = r_core / FX_VOX_SIZE
            pad = rv + 1.5
            lo = np.minimum(va, vb) - pad
            hi = np.maximum(va, vb) + pad
            sl, x, y, z = c.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=0.5)
            if sl is not None:
                d = sd_tapered_capsule(x, y, z, va[0], va[1], va[2], vb[0], vb[1], vb[2], rv, rv)
                mask = d <= np.float32(0.0)
                if fragment_thresh > 0.25:
                    n_val = value_noise_3d(x, y, z, scale=(2.4, 3.2, 2.4), seed=seed + 99 + claw_idx * 13)
                    mask = mask & (n_val > np.float32(fragment_thresh * 0.7))
                c.fill_mask(sl, mask, color=col_white, mat=core_mat, part=1, overwrite=True)


def build_swing_fx_canvas(frame_idx: int) -> VoxelCanvas:
    """Build the 3D voxel white claw-swipe FX canvas for `swing` frame `frame_idx` (0..3)."""
    # Bounding volume in FX_VOX_SIZE=0.018u covering front cleave zone:
    # X: [-1.45, +1.45]u, Y: [-2.55, -0.55]u, Z: [0.05, 2.65]u
    inv = 1.0 / FX_VOX_SIZE
    c = VoxelCanvas.from_bounds(
        -1.50 * inv, 1.50 * inv,
        -2.60 * inv, -0.55 * inv,
        0.04 * inv, 2.68 * inv,
    )

    col_white = hex_to_lin("#ffffff")
    col_silver = hex_to_lin("#c8d6e8")

    if frame_idx == 0:
        # F0 (Coil / Wind-up): Crisp bright-white star-glints & rising sparks on raised forepaw claws!
        # Left (+X) & right (-X) forepaws coiled forward/up as wolf prepares to cleave
        glints = [
            (( 0.48, -1.26, 0.56), 0.042, True),
            (( 0.36, -1.32, 0.44), 0.032, False),
            (( 0.58, -1.20, 0.68), 0.028, False),
            ((-0.44, -1.04, 0.50), 0.036, True),
            ((-0.34, -1.10, 0.38), 0.026, False),
            # Subtle bright tooth/jaw glint spark framing the snarling coil
            (( 0.14, -1.84, 1.54), 0.028, False),
        ]
        for pt, r, is_star in glints:
            _stamp_spark(c, pt, r, col_white, FX_MAT_CORE, cross=is_star)

        # Tiny upward-curling tension scratch trails off the raised left forepaw
        for dx, dz in ((-0.09, -0.04), (0.0, 0.0), (0.09, 0.05)):
            va = _to_vox((0.46 + dx, -1.22, 0.48 + dz))
            vb = _to_vox((0.54 + dx, -1.38, 0.72 + dz))
            rv = 0.020 / FX_VOX_SIZE
            lo = np.minimum(va, vb) - (rv + 2.0)
            hi = np.maximum(va, vb) + (rv + 2.0)
            sl, x, y, z = c.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=0.5)
            if sl is not None:
                d = sd_tapered_capsule(x, y, z, va[0], va[1], va[2], vb[0], vb[1], vb[2], rv * 0.55, rv)
                c.fill_mask(sl, d <= 0.0, color=col_silver, mat=FX_MAT_TRAIL, part=2, overwrite=False)
        return c

    if frame_idx == 1:
        # F1 (PEAK STRIKE): 3 DRAMATIC PARALLEL CURVED RAZOR-SHARP WHITE CLAW-SWIPE ARCS!
        # Bold vertical-forward direwolf rake — crisp & separated from ALL 8 directions!
        for claw_idx, u0, u1, w_max, r_sc in [
            (-1, 0.06, 0.94, 0.17, 0.92),
            ( 0, 0.02, 1.00, 0.22, 1.03),  # Center claw slash longest & boldest!
            ( 1, 0.06, 0.94, 0.17, 0.92),
        ]:
            _sculpt_claw_ribbon(
                c,
                claw_idx=claw_idx,
                u_start=u0,
                u_end=u1,
                phase_shift=-2.0,
                width_max=w_max,
                thick_world=0.021,
                core_frac=0.90,
                radius_scale=r_sc,
                claw_spacing=0.30,
                fragment_thresh=0.12,
                trail_mat=FX_MAT_TRAIL,
                core_mat=FX_MAT_CORE,
                seed=101,
            )

        # Crisp scattered white impact sparks flying off the forward slash apex!
        sparks = [
            (( 0.28, -2.38, 1.56), 0.034, True),
            ((-0.26, -2.36, 0.96), 0.032, True),
            (( 0.48, -2.14, 1.92), 0.026, False),
            ((-0.48, -2.12, 0.66), 0.028, False),
            (( 0.00, -2.42, 1.24), 0.024, False),
            ((-0.54, -1.86, 0.42), 0.024, False),
            (( 0.54, -1.86, 2.08), 0.022, False),
            ((-0.36, -2.26, 1.48), 0.020, False),
            (( 0.36, -2.26, 0.92), 0.020, False),
        ]
        for pt, r, is_star in sparks:
            _stamp_spark(c, pt, r, col_white, FX_MAT_CORE, cross=is_star)
        return c

    if frame_idx == 2:
        # F2 (FOLLOW-THROUGH): Extended, thinning triple white claw streaks breaking into vapor wisps!
        for claw_idx, u0, u1, w_max, r_sc in [
            (-1, 0.26, 1.00, 0.13, 0.94),
            ( 0, 0.20, 1.04, 0.16, 1.04),
            ( 1, 0.26, 1.00, 0.13, 0.94),
        ]:
            _sculpt_claw_ribbon(
                c,
                claw_idx=claw_idx,
                u_start=u0,
                u_end=u1,
                phase_shift=14.0,
                width_max=w_max,
                thick_world=0.017,
                core_frac=0.55,
                radius_scale=r_sc,
                claw_spacing=0.31,
                fragment_thresh=0.34,
                trail_mat=FX_MAT_TRAIL,
                core_mat=FX_MAT_CORE,
                seed=202,
            )

        # Scattered trailing white slash motes peeling off the finishing end of the swipe
        motes = [
            ((-0.34, -2.20, 0.72), 0.026, True),
            (( 0.26, -2.16, 0.88), 0.024, False),
            ((-0.56, -1.94, 0.42), 0.024, False),
            (( 0.02, -2.32, 1.02), 0.022, False),
            (( 0.38, -2.04, 1.46), 0.020, False),
            ((-0.44, -2.04, 0.94), 0.020, False),
        ]
        for pt, r, is_star in motes:
            _stamp_spark(c, pt, r, col_white if is_star else col_silver, FX_MAT_CORE if is_star else FX_MAT_TRAIL, cross=is_star)
        return c

    # F3 (RECOVER): Faint dissipating translucent silver-white claw-tip wisps as wolf lands on Z=0
    for claw_idx, u0, u1 in [(-1, 0.56, 0.98), (0, 0.50, 1.02), (1, 0.56, 0.98)]:
        _sculpt_claw_ribbon(
            c,
            claw_idx=claw_idx,
            u_start=u0,
            u_end=u1,
            phase_shift=22.0,
            width_max=0.09,
            thick_world=0.015,
            core_frac=0.14,
            radius_scale=0.98,
            claw_spacing=0.32,
            fragment_thresh=0.56,
            trail_mat=FX_MAT_MIST,
            core_mat=FX_MAT_TRAIL,
            seed=303,
        )
    for pt in [(-0.78, -1.78, 0.42), (-0.52, -2.02, 0.64), (-0.96, -1.54, 0.28)]:
        _stamp_spark(c, pt, 0.020, col_silver, FX_MAT_MIST, cross=False)
    return c


def build_swing_fx_meshes(arm_obj) -> dict[int, list]:
    """Build culled-quad Blender FX objects for `swing` frames 0..3, parented to `arm_obj`."""
    import bpy

    mats_cache = {mid: _make_fx_material(mid) for mid in (FX_MAT_CORE, FX_MAT_TRAIL, FX_MAT_MIST)}
    vs32 = np.float32(FX_VOX_SIZE)
    fx_by_frame: dict[int, list] = {}

    for fi in range(4):
        canvas = build_swing_fx_canvas(fi)
        occ = canvas.occ
        rgb = canvas.rgb
        mats = canvas.mat
        gx0, gy0, gz0 = canvas.origin
        pad = np.pad(occ, 1, mode="constant", constant_values=False)
        nx, ny, nz = occ.shape

        frame_objs = []
        for mat_id in (FX_MAT_CORE, FX_MAT_TRAIL, FX_MAT_MIST):
            mat_mask = occ & (mats == np.uint8(mat_id))
            if not np.any(mat_mask):
                continue

            verts_list, cols_list = [], []
            n_quads = 0
            for (dx, dy, dz), corners in _FACE_DEFS:
                nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
                vis = mat_mask & (~nbr)
                if not np.any(vis):
                    continue
                ii, jj, kk = np.where(vis)
                m = len(ii)
                cx = (ii.astype(np.float32) + np.float32(gx0)) * vs32
                cy = (jj.astype(np.float32) + np.float32(gy0)) * vs32
                cz = (kk.astype(np.float32) + np.float32(gz0)) * vs32
                centers = np.stack([cx, cy, cz], axis=1)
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

            mesh = bpy.data.meshes.new(f"UndeadWolf_SwingFX_F{fi}_M{mat_id}_Mesh")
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
            mesh.materials.append(mats_cache[mat_id])

            obj = bpy.data.objects.new(f"UndeadWolf_SwingFX_F{fi}_M{mat_id}", mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj.parent = arm_obj
            # Air-slash energy ribbons should cast light, NOT opaque dark shadows onto floor/skull!
            obj.visible_shadow = False
            obj.hide_render = True
            obj.hide_viewport = True
            frame_objs.append(obj)

        fx_by_frame[fi] = frame_objs

    return fx_by_frame


def set_swing_fx_visible(fx_by_frame: dict[int, list] | None, active_frame: int | None) -> None:
    """Show only the FX meshes for `active_frame` (0..3), hiding all others."""
    if not fx_by_frame:
        return
    for fi, objs in fx_by_frame.items():
        hide = (active_frame is None) or (fi != active_frame)
        for obj in objs:
            obj.hide_render = hide
            obj.hide_viewport = hide
