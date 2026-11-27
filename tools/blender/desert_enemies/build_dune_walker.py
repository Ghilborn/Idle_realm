"""Desert Enemies — Dune Walker (Tier 1) on Hero V6 Base (300v, 0.0055u/vox = 1.65u).

Composes any of the 3 modular 5-piece desert outfits (`nomad`, `stalker`, `raider`)
from `hero_v6.clothing.desert_outfits` (Reference: `reference_art/enemies/desert/dune_walker_outfits_ref.jpg`)
onto IdleRealm's canonical Hero V6 base, equipped with a curved steel desert
dagger/scimitar gripped in the right hand (-X).

Exports:
    - `build_dune_walker(outfit="nomad", sex="male") -> VoxelCanvas`
    - `build_dune_walker_nomad(sex="male") -> VoxelCanvas`
    - `build_dune_walker_stalker(sex="male") -> VoxelCanvas`
    - `build_dune_walker_raider(sex="male") -> VoxelCanvas`
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6 import body_physique, head_hair
from hero_v6.body_physique import PART_BODY, sculpt_male_body
from hero_v6.clothing.desert_outfits import (
    PART_BOOTS,
    equip_desert_nomad_boots,
    equip_desert_nomad_gloves,
    equip_desert_nomad_head,
    equip_desert_nomad_legs,
    equip_desert_nomad_torso,
    equip_desert_raider_boots,
    equip_desert_raider_gloves,
    equip_desert_raider_head,
    equip_desert_raider_legs,
    equip_desert_raider_torso,
    equip_desert_stalker_boots,
    equip_desert_stalker_gloves,
    equip_desert_stalker_head,
    equip_desert_stalker_legs,
    equip_desert_stalker_torso,
)
from hero_v6.clothing.dye_system import (
    PART_GLOVES,
    PART_HAT,
    PART_PANTS,
    PART_SHIRT,
)
from hero_v6.head_hair import sculpt_male_head_and_hair
from hero_v6.sdf_core import (
    MAT_EYE,
    MAT_GOLD,
    MAT_HAIR,
    MAT_LEATHER,
    MAT_SKIN,
    MAT_STEEL,
    VoxelCanvas,
    bake_stylized_shading,
    hex_to_lin,
    sd_capsule,
    sd_ellipsoid,
    sd_sphere,
    sd_tapered_capsule,
    smin,
)

# Canonical Hero V6 voxel size (300v * 0.0055 = 1.650u)
HERO_V6_VOX_SIZE = 0.0055

# Non-overlapping equipment part ID for right-hand curved desert dagger/scimitar
PART_WEAPON = 48

_OUTFIT_SLOTS = {
    "nomad": (
        equip_desert_nomad_legs,
        equip_desert_nomad_boots,
        equip_desert_nomad_torso,
        equip_desert_nomad_gloves,
        equip_desert_nomad_head,
    ),
    "stalker": (
        equip_desert_stalker_legs,
        equip_desert_stalker_boots,
        equip_desert_stalker_torso,
        equip_desert_stalker_gloves,
        equip_desert_stalker_head,
    ),
    "raider": (
        equip_desert_raider_legs,
        equip_desert_raider_boots,
        equip_desert_raider_torso,
        equip_desert_raider_gloves,
        equip_desert_raider_head,
    ),
}

_RAMP_STEEL = np.stack(
    [hex_to_lin(h) for h in ("#3E444E", "#5D6674", "#828D9E", "#A9B5C7", "#D6E0EE")],
    axis=0,
).astype(np.float32)
_RAMP_BRONZE = np.stack(
    [hex_to_lin(h) for h in ("#5C431E", "#87632B", "#B5883C", "#DFB559")],
    axis=0,
).astype(np.float32)
_RAMP_GRIP = np.stack(
    [hex_to_lin(h) for h in ("#241710", "#3B261A", "#543726", "#6D4933")],
    axis=0,
).astype(np.float32)


def _sample_ramp(ramp: np.ndarray, tone: np.ndarray | float) -> np.ndarray:
    n = ramp.shape[0]
    t = np.clip(np.asarray(tone, dtype=np.float32), np.float32(0.0), np.float32(1.0))
    u = t * np.float32(n - 1)
    idx0 = np.minimum(u.astype(np.int32), np.int32(n - 2))
    frac = (u - idx0.astype(np.float32))[..., None]
    return (ramp[idx0] + frac * (ramp[idx0 + 1] - ramp[idx0])).astype(np.float32)


def _apply_desert_skin_tan(canvas: VoxelCanvas) -> None:
    """Warm sun-baked desert skin tint preserving Hero V6 anatomical shading."""
    skin_m = canvas.occ & (canvas.mat == np.uint8(MAT_SKIN))
    if not np.any(skin_m):
        return
    tan_tint = hex_to_lin("#B5744B")
    canvas.rgb[skin_m] = (
        canvas.rgb[skin_m] * np.float32(0.72) + tan_tint[None, :] * np.float32(0.28)
    ).astype(np.float32)


def _sculpt_curved_desert_dagger(canvas: VoxelCanvas, outfit: str = "nomad") -> None:
    """Sculpt curved steel desert dagger/scimitar gripped in right fist (-X, ref: dune_walker_outfits_ref.jpg)."""
    # Hero V6 right palm hollow center: (-42.2, -9.0, 116.5)
    hx, hy, hz = -42.2, -9.0, 116.5

    # Orthonormal blade frame:
    # u: hilt -> guard -> blade axis sweeping outward (-X), forward (-Y), slightly downward (-Z)
    ux, uy, uz = -0.82, -0.44, -0.36
    ul = math.sqrt(ux * ux + uy * uy + uz * uz)
    ux, uy, uz = ux / ul, uy / ul, uz / ul

    # v: blade width direction (outer belly toward -Z, hooking tip curves upward toward +Z)
    vx, vy, vz = -0.30, -0.15, 0.94
    dot_uv = ux * vx + uy * vy + uz * vz
    vx, vy, vz = vx - dot_uv * ux, vy - dot_uv * uy, vz - dot_uv * uz
    vl = math.sqrt(vx * vx + vy * vy + vz * vz)
    vx, vy, vz = vx / vl, vy / vl, vz / vl

    # w = u x v: blade thickness normal
    wx = uy * vz - uz * vy
    wy = uz * vx - ux * vz
    wz = ux * vy - uy * vx
    wl = math.sqrt(wx * wx + wy * wy + wz * wz)
    wx, wy, wz = wx / wl, wy / wl, wz / wl

    pommel = (hx - ux * 11.5, hy - uy * 11.5, hz - uz * 11.5)
    guard_c = (hx + ux * 9.5, hy + uy * 9.5, hz + uz * 9.5)

    # 1. Leather grip, pommel & curved bronze/steel crossguard
    sl, x, y, z = canvas.bbox_slice(hx - 24.0, hx + 20.0, hy - 22.0, hy + 18.0, hz - 22.0, hz + 22.0)
    if sl is not None:
        d_grip = sd_capsule(x, y, z, pommel[0], pommel[1], pommel[2], guard_c[0], guard_c[1], guard_c[2], 2.55)
        # Preserve outer gloved/bare fingers wrapping around hilt
        m_grip = (
            (d_grip <= np.float32(0.0))
            & (~(canvas.occ[sl] & ((canvas.part[sl] == np.uint8(PART_BODY)) | (canvas.part[sl] == np.uint8(PART_GLOVES)))))
        )
        if np.any(m_grip):
            ix, iy, iz = np.where(m_grip)
            px, pz = x[ix, 0, 0], z[0, 0, iz]
            wrap_t = np.float32(0.35) + np.float32(0.35) * np.sin((px + pz) * np.float32(0.85))
            canvas.occ[sl][m_grip] = True
            canvas.mat[sl][m_grip] = np.uint8(MAT_LEATHER)
            canvas.part[sl][m_grip] = np.uint8(PART_WEAPON)
            canvas.rgb[sl][m_grip] = _sample_ramp(_RAMP_GRIP, wrap_t)

        guard_mat = np.uint8(MAT_GOLD if outfit in ("raider", "nomad") else MAT_STEEL)
        guard_ramp = _RAMP_BRONZE if outfit in ("raider", "nomad") else _RAMP_STEEL

        d_pom = sd_sphere(x, y, z, pommel[0], pommel[1], pommel[2], 3.7)
        g_a = (guard_c[0] - vx * 9.5 - ux * 1.5, guard_c[1] - vy * 9.5 - uy * 1.5, guard_c[2] - vz * 9.5 - uz * 1.5)
        g_b = (guard_c[0] + vx * 9.5 + ux * 2.2, guard_c[1] + vy * 9.5 + uy * 2.2, guard_c[2] + vz * 9.5 + uz * 2.2)
        d_g1 = sd_tapered_capsule(x, y, z, guard_c[0], guard_c[1], guard_c[2], g_a[0], g_a[1], g_a[2], 3.0, 1.8)
        d_g2 = sd_tapered_capsule(x, y, z, guard_c[0], guard_c[1], guard_c[2], g_b[0], g_b[1], g_b[2], 3.0, 1.8)
        d_gc = sd_ellipsoid(x, y, z, guard_c[0], guard_c[1], guard_c[2], 3.8, 3.8, 3.8)
        m_metal = np.minimum(d_pom, smin(np.minimum(d_g1, d_g2), d_gc, 0.9)) <= np.float32(0.0)
        if np.any(m_metal):
            ix, iy, iz = np.where(m_metal)
            px, pz = x[ix, 0, 0], z[0, 0, iz]
            sheen = np.clip(np.float32(0.66) + np.float32(0.24) * np.sin((px + pz) * np.float32(0.22)), np.float32(0.35), np.float32(1.0))
            canvas.occ[sl][m_metal] = True
            canvas.mat[sl][m_metal] = guard_mat
            canvas.part[sl][m_metal] = np.uint8(PART_WEAPON)
            canvas.rgb[sl][m_metal] = _sample_ramp(guard_ramp, sheen)

    # 2. Curved Steel Desert Jambiya/Scimitar Blade (length = 52v, pronounced upward crescent hook)
    blade_len = 52.0
    pts = []
    for i in range(25):
        t = i / 24.0
        s_u = t * blade_len
        curve = 18.0 * (t ** 1.95)
        if t < 0.62:
            width = 6.4 + 4.4 * math.sin((t / 0.62) * math.pi * 0.5)
        else:
            u_tip = min(1.0, max(0.0, (t - 0.62) / 0.38))
            rem = max(0.0, 1.0 - u_tip)
            width = 10.8 * (rem ** 1.25) + 0.8 * rem
        px = guard_c[0] + ux * s_u + vx * curve
        py = guard_c[1] + uy * s_u + vy * curve
        pz = guard_c[2] + uz * s_u + vz * curve
        pts.append((px, py, pz))
        pts.append((px - vx * width, py - vy * width, pz - vz * width))

    all_pts = np.array(pts, dtype=np.float32)
    lo = all_pts.min(axis=0) - 4.0
    hi = all_pts.max(axis=0) + 4.0
    sl_b, xb, yb, zb = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    if sl_b is None:
        return

    rx = xb - np.float32(guard_c[0])
    ry = yb - np.float32(guard_c[1])
    rz = zb - np.float32(guard_c[2])

    lu = rx * np.float32(ux) + ry * np.float32(uy) + rz * np.float32(uz)
    lv = rx * np.float32(vx) + ry * np.float32(vy) + rz * np.float32(vz)
    lw = rx * np.float32(wx) + ry * np.float32(wy) + rz * np.float32(wz)

    t_arr = np.clip(lu * np.float32(1.0 / blade_len), np.float32(0.0), np.float32(1.0))
    curve_arr = np.float32(18.0) * np.power(t_arr, np.float32(1.95))

    w_grow = np.float32(6.4) + np.float32(4.4) * np.sin(
        np.minimum(t_arr * np.float32(1.0 / 0.62), np.float32(1.0)) * np.float32(math.pi * 0.5)
    )
    u_tip_arr = np.clip((t_arr - np.float32(0.62)) * np.float32(1.0 / 0.38), np.float32(0.0), np.float32(1.0))
    w_tip = np.float32(10.8) * np.power(np.float32(1.0) - u_tip_arr, np.float32(1.25)) + np.float32(0.7) * (np.float32(1.0) - u_tip_arr)
    w_arr = np.where(t_arr < np.float32(0.62), w_grow, w_tip)

    # Spine at lv == curve_arr, honed outer cutting edge at lv == curve_arr - w_arr
    v_rel = curve_arr - lv
    frac_edge = np.clip(v_rel / np.maximum(w_arr, np.float32(0.8)), np.float32(0.0), np.float32(1.0))
    half_thick = (np.float32(2.05) * (np.float32(1.0) - frac_edge * np.float32(0.62))) * (np.float32(1.0) - np.float32(0.30) * u_tip_arr)

    in_blade = (
        (lu >= np.float32(0.4))
        & (lu <= np.float32(blade_len + 0.6))
        & (v_rel >= np.float32(-0.3))
        & (v_rel <= w_arr)
        & (np.abs(lw) <= half_thick)
    )
    if not np.any(in_blade):
        return

    ix, iy, iz = np.where(in_blade)
    f_e = frac_edge[in_blade]
    tone = np.clip(np.float32(0.20) + np.float32(0.72) * f_e, np.float32(0.0), np.float32(1.0))
    col = _sample_ramp(_RAMP_STEEL, tone)
    col[f_e < np.float32(0.24)] = hex_to_lin("#3E444E")
    col[f_e > np.float32(0.78)] = hex_to_lin("#DCE5F2")

    canvas.occ[sl_b][ix, iy, iz] = True
    canvas.mat[sl_b][ix, iy, iz] = np.uint8(MAT_STEEL)
    canvas.part[sl_b][ix, iy, iz] = np.uint8(PART_WEAPON)
    canvas.rgb[sl_b][ix, iy, iz] = col


# -----------------------------------------------------------------------------
# Main Builders
# -----------------------------------------------------------------------------


def build_dune_walker(outfit: str = "nomad", sex: str = "male") -> VoxelCanvas:
    """Build Dune Walker on Hero V6 base with one of the 3 modular desert outfits.

    Parameters
    ----------
    outfit : str
        One of `"nomad"` (Sand Nomad), `"stalker"` (Shadow Stalker), or
        `"raider"` (Crimson Sun-Raider).
    sex : str
        `"male"` (default) or `"female"`. Uses `sculpt_female_body`/`sculpt_female_head_and_hair`
        if available in `hero_v6`, otherwise cleanly falls back to Hero V6 Male base with `sex`
        propagated into `rig`.
    """
    key = outfit.strip().lower()
    if key not in _OUTFIT_SLOTS:
        raise ValueError(f"Unknown Dune Walker outfit {outfit!r}. Expected one of {tuple(_OUTFIT_SLOTS)}")

    sex_norm = "female" if str(sex).strip().lower().startswith("f") else "male"

    canvas = VoxelCanvas.from_bounds(
        xmin=-108.0,
        xmax=72.0,
        ymin=-62.0,
        ymax=64.0,
        zmin=0.0,
        zmax=304.0,
    )

    # 1. Hero V6 Base Body & Head
    if sex_norm == "female" and hasattr(body_physique, "sculpt_female_body"):
        rig = body_physique.sculpt_female_body(canvas, underwear=False, return_sdfs=True)
    else:
        rig = sculpt_male_body(canvas, underwear=False, return_sdfs=True)
    rig["sex"] = sex_norm

    if sex_norm == "female" and hasattr(head_hair, "sculpt_female_head_and_hair"):
        head_hair.sculpt_female_head_and_hair(canvas)
    else:
        sculpt_male_head_and_hair(canvas)

    _apply_desert_skin_tan(canvas)

    # 2. Apply the 5 Modular Desert Clothing Pieces (legs, boots, torso, gloves, head)
    for equip_fn in _OUTFIT_SLOTS[key]:
        equip_fn(canvas, rig, sex=sex_norm)

    # 3. Curved Steel Desert Dagger/Scimitar in Right Hand (-X)
    _sculpt_curved_desert_dagger(canvas, outfit=key)

    # 4. Hero V6 Clean & Stylized Shading (protect delicate details, armor, & grounded soles)
    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == np.uint8(MAT_EYE))
        | (canvas.mat == np.uint8(MAT_HAIR))
        | (canvas.mat == np.uint8(MAT_STEEL))
        | (canvas.mat == np.uint8(MAT_GOLD))
        | (canvas.part == np.uint8(PART_HAT))
        | (canvas.part == np.uint8(PART_SHIRT))
        | (canvas.part == np.uint8(PART_PANTS))
        | (canvas.part == np.uint8(PART_GLOVES))
        | (canvas.part == np.uint8(PART_BOOTS))
        | (canvas.part == np.uint8(PART_WEAPON))
        | (gz < np.float32(10.0))
        | ((gz >= np.float32(106.0)) & (gz <= np.float32(132.0)))
        | ((gz >= np.float32(224.0)) & (gz <= np.float32(258.0)))
    )
    canvas.clean(protect_mask=protect, passes=1)
    bake_stylized_shading(canvas)
    return canvas


def build_dune_walker_nomad(sex: str = "male") -> VoxelCanvas:
    """Build Sand Nomad Dune Walker (Figure 1)."""
    return build_dune_walker(outfit="nomad", sex=sex)


def build_dune_walker_stalker(sex: str = "male") -> VoxelCanvas:
    """Build Shadow Stalker Dune Walker (Figure 2)."""
    return build_dune_walker(outfit="stalker", sex=sex)


def build_dune_walker_raider(sex: str = "male") -> VoxelCanvas:
    """Build Crimson Sun-Raider Dune Walker (Figure 3)."""
    return build_dune_walker(outfit="raider", sex=sex)


if __name__ == "__main__":
    outfits_to_run = sys.argv[1:] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else ["nomad", "stalker", "raider"]
    for name in outfits_to_run:
        c = build_dune_walker(outfit=name)
        idx = np.where(c.occ)
        zmin, zmax = int(idx[2].min()), int(idx[2].max())
        xmin, xmax = int(idx[0].min()), int(idx[0].max())
        ymin, ymax = int(idx[1].min()), int(idx[1].max())
        h_v = zmax - zmin + 1
        parts = sorted(int(p) for p in np.unique(c.part[c.occ]))
        mats = sorted(int(m) for m in np.unique(c.mat[c.occ]))
        print(f"=== Dune Walker ({name}) ===")
        print(f"  Canvas shape: {c.shape} | Occupied voxels: {int(c.occ.sum()):,}")
        print(f"  BBox idx X:[{xmin},{xmax}] Y:[{ymin},{ymax}] Z:[{zmin},{zmax}]")
        print(f"  Height: {h_v}v ({h_v * HERO_V6_VOX_SIZE:.3f}u @ {HERO_V6_VOX_SIZE}u/vox), grounded zmin={zmin}")
        print(f"  Part IDs: {parts} | Mat IDs: {mats}")
