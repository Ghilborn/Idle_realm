"""IdleRealm Hero V6 — Modular Desert Outfits (Nomad, Stalker, Raider).

15 independent, mix-and-match modular clothing pieces (3 outfits x 5 slots:
head, torso, legs, gloves, boots) authored directly onto IdleRealm's 300-voxel
canonical Hero V6 Male and Female bases (`0.0055 u/vox`, `Z = 0..300`).

Reference Sheet: `reference_art/enemies/desert/dune_walker_outfits_ref.jpg`
    1. `nomad`   (Figure 1 — Sand Nomad):
       Hoodless desert face covering (layered sand/tan keffiyeh scarf wrapped
       snugly over neck, chin, mouth & nose) + woven brow headband & brass-rimmed
       desert goggles leaving Hero V6 top hair visible; layered sand/tan coat with
       flared ragged skirt panels, riveted shoulder pauldrons, crimson waist sash
       & multi-pouch leather belt; dark charcoal trousers; leather-strapped
       bracers/gloves; wrapped desert shin-guard boots.
    2. `stalker` (Figure 2 — Shadow Stalker):
       Deep charcoal/slate hood + heavy draped cowl + dark face mask; dark
       charcoal/brown layered tunic with segmented leather pauldrons, crimson
       sash, utility pouch belt & ragged dark-brown split coat-tails; charcoal-
       black desert trousers; dark studded leather bracers/gloves; heavy strapped
       dark-brown boots.
    3. `raider`  (Figure 3 — Crimson Sun-Raider):
       Sleek form-fitting crimson wrapped headcloth banded by an ornate bronze/
       gold desert war-crown brow-circlet with central ruby/gold sun emblem, dark
       charcoal face veil & gold-trimmed crimson neck-cloth trailing into the
       mantle; rich crimson & gold-trimmed draped shoulder mantle/cape over brown
       leather cross-strapped tunic, ornate gold-buckled belt & layered crimson/
       cream waist banners; dark slate trousers with crimson/cream wraps;
       bronze-banded bracers/gloves; crimson-strapped leather boots.

Canonical Coordinate Contract (300-Voxel Scale):
    - 1.0 unit = 1 voxel (Z = 0.0 flat boot sole -> Z ~ 286..290 hooded/turbaned crest)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera (+Y: back)
    - +Z: up
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from ..head_hair import PART_BROW, PART_EYE, PART_HAIR, PART_HEAD
from ..sdf_core import (
    MAT_CLOTH,
    MAT_EYE,
    MAT_GOLD,
    MAT_LEATHER,
    MAT_STEEL,
    VoxelCanvas,
    hex_to_lin,
    sd_capsule,
    sd_ellipsoid,
    sd_elliptic_capsule,
    sd_rotated_ellipsoid,
    sd_rounded_box,
    sd_tapered_capsule,
    smax,
    smin,
)
from .dye_system import (
    PART_GLOVES,
    PART_HAT,
    PART_PANTS,
    PART_SHIRT,
)

# Canonical 5th clothing slot part ID (cleanly following PART_PANTS..PART_HAT = 20..23)
PART_BOOTS = 24


# -----------------------------------------------------------------------------
# Pure Float32 Helpers, Linear Ramps & Weathering
# -----------------------------------------------------------------------------


def _local_slice(
    xs: np.ndarray,
    ys: np.ndarray,
    zs: np.ndarray,
    xmin: float,
    xmax: float,
    ymin: float,
    ymax: float,
    zmin: float,
    zmax: float,
):
    """Return tight `(sub_sl, x, y, z)` broadcastable float32 slice into a rig buffer."""
    ix0 = int(np.searchsorted(xs, xmin, side="left"))
    ix1 = int(np.searchsorted(xs, xmax, side="right"))
    iy0 = int(np.searchsorted(ys, ymin, side="left"))
    iy1 = int(np.searchsorted(ys, ymax, side="right"))
    iz0 = int(np.searchsorted(zs, zmin, side="left"))
    iz1 = int(np.searchsorted(zs, zmax, side="right"))
    if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
        return None, None, None, None
    sub = (slice(ix0, ix1), slice(iy0, iy1), slice(iz0, iz1))
    return (
        sub,
        xs[ix0:ix1, None, None],
        ys[None, iy0:iy1, None],
        zs[None, None, iz0:iz1],
    )


def _global_slice(
    parent_sl: tuple[slice, slice, slice],
    sub_sl: tuple[slice, slice, slice],
) -> tuple[slice, slice, slice]:
    """Map a local rig sub-slice back onto the global `VoxelCanvas` slice."""
    return (
        slice(parent_sl[0].start + sub_sl[0].start, parent_sl[0].start + sub_sl[0].stop),
        slice(parent_sl[1].start + sub_sl[1].start, parent_sl[1].start + sub_sl[1].stop),
        slice(parent_sl[2].start + sub_sl[2].start, parent_sl[2].start + sub_sl[2].stop),
    )


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    """Hermite smoothstep in float32."""
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return t * t * (np.float32(3.0) - np.float32(2.0) * t)


def _make_ramp(*hex_stops: str) -> np.ndarray:
    """Build an `(N, 3)` linear float32 RGB shading ramp from sRGB hex stops."""
    return np.stack([hex_to_lin(h) for h in hex_stops], axis=0).astype(np.float32)


def _sample_ramp(ramp: np.ndarray, tone: np.ndarray | float) -> np.ndarray:
    """Sample a multi-stop `(N, 3)` linear RGB ramp with `tone` in `[0, 1]`."""
    n = ramp.shape[0]
    t = np.clip(np.asarray(tone, dtype=np.float32), np.float32(0.0), np.float32(1.0))
    u = t * np.float32(n - 1)
    idx0 = np.minimum(u.astype(np.int32), np.int32(n - 2))
    frac = (u - idx0.astype(np.float32))[..., None]
    return (ramp[idx0] + frac * (ramp[idx0 + 1] - ramp[idx0])).astype(np.float32)


def _weave_noise(
    px: np.ndarray,
    py: np.ndarray,
    pz: np.ndarray,
    seed: float = 0.0,
) -> np.ndarray:
    """Low-amplitude smooth desert cloth/leather grain in `[0, 1]` (speckle-free under AgX)."""
    s = np.float32(seed)
    n1 = np.sin(px * np.float32(0.29) + py * np.float32(0.23) + pz * np.float32(0.19) + s)
    n2 = np.cos(px * np.float32(0.17) - py * np.float32(0.31) + pz * np.float32(0.27) - s * np.float32(0.7))
    return (np.float32(0.5) + np.float32(0.30) * n1 + np.float32(0.20) * n2).astype(np.float32)


def _resolve_sex(rig: dict | None, sex: str | None) -> str:
    """Resolve `'male'` or `'female'` fit mode from explicit arg or `rig['sex']`."""
    if sex is not None:
        return "female" if str(sex).lower().startswith("f") else "male"
    if isinstance(rig, dict) and rig.get("sex"):
        return "female" if str(rig["sex"]).lower().startswith("f") else "male"
    return "male"


def _head_center(rig: dict | None) -> tuple[float, float, float]:
    """Read `CRANIUM_CENTER` from `rig['landmarks']` with canonical Hero V6 fallback."""
    landmarks = rig.get("landmarks", {}) if isinstance(rig, dict) else {}
    c = landmarks.get("CRANIUM_CENTER", (0.0, 1.5, 257.4))
    return float(c[0]), float(c[1]), float(c[2])


def _tuck_hair_for_desert_headgear(
    canvas: VoxelCanvas,
    cx_head: float,
    cy_head: float,
    mode: str = "hood",
) -> None:
    """Cleanly tuck `PART_HAIR` under hood or turban and prune any floating hair specks."""
    sl_h, xh, yh, zh = canvas.bbox_slice(-36.0, 36.0, -34.0, 36.0, 224.0, 304.0)
    if sl_h is None:
        return

    dx = xh - np.float32(cx_head)
    dy = yh - np.float32(cy_head)
    r_xy = np.sqrt(dx * dx + dy * dy)
    is_hair = canvas.part[sl_h] == np.uint8(PART_HAIR)
    if not np.any(is_hair):
        return

    if mode == "headwrap":
        # Form-fitting skull headcloth: cleanly tuck all hair above brow & outside skull wrap
        z_cut = np.float32(254.0) + np.float32(0.05) * (yh + np.float32(10.0))
        carve = is_hair & ((zh > z_cut) | (yh > np.float32(-4.0)) | (r_xy > np.float32(18.6)))
    else:
        # Full draped desert hood encloses entire crown, sides, and back of head
        z_cut = np.float32(252.5)
        carve = is_hair & ((zh > z_cut) | (yh > np.float32(-6.0)) | (r_xy > np.float32(18.8)))

    canvas.carve_mask(sl_h, carve)

    # Flood-fill remaining PART_HAIR from PART_HEAD so zero floating hair specks survive
    sub_occ = canvas.occ[sl_h]
    sub_part = canvas.part[sl_h]
    rem_hair = sub_occ & (sub_part == np.uint8(PART_HAIR))
    if np.any(rem_hair):
        attached = sub_occ & (sub_part == np.uint8(PART_HEAD))
        frontier = attached.copy()
        for _ in range(36):
            nxt = np.zeros_like(frontier)
            nxt[1:, :, :] |= frontier[:-1, :, :]
            nxt[:-1, :, :] |= frontier[1:, :, :]
            nxt[:, 1:, :] |= frontier[:, :-1, :]
            nxt[:, :-1, :] |= frontier[:, 1:, :]
            nxt[:, :, 1:] |= frontier[:, :, :-1]
            nxt[:, :, :-1] |= frontier[:, :, 1:]
            nxt &= rem_hair & (~attached)
            if not np.any(nxt):
                break
            attached |= nxt
            frontier = nxt
        floating = rem_hair & (~attached)
        if np.any(floating):
            canvas.carve_mask(sl_h, floating)


# -----------------------------------------------------------------------------
# Curated Linear RGB Ramps (Sampled from dune_walker_outfits_ref.jpg)
# -----------------------------------------------------------------------------

# Shared darks, metals, lenses & leathers
RAMP_VEIL_DARK = _make_ramp("#17161B", "#232129", "#322F3A", "#44404E")
RAMP_GOGGLE_LENS = _make_ramp("#182026", "#2B3A45", "#4D6475", "#86A6BA")
RAMP_RUBY_GEM = _make_ramp("#4A0810", "#8A1220", "#CC2034", "#F2586A")
RAMP_IRON_STEEL = _make_ramp("#3A3E45", "#565C66", "#78808D", "#9EA7B5")
RAMP_GOLD_TRIM = _make_ramp("#6E4F1C", "#9C7329", "#C99A3B", "#E8C365")
RAMP_BRONZE = _make_ramp("#573E1C", "#7B5929", "#A3783A", "#C89B54")
RAMP_SOLE_DARK = _make_ramp("#161210", "#241D19", "#332923", "#43362E")

# Figure 1 — Sand Nomad
RAMP_NOMAD_CREAM = _make_ramp("#826B4D", "#A68B66", "#C8AD84", "#E2CCA5")
RAMP_NOMAD_TAN = _make_ramp("#664E35", "#866847", "#A8855E", "#C4A178")
RAMP_NOMAD_LEATHER = _make_ramp("#342115", "#4D3220", "#69462E", "#845B3E")
RAMP_NOMAD_CRIMSON = _make_ramp("#521614", "#78211D", "#9E2E28", "#BD423A")
RAMP_NOMAD_TROUSER = _make_ramp("#1E1E24", "#2D2D36", "#3E3E4A", "#525260")

# Figure 2 — Shadow Stalker
RAMP_STALKER_HOOD = _make_ramp("#1A1B20", "#282A31", "#3A3D46", "#4F535E")
RAMP_STALKER_TUNIC = _make_ramp("#221C1A", "#352C28", "#4A3E38", "#61524A")
RAMP_STALKER_LEATHER = _make_ramp("#241812", "#38261C", "#503729", "#694A38")
RAMP_STALKER_CRIMSON = _make_ramp("#4C1414", "#701E1D", "#942A27", "#B53C37")
RAMP_STALKER_TROUSER = _make_ramp("#151519", "#212128", "#303039", "#42424D")

# Figure 3 — Crimson Sun-Raider
RAMP_RAIDER_WHITE = _make_ramp("#8F8472", "#B5A892", "#D6C9B2", "#EDE2CC")
RAMP_RAIDER_CRIMSON = _make_ramp("#4F1012", "#78181A", "#A12224", "#C43434")
RAMP_RAIDER_LEATHER = _make_ramp("#321E14", "#4D2F20", "#6B432E", "#87573E")
RAMP_RAIDER_SLATE = _make_ramp("#1E2028", "#2E313D", "#414656", "#565C70")


@dataclass(frozen=True)
class _OutfitSpec:
    name: str
    # Head
    head_style: str  # "nomad_goggles" | "stalker_hood" | "raider_crown"
    head_main: np.ndarray
    head_cowl: np.ndarray
    head_accent: np.ndarray
    head_metal: np.ndarray
    # Torso
    torso_style: str  # "nomad" | "stalker" | "raider"
    tunic_ramp: np.ndarray
    skirt_outer: np.ndarray
    skirt_center: np.ndarray
    sash_ramp: np.ndarray
    leather_ramp: np.ndarray
    metal_ramp: np.ndarray
    metal_mat: int
    pauldron_mat: int
    pauldron_ramp: np.ndarray
    has_cape: bool
    # Legs
    trouser_ramp: np.ndarray
    leg_wrap_ramp: np.ndarray | None
    leg_wrap_accent: np.ndarray | None
    # Gloves
    glove_leather: np.ndarray
    glove_strap: np.ndarray
    glove_metal: np.ndarray
    glove_metal_mat: int
    # Boots
    boot_leather: np.ndarray
    boot_strap: np.ndarray
    boot_cuff: np.ndarray
    boot_metal: np.ndarray
    boot_metal_mat: int


_SPECS: dict[str, _OutfitSpec] = {
    "nomad": _OutfitSpec(
        name="nomad",
        head_style="nomad_goggles",
        head_main=RAMP_NOMAD_CREAM,
        head_cowl=RAMP_NOMAD_CREAM,
        head_accent=RAMP_NOMAD_TAN,
        head_metal=RAMP_BRONZE,
        torso_style="nomad",
        tunic_ramp=RAMP_NOMAD_TAN,
        skirt_outer=RAMP_NOMAD_TAN,
        skirt_center=RAMP_NOMAD_CREAM,
        sash_ramp=RAMP_NOMAD_CRIMSON,
        leather_ramp=RAMP_NOMAD_LEATHER,
        metal_ramp=RAMP_IRON_STEEL,
        metal_mat=MAT_STEEL,
        pauldron_mat=MAT_STEEL,
        pauldron_ramp=RAMP_IRON_STEEL,
        has_cape=False,
        trouser_ramp=RAMP_NOMAD_TROUSER,
        leg_wrap_ramp=RAMP_NOMAD_LEATHER,
        leg_wrap_accent=None,
        glove_leather=RAMP_NOMAD_LEATHER,
        glove_strap=RAMP_NOMAD_TAN,
        glove_metal=RAMP_IRON_STEEL,
        glove_metal_mat=MAT_STEEL,
        boot_leather=RAMP_NOMAD_LEATHER,
        boot_strap=RAMP_NOMAD_TAN,
        boot_cuff=RAMP_NOMAD_CREAM,
        boot_metal=RAMP_BRONZE,
        boot_metal_mat=MAT_GOLD,
    ),
    "stalker": _OutfitSpec(
        name="stalker",
        head_style="stalker_hood",
        head_main=RAMP_STALKER_HOOD,
        head_cowl=RAMP_STALKER_HOOD,
        head_accent=RAMP_STALKER_LEATHER,
        head_metal=RAMP_IRON_STEEL,
        torso_style="stalker",
        tunic_ramp=RAMP_STALKER_TUNIC,
        skirt_outer=RAMP_STALKER_TUNIC,
        skirt_center=RAMP_STALKER_CRIMSON,
        sash_ramp=RAMP_STALKER_CRIMSON,
        leather_ramp=RAMP_STALKER_LEATHER,
        metal_ramp=RAMP_IRON_STEEL,
        metal_mat=MAT_STEEL,
        pauldron_mat=MAT_LEATHER,
        pauldron_ramp=RAMP_STALKER_LEATHER,
        has_cape=False,
        trouser_ramp=RAMP_STALKER_TROUSER,
        leg_wrap_ramp=RAMP_STALKER_LEATHER,
        leg_wrap_accent=None,
        glove_leather=RAMP_STALKER_LEATHER,
        glove_strap=RAMP_STALKER_HOOD,
        glove_metal=RAMP_IRON_STEEL,
        glove_metal_mat=MAT_STEEL,
        boot_leather=RAMP_STALKER_LEATHER,
        boot_strap=RAMP_STALKER_TUNIC,
        boot_cuff=RAMP_STALKER_LEATHER,
        boot_metal=RAMP_IRON_STEEL,
        boot_metal_mat=MAT_STEEL,
    ),
    "raider": _OutfitSpec(
        name="raider",
        head_style="raider_crown",
        head_main=RAMP_RAIDER_CRIMSON,
        head_cowl=RAMP_RAIDER_CRIMSON,
        head_accent=RAMP_GOLD_TRIM,
        head_metal=RAMP_GOLD_TRIM,
        torso_style="raider",
        tunic_ramp=RAMP_RAIDER_LEATHER,
        skirt_outer=RAMP_RAIDER_CRIMSON,
        skirt_center=RAMP_RAIDER_WHITE,
        sash_ramp=RAMP_RAIDER_CRIMSON,
        leather_ramp=RAMP_RAIDER_LEATHER,
        metal_ramp=RAMP_GOLD_TRIM,
        metal_mat=MAT_GOLD,
        pauldron_mat=MAT_CLOTH,
        pauldron_ramp=RAMP_RAIDER_CRIMSON,
        has_cape=True,
        trouser_ramp=RAMP_RAIDER_SLATE,
        leg_wrap_ramp=RAMP_RAIDER_WHITE,
        leg_wrap_accent=RAMP_RAIDER_CRIMSON,
        glove_leather=RAMP_RAIDER_LEATHER,
        glove_strap=RAMP_RAIDER_CRIMSON,
        glove_metal=RAMP_GOLD_TRIM,
        glove_metal_mat=MAT_GOLD,
        boot_leather=RAMP_RAIDER_LEATHER,
        boot_strap=RAMP_RAIDER_CRIMSON,
        boot_cuff=RAMP_RAIDER_CRIMSON,
        boot_metal=RAMP_GOLD_TRIM,
        boot_metal_mat=MAT_GOLD,
    ),
}


# -----------------------------------------------------------------------------
# Shared Modular Slot Builders (Parameterized per Outfit & Male/Female Fit)
# -----------------------------------------------------------------------------


def _sculpt_face_veil(canvas: VoxelCanvas, cx: float, cy: float) -> None:
    """Dark charcoal cloth face veil covering nose & mouth (Z = 224..243.5), eyes open."""
    sl, x, y, z = canvas.bbox_slice(cx - 21.0, cx + 21.0, cy - 24.5, cy + 8.0, 223.5, 246.0)
    if sl is None:
        return
    dx = x - np.float32(cx)
    dy = y - np.float32(cy)
    ax = np.abs(dx)

    # Gentle cheek curve strictly below Hero V6 eyes (eyes sit around Z = 245..254)
    z_top = np.float32(243.6) - np.float32(0.018) * (ax * ax)
    d_wrap = sd_ellipsoid(dx, dy, z, 0.0, -4.5, 234.0, 17.6, 16.4, 12.2)
    d_nose = sd_rotated_ellipsoid(dx, dy, z, 0.0, -17.6, 237.4, 8.2, 4.8, 7.2, rot=(10.0, 0.0, 0.0))
    d_mask = smin(d_wrap, d_nose, 2.2)
    d_mask = smax(d_mask, z - z_top, 0.45)
    d_mask = smax(d_mask, np.float32(224.0) - z, 0.45)
    d_mask = smax(d_mask, dy - np.float32(3.5), 0.9)
    d_mask = d_mask - np.float32(0.38) * np.sin((z - np.float32(234.0)) * np.float32(0.95) + dx * np.float32(0.10))

    part_sl = canvas.part[sl]
    mat_sl = canvas.mat[sl]
    m = (
        (d_mask <= np.float32(0.0))
        & (mat_sl != np.uint8(MAT_EYE))
        & (part_sl != np.uint8(PART_EYE))
        & (part_sl != np.uint8(PART_BROW))
    )
    if not np.any(m):
        return

    ix, iy, iz = np.where(m)
    px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
    wn = _weave_noise(px, py, pz, seed=13.7)
    fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(234.0)) * np.float32(0.95) + px * np.float32(0.10))
    front = np.clip((-py - np.float32(10.0)) * np.float32(1.0 / 10.0), np.float32(0.0), np.float32(1.0))
    tone = np.float32(0.18) + np.float32(0.32) * fold + np.float32(0.28) * front + np.float32(0.18) * wn

    canvas.occ[sl][m] = True
    canvas.mat[sl][m] = np.uint8(MAT_CLOTH)
    canvas.part[sl][m] = np.uint8(PART_HAT)
    canvas.rgb[sl][m] = _sample_ramp(RAMP_VEIL_DARK, tone)


def _equip_desert_head(canvas: VoxelCanvas, rig: dict, spec: _OutfitSpec, sex: str | None = None) -> None:
    """Sculpt outfit-specific desert headgear (Nomad goggles+keffiyeh, Stalker hood, Raider war-crown)."""
    _ = _resolve_sex(rig, sex)
    cx, cy, cz = _head_center(rig)

    if spec.head_style == "nomad_goggles":
        # ------------------------------------------------------------------
        # Sand Nomad (Hoodless): Layered Sand/Tan Keffiyeh Face+Neck Wrap,
        # Low Woven Brow Headband & Brass-Rimmed Desert Goggles (Hair Visible!)
        # ------------------------------------------------------------------
        # 1. Sand/tan keffiyeh lower-face covering (chin, mouth, nose; Z = 224..243.8, eyes clear)
        sl_f, xf, yf, zf = canvas.bbox_slice(cx - 22.5, cx + 22.5, cy - 25.0, cy + 16.0, 223.5, 246.0)
        if sl_f is not None:
            dx = xf - np.float32(cx)
            dy = yf - np.float32(cy)
            ax = np.abs(dx)
            z_top = np.float32(243.8) - np.float32(0.017) * (ax * ax)
            d_wrap = sd_ellipsoid(dx, dy, zf, 0.0, -3.2, 234.0, 18.8, 17.6, 12.6)
            d_nose = sd_rotated_ellipsoid(dx, dy, zf, 0.0, -18.0, 237.6, 8.6, 5.2, 7.4, rot=(10.0, 0.0, 0.0))
            d_kf = smin(d_wrap, d_nose, 2.4)
            d_kf = smax(d_kf, zf - z_top, 0.45)
            d_kf = smax(d_kf, np.float32(224.0) - zf, 0.45)
            d_kf = smax(d_kf, dy - np.float32(14.5), 1.0)
            wr_f = np.float32(0.58) * np.sin((zf - np.float32(233.0)) * np.float32(0.95) + dx * np.float32(0.11))
            d_kf = d_kf - wr_f

            part_sl = canvas.part[sl_f]
            mat_sl = canvas.mat[sl_f]
            m_kf = (
                (d_kf <= np.float32(0.0))
                & (mat_sl != np.uint8(MAT_EYE))
                & (part_sl != np.uint8(PART_EYE))
                & (part_sl != np.uint8(PART_BROW))
            )
            if np.any(m_kf):
                ix, iy, iz = np.where(m_kf)
                px, py, pz = xf[ix, 0, 0], yf[0, iy, 0], zf[0, 0, iz]
                wn = _weave_noise(px, py, pz, seed=14.9)
                fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(233.0)) * np.float32(0.95) + (px - np.float32(cx)) * np.float32(0.11))
                front = np.clip((-py - np.float32(6.0)) * np.float32(1.0 / 16.0), np.float32(0.0), np.float32(1.0))
                tone = np.float32(0.24) + np.float32(0.36) * fold + np.float32(0.24) * front + np.float32(0.16) * wn
                canvas.occ[sl_f][m_kf] = True
                canvas.mat[sl_f][m_kf] = np.uint8(MAT_CLOTH)
                canvas.part[sl_f][m_kf] = np.uint8(PART_HAT)
                canvas.rgb[sl_f][m_kf] = _sample_ramp(spec.head_cowl, tone)

        # 2. Thick layered sand/tan keffiyeh neck scarf & V-draped chest/back shawl (Z = 188..233)
        sl_c, xc, yc, zc = canvas.bbox_slice(cx - 34.0, cx + 34.0, cy - 26.0, cy + 28.0, 186.0, 235.0)
        if sl_c is not None:
            dx = xc - np.float32(cx)
            dy = yc - np.float32(cy)
            d_c1 = sd_ellipsoid(dx, dy, zc, 0.0, -1.8, 224.5, 22.8, 18.4, 6.8)
            d_c2 = sd_rotated_ellipsoid(dx, dy, zc, 0.0, -3.5, 216.0, 27.6, 20.0, 7.2, rot=(10.0, 0.0, 0.0))
            d_c3 = sd_rotated_ellipsoid(dx, dy, zc, 0.0, -7.8, 206.5, 22.6, 14.8, 7.8, rot=(16.0, 0.0, 0.0))
            d_vbib = sd_tapered_capsule(dx, dy, zc, 0.0, -16.8, 210.0, 0.0, -19.8, 189.5, 11.4, 3.2)
            d_back_shawl = sd_tapered_capsule(dx, dy, zc, 0.0, 14.5, 220.0, 0.0, 18.8, 194.0, 17.5, 6.2)

            d_cowl = smin(d_c1, smin(d_c2, smin(d_c3, d_vbib, 2.2), 2.4), 2.2)
            d_cowl = smin(d_cowl, d_back_shawl, 2.6)
            wr = np.float32(1.05) * np.sin((zc - np.float32(212.0)) * np.float32(0.84) + np.abs(dx) * np.float32(0.16))
            d_cowl = smax(d_cowl - wr, np.maximum(np.float32(187.5) - zc, zc - np.float32(231.0)), 0.45)

            m_cowl = d_cowl <= np.float32(0.0)
            if np.any(m_cowl):
                ix, iy, iz = np.where(m_cowl)
                px, py, pz = xc[ix, 0, 0], yc[0, iy, 0], zc[0, 0, iz]
                wn = _weave_noise(px, py, pz, seed=39.6)
                fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(212.0)) * np.float32(0.84) + np.abs(px - np.float32(cx)) * np.float32(0.16))
                front = np.clip((-py - np.float32(2.0)) * np.float32(1.0 / 20.0), np.float32(0.0), np.float32(1.0))
                tone = np.float32(0.24) + np.float32(0.38) * fold + np.float32(0.24) * front + np.float32(0.14) * wn
                col = _sample_ramp(spec.head_cowl, tone)
                is_trim = (pz < np.float32(196.0)) & (d_cowl[ix, iy, iz] > np.float32(-1.6))
                if np.any(is_trim):
                    col[is_trim] = _sample_ramp(spec.head_accent, np.float32(0.38) + np.float32(0.28) * wn[is_trim])
                canvas.occ[sl_c][ix, iy, iz] = True
                canvas.mat[sl_c][ix, iy, iz] = np.uint8(MAT_CLOTH)
                canvas.part[sl_c][ix, iy, iz] = np.uint8(PART_HAT)
                canvas.rgb[sl_c][ix, iy, iz] = col

        # 3. Low Woven Tan/Brown Forehead Headband + Brass-Rimmed Desert Goggles (Hair Untouched Above!)
        sl_g, xg, yg, zg = canvas.bbox_slice(cx - 28.0, cx + 28.0, cy - 31.0, cy + 28.0, 255.0, 274.0)
        if sl_g is not None:
            dx = xg - np.float32(cx)
            dy = yg - np.float32(cy)
            # Gentle rearward tilt matching brow-to-occiput wrap line
            z_band_c = np.float32(262.4) - np.float32(0.07) * (dy + np.float32(10.0))
            rho_b = np.sqrt((dx / np.float32(21.6)) ** 2 + ((dy - np.float32(0.8)) / np.float32(22.4)) ** 2)
            d_ring = np.abs(rho_b - np.float32(1.0)) * np.float32(21.6) - np.float32(2.4)
            band_fold = np.float32(0.35) * np.sin((zg - z_band_c) * np.float32(1.4) + dx * np.float32(0.12))
            d_band = smax(d_ring - band_fold, np.abs(zg - z_band_c) - np.float32(4.1), 0.35)

            # Dark leather goggle strap running cleanly along center of the headband
            d_strap = smax(
                np.abs(rho_b - np.float32(1.03)) * np.float32(21.6) - np.float32(1.6),
                np.abs(zg - z_band_c) - np.float32(1.65),
                0.25,
            )

            # Pair of circular brass-rimmed desert goggles resting on the forehead (x = +-8.0, z ~ 263.4)
            d_rims = np.full_like(d_band, np.float32(1e4))
            d_lenses = np.full_like(d_band, np.float32(1e4))
            for sx in (-1.0, 1.0):
                gx = sx * 8.0
                gy = -22.2
                gz_c = 263.6
                # Angled cylindrical goggle cup following forehead curvature
                lx = (dx - np.float32(gx)) * np.float32(0.95) - (dy - np.float32(gy)) * np.float32(sx * 0.30)
                ly = (dx - np.float32(gx)) * np.float32(sx * 0.30) + (dy - np.float32(gy)) * np.float32(0.95)
                lz = zg - np.float32(gz_c)
                r_cup = np.sqrt(lx * lx + lz * lz)

                d_cup_out = np.maximum(r_cup - np.float32(5.2), np.abs(ly + np.float32(1.6)) - np.float32(2.9))
                d_cup_in = np.maximum(r_cup - np.float32(3.55), ly + np.float32(2.6))
                d_rim = smax(d_cup_out, -d_cup_in, 0.25)
                d_rims = np.minimum(d_rims, d_rim)

                d_lens = np.maximum(r_cup - np.float32(3.85), np.abs(ly + np.float32(2.1)) - np.float32(1.1))
                d_lenses = np.minimum(d_lenses, d_lens)

            # Central brass/leather nose bridge connecting the two goggle cups
            d_bridge = sd_rounded_box(dx, dy, zg, 0.0, -24.2, 263.8, 3.6, 1.8, 1.7, r=0.5)

            part_sl = canvas.part[sl_g]
            mat_sl = canvas.mat[sl_g]
            prot = (mat_sl == np.uint8(MAT_EYE)) | (part_sl == np.uint8(PART_EYE)) | (part_sl == np.uint8(PART_BROW))

            m_band = (d_band <= np.float32(0.0)) & (~prot)
            if np.any(m_band):
                ix, iy, iz = np.where(m_band)
                px, py, pz = xg[ix, 0, 0], yg[0, iy, 0], zg[0, 0, iz]
                wn = _weave_noise(px, py, pz, seed=18.4)
                fold = np.float32(0.5) + np.float32(0.5) * np.sin(pz * np.float32(1.4) + px * np.float32(0.12))
                tone = np.float32(0.26) + np.float32(0.34) * fold + np.float32(0.22) * wn
                canvas.occ[sl_g][m_band] = True
                canvas.mat[sl_g][m_band] = np.uint8(MAT_CLOTH)
                canvas.part[sl_g][m_band] = np.uint8(PART_HAT)
                canvas.rgb[sl_g][m_band] = _sample_ramp(spec.head_accent, tone)

            m_strap = (d_strap <= np.float32(0.0)) & (~prot)
            if np.any(m_strap):
                ix, iy, iz = np.where(m_strap)
                px, py, pz = xg[ix, 0, 0], yg[0, iy, 0], zg[0, 0, iz]
                wn = _weave_noise(px, py, pz, seed=20.2)
                canvas.occ[sl_g][m_strap] = True
                canvas.mat[sl_g][m_strap] = np.uint8(MAT_LEATHER)
                canvas.part[sl_g][m_strap] = np.uint8(PART_HAT)
                canvas.rgb[sl_g][m_strap] = _sample_ramp(spec.leather_ramp, np.float32(0.32) + np.float32(0.28) * wn)

            m_lens = (d_lenses <= np.float32(0.0)) & (~prot)
            if np.any(m_lens):
                ix, iy, iz = np.where(m_lens)
                px, pz = xg[ix, 0, 0], zg[0, 0, iz]
                # Crisp diagonal glass glint across each tinted desert lens
                glint = np.exp(-((((np.abs(px - np.float32(cx)) - np.float32(7.4)) + (pz - np.float32(264.6))) * np.float32(0.65)) ** 2))
                tone = np.clip(np.float32(0.26) + np.float32(0.66) * glint, np.float32(0.10), np.float32(1.0))
                canvas.occ[sl_g][m_lens] = True
                canvas.mat[sl_g][m_lens] = np.uint8(MAT_STEEL)
                canvas.part[sl_g][m_lens] = np.uint8(PART_HAT)
                canvas.rgb[sl_g][m_lens] = _sample_ramp(RAMP_GOGGLE_LENS, tone)

            m_rim = (np.minimum(d_rims, d_bridge) <= np.float32(0.0)) & (~prot)
            if np.any(m_rim):
                ix, iy, iz = np.where(m_rim)
                px, pz = xg[ix, 0, 0], zg[0, 0, iz]
                sheen = np.clip(np.float32(0.64) + np.float32(0.26) * np.sin((px + pz) * np.float32(0.35)), np.float32(0.35), np.float32(1.0))
                canvas.occ[sl_g][m_rim] = True
                canvas.mat[sl_g][m_rim] = np.uint8(MAT_GOLD)
                canvas.part[sl_g][m_rim] = np.uint8(PART_HAT)
                canvas.rgb[sl_g][m_rim] = _sample_ramp(spec.head_metal, sheen)
        return

    if spec.head_style == "raider_crown":
        # ------------------------------------------------------------------
        # Sun Raider: Sleek Form-Fitting Crimson Headcloth + Ornate Bronze/Gold
        # Desert War-Crown Circlet w/ Ruby Sun Emblem + Dark Veil + Trailing Neck-Cloth
        # ------------------------------------------------------------------
        _tuck_hair_for_desert_headgear(canvas, cx, cy, mode="headwrap")
        _sculpt_face_veil(canvas, cx, cy)

        # 1. Sleek form-fitting crimson wrapped headcloth (close to skull, Z_top ~ 281, NOT puffy!)
        sl, x, y, z = canvas.bbox_slice(cx - 28.0, cx + 28.0, cy - 30.0, cy + 28.0, 244.0, 286.0)
        if sl is not None:
            dx = x - np.float32(cx)
            dy = y - np.float32(cy)
            phi = np.arctan2(dx, -dy)

            # Tight cranial skull-wrap following Hero V6 head contour (+1.6..2.2v cloth thickness)
            d_skull_wrap = sd_ellipsoid(dx, dy, z, 0.0, 1.2, 260.2, 21.8, 22.6, 20.6)
            # Subtle woven wrap folds (low-profile, sleek!)
            w_fold = np.float32(0.45) * np.sin((z - np.float32(256.0)) * np.float32(0.85) + phi * np.float32(2.0))
            d_headcloth = d_skull_wrap - w_fold

            # Crisp open eye-window cutout strictly above face veil & below gold brow-circlet
            d_eye_cut = sd_rounded_box(dx, dy, z, 0.0, -18.5, 249.8, 16.0, 12.2, 7.2, r=2.5)
            d_headcloth = smax(d_headcloth, -d_eye_cut, 0.65)
            d_headcloth = smax(d_headcloth, np.maximum(np.float32(244.5) - z, z - np.float32(282.0)), 0.45)

            # 2. Sculpted ornate bronze/gold desert war-crown brow-circlet (Z = 259..274)
            z_circ_c = np.float32(263.8) - np.float32(0.05) * (dy + np.float32(10.0))
            rho_c = np.sqrt((dx / np.float32(22.2)) ** 2 + ((dy - np.float32(0.9)) / np.float32(22.9)) ** 2)
            # Stepped/beveled gold circlet band wrapping 360 deg around brow & temples
            front_w = np.clip((-dy - np.float32(6.0)) * np.float32(1.0 / 18.0), np.float32(0.0), np.float32(1.0))
            circ_half_h = np.float32(3.2) + np.float32(1.3) * front_w
            d_circ = smax(
                np.abs(rho_c - np.float32(1.02)) * np.float32(22.2) - np.float32(1.85),
                np.abs(z - z_circ_c) - circ_half_h,
                0.25,
            )

            # Ornate central raised gold sun-emblem & swept crown peak over forehead
            d_sun_peak = sd_tapered_capsule(dx, dy, z, 0.0, -24.0, 261.0, 0.0, -23.0, 273.5, 4.6, 1.5)
            d_sun_wing_l = sd_tapered_capsule(dx, dy, z, 0.0, -24.2, 266.2, 10.5, -21.2, 269.6, 2.8, 1.3)
            d_sun_wing_r = sd_tapered_capsule(dx, dy, z, 0.0, -24.2, 266.2, -10.5, -21.2, 269.6, 2.8, 1.3)
            d_sun_disc = sd_ellipsoid(dx, dy, z, 0.0, -24.8, 265.2, 4.6, 2.2, 4.6)
            d_crown = smin(d_circ, smin(d_sun_disc, np.minimum(d_sun_peak, np.minimum(d_sun_wing_l, d_sun_wing_r)), 0.9), 0.9)

            # Central faceted ruby gem set into the gold sun emblem
            d_ruby = sd_ellipsoid(dx, dy, z, 0.0, -26.4, 265.2, 2.2, 1.5, 2.6)

            part_sl = canvas.part[sl]
            mat_sl = canvas.mat[sl]
            prot = (mat_sl == np.uint8(MAT_EYE)) | (part_sl == np.uint8(PART_EYE)) | (part_sl == np.uint8(PART_BROW))

            m_cloth = (d_headcloth <= np.float32(0.0)) & (~prot)
            if np.any(m_cloth):
                ix, iy, iz = np.where(m_cloth)
                px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
                p_phi = np.arctan2(px - np.float32(cx), -(py - np.float32(cy)))
                wn = _weave_noise(px, py, pz, seed=21.7)
                fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(256.0)) * np.float32(0.85) + p_phi * np.float32(2.0))
                top_l = np.clip((pz - np.float32(248.0)) * np.float32(1.0 / 32.0), np.float32(0.0), np.float32(1.0))
                tone = np.float32(0.24) + np.float32(0.36) * top_l + np.float32(0.24) * fold + np.float32(0.16) * wn
                canvas.occ[sl][m_cloth] = True
                canvas.mat[sl][m_cloth] = np.uint8(MAT_CLOTH)
                canvas.part[sl][m_cloth] = np.uint8(PART_HAT)
                canvas.rgb[sl][m_cloth] = _sample_ramp(spec.head_main, tone)

            m_crown = (d_crown <= np.float32(0.0)) & (~prot)
            if np.any(m_crown):
                ix, iy, iz = np.where(m_crown)
                px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
                # Subtle gilded filigree wave + metallic specular sheen
                filigree = np.float32(0.14) * np.sin((px - np.float32(cx)) * np.float32(0.75) + pz * np.float32(0.45))
                sheen = np.clip(np.float32(0.68) + filigree + np.float32(0.16) * np.clip((-py) * np.float32(0.04), np.float32(-0.2), np.float32(1.0)), np.float32(0.35), np.float32(1.0))
                canvas.occ[sl][m_crown] = True
                canvas.mat[sl][m_crown] = np.uint8(MAT_GOLD)
                canvas.part[sl][m_crown] = np.uint8(PART_HAT)
                canvas.rgb[sl][m_crown] = _sample_ramp(spec.head_metal, sheen)

            m_ruby = (d_ruby <= np.float32(0.0)) & (~prot)
            if np.any(m_ruby):
                ix, iy, iz = np.where(m_ruby)
                pz = z[0, 0, iz]
                r_hi = np.clip(np.float32(0.55) + np.float32(0.35) * ((pz - np.float32(263.5)) * np.float32(0.28)), np.float32(0.25), np.float32(1.0))
                canvas.occ[sl][m_ruby] = True
                canvas.mat[sl][m_ruby] = np.uint8(MAT_GOLD)
                canvas.part[sl][m_ruby] = np.uint8(PART_HAT)
                canvas.rgb[sl][m_ruby] = _sample_ramp(RAMP_RUBY_GEM, r_hi)

        # 3. Draped crimson & gold-trimmed neck-cloth trailing down the back of the neck into the mantle
        sl_s, xs, ys, zs = canvas.bbox_slice(cx - 28.0, cx + 28.0, cy - 24.0, cy + 30.0, 192.0, 252.0)
        if sl_s is not None:
            dx = xs - np.float32(cx)
            dy = ys - np.float32(cy)
            # Snug wrapped crimson neck collar (Z = 208..233)
            d_n1 = sd_ellipsoid(dx, dy, zs, 0.0, -1.8, 224.5, 20.6, 17.8, 6.8)
            d_n2 = sd_rotated_ellipsoid(dx, dy, zs, 0.0, -3.2, 215.5, 23.2, 18.8, 7.2, rot=(10.0, 0.0, 0.0))
            # Flowing rear neck-cloth veil trailing from back of headwrap (Z = 248) cleanly into mantle (Z = 194)
            d_trail = sd_elliptic_capsule(dx, dy, zs, 0.0, 15.5, 248.0, 0.0, 21.5, 196.0, 18.5, 5.2, 23.0, 5.8)
            d_sc = smin(smin(d_n1, d_n2, 2.2), d_trail, 2.6)
            wr = np.float32(0.85) * np.sin((zs - np.float32(214.0)) * np.float32(0.88) + dx * np.float32(0.14))
            d_sc = smax(d_sc - wr, np.maximum(np.float32(194.0) - zs, zs - np.float32(249.0)), 0.45)

            part_sl = canvas.part[sl_s]
            m_sc = (
                (d_sc <= np.float32(0.0))
                & (part_sl != np.uint8(PART_EYE))
                & (part_sl != np.uint8(PART_BROW))
                & (~((part_sl == np.uint8(PART_HAT)) & (dy < np.float32(-8.0)) & (zs >= np.float32(226.0))))
            )
            if np.any(m_sc):
                ix, iy, iz = np.where(m_sc)
                px, py, pz = xs[ix, 0, 0], ys[0, iy, 0], zs[0, 0, iz]
                wn = _weave_noise(px, py, pz, seed=29.4)
                fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(214.0)) * np.float32(0.88) + (px - np.float32(cx)) * np.float32(0.14))
                front = np.clip((-py - np.float32(2.0)) * np.float32(1.0 / 22.0), np.float32(0.0), np.float32(1.0))
                tone = np.float32(0.24) + np.float32(0.38) * fold + np.float32(0.22) * front + np.float32(0.16) * wn

                col = _sample_ramp(spec.head_cowl, tone)
                mat_arr = np.full(len(ix), np.uint8(MAT_CLOTH), dtype=np.uint8)
                # Crisp gold-embroidered trim along lower neck-cloth & rear veil hem
                is_gold_hem = ((pz <= np.float32(200.0)) & (py > np.float32(6.0))) | ((pz >= np.float32(208.0)) & (pz <= np.float32(211.5)) & (py < np.float32(4.0)))
                if np.any(is_gold_hem):
                    col[is_gold_hem] = _sample_ramp(RAMP_GOLD_TRIM, np.float32(0.70) + np.float32(0.18) * wn[is_gold_hem])
                    mat_arr[is_gold_hem] = np.uint8(MAT_GOLD)

                canvas.occ[sl_s][ix, iy, iz] = True
                canvas.mat[sl_s][ix, iy, iz] = mat_arr
                canvas.part[sl_s][ix, iy, iz] = np.uint8(PART_HAT)
                canvas.rgb[sl_s][ix, iy, iz] = col
        return

    # ------------------------------------------------------------------
    # Figure 2 (Shadow Stalker): Natural Rounded Draped Desert Hood + Heavy Cowl
    # (Z_top ~ 286..288 — approved, untouched!)
    # ------------------------------------------------------------------
    _tuck_hair_for_desert_headgear(canvas, cx, cy, mode="hood")
    _sculpt_face_veil(canvas, cx, cy)
    sl_h, x, y, z = canvas.bbox_slice(cx - 36.0, cx + 36.0, cy - 34.0, cy + 38.0, 212.0, 293.0)
    if sl_h is not None:
        dx = x - np.float32(cx)
        dy = y - np.float32(cy)
        ax = np.abs(dx)

        # Rounded draped hood shell hugging cranium with natural cloth slack at back
        d_dome = sd_ellipsoid(dx, dy, z, 0.0, 2.0, 261.0, 24.2, 25.2, 23.2)
        # Soft draped upper fold sloping gently back (peaks cleanly around Z = 286..287)
        d_crown = sd_rotated_ellipsoid(dx, dy, z, 0.0, 5.2, 275.5, 19.6, 21.4, 11.4, rot=(-10.0, 0.0, 0.0))
        # Overhanging sun-shading front brow rim
        d_brow = sd_rotated_ellipsoid(dx, dy, z, 0.0, -14.5, 266.5, 19.5, 11.2, 7.6, rot=(14.0, 0.0, 0.0))
        # Lateral draped hood cheeks curving down into the shoulder cowl
        d_sides = sd_elliptic_capsule(ax, dy, z, 19.8, 1.5, 260.0, 22.8, 1.8, 224.0, 6.2, 18.2, 8.2, 18.6)
        # Soft bunched rear hood drape resting over upper back (no tall wizard tail!)
        d_rear = sd_elliptic_capsule(dx, dy, z, 0.0, 14.5, 268.0, 0.0, 20.5, 232.0, 16.5, 9.8, 21.5, 9.2)

        d_hood = smin(d_dome, d_crown, 4.2)
        d_hood = smin(d_hood, d_brow, 3.4)
        d_hood = smin(d_hood, d_sides, 3.6)
        d_hood = smin(d_hood, d_rear, 4.0)

        # Layered cloth folds across hood crown & sides
        h_fold = np.float32(0.85) * np.sin(dy * np.float32(0.28) + ax * np.float32(0.20) - z * np.float32(0.18))
        d_hood = d_hood - h_fold * _smoothstep(222.0, 252.0, z)

        # Shadowed arched face-opening cavity framing eyes & dark face veil cleanly
        arch_drop = np.float32(0.036) * (ax * ax)
        d_face_open = sd_ellipsoid(dx, dy, z, 0.0, -17.8, 245.5, 15.8, 14.2, 14.8)
        d_eye_corr = sd_rotated_ellipsoid(dx, dy, z, 0.0, -23.5, 246.2, 14.8, 10.8, 11.2, rot=(5.0, 0.0, 0.0))
        d_cut = smin(d_face_open, d_eye_corr, 2.2)
        d_cut = smax(d_cut, z - (np.float32(257.6) - arch_drop), 1.1)
        d_cut = smax(d_cut, dy + np.float32(4.5), 1.2)

        d_hood = smax(d_hood, -d_cut, 0.85)
        d_hood = smax(d_hood, np.maximum(np.float32(214.0) - z, z - np.float32(288.5)), 0.45)

        part_sl = canvas.part[sl_h]
        mat_sl = canvas.mat[sl_h]
        m_hood = (
            (d_hood <= np.float32(0.0))
            & (mat_sl != np.uint8(MAT_EYE))
            & (part_sl != np.uint8(PART_EYE))
            & (part_sl != np.uint8(PART_BROW))
            & (~((part_sl == np.uint8(PART_HEAD)) & (dy < np.float32(-11.0)) & (ax < np.float32(15.2)) & (z < np.float32(254.5))))
            & (~((part_sl == np.uint8(PART_HAT)) & (dy < np.float32(-10.0)) & (z < np.float32(244.0))))
        )
        if np.any(m_hood):
            ix, iy, iz = np.where(m_hood)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=31.2)
            f_s = np.float32(0.5) + np.float32(0.5) * np.sin((py - np.float32(cy)) * np.float32(0.28) + np.abs(px - np.float32(cx)) * np.float32(0.20) - pz * np.float32(0.18))
            top_l = np.clip((pz - np.float32(236.0)) * np.float32(1.0 / 50.0), np.float32(0.0), np.float32(1.0))
            in_recess = ((py < np.float32(cy - 13.0)) & (pz < np.float32(257.5)) & (np.abs(px - np.float32(cx)) < np.float32(16.8))).astype(np.float32)
            tone = np.float32(0.24) + np.float32(0.38) * top_l + np.float32(0.22) * f_s + np.float32(0.16) * wn - np.float32(0.38) * in_recess

            canvas.occ[sl_h][m_hood] = True
            canvas.mat[sl_h][m_hood] = np.uint8(MAT_CLOTH)
            canvas.part[sl_h][m_hood] = np.uint8(PART_HAT)
            canvas.rgb[sl_h][m_hood] = _sample_ramp(spec.head_main, tone)

    # Thick Layered Draped Keffiyeh Scarf / Heavy Cowl (Z = 186..234)
    # Front V-draped chest scarf + rear shawl fold matching Figures 1 & 2 turnarounds
    sl_c, xc, yc, zc = canvas.bbox_slice(cx - 34.0, cx + 34.0, cy - 26.0, cy + 28.0, 185.0, 235.0)
    if sl_c is not None:
        dx = xc - np.float32(cx)
        dy = yc - np.float32(cy)

        d_c1 = sd_ellipsoid(dx, dy, zc, 0.0, -1.8, 224.5, 22.8, 18.2, 6.6)
        d_c2 = sd_rotated_ellipsoid(dx, dy, zc, 0.0, -3.5, 216.0, 27.8, 20.2, 7.2, rot=(10.0, 0.0, 0.0))
        d_c3 = sd_rotated_ellipsoid(dx, dy, zc, 0.0, -7.8, 206.5, 22.8, 14.8, 7.8, rot=(16.0, 0.0, 0.0))
        # Iconic V-draped front keffiyeh point resting over sternum
        d_vbib = sd_tapered_capsule(dx, dy, zc, 0.0, -16.8, 210.0, 0.0, -19.8, 189.5, 11.4, 3.2)
        # Rear V-draped cowl shawl over upper shoulder blades (visible in back turnaround)
        d_back_shawl = sd_tapered_capsule(dx, dy, zc, 0.0, 14.5, 220.0, 0.0, 18.8, 194.0, 17.5, 6.2)

        d_cowl = smin(d_c1, smin(d_c2, smin(d_c3, d_vbib, 2.2), 2.4), 2.2)
        d_cowl = smin(d_cowl, d_back_shawl, 2.6)

        wr = np.float32(1.05) * np.sin((zc - np.float32(212.0)) * np.float32(0.84) + np.abs(dx) * np.float32(0.16))
        d_cowl = d_cowl - wr
        d_cowl = smax(d_cowl, np.maximum(np.float32(187.5) - zc, zc - np.float32(230.5)), 0.45)

        m_cowl = d_cowl <= np.float32(0.0)
        if np.any(m_cowl):
            ix, iy, iz = np.where(m_cowl)
            px, py, pz = xc[ix, 0, 0], yc[0, iy, 0], zc[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=39.6)
            fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(212.0)) * np.float32(0.84) + np.abs(px - np.float32(cx)) * np.float32(0.16))
            front = np.clip((-py - np.float32(2.0)) * np.float32(1.0 / 20.0), np.float32(0.0), np.float32(1.0))
            tone = np.float32(0.22) + np.float32(0.38) * fold + np.float32(0.24) * front + np.float32(0.16) * wn

            col = _sample_ramp(spec.head_cowl, tone)
            # Subtle warm-brown/tan stitched trim along lower cowl hem (especially crisp on Stalker & Nomad)
            is_trim = (pz < np.float32(196.0)) & (d_cowl[ix, iy, iz] > np.float32(-1.6))
            if np.any(is_trim):
                col[is_trim] = _sample_ramp(spec.head_accent, np.float32(0.38) + np.float32(0.28) * wn[is_trim])

            canvas.occ[sl_c][ix, iy, iz] = True
            canvas.mat[sl_c][ix, iy, iz] = np.uint8(MAT_CLOTH)
            canvas.part[sl_c][ix, iy, iz] = np.uint8(PART_HAT)
            canvas.rgb[sl_c][ix, iy, iz] = col


def _equip_desert_legs(canvas: VoxelCanvas, rig: dict, spec: _OutfitSpec, sex: str | None = None) -> None:
    """Sculpt relaxed desert trousers (Z = 42..154) strictly on arm-free `d_core`."""
    sl_core, d_core = rig.get("sl_core"), rig.get("d_core")
    if sl_core is None or d_core is None:
        raise ValueError("rig must contain 'sl_core' and 'd_core'")

    is_fem = _resolve_sex(rig, sex) == "female"
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]
    sub, ux, uy, uz = _local_slice(cx, cy, cz, -36.0, 36.0, -24.0, 24.0, 41.0, 155.0)
    if sub is None:
        return

    d_body = d_core[sub]
    ax = np.abs(ux)

    # Relaxed desert trousers with soft knee/calf billow over boot tops
    d_legs = np.full_like(d_body, np.float32(1e4))
    leg_scale = 0.94 if is_fem else 1.0
    for sx in (-1.0, 1.0):
        d_shin = sd_elliptic_capsule(
            ux, uy, uz,
            sx * 15.8, 1.2, 42.0,
            sx * 15.2, 0.6, 84.0,
            9.6 * leg_scale, 10.0 * leg_scale, 11.8 * leg_scale, 12.2 * leg_scale,
        )
        d_thigh = sd_elliptic_capsule(
            ux, uy, uz,
            sx * 15.2, 0.6, 84.0,
            sx * 13.6, 0.5, 136.0,
            11.8 * leg_scale, 12.2 * leg_scale, 14.4 * leg_scale, 15.2 * leg_scale,
        )
        d_billow = sd_ellipsoid(ux, uy, uz, sx * 15.5, 0.8, 72.0, 12.4 * leg_scale, 12.8 * leg_scale, 16.5)
        d_legs = np.minimum(d_legs, smin(smin(d_shin, d_thigh, 2.8), d_billow, 2.4))

    below_crotch = np.float32(1.0) - _smoothstep(114.0, 122.0, uz)
    inner_near = np.float32(1.0) - _smoothstep(2.0, 7.6, ax)
    t_off = np.float32(2.45) - np.float32(0.80) * below_crotch * inner_near

    d_tr = smin(d_body - t_off, d_legs, 2.0)
    d_pelvis = sd_rounded_box(ux, uy, uz, 0.0, -4.5, 137.0, 18.2, 12.0, 11.2, r=4.0)
    d_tr = smin(d_tr, d_pelvis, 2.2)

    # Diagonal cloth drapery folds + blousing right above boot cuff
    blouse = np.float32(1.15) * np.exp(-((uz - np.float32(66.0)) * np.float32(1.0 / 6.0)) ** 2)
    drape = np.float32(0.45) * np.sin(uz * np.float32(0.22) + ux * np.float32(0.14) - uy * np.float32(0.10))
    d_tr = d_tr - blouse + drape * _smoothstep(52.0, 74.0, uz)
    d_tr = smax(d_tr, np.maximum(np.float32(42.0) - uz, uz - np.float32(154.0)), 0.25)

    # Clean inner-leg daylight gap strictly below crotch
    gap_hw = np.float32(1.55) + np.float32(0.65) * (np.float32(1.0) - _smoothstep(106.0, 118.0, uz))
    d_gap = np.maximum(ax - gap_hw, uz - np.float32(118.0))
    d_tr = np.maximum(d_tr, np.minimum(-d_gap, d_body - np.float32(0.75)))

    g_sl = _global_slice(sl_core, sub)
    existing = canvas.part[g_sl]
    # Order independence: respect existing shirt/skirt or boots if equipped first
    mask = (d_tr <= np.float32(0.0)) & (existing != np.uint8(PART_SHIRT)) & (existing != np.uint8(PART_BOOTS))
    if not np.any(mask):
        return

    ix, iy, iz = np.where(mask)
    px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
    wn = _weave_noise(px, py, pz, seed=43.1)
    folds = np.float32(0.5) + np.float32(0.5) * np.sin(pz * np.float32(0.22) + px * np.float32(0.14) - py * np.float32(0.10))
    front = np.clip((-py - np.float32(2.0)) * np.float32(1.0 / 16.0), np.float32(0.0), np.float32(1.0))
    knee_sh = np.exp(-((pz - np.float32(82.0)) * np.float32(1.0 / 4.5)) ** 2) * np.float32(0.18)
    tone = np.float32(0.24) + np.float32(0.30) * front + np.float32(0.24) * folds + np.float32(0.20) * wn - knee_sh

    col = _sample_ramp(spec.trouser_ramp, tone)
    mat_arr = np.full(len(ix), np.uint8(MAT_CLOTH), dtype=np.uint8)

    # Knee/thigh wrap bands (Figure 3 crimson/cream wraps; Figures 1 & 2 leather knee straps)
    if spec.leg_wrap_ramp is not None:
        m_wrap = (pz >= np.float32(72.0)) & (pz <= np.float32(82.5))
        if np.any(m_wrap):
            w_stripe = np.sin((pz[m_wrap] - np.float32(72.0)) * np.float32(0.90))
            if spec.leg_wrap_accent is not None:
                is_acc = w_stripe > np.float32(0.25)
                w_col = _sample_ramp(spec.leg_wrap_ramp, np.float32(0.42) + np.float32(0.28) * wn[m_wrap])
                if np.any(is_acc):
                    w_col[is_acc] = _sample_ramp(spec.leg_wrap_accent, np.float32(0.45) + np.float32(0.28) * wn[m_wrap][is_acc])
                col[m_wrap] = w_col
            else:
                is_strap = (pz[m_wrap] >= np.float32(74.5)) & (pz[m_wrap] <= np.float32(79.5))
                if np.any(is_strap):
                    idx_s = np.where(m_wrap)[0][is_strap]
                    col[idx_s] = _sample_ramp(spec.leg_wrap_ramp, np.float32(0.32) + np.float32(0.26) * wn[idx_s])
                    mat_arr[idx_s] = np.uint8(MAT_LEATHER)

    canvas.occ[g_sl][ix, iy, iz] = True
    canvas.mat[g_sl][ix, iy, iz] = mat_arr
    canvas.part[g_sl][ix, iy, iz] = np.uint8(PART_PANTS)
    canvas.rgb[g_sl][ix, iy, iz] = col


def _equip_desert_boots(canvas: VoxelCanvas, rig: dict, spec: _OutfitSpec, sex: str | None = None) -> None:
    """Sculpt grounded wrapped/strapped desert shin-guard boots (flat soles strictly at Z = 0.0)."""
    sl_core, d_core = rig.get("sl_core"), rig.get("d_core")
    if sl_core is None or d_core is None:
        raise ValueError("rig must contain 'sl_core' and 'd_core'")

    is_fem = _resolve_sex(rig, sex) == "female"
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]
    sub, ux, uy, uz = _local_slice(cx, cy, cz, -36.0, 36.0, -28.0, 22.0, 0.0, 68.0)
    if sub is None:
        return

    g_sl = _global_slice(sl_core, sub)
    d_body = d_core[sub]
    sc = 0.94 if is_fem else 1.0

    d_sole_all = np.full_like(d_body, np.float32(1e4))
    d_boot_all = np.full_like(d_body, np.float32(1e4))
    d_strap_all = np.full_like(d_body, np.float32(1e4))
    d_cuff_all = np.full_like(d_body, np.float32(1e4))
    d_buckle_all = np.full_like(d_body, np.float32(1e4))

    for sx in (-1.0, 1.0):
        # 1. Grounded rugged sole strictly flat at Z = 0.0
        d_s_heel = sd_rounded_box(ux, uy, uz, sx * 16.4, 2.2, 2.8, 7.6 * sc, 8.0 * sc, 2.8, r=1.3)
        d_s_fore = sd_rounded_box(ux, uy, uz, sx * 16.6, -11.6, 2.5, 8.8 * sc, 11.4 * sc, 2.5, r=1.5)
        d_sole = np.maximum(smin(d_s_heel, d_s_fore, 1.8), -uz)
        d_sole_all = np.minimum(d_sole_all, d_sole)

        # 2. Boot vamp, instep, heel & armored shin-guard shaft (Z = 2..58)
        d_vamp = sd_ellipsoid(ux, uy, uz, sx * 16.6, -12.6, 6.2, 8.3 * sc, 10.6 * sc, 5.2)
        d_instep = sd_rotated_ellipsoid(ux, uy, uz, sx * 16.4, -2.5, 11.8, 7.5 * sc, 9.6 * sc, 6.2, rot=(-22.0, 0.0, 0.0))
        d_heel = sd_ellipsoid(ux, uy, uz, sx * 16.3, 4.2, 7.6, 7.1 * sc, 6.8 * sc, 6.6)
        d_foot = smin(d_vamp, smin(d_instep, d_heel, 2.2), 2.4)

        d_shaft = sd_elliptic_capsule(
            ux, uy, uz,
            sx * 16.2, 1.4, 14.0,
            sx * 15.6, 1.1, 57.5,
            8.0 * sc, 8.8 * sc, 10.4 * sc, 11.0 * sc,
        )
        # Front shin-guard plate ridge
        d_shin_guard = sd_rounded_box(ux, uy, uz, sx * 15.9, -7.8, 36.0, 5.8 * sc, 3.2, 17.5, r=2.0)
        d_boot_one = smin(d_foot, smin(d_shaft, d_shin_guard, 1.6), 2.0)
        d_boot_one = np.maximum(d_boot_one, np.maximum(-uz, uz - np.float32(58.0)))
        d_boot_all = np.minimum(d_boot_all, d_boot_one)

        # 3. Three chunky horizontal leather/cloth shin straps (Z = 20, 34, 48) + outer buckles
        for zs_b, rad_b in ((20.5, 9.5), (34.5, 10.3), (48.0, 11.1)):
            d_st = sd_elliptic_capsule(
                ux, uy, uz,
                sx * 16.0, 1.2, zs_b - 2.1,
                sx * 15.9, 1.2, zs_b + 2.1,
                rad_b * sc, (rad_b + 0.8) * sc, rad_b * sc, (rad_b + 0.8) * sc,
            )
            d_st = smax(d_st, np.maximum(np.float32(zs_b - 2.3) - uz, uz - np.float32(zs_b + 2.3)), 0.25)
            d_strap_all = np.minimum(d_strap_all, d_st)

            # Metallic outer-side & front shin buckle studs
            d_bk = sd_rounded_box(ux, uy, uz, sx * (16.0 + (rad_b + 0.4) * sc), -2.0, zs_b, 1.6, 2.4, 2.2, r=0.5)
            d_bk_f = sd_rounded_box(ux, uy, uz, sx * 15.9, -(rad_b + 0.2) * sc, zs_b, 2.2, 1.5, 2.0, r=0.5)
            d_buckle_all = np.minimum(d_buckle_all, np.minimum(d_bk, d_bk_f))

        # 4. Chunky upper knee/calf binding cuff (Z = 56..64)
        d_cuff = sd_elliptic_capsule(
            ux, uy, uz,
            sx * 15.6, 1.0, 56.5,
            sx * 15.5, 0.9, 63.5,
            11.4 * sc, 11.8 * sc, 11.8 * sc, 12.2 * sc,
        )
        d_cuff = smax(d_cuff, np.maximum(np.float32(56.0) - uz, uz - np.float32(64.0)), 0.30)
        d_cuff_all = np.minimum(d_cuff_all, d_cuff)

    m_sole = d_sole_all <= np.float32(0.0)
    m_boot = (d_boot_all <= np.float32(0.0)) & (~m_sole)
    m_strap = (d_strap_all <= np.float32(0.0)) & (~m_sole)
    m_cuff = d_cuff_all <= np.float32(0.0)
    m_buckle = d_buckle_all <= np.float32(0.0)

    if np.any(m_sole):
        ix, iy, iz = np.where(m_sole)
        pz = uz[0, 0, iz]
        t_s = np.clip(pz * np.float32(0.20), np.float32(0.0), np.float32(1.0))
        canvas.occ[g_sl][m_sole] = True
        canvas.mat[g_sl][m_sole] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_sole] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_sole] = _sample_ramp(RAMP_SOLE_DARK, t_s)

    if np.any(m_boot):
        ix, iy, iz = np.where(m_boot)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = _weave_noise(px, py, pz, seed=51.3)
        toe_hi = np.exp(-((py + np.float32(15.0)) * np.float32(1.0 / 6.0)) ** 2) * np.float32(0.28)
        h_g = np.clip((pz - np.float32(4.0)) * np.float32(1.0 / 52.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.24) + np.float32(0.28) * h_g + toe_hi + np.float32(0.22) * wn
        canvas.occ[g_sl][m_boot] = True
        canvas.mat[g_sl][m_boot] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_boot] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_boot] = _sample_ramp(spec.boot_leather, tone)

    if np.any(m_strap):
        ix, iy, iz = np.where(m_strap)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = _weave_noise(px, py, pz, seed=54.7)
        front = np.clip((-py) * np.float32(1.0 / 14.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.28) + np.float32(0.32) * front + np.float32(0.22) * wn
        canvas.occ[g_sl][m_strap] = True
        canvas.mat[g_sl][m_strap] = np.uint8(MAT_CLOTH if spec.name == "raider" else MAT_LEATHER)
        canvas.part[g_sl][m_strap] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_strap] = _sample_ramp(spec.boot_strap, tone)

    if np.any(m_cuff):
        ix, iy, iz = np.where(m_cuff)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = _weave_noise(px, py, pz, seed=57.2)
        fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(56.0)) * np.float32(1.1))
        tone = np.float32(0.28) + np.float32(0.32) * fold + np.float32(0.20) * wn
        canvas.occ[g_sl][m_cuff] = True
        canvas.mat[g_sl][m_cuff] = np.uint8(MAT_CLOTH if spec.name in ("nomad", "raider") else MAT_LEATHER)
        canvas.part[g_sl][m_cuff] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_cuff] = _sample_ramp(spec.boot_cuff, tone)

    if np.any(m_buckle):
        ix, iy, iz = np.where(m_buckle)
        px, pz = ux[ix, 0, 0], uz[0, 0, iz]
        sheen = np.clip(np.float32(0.62) + np.float32(0.25) * np.sin((px + pz) * np.float32(0.3)), np.float32(0.35), np.float32(1.0))
        canvas.occ[g_sl][m_buckle] = True
        canvas.mat[g_sl][m_buckle] = np.uint8(spec.boot_metal_mat)
        canvas.part[g_sl][m_buckle] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_buckle] = _sample_ramp(spec.boot_metal, sheen)


def _equip_desert_gloves(canvas: VoxelCanvas, rig: dict, spec: _OutfitSpec, sex: str | None = None) -> None:
    """Sculpt strapped/studded leather forearm bracers & articulated desert gloves on `d_arm_l`/`d_arm_r`."""
    _ = _resolve_sex(rig, sex)
    arm_entries = (
        (1.0, rig.get("sl_arm_l"), rig.get("d_arm_l")),
        (-1.0, rig.get("sl_arm_r"), rig.get("d_arm_r")),
    )

    for sx, sl_arm, d_arm in arm_entries:
        if sl_arm is None or d_arm is None:
            continue

        zs_arm = canvas.zs[sl_arm[2]]
        iz0 = int(np.searchsorted(zs_arm, 105.0, side="left"))
        iz1 = int(np.searchsorted(zs_arm, 162.0, side="right"))
        if iz0 >= iz1:
            continue

        g_sl = (sl_arm[0], sl_arm[1], slice(sl_arm[2].start + iz0, sl_arm[2].start + iz1))
        d_sub = d_arm[:, :, iz0:iz1]
        x = canvas.xs[g_sl[0], None, None]
        y = canvas.ys[None, g_sl[1], None]
        z = canvas.zs[None, None, g_sl[2]]
        ax = x * np.float32(sx)

        # 1. Articulated leather glove over hand & curled fist (Z = 106..131, slim +1.05..1.20v)
        finger_taper = np.clip((np.float32(118.5) - z) * np.float32(1.0 / 6.0), np.float32(0.0), np.float32(1.0))
        d_hand = smax(d_sub - (np.float32(1.20) - np.float32(0.20) * finger_taper), np.maximum(np.float32(106.0) - z, z - np.float32(131.5)), 0.25)

        # 2. Layered leather forearm bracer (Z = 130..159.5, +2.35..3.15v)
        t_br = np.clip((z - np.float32(130.0)) * np.float32(1.0 / 29.5), np.float32(0.0), np.float32(1.0))
        br_off = np.float32(2.35) + np.float32(0.80) * t_br
        d_bracer = smax(d_sub - br_off, np.maximum(np.float32(130.0) - z, z - np.float32(159.5)), 0.28)

        # 3. Raised strap / bronze-band rings along bracer (Z = 135, 145, 155)
        d_bands = np.full_like(d_sub, np.float32(1e4))
        for zb in (135.0, 145.0, 155.0):
            db = smax(d_sub - (br_off + np.float32(0.65)), np.maximum(np.float32(zb - 1.6) - z, z - np.float32(zb + 1.6)), 0.18)
            d_bands = np.minimum(d_bands, db)

        # 4. Outer-forearm armor plate / stud ridge on lateral arm face
        m_main = (np.minimum(d_hand, d_bracer) <= np.float32(0.0)) & (ax >= np.float32(30.0))
        m_bands = (d_bands <= np.float32(0.0)) & (ax >= np.float32(30.0))

        if np.any(m_main):
            ix, iy, iz = np.where(m_main)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            pax = px * np.float32(sx)
            wn = _weave_noise(px, py, pz, seed=63.0 + sx * 2.0)
            outer_w = np.clip((pax - np.float32(40.0)) * np.float32(1.0 / 12.0), np.float32(0.0), np.float32(1.0))
            is_hand = pz < np.float32(130.5)
            tone = np.float32(0.24) + np.float32(0.30) * outer_w + np.float32(0.22) * wn - np.where(is_hand, np.float32(0.08), np.float32(0.0))

            col = _sample_ramp(spec.glove_leather, tone)
            # Crisp knuckle guard band on back of hand (Z = 119..123, outer side)
            m_knuck = (pz >= np.float32(119.5)) & (pz <= np.float32(122.8)) & (pax >= np.float32(43.0))
            mat_arr = np.full(len(ix), np.uint8(MAT_LEATHER), dtype=np.uint8)
            if np.any(m_knuck):
                col[m_knuck] = _sample_ramp(spec.glove_metal, np.float32(0.66) + np.float32(0.18) * wn[m_knuck])
                mat_arr[m_knuck] = np.uint8(spec.glove_metal_mat)

            canvas.occ[g_sl][ix, iy, iz] = True
            canvas.mat[g_sl][ix, iy, iz] = mat_arr
            canvas.part[g_sl][ix, iy, iz] = np.uint8(PART_GLOVES)
            canvas.rgb[g_sl][ix, iy, iz] = col

        if np.any(m_bands):
            ix, iy, iz = np.where(m_bands)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            pax = px * np.float32(sx)
            wn = _weave_noise(px, py, pz, seed=67.5 + sx * 2.0)
            # Raider has gleaming bronze/gold bands; Nomad & Stalker have leather/cloth straps with outer metal studs
            if spec.name == "raider":
                sheen = np.clip(np.float32(0.58) + np.float32(0.30) * np.sin((pz + py) * np.float32(0.25)), np.float32(0.35), np.float32(1.0))
                b_col = _sample_ramp(spec.glove_metal, sheen)
                b_mat = np.full(len(ix), np.uint8(spec.glove_metal_mat), dtype=np.uint8)
            else:
                b_col = _sample_ramp(spec.glove_strap, np.float32(0.30) + np.float32(0.32) * wn)
                b_mat = np.full(len(ix), np.uint8(MAT_LEATHER), dtype=np.uint8)
                is_stud = (pax >= np.float32(48.0)) & (np.abs(py + np.float32(2.5)) <= np.float32(2.4))
                if np.any(is_stud):
                    b_col[is_stud] = _sample_ramp(spec.glove_metal, np.float32(0.72))
                    b_mat[is_stud] = np.uint8(spec.glove_metal_mat)

            canvas.occ[g_sl][ix, iy, iz] = True
            canvas.mat[g_sl][ix, iy, iz] = b_mat
            canvas.part[g_sl][ix, iy, iz] = np.uint8(PART_GLOVES)
            canvas.rgb[g_sl][ix, iy, iz] = b_col


def _equip_desert_torso(canvas: VoxelCanvas, rig: dict, spec: _OutfitSpec, sex: str | None = None) -> None:
    """Sculpt layered desert tunic/coat, cross-straps, pauldrons, sash, multi-pouch belt, skirt & optional cape."""
    sl_core, d_core = rig.get("sl_core"), rig.get("d_core")
    if sl_core is None or d_core is None:
        raise ValueError("rig must contain 'sl_core' and 'd_core'")

    is_fem = _resolve_sex(rig, sex) == "female"
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]

    # ------------------------------------------------------------------
    # A. Core Layered Tunic / Coat + Cross-Straps (d_core, Z = 146..225)
    # ------------------------------------------------------------------
    sub_t, ux, uy, uz = _local_slice(cx, cy, cz, -36.0, 36.0, -26.0, 26.0, 146.0, 226.0)
    if sub_t is not None:
        g_t = _global_slice(sl_core, sub_t)
        d_body = d_core[sub_t]
        ax = np.abs(ux)

        hw_x = 24.0 if is_fem else 25.8
        d_hull = sd_rounded_box(ux, uy, uz, 0.0, -0.8, 187.5, hw_x, 16.0, 29.0, r=6.8)
        d_tunic = smin(d_body - np.float32(2.75), d_hull, 2.2)
        d_tunic = d_tunic + np.float32(0.42) * np.sin(ux * np.float32(0.26) + uz * np.float32(0.16) - uy * np.float32(0.12))
        d_tunic = smax(d_tunic, np.maximum(np.float32(147.0) - uz, uz - np.float32(223.5)), 0.40)

        # Keep underarm daylight crisp below Z = 189
        x_max_t = np.float32(27.8 if is_fem else 29.2) + np.float32(5.5) * _smoothstep(188.0, 195.0, uz)
        d_tunic = np.maximum(d_tunic, np.minimum(ax - x_max_t, d_body - np.float32(0.75)))

        m_t = (d_tunic <= np.float32(0.0)) & (canvas.part[g_t] != np.uint8(PART_HAT))
        if np.any(m_t):
            ix, iy, iz = np.where(m_t)
            px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=71.2)
            fold = np.float32(0.5) + np.float32(0.5) * np.sin(px * np.float32(0.26) + pz * np.float32(0.16) - py * np.float32(0.12))
            lift = np.clip((pz - np.float32(154.0)) * np.float32(1.0 / 62.0), np.float32(0.0), np.float32(1.0))
            tone = np.float32(0.24) + np.float32(0.32) * lift + np.float32(0.22) * fold + np.float32(0.22) * wn

            canvas.occ[g_t][m_t] = True
            canvas.mat[g_t][m_t] = np.uint8(MAT_LEATHER if spec.torso_style == "raider" else MAT_CLOTH)
            canvas.part[g_t][m_t] = np.uint8(PART_SHIRT)
            canvas.rgb[g_t][m_t] = _sample_ramp(spec.tunic_ramp, tone)

        # Diagonal Leather Chest X-Harness Straps & Front Medallion / Buckles
        d_s1 = sd_tapered_capsule(ux, uy, uz, -19.0, -13.5, 213.0, 18.5, -18.2, 155.0, 3.0, 2.8)
        d_s2 = sd_tapered_capsule(ux, uy, uz, 19.0, -13.5, 213.0, -18.5, -18.2, 155.0, 3.0, 2.8)
        d_s3 = sd_tapered_capsule(ux, uy, uz, -18.5, 14.2, 213.0, 18.5, 16.5, 155.0, 2.9, 2.7)
        d_s4 = sd_tapered_capsule(ux, uy, uz, 18.5, 14.2, 213.0, -18.5, 16.5, 155.0, 2.9, 2.7)
        d_straps = smax(np.minimum(np.minimum(d_s1, d_s2), np.minimum(d_s3, d_s4)), d_body - np.float32(6.0), 0.45)

        m_st = (d_straps <= np.float32(0.0)) & (canvas.part[g_t] != np.uint8(PART_HAT))
        if np.any(m_st):
            ix, iy, iz = np.where(m_st)
            px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=74.8)
            canvas.occ[g_t][m_st] = True
            canvas.mat[g_t][m_st] = np.uint8(MAT_LEATHER)
            canvas.part[g_t][m_st] = np.uint8(PART_SHIRT)
            canvas.rgb[g_t][m_st] = _sample_ramp(spec.leather_ramp, np.float32(0.30) + np.float32(0.34) * wn)

        # Chest cross-clasp & strap rivets
        d_clasp = sd_rounded_box(ux, uy, uz, 0.0, -20.5, 183.5, 3.4, 1.6, 3.4, r=1.0)
        for rx_p, ry_p, rz_p in ((-11.2, -18.0, 200.0), (11.2, -18.0, 200.0), (-11.2, -19.6, 167.5), (11.2, -19.6, 167.5)):
            d_clasp = np.minimum(d_clasp, sd_ellipsoid(ux, uy, uz, rx_p, ry_p, rz_p, 1.35, 1.35, 1.35))
        m_cl = (d_clasp <= np.float32(0.0)) & (canvas.part[g_t] != np.uint8(PART_HAT))
        if np.any(m_cl):
            canvas.occ[g_t][m_cl] = True
            canvas.mat[g_t][m_cl] = np.uint8(spec.metal_mat)
            canvas.part[g_t][m_cl] = np.uint8(PART_SHIRT)
            canvas.rgb[g_t][m_cl] = _sample_ramp(spec.metal_ramp, np.float32(0.76))

    # ------------------------------------------------------------------
    # B. Sleeves & Riveted / Segmented Shoulder Pauldrons (d_arm_l, d_arm_r)
    # ------------------------------------------------------------------
    for sx, sl_arm, d_arm in (
        (1.0, rig.get("sl_arm_l"), rig.get("d_arm_l")),
        (-1.0, rig.get("sl_arm_r"), rig.get("d_arm_r")),
    ):
        if sl_arm is None or d_arm is None:
            continue
        x = canvas.xs[sl_arm[0], None, None]
        y = canvas.ys[None, sl_arm[1], None]
        z = canvas.zs[None, None, sl_arm[2]]
        ax = x * np.float32(sx)

        # Upper sleeve extending cleanly down to meet forearm bracer (Z = 156..221)
        d_slv = smax(d_arm - np.float32(2.45), np.maximum(np.float32(156.5) - z, z - np.float32(221.5)), 0.35)
        m_slv = (d_slv <= np.float32(0.0)) & (ax >= np.float32(22.5)) & (canvas.part[sl_arm] != np.uint8(PART_GLOVES))
        if np.any(m_slv):
            ix, iy, iz = np.where(m_slv)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=79.1 + sx)
            fold = np.float32(0.5) + np.float32(0.5) * np.sin(pz * np.float32(0.28) + py * np.float32(0.18))
            tone = np.float32(0.24) + np.float32(0.32) * fold + np.float32(0.24) * wn
            canvas.occ[sl_arm][m_slv] = True
            canvas.mat[sl_arm][m_slv] = np.uint8(MAT_CLOTH)
            canvas.part[sl_arm][m_slv] = np.uint8(PART_SHIRT)
            canvas.rgb[sl_arm][m_slv] = _sample_ramp(spec.tunic_ramp, tone)

        # Layered shoulder pauldrons (3 overlapping lames: Nomad steel+rivets, Stalker segmented leather, Raider crimson mantle)
        d_p_all = np.full_like(d_arm, np.float32(1e4))
        for k, (zp, off_p) in enumerate(((212.0, 5.2), (202.0, 4.7), (192.5, 4.1))):
            d_lame = smax(d_arm - np.float32(off_p), np.maximum(np.float32(zp - 5.2) - z, z - np.float32(zp + 5.2)), 0.45)
            d_lame = smax(d_lame, np.float32(26.5) - ax, 1.2)
            d_p_all = np.minimum(d_p_all, d_lame)

        m_p = (d_p_all <= np.float32(0.0)) & (ax >= np.float32(25.5)) & (z >= np.float32(186.5)) & (z <= np.float32(220.0))
        if np.any(m_p):
            ix, iy, iz = np.where(m_p)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=82.5 + sx)
            lame_sh = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(187.0)) * np.float32(0.66))
            top_l = np.clip((pz - np.float32(188.0)) * np.float32(1.0 / 30.0), np.float32(0.0), np.float32(1.0))
            tone = np.float32(0.24) + np.float32(0.32) * top_l + np.float32(0.24) * lame_sh + np.float32(0.18) * wn

            col = _sample_ramp(spec.pauldron_ramp, tone)
            mat_arr = np.full(len(ix), np.uint8(spec.pauldron_mat), dtype=np.uint8)
            # Rivets on Nomad & Stalker pauldrons; gold border trim on Raider mantle shoulder
            if spec.torso_style == "raider":
                is_trim = (pz <= np.float32(190.5)) | ((pz >= np.float32(197.0)) & (pz <= np.float32(199.0)))
                if np.any(is_trim):
                    col[is_trim] = _sample_ramp(RAMP_GOLD_TRIM, np.float32(0.74))
                    mat_arr[is_trim] = np.uint8(MAT_GOLD)
            else:
                is_rivet = (np.abs(py + np.float32(3.5)) < np.float32(1.6)) & (
                    (np.abs(pz - np.float32(211.5)) < np.float32(1.5))
                    | (np.abs(pz - np.float32(201.5)) < np.float32(1.5))
                    | (np.abs(pz - np.float32(192.5)) < np.float32(1.5))
                )
                if np.any(is_rivet):
                    col[is_rivet] = _sample_ramp(spec.metal_ramp, np.float32(0.84))
                    mat_arr[is_rivet] = np.uint8(spec.metal_mat)

            canvas.occ[sl_arm][ix, iy, iz] = True
            canvas.mat[sl_arm][ix, iy, iz] = mat_arr
            canvas.part[sl_arm][ix, iy, iz] = np.uint8(PART_SHIRT)
            canvas.rgb[sl_arm][ix, iy, iz] = col

    # ------------------------------------------------------------------
    # C. Raider Draped Crimson & Gold-Trimmed Shoulder Mantle & Flowing Cape
    # ------------------------------------------------------------------
    if spec.has_cape:
        sl_cp, x, y, z = canvas.bbox_slice(-38.0, 44.0, -24.0, 44.0, 56.0, 228.0)
        if sl_cp is not None:
            # 1. Draped crimson shoulder mantle crossing upper shoulders & chest edges (Z = 184..225)
            d_m_top = sd_ellipsoid(x, y, z, 1.5, 2.0, 214.0, 34.0, 22.0, 12.0)
            d_m_in = sd_ellipsoid(x, y, z, 0.0, -3.5, 211.0, 25.0, 15.5, 18.0)
            d_mantle = smax(d_m_top, -d_m_in, 1.4)
            # Front open V-notched mantle drape exposing leather cross-straps
            d_front_v = np.maximum(np.abs(x) - (np.float32(13.5) + np.float32(0.28) * (np.float32(214.0) - z)), y + np.float32(2.0))
            d_mantle = smax(d_mantle, -d_front_v, 1.2)
            d_mantle = smax(d_mantle, np.maximum(np.float32(186.0) - z, z - np.float32(224.5)), 0.6)

            # 2. Flowing crimson back/left-side cape descending cleanly to mid-calf (Z = 58..214)
            t_c = np.clip((np.float32(214.0) - z) * np.float32(1.0 / 156.0), np.float32(0.0), np.float32(1.0))
            y_cape = np.float32(17.5) + np.float32(13.5) * np.power(t_c, np.float32(0.90))
            w_cape = np.float32(24.0) + np.float32(12.5) * t_c
            x_center = np.float32(2.5) + np.float32(3.5) * t_c  # slightly biased toward +X shoulder like Figure 3
            cape_wave = np.float32(1.8) * np.sin((x - x_center) * np.float32(0.22) + t_c * np.float32(1.6)) * t_c
            d_cape_sheet = np.abs(y - (y_cape + cape_wave)) - np.float32(2.1)
            d_cape_x = np.abs(x - x_center) - w_cape
            # Gently scalloped hem around Z = 60..66
            z_hem = np.float32(60.0) + np.float32(3.5) * np.sin((x - x_center) * np.float32(0.20))
            d_cape_v = np.maximum(z_hem - z, z - np.float32(214.5))
            d_cape = smax(smax(d_cape_sheet, d_cape_x, 1.5), d_cape_v, 0.6)

            d_all_c = smin(d_mantle, d_cape, 2.4)
            m_cp = (d_all_c <= np.float32(0.0)) & (canvas.part[sl_cp] != np.uint8(PART_HAT))
            if np.any(m_cp):
                ix, iy, iz = np.where(m_cp)
                px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
                wn = _weave_noise(px, py, pz, seed=85.4)
                p_tc = np.clip((np.float32(214.0) - pz) * np.float32(1.0 / 156.0), np.float32(0.0), np.float32(1.0))
                p_xc = np.float32(2.5) + np.float32(3.5) * p_tc
                p_wc = np.float32(24.0) + np.float32(12.5) * p_tc
                p_zhem = np.float32(60.0) + np.float32(3.5) * np.sin((px - p_xc) * np.float32(0.20))
                fold = np.float32(0.5) + np.float32(0.5) * np.sin((px - p_xc) * np.float32(0.22) + p_tc * np.float32(1.6))
                tone = np.float32(0.24) + np.float32(0.38) * fold + np.float32(0.20) * wn

                col = _sample_ramp(RAMP_RAIDER_CRIMSON, tone)
                mat_arr = np.full(len(ix), np.uint8(MAT_CLOTH), dtype=np.uint8)

                # Rich gold-embroidered border along cape bottom hem, outer side edges & mantle rim
                is_gold_border = (
                    ((pz >= p_zhem + np.float32(2.0)) & (pz <= p_zhem + np.float32(7.5)))
                    | ((np.abs(np.abs(px - p_xc) - (p_wc - np.float32(3.0))) < np.float32(2.2)) & (pz < np.float32(204.0)))
                    | ((pz >= np.float32(187.0)) & (pz <= np.float32(191.5)) & (py < np.float32(8.0)))
                )
                if np.any(is_gold_border):
                    col[is_gold_border] = _sample_ramp(RAMP_GOLD_TRIM, np.float32(0.68) + np.float32(0.20) * wn[is_gold_border])
                    mat_arr[is_gold_border] = np.uint8(MAT_GOLD)

                canvas.occ[sl_cp][ix, iy, iz] = True
                canvas.mat[sl_cp][ix, iy, iz] = mat_arr
                canvas.part[sl_cp][ix, iy, iz] = np.uint8(PART_SHIRT)
                canvas.rgb[sl_cp][ix, iy, iz] = col

    # ------------------------------------------------------------------
    # D. Flared Ragged Coat-Tails / Split Waist Banners (Z = 56..151)
    # ------------------------------------------------------------------
    sl_sk, x, y, z = canvas.bbox_slice(-36.0, 36.0, -26.0, 28.0, 54.0, 153.0)
    if sl_sk is not None:
        ax = np.abs(x)
        t_down = np.clip((np.float32(149.0) - z) * np.float32(1.0 / 90.0), np.float32(0.0), np.float32(1.0))
        rx_out = np.float32(24.4 if is_fem else 25.4) + np.float32(9.2) * t_down
        ry_out = np.float32(17.2) + np.float32(7.4) * t_down
        phi = np.arctan2(x, -y)

        wave = (
            np.float32(1.3) * np.sin(phi * np.float32(7.0) - np.float32(0.4))
            + np.float32(0.8) * np.cos(phi * np.float32(11.0) + t_down * np.float32(2.0))
        ) * t_down
        r_el = np.sqrt((x / rx_out) ** 2 + (y / ry_out) ** 2)
        d_shell = np.abs(r_el - (np.float32(1.0) + wave * np.float32(0.028))) * np.minimum(rx_out, ry_out) - np.float32(1.85)

        tatter = (
            np.float32(9.5) * np.sin(phi * np.float32(7.0) + np.float32(0.5))
            + np.float32(5.5) * np.cos(phi * np.float32(13.0) - np.float32(0.9))
            - np.where(y > np.float32(2.0), np.float32(5.0), np.float32(0.0))
            - np.where(ax > np.float32(17.0), np.float32(6.5), np.float32(0.0))
        )
        z_bot = np.float32(76.0) + tatter
        d_outer_skirt = smax(d_shell, np.maximum(z_bot - z, z - np.float32(150.0)), 0.35)

        # Inverted-V front split exposing trousers & central hanging tabard/sash
        front_gap = np.float32(4.0) + np.float32(18.5) * np.power(t_down, np.float32(0.92))
        d_fcut = np.maximum(ax - front_gap, y + np.float32(2.0))
        d_outer_skirt = smax(d_outer_skirt, -d_fcut, 0.5)

        m_sk = (d_outer_skirt <= np.float32(0.0)) & (ax <= np.float32(34.0))
        if np.any(m_sk):
            ix, iy, iz = np.where(m_sk)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            p_phi = np.arctan2(px, -py)
            wn = _weave_noise(px, py, pz, seed=88.1)
            fold = np.float32(0.5) + np.float32(0.5) * np.sin(p_phi * np.float32(7.0) - np.float32(0.4))
            h_g = np.clip((pz - np.float32(64.0)) * np.float32(1.0 / 82.0), np.float32(0.0), np.float32(1.0))
            tone = np.float32(0.24) + np.float32(0.28) * h_g + np.float32(0.26) * fold + np.float32(0.20) * wn

            col = _sample_ramp(spec.skirt_outer, tone)
            mat_arr = np.full(len(ix), np.uint8(MAT_CLOTH), dtype=np.uint8)
            # Raider has cream/white inner side banners flanking the crimson panels
            if spec.torso_style == "raider":
                is_cream_panel = (py < np.float32(2.0)) & (np.abs(px) > np.float32(9.0)) & (np.abs(px) < np.float32(20.5))
                if np.any(is_cream_panel):
                    col[is_cream_panel] = _sample_ramp(RAMP_RAIDER_WHITE, np.clip(tone[is_cream_panel] + np.float32(0.10), np.float32(0.1), np.float32(0.95)))
            elif spec.torso_style == "nomad":
                # Subtle dark leather vertical hem trim along front split edges
                is_edge = (py < np.float32(-6.0)) & (np.abs(np.abs(px) - (np.float32(4.5) + np.float32(18.5) * np.clip((np.float32(149.0) - pz) / np.float32(90.0), np.float32(0.0), np.float32(1.0)))) < np.float32(2.6))
                if np.any(is_edge):
                    col[is_edge] = _sample_ramp(spec.leather_ramp, np.float32(0.32) + np.float32(0.25) * wn[is_edge])
                    mat_arr[is_edge] = np.uint8(MAT_LEATHER)

            canvas.occ[sl_sk][ix, iy, iz] = True
            canvas.mat[sl_sk][ix, iy, iz] = mat_arr
            canvas.part[sl_sk][ix, iy, iz] = np.uint8(PART_SHIRT)
            canvas.rgb[sl_sk][ix, iy, iz] = col

        # Front Center Hanging Tabard / Sash Strip (Nomad cream+crimson, Stalker crimson, Raider crimson+gold)
        t_tab = np.clip((np.float32(146.0) - z) * np.float32(1.0 / 64.0), np.float32(0.0), np.float32(1.0))
        y_tab = np.float32(-19.0) - np.float32(2.8) * t_tab
        hw_tab = np.float32(7.6 if spec.torso_style == "nomad" else 6.6) + np.float32(1.8) * t_tab
        z_tab_bot = np.float32(78.0) + np.float32(4.2) * np.sin(x * np.float32(0.75))
        d_tab = smax(
            np.maximum(np.abs(x) - hw_tab, np.abs(y - y_tab) - np.float32(1.8)),
            np.maximum(z_tab_bot - z, z - np.float32(146.5)),
            0.35,
        )
        m_tab = d_tab <= np.float32(0.0)
        if np.any(m_tab):
            ix, iy, iz = np.where(m_tab)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=91.3)
            pleat = np.float32(0.5) + np.float32(0.5) * np.sin(px * np.float32(0.85))
            tone = np.float32(0.28) + np.float32(0.36) * pleat + np.float32(0.20) * wn

            if spec.torso_style == "raider":
                col = _sample_ramp(RAMP_RAIDER_CRIMSON, tone)
                is_g = (np.abs(np.abs(px) - np.float32(5.6)) < np.float32(1.3)) | (pz < np.float32(85.0))
                mat_arr = np.full(len(ix), np.uint8(MAT_CLOTH), dtype=np.uint8)
                if np.any(is_g):
                    col[is_g] = _sample_ramp(RAMP_GOLD_TRIM, np.float32(0.72))
                    mat_arr[is_g] = np.uint8(MAT_GOLD)
            else:
                col = _sample_ramp(spec.skirt_center, tone)
                mat_arr = np.full(len(ix), np.uint8(MAT_CLOTH), dtype=np.uint8)

            canvas.occ[sl_sk][ix, iy, iz] = True
            canvas.mat[sl_sk][ix, iy, iz] = mat_arr
            canvas.part[sl_sk][ix, iy, iz] = np.uint8(PART_SHIRT)
            canvas.rgb[sl_sk][ix, iy, iz] = col

    # ------------------------------------------------------------------
    # E. Crimson Waist Sash, Multi-Pouch Leather Belt & Ornate Buckle (d_core, Z = 128..166)
    # ------------------------------------------------------------------
    sub_b, ux, uy, uz = _local_slice(cx, cy, cz, -34.0, 34.0, -28.0, 26.0, 128.0, 166.0)
    if sub_b is not None:
        g_b = _global_slice(sl_core, sub_b)
        d_body = d_core[sub_b]

        # 1. Crimson waist sash wrapped right above/under belt (Z = 152.5..162.5 + diagonal front drape)
        sash_fold = np.float32(0.45) * np.sin((uz - np.float32(153.0)) * np.float32(1.15) + ux * np.float32(0.08))
        d_sash = smax(d_body - np.float32(4.0) - sash_fold, np.maximum(np.float32(152.5) - uz, uz - np.float32(162.5)), 0.35)
        # Diagonal crimson sash tails wrapping across upper hips (iconic on Nomad & Stalker!)
        d_sash_diag1 = sd_tapered_capsule(ux, uy, uz, -2.0, -20.5, 146.5, -21.5, -16.2, 131.0, 3.6, 2.8)
        d_sash_diag2 = sd_tapered_capsule(ux, uy, uz, 2.0, -20.5, 146.5, 21.5, -16.2, 131.0, 3.6, 2.8)
        d_sash_all = np.minimum(d_sash, np.minimum(d_sash_diag1, d_sash_diag2))
        m_sash = d_sash_all <= np.float32(0.0)
        if np.any(m_sash):
            ix, iy, iz = np.where(m_sash)
            px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=94.2)
            fold = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(153.0)) * np.float32(1.15) + px * np.float32(0.08))
            tone = np.float32(0.24) + np.float32(0.38) * fold + np.float32(0.20) * wn
            canvas.occ[g_b][m_sash] = True
            canvas.mat[g_b][m_sash] = np.uint8(MAT_CLOTH)
            canvas.part[g_b][m_sash] = np.uint8(PART_SHIRT)
            canvas.rgb[g_b][m_sash] = _sample_ramp(spec.sash_ramp, tone)

        # 2. Wide Leather Utility Belt (Z = 144.5..154.5)
        zc_b = 149.5
        bh = 5.0
        d_belt_v = np.maximum(np.float32(zc_b - bh) - uz, uz - np.float32(zc_b + bh))
        d_belt = smax(d_body - np.float32(4.5), d_belt_v, 0.35)
        d_bflat = sd_rounded_box(ux, uy, uz, 0.0, -4.0, zc_b, 24.5, 16.5, bh, r=2.0)
        d_belt = smax(smin(d_belt, d_bflat, 1.2), d_belt_v, 0.25)
        m_belt = d_belt <= np.float32(0.0)
        if np.any(m_belt):
            ix, iy, iz = np.where(m_belt)
            px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
            wn = _weave_noise(px, py, pz, seed=97.0)
            edge = (np.abs(pz - np.float32(zc_b)) > np.float32(bh - 1.2)).astype(np.float32)
            tone = np.float32(0.32) - np.float32(0.15) * edge + np.float32(0.26) * wn
            canvas.occ[g_b][m_belt] = True
            canvas.mat[g_b][m_belt] = np.uint8(MAT_LEATHER)
            canvas.part[g_b][m_belt] = np.uint8(PART_SHIRT)
            canvas.rgb[g_b][m_belt] = _sample_ramp(spec.leather_ramp, tone)

        # 3. Center Belt Buckle (Ornate circular gold medallion on Raider; steel frame on Nomad/Stalker)
        if spec.torso_style == "raider":
            d_bk = sd_ellipsoid(ux, uy, uz, 0.0, -21.2, zc_b, 6.2, 2.6, 6.2)
            d_bk_in = sd_ellipsoid(ux, uy, uz, 0.0, -22.2, zc_b, 3.2, 2.2, 3.2)
            m_bk = d_bk <= np.float32(0.0)
            m_bk_gem = d_bk_in <= np.float32(0.0)
        else:
            d_bk_o = sd_rounded_box(ux, uy, uz, 0.0, -21.0, zc_b, 5.8, 2.2, 5.8, r=0.8)
            d_bk_i = sd_rounded_box(ux, uy, uz, 0.0, -21.4, zc_b, 3.6, 3.0, 3.6, r=0.4)
            d_bk_p = sd_rounded_box(ux, uy, uz, -1.2, -22.2, zc_b, 2.2, 0.9, 0.9, r=0.2)
            m_bk = np.minimum(smax(d_bk_o, -d_bk_i, 0.15), d_bk_p) <= np.float32(0.0)
            m_bk_gem = None

        if np.any(m_bk):
            ix, iy, iz = np.where(m_bk)
            px, pz = ux[ix, 0, 0], uz[0, 0, iz]
            sheen = np.clip(np.float32(0.68) + np.float32(0.24) * np.sin((px + pz) * np.float32(0.25)), np.float32(0.4), np.float32(1.0))
            canvas.occ[g_b][m_bk] = True
            canvas.mat[g_b][m_bk] = np.uint8(spec.metal_mat)
            canvas.part[g_b][m_bk] = np.uint8(PART_SHIRT)
            canvas.rgb[g_b][m_bk] = _sample_ramp(spec.metal_ramp, sheen)
        if m_bk_gem is not None and np.any(m_bk_gem):
            canvas.occ[g_b][m_bk_gem] = True
            canvas.mat[g_b][m_bk_gem] = np.uint8(MAT_CLOTH)
            canvas.part[g_b][m_bk_gem] = np.uint8(PART_SHIRT)
            canvas.rgb[g_b][m_bk_gem] = _sample_ramp(RAMP_RAIDER_CRIMSON, np.float32(0.70))

        # 4. Multi-Pouch Leather Utility Pouches (strictly |x| <= 30.5 so ZERO arm collision!)
        pouch_specs = (
            (-14.5, -18.8, 144.0, 4.2, 3.6, 5.8),
            (14.5, -18.8, 144.0, 4.2, 3.6, 5.8),
            (-23.2, -5.5, 143.5, 4.0, 4.8, 6.0),
            (23.2, -5.5, 143.5, 4.0, 4.8, 6.0),
            (-16.0, 17.5, 144.0, 4.8, 4.0, 5.8),
            (16.0, 17.5, 144.0, 4.8, 4.0, 5.8),
        )
        for pcx, pcy, pcz, hx, hy, hz in pouch_specs:
            d_p = sd_rounded_box(ux, uy, uz, pcx, pcy, pcz, hx, hy, hz, r=1.4)
            d_fl = sd_rounded_box(ux, uy, uz, pcx, pcy + (0.6 if pcy > 0 else -0.6), pcz + 2.2, hx + 0.4, hy + 0.5, 2.5, r=0.9)
            m_p = np.minimum(d_p, d_fl) <= np.float32(0.0)
            if np.any(m_p):
                ix, iy, iz = np.where(m_p)
                px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
                wn = _weave_noise(px, py, pz, seed=101.0 + pcx * 0.3)
                is_fl = (pz >= np.float32(pcz + 0.2)).astype(np.float32)
                tone = np.float32(0.24) + np.float32(0.22) * is_fl + np.float32(0.26) * wn
                canvas.occ[g_b][m_p] = True
                canvas.mat[g_b][m_p] = np.uint8(MAT_LEATHER)
                canvas.part[g_b][m_p] = np.uint8(PART_SHIRT)
                canvas.rgb[g_b][m_p] = _sample_ramp(spec.leather_ramp, tone)

            clasp_y = pcy + (hy + 0.7 if pcy > 0 else -(hy + 0.7))
            m_cl = sd_ellipsoid(ux, uy, uz, pcx, clasp_y, pcz + 0.5, 1.1, 1.1, 1.1) <= np.float32(0.0)
            if np.any(m_cl):
                canvas.occ[g_b][m_cl] = True
                canvas.mat[g_b][m_cl] = np.uint8(spec.metal_mat)
                canvas.part[g_b][m_cl] = np.uint8(PART_SHIRT)
                canvas.rgb[g_b][m_cl] = _sample_ramp(spec.metal_ramp, np.float32(0.80))


# -----------------------------------------------------------------------------
# Public Modular Piece Functions (15 Independent Mix-and-Match Slots)
# -----------------------------------------------------------------------------

# --- Outfit 1: Sand Nomad (Figure 1) ---

def equip_desert_nomad_head(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Sand Nomad: Hoodless sand/tan keffiyeh face+neck wrap, brow headband & brass desert goggles (hair visible)."""
    _equip_desert_head(canvas, rig, _SPECS["nomad"], sex=sex)


def equip_desert_nomad_torso(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Sand Nomad: Layered sand/tan coat, flared ragged skirt, riveted pauldrons, crimson sash & pouch belt."""
    _equip_desert_torso(canvas, rig, _SPECS["nomad"], sex=sex)


def equip_desert_nomad_legs(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Sand Nomad: Dark charcoal desert trousers with leather knee straps."""
    _equip_desert_legs(canvas, rig, _SPECS["nomad"], sex=sex)


def equip_desert_nomad_gloves(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Sand Nomad: Leather-strapped forearm bracers & articulated desert gloves."""
    _equip_desert_gloves(canvas, rig, _SPECS["nomad"], sex=sex)


def equip_desert_nomad_boots(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Sand Nomad: Wrapped desert shin-guard boots with cream cuff (grounded at Z = 0)."""
    _equip_desert_boots(canvas, rig, _SPECS["nomad"], sex=sex)


# --- Outfit 2: Shadow Stalker (Figure 2) ---

def equip_desert_stalker_head(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Shadow Stalker: Deep charcoal/slate hood, heavy draped cowl & dark face mask."""
    _equip_desert_head(canvas, rig, _SPECS["stalker"], sex=sex)


def equip_desert_stalker_torso(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Shadow Stalker: Dark charcoal/brown tunic, segmented leather pauldrons, crimson sash & split coat-tails."""
    _equip_desert_torso(canvas, rig, _SPECS["stalker"], sex=sex)


def equip_desert_stalker_legs(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Shadow Stalker: Charcoal-black desert trousers."""
    _equip_desert_legs(canvas, rig, _SPECS["stalker"], sex=sex)


def equip_desert_stalker_gloves(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Shadow Stalker: Dark studded leather bracers & gloves."""
    _equip_desert_gloves(canvas, rig, _SPECS["stalker"], sex=sex)


def equip_desert_stalker_boots(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Shadow Stalker: Heavy strapped dark-brown desert boots (grounded at Z = 0)."""
    _equip_desert_boots(canvas, rig, _SPECS["stalker"], sex=sex)


# --- Outfit 3: Crimson Sun-Raider (Figure 3) ---

def equip_desert_raider_head(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Crimson Sun-Raider: Sleek crimson headcloth, ornate gold war-crown circlet w/ ruby sun emblem, dark veil & trailing neck-cloth."""
    _equip_desert_head(canvas, rig, _SPECS["raider"], sex=sex)


def equip_desert_raider_torso(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Crimson Sun-Raider: Crimson & gold-trimmed mantle/cape over leather tunic, ornate gold belt & banners."""
    _equip_desert_torso(canvas, rig, _SPECS["raider"], sex=sex)


def equip_desert_raider_legs(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Crimson Sun-Raider: Dark slate trousers with crimson & cream leg wraps."""
    _equip_desert_legs(canvas, rig, _SPECS["raider"], sex=sex)


def equip_desert_raider_gloves(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Crimson Sun-Raider: Bronze-banded leather bracers & gloves."""
    _equip_desert_gloves(canvas, rig, _SPECS["raider"], sex=sex)


def equip_desert_raider_boots(canvas: VoxelCanvas, rig: dict, sex: str | None = None) -> None:
    """Crimson Sun-Raider: Crimson-strapped leather boots with gold buckles (grounded at Z = 0)."""
    _equip_desert_boots(canvas, rig, _SPECS["raider"], sex=sex)


# -----------------------------------------------------------------------------
# Registry & Full-Outfit Convenience Composer
# -----------------------------------------------------------------------------

DESERT_OUTFIT_PIECES: dict[str, dict[str, callable]] = {
    "nomad": {
        "head": equip_desert_nomad_head,
        "torso": equip_desert_nomad_torso,
        "legs": equip_desert_nomad_legs,
        "gloves": equip_desert_nomad_gloves,
        "boots": equip_desert_nomad_boots,
    },
    "stalker": {
        "head": equip_desert_stalker_head,
        "torso": equip_desert_stalker_torso,
        "legs": equip_desert_stalker_legs,
        "gloves": equip_desert_stalker_gloves,
        "boots": equip_desert_stalker_boots,
    },
    "raider": {
        "head": equip_desert_raider_head,
        "torso": equip_desert_raider_torso,
        "legs": equip_desert_raider_legs,
        "gloves": equip_desert_raider_gloves,
        "boots": equip_desert_raider_boots,
    },
}


def equip_desert_outfit(
    canvas: VoxelCanvas,
    rig: dict,
    outfit: str = "nomad",
    *,
    sex: str | None = None,
    head: str | None = "__default__",
    torso: str | None = "__default__",
    legs: str | None = "__default__",
    gloves: str | None = "__default__",
    boots: str | None = "__default__",
) -> None:
    """Equip a full or mix-and-matched 5-piece desert outfit onto a Hero V6 base.

    Pass `None` for any slot to leave it bare, or pass `"nomad"|"stalker"|"raider"`
    per slot to mix and match pieces freely.
    """
    key = outfit.strip().lower()
    if key not in DESERT_OUTFIT_PIECES:
        raise ValueError(f"Unknown desert outfit {outfit!r}. Expected one of {tuple(DESERT_OUTFIT_PIECES)}")

    slot_choices = (
        ("legs", legs),
        ("boots", boots),
        ("torso", torso),
        ("gloves", gloves),
        ("head", head),
    )
    for slot_name, choice in slot_choices:
        if choice is None:
            continue
        style = key if choice == "__default__" else choice.strip().lower()
        if style not in DESERT_OUTFIT_PIECES:
            raise ValueError(f"Unknown desert outfit style {style!r} for slot {slot_name!r}")
        DESERT_OUTFIT_PIECES[style][slot_name](canvas, rig, sex=sex)


__all__ = [
    "PART_BOOTS",
    "DESERT_OUTFIT_PIECES",
    "equip_desert_outfit",
    "equip_desert_nomad_head",
    "equip_desert_nomad_torso",
    "equip_desert_nomad_legs",
    "equip_desert_nomad_gloves",
    "equip_desert_nomad_boots",
    "equip_desert_stalker_head",
    "equip_desert_stalker_torso",
    "equip_desert_stalker_legs",
    "equip_desert_stalker_gloves",
    "equip_desert_stalker_boots",
    "equip_desert_raider_head",
    "equip_desert_raider_torso",
    "equip_desert_raider_legs",
    "equip_desert_raider_gloves",
    "equip_desert_raider_boots",
]
