"""Desert Dungeon Boss — THE CRIMSON WENDIGO v3 (2x Micro-Voxel Resolution @ VOX_SIZE = 1/168 u).

Upgrades v2 to address all 3 owner critiques while preserving every approved detail:
  - DISTINCT, ANATOMICAL, NON-CYLINDRICAL ARMS:
      * Broad, bony sculpted deltoid shoulder cap & protruding bone acromion/scapula ridge
        draped with ragged frosted-bone shoulder spines.
      * Lean corded biceps & triceps bellies separated by a longitudinal lateral groove,
        bulging near shoulder/mid-humerus and pinching dramatically tight right above the elbow.
      * Sharp, angular, protruding bony elbow joint (pale-ivory olecranon spur + epicondyles)
        with 3 ragged dark/frosted elbow fur tufts jutting backward off the bend.
      * Sculpted, flattened gaunt forearm with wide brachioradialis flare below the elbow,
        twin lengthwise radius/ulna bone ridges with exposed ulnar crest & recessed central
        groove, tapering sharply into narrow bone-and-crimson-beaded wrist cuffs.
  - TRUE QUADRUPEDAL ALL-FOURS REST STANCE:
      * Both skeletal claw hands planted solidly forward & slightly wide on Z = 0, sharp bent
        elbows pointing back-out, elongated gaunt spine sloping low & forward, skull lowered
        forward beneath towering pale-bone antlers (~2.0x Hero height even crouched low!),
        short compact crouched hind haunches behind, Navajo diamond loincloth framed cleanly
        in the wide unobstructed bay between front/hind limbs.
  - PRESERVED V2 APPROVALS:
      * 1/168 u 2x micro-voxel resolution, lean per-part WendigoSurfaceAssembly.
      * Bleached deer/canid skull mask with 22 crisp individually separated fangs & forehead mark.
      * 95%+ pale-ivory 7-tine gnarled bone antlers + delicate crimson-beaded chains.
      * Articulated pale-ivory skeletal hands & digitigrade feet with subtle dried-crimson tips.
      * Razor-crisp Navajo stepped-diamond & chevron woven crimson/ivory loincloth.

Canonical Coordinate Frame (1 unit = 1 voxel @ VOX_SIZE = 1/168 u):
  - -Y: front facing viewer (SE camera views front-right 3/4 via row_yaws[5] + pi)
  - +Y: back (trailing sinuous barbed tail & back woven sash)
  - +X: Wendigo's anatomical left (viewer's far-front in SE — planted all-fours arm, lunge-rake arm)
  - -X: Wendigo's anatomical right (viewer's near-front in SE — planted all-fours arm, wide-swipe arm)
  - +Z: up (Z = 0 ground plane)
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

from hero_v6.sdf_core import (
    VoxelCanvas,
    MAT_EMPTY,
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_STEEL,
    MAT_GOLD,
    MAT_EMISSIVE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_box,
    sd_rounded_box,
    gaussian_smooth_3d,
    box_sum_3d,
    face_neighbor_count,
)
from hero_v6.render_engine import _FACE_DEFS, _MAT_SPECS
from meadow_neon_v2.animals.voxel_sculpt import value_noise_3d
from meadow_undead.humanoids.undead_common import mottled_fill

# -----------------------------------------------------------------------------
# Scale, Semantic Material Aliases, and Rig-Ready Anatomical Part IDs
# -----------------------------------------------------------------------------

VOX_SIZE = 1.0 / 168.0  # 0.005952381 u/vox (2x resolution! Hero = 1.655u = 278v)

# Semantic Material Aliases (mapped cleanly onto HeroV6 Principled BSDF materials)
MAT_CHAR_FUR = MAT_CLOTH       # Deep matte charcoal-black fur / charred bark muscle (roughness 0.85)
MAT_FROST_FUR = MAT_HAIR       # Frosted pale ash-bone fur crests & mane tips (roughness 0.58)
MAT_BONE = MAT_LEATHER         # Bleached deer skull, gnarled antlers, skeletal claws & cuffs (roughness 0.60)
MAT_BLOOD = MAT_EYE            # Forehead ritual mark, subtle dried-crimson claw tips & dark red beads (coat 0.35)
MAT_WOVEN = MAT_CLOTH          # Navajo crimson & ivory woven geometric diamond loincloth (roughness 0.85)
MAT_CHARM_METAL = MAT_STEEL    # Weathered dark-iron/silver clasp rings on talismans
MAT_SPIRIT_GLOW = MAT_EMISSIVE # Sparse wispy ruby-magenta spirit-smoke ribbons & socket embers

# Logical Anatomical Part IDs (1-to-1 with wendigo_rig.py 29-bone dancer armature!)
PART_PELVIS = 1
PART_LOINCLOTH = 2
PART_SPINE1 = 3
PART_SPINE2 = 4
PART_NECK = 5
PART_HEAD_SKULL = 6
PART_JAW = 7
PART_ANTLERS = 8
PART_SPIRIT_RIBBONS = 9
PART_UPPER_ARM_L = 10
PART_FOREARM_L = 11
PART_HAND_L = 12
PART_CLAWS_L = 13
PART_UPPER_ARM_R = 14
PART_FOREARM_R = 15
PART_HAND_R = 16
PART_CLAWS_R = 17
PART_THIGH_L = 18
PART_SHIN_L = 19
PART_FOOT_L = 20
PART_THIGH_R = 21
PART_SHIN_R = 22
PART_FOOT_R = 23
PART_TAIL1 = 24
PART_TAIL2 = 25
PART_TAIL3 = 26
PART_TAIL4 = 27

# -----------------------------------------------------------------------------
# High-Contrast Desert Boss Palette (Faithful to ref_wendigo.jpg, Restrained Red!)
# -----------------------------------------------------------------------------

# Deep charred-bark / obsidian charcoal fur with striated highlight bands
FUR_CHARCOAL_PAL = ["#0d0c10", "#16141a", "#211e26", "#2e2a33", "#3d3742"]
FUR_DEEP_PAL = ["#09080b", "#111015", "#1b1920", "#26222b"]
# Pale frosted bone-ash fur tips on mane spikes, shoulders, knee crests & hip mantle
FUR_FROST_PAL = ["#6c645a", "#8a8074", "#aba192", "#cac0b0", "#e2dacc"]
# Bleached deer/canid skull bone (high contrast against dark charcoal mane)
BONE_SKULL_PAL = ["#968b7a", "#b4a996", "#cec4b2", "#e3dbcc", "#f4eee0"]
# Gnarled weathered pale ivory / ash-tan antlers (95%+ pure bone, crisp organic contrast!)
BONE_ANTLER_PAL = ["#685d4f", "#877a68", "#a89a85", "#c7baa4", "#e3d9c5"]
# Clean weathered pale ivory skeletal hands, knuckles & claws
BONE_CLAW_PAL = ["#7c7060", "#9f917d", "#c1b49e", "#ded2be", "#f1e8d7"]
# Subtle DARK dried-crimson blood ONLY for terminal ~18-20% claw tips (NOT bright neon red!)
BLOOD_DRIED_PAL = ["#2b0408", "#47070e", "#660a14", "#82101c"]
# Rich ritual crimson for forehead target mark & small glossy talisman beads
BLOOD_RITUAL_PAL = ["#54060d", "#7d0b15", "#a8111f", "#cc1828"]
BLOOD_DARK_PAL = ["#330408", "#50070e", "#700b15", "#8f101c"]
# Navajo-inspired woven regalia (rich desert crimson, crisp ivory stepped-diamond motif, dark loom outlines)
NAVAJO_CRIMSON_PAL = ["#4f0912", "#720f1c", "#961727", "#b52034"]
NAVAJO_IVORY_PAL = ["#cec3b0", "#e4dbca", "#f6f0e2"]
NAVAJO_DARK_PAL = ["#140f12", "#231a1e", "#34262c"]
# Dark sinew / leather wraps & weathered iron clasps
SINEW_DARK_PAL = ["#1c1412", "#2d1f1b", "#402b26", "#553a33"]
CHARM_IRON_PAL = ["#2d2c32", "#47454e", "#66646e", "#8a8894"]
# Pitch-black skull socket cavity & fine weathered bone cracks
VOID_CAVITY_HEX = "#050406"
BONE_CRACK_HEX = "#302822"
# Sparse wispy ruby-magenta spirit-smoke ribbons (deep moody ruby, linear RGB <= 1.0)
SPIRIT_CORE_LIN = np.array([0.78, 0.05, 0.19], dtype=np.float32)
SPIRIT_MID_LIN = np.array([0.52, 0.03, 0.14], dtype=np.float32)
SPIRIT_EDGE_PAL = ["#26030d", "#470517", "#6e0a24", "#911030"]
EYE_EMBER_LIN = np.array([0.96, 0.12, 0.16], dtype=np.float32)

# -----------------------------------------------------------------------------
# Exact Anatomical Joint Coordinates @ 1/168 u (Quadrupedal All-Fours Predator Stance!)
# -----------------------------------------------------------------------------

WENDIGO_JOINTS_V: dict[str, tuple[float, float, float]] = {
    "root":           (   0.0,    0.0,   0.0),
    # Low, compact, crouched hind pelvis balanced behind center over short digitigrade legs!
    "pelvis":         (   0.0,  132.0, 128.0),
    "loincloth":      (   0.0,   96.0, 128.0),
    # Elongated gaunt predatory spine & ribcage sloping LOW and FORWARD in all-fours prowl!
    "spine1":         (   0.0,   56.0, 184.0),
    "spine2":         (   0.0,  -24.0, 256.0),
    "neck":           (   0.0,  -86.0, 294.0),
    "head":           (   0.0, -140.0, 304.0),
    "jaw":            (   0.0, -136.0, 274.0),
    "antlers":        (   0.0, -128.0, 330.0),
    "spirit_ribbons": (   0.0,  -48.0, 316.0),
    # Right Arm (-X, near foreground arm in SE — planted solidly on Z=0, sharply bent back-out elbow!)
    "shoulder_r":     ( -54.0,  -32.0, 256.0),
    "upper_arm_r":    ( -74.0,  -36.0, 250.0),
    "forearm_r":      (-110.0,  -12.0, 156.0),
    "hand_r":         ( -84.0, -110.0,  44.0),
    "claws_r":        ( -82.0, -138.0,  22.0),
    # Left Arm (+X, far-front arm in SE — planted slightly further forward on Z=0, bent back-out elbow!)
    "shoulder_l":     (  54.0,  -32.0, 256.0),
    "upper_arm_l":    (  74.0,  -36.0, 250.0),
    "forearm_l":      ( 106.0,  -14.0, 160.0),
    "hand_l":         (  92.0, -122.0,  44.0),
    "claws_l":        (  92.0, -150.0,  22.0),
    # Right Digitigrade Leg (-X — short, low, compact crouched haunch behind Navajo loincloth!)
    "thigh_r":        ( -48.0,  136.0, 124.0),
    "shin_r":         ( -94.0,   68.0, 144.0),
    "foot_r":         (-108.0,  132.0,  46.0),
    # Left Digitigrade Leg (+X — compact forward-tucked crouched knee!)
    "thigh_l":        (  46.0,  132.0, 124.0),
    "shin_l":         (  86.0,   52.0, 144.0),
    "foot_l":         (  90.0,  114.0,  46.0),
    # Sinuous Barbed Tail (+Y curling low around rear right haunch -X)
    "tail1":          (   0.0,  162.0, 118.0),
    "tail2":          ( -58.0,  206.0,  76.0),
    "tail3":          (-134.0,  232.0,  46.0),
    "tail4":          (-198.0,  190.0,  64.0),
}


# -----------------------------------------------------------------------------
# Memory-Lean Per-Part Surface Assembly (ZERO Monolithic 200M-Voxel Grid!)
# -----------------------------------------------------------------------------

class WendigoSurfaceAssembly:
    """Accumulates face-culled surface quads from tight per-part local VoxelCanvases.

    Peak memory stays under ~250 MB even at 2x resolution (~520x460x690 voxels) because each
    body part is sculpted, cleaned, AO-shaded, face-culled, and freed before the next part starts.
    """

    def __init__(self, vox_size: float = VOX_SIZE):
        self.vox_size = float(vox_size)
        self.mat_chunks: dict[int, list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]]] = {
            mid: [] for mid in _MAT_SPECS
        }
        self.solid_voxels: int = 0
        self.exposed_voxels: int = 0
        self.total_quads: int = 0
        self.xmin_v: int = 10**9
        self.xmax_v: int = -10**9
        self.ymin_v: int = 10**9
        self.ymax_v: int = -10**9
        self.zmin_v: int = 10**9
        self.zmax_v: int = -10**9
        self._finalized: bool = False
        self._merged: dict[int, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}

    def add_part_canvas(
        self,
        canvas: VoxelCanvas,
        protect_parts: tuple[int, ...] = (),
        clean_passes: int = 1,
        bake_ao: bool = True,
    ) -> None:
        """Clean, locally shade, face-cull, and absorb one local part canvas."""
        occ = canvas.occ
        if not np.any(occ):
            return

        if clean_passes > 0:
            if protect_parts:
                pm = np.zeros(occ.shape, dtype=bool)
                for pid in protect_parts:
                    pm |= (canvas.part == np.uint8(pid))
            else:
                pm = None
            canvas.clean(protect_mask=pm, passes=clean_passes)
            occ = canvas.occ
            if not np.any(occ):
                return

        if bake_ao:
            _bake_wendigo_shading_local(canvas)

        gx0, gy0, gz0 = canvas.origin
        xs = np.where(occ.any(axis=(1, 2)))[0]
        ys = np.where(occ.any(axis=(0, 2)))[0]
        zs = np.where(occ.any(axis=(0, 1)))[0]
        x0, x1 = int(xs[0]), int(xs[-1]) + 1
        y0, y1 = int(ys[0]), int(ys[-1]) + 1
        z0, z1 = int(zs[0]), int(zs[-1]) + 1

        self.xmin_v = min(self.xmin_v, gx0 + x0)
        self.xmax_v = max(self.xmax_v, gx0 + x1 - 1)
        self.ymin_v = min(self.ymin_v, gy0 + y0)
        self.ymax_v = max(self.ymax_v, gy0 + y1 - 1)
        self.zmin_v = min(self.zmin_v, gz0 + z0)
        self.zmax_v = max(self.zmax_v, gz0 + z1 - 1)

        sl = (slice(x0, x1), slice(y0, y1), slice(z0, z1))
        occ_sub = occ[sl]
        rgb_sub = canvas.rgb[sl]
        mat_sub = canvas.mat[sl]
        part_sub = canvas.part[sl]

        self.solid_voxels += int(occ_sub.sum())
        fc = face_neighbor_count(occ_sub)
        self.exposed_voxels += int((occ_sub & (fc < 6)).sum())

        eff_mats = np.where(occ_sub & (mat_sub == 0), np.uint8(MAT_CLOTH), mat_sub)
        pad = np.pad(occ_sub, 1, mode="constant", constant_values=False)
        nx, ny, nz = occ_sub.shape
        vs32 = np.float32(self.vox_size)
        ox = np.float32(gx0 + x0)
        oy = np.float32(gy0 + y0)
        oz = np.float32(gz0 + z0)

        for mat_id in _MAT_SPECS:
            mat_mask = occ_sub & (eff_mats == np.uint8(mat_id))
            if not np.any(mat_mask):
                continue

            verts_list, cols_list = [], []
            xv_list, yv_list, zv_list, part_list = [], [], [], []
            n_q = 0

            for (dx, dy, dz), corners in _FACE_DEFS:
                nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
                vis = mat_mask & (~nbr)
                if not np.any(vis):
                    continue

                ii, jj, kk = np.where(vis)
                m = len(ii)
                vx = ii.astype(np.float32) + ox
                vy = jj.astype(np.float32) + oy
                vz = kk.astype(np.float32) + oz + np.float32(0.5)

                xv_list.append(vx)
                yv_list.append(vy)
                zv_list.append(vz)
                part_list.append(part_sub[ii, jj, kk])

                centers = np.stack([vx * vs32, vy * vs32, vz * vs32], axis=1)
                c_arr = np.array(corners, dtype=np.float32) * vs32
                verts_list.append((centers[:, None, :] + c_arr[None, :, :]).reshape(-1, 3))

                col_rgb = rgb_sub[ii, jj, kk]
                rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
                cols_list.append(np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4))
                n_q += m

            if n_q > 0:
                self.mat_chunks[mat_id].append((
                    np.concatenate(verts_list, axis=0),
                    np.concatenate(cols_list, axis=0),
                    np.concatenate(xv_list, axis=0),
                    np.concatenate(yv_list, axis=0),
                    np.concatenate(zv_list, axis=0),
                    np.concatenate(part_list, axis=0),
                ))
                self.total_quads += n_q

    def finalize(self) -> None:
        """Concatenate per-material surface chunks and ground exact Z=0 if needed."""
        if self._finalized:
            return
        z_shift_v = float(self.zmin_v) if self.zmin_v < 10**8 else 0.0
        z_shift_w = np.float32(z_shift_v * self.vox_size)
        z_shift_v32 = np.float32(z_shift_v)

        for mat_id, chunks in self.mat_chunks.items():
            if not chunks:
                continue
            all_verts = np.ascontiguousarray(np.concatenate([c[0] for c in chunks], axis=0), dtype=np.float32)
            all_cols = np.ascontiguousarray(np.concatenate([c[1] for c in chunks], axis=0), dtype=np.float32)
            all_xv = np.concatenate([c[2] for c in chunks], axis=0)
            all_yv = np.concatenate([c[3] for c in chunks], axis=0)
            all_zv = np.concatenate([c[4] for c in chunks], axis=0)
            all_parts = np.concatenate([c[5] for c in chunks], axis=0)
            if abs(z_shift_v) > 1e-4:
                all_verts[:, 2] -= z_shift_w
                all_zv = all_zv - z_shift_v32
            self._merged[mat_id] = (all_verts, all_cols, all_xv, all_yv, all_zv, all_parts)
            chunks.clear()

        if abs(z_shift_v) > 1e-4:
            self.zmax_v -= int(round(z_shift_v))
            self.zmin_v = 0
        self._finalized = True

    def iter_material_meshes(self):
        self.finalize()
        for mat_id, data in self._merged.items():
            yield mat_id, _MAT_SPECS[mat_id], data

    def height_voxels(self) -> tuple[int, int, int]:
        if self.zmax_v < self.zmin_v:
            return 0, 0, 0
        return int(self.zmax_v - self.zmin_v + 1), int(self.zmin_v), int(self.zmax_v)

    def stats(self) -> dict:
        w = int(self.xmax_v - self.xmin_v + 1) if self.xmax_v >= self.xmin_v else 0
        d = int(self.ymax_v - self.ymin_v + 1) if self.ymax_v >= self.ymin_v else 0
        h = int(self.zmax_v - self.zmin_v + 1) if self.zmax_v >= self.zmin_v else 0
        return {
            "solid_voxels": self.solid_voxels,
            "exposed_voxels": self.exposed_voxels,
            "total_quads": self.total_quads,
            "bbox_voxels": {"width_v": w, "depth_v": d, "height_v": h},
        }


# -----------------------------------------------------------------------------
# Smooth Organic Micro-Voxel Sculpting Helpers (Tuned for 1/168 u!)
# -----------------------------------------------------------------------------

def _sample_polyline(pts: list[tuple[float, float, float]], radii: list[float], n_sub: int):
    """Smooth Catmull-Rom subdivision of a 3D polyline and radius list."""
    arr = np.asarray(pts, dtype=np.float32)
    r_arr = np.asarray(radii, dtype=np.float32)
    m = len(arr)
    if m < 2:
        return arr, r_arr
    if m == 2:
        ts = np.linspace(0.0, 1.0, n_sub + 1, dtype=np.float32)
        p_out = arr[0][None, :] * (1.0 - ts[:, None]) + arr[1][None, :] * ts[:, None]
        r_out = r_arr[0] * (1.0 - ts) + r_arr[1] * ts
        return p_out, r_out

    ext = np.vstack([2.0 * arr[0] - arr[1], arr, 2.0 * arr[-1] - arr[-2]])
    out_p = []
    out_r = []
    for k in range(n_sub + 1):
        u = (k / float(n_sub)) * (m - 1)
        seg = min(int(math.floor(u)), m - 2)
        t = u - seg
        t2 = t * t
        t3 = t2 * t
        p0, p1, p2, p3 = ext[seg], ext[seg + 1], ext[seg + 2], ext[seg + 3]
        p = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        r = float(r_arr[seg]) * (1.0 - t) + float(r_arr[seg + 1]) * t
        out_p.append(p)
        out_r.append(r)
    return np.asarray(out_p, dtype=np.float32), np.asarray(out_r, dtype=np.float32)


def _add_organic_spline(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    radii: list[float],
    pal: list[str],
    mat: int = MAT_CHAR_FUR,
    part: int = PART_SPINE2,
    seed: int = 100,
    noise_amp: float = 0.95,
    noise_scale: tuple[float, float, float] = (5.4, 5.4, 7.6),
    smin_k: float = 1.4,
    subdiv: int = 5,
    z_floor: float | None = 0.0,
    frost_tip_frac: float = 0.0,
    blood_tip_frac: float = 0.0,
    blood_pal: list[str] | None = None,
    bark_striations: bool = False,
    bone_flutes: bool = False,
    overwrite: bool = True,
):
    """Sculpt a high-resolution organic limb, antler branch, fur spike, claw, or tail at 1/168 u."""
    n_sub = max(5, (len(pts) - 1) * subdiv)
    sp, sr = _sample_polyline(pts, radii, n_sub)
    rmax = float(sr.max()) + noise_amp + 3.5
    lo = sp.min(axis=0) - rmax
    hi = sp.max(axis=0) + rmax
    if z_floor is not None:
        lo[2] = max(lo[2], z_floor)
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    shape = np.broadcast_shapes(x.shape, y.shape, z.shape)
    d = np.full(shape, np.float32(1e4), dtype=np.float32)
    t_closest = np.zeros(shape, dtype=np.float32)
    n_segs = len(sp) - 1
    for k in range(n_segs):
        a, b = sp[k], sp[k + 1]
        seg = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], sr[k], sr[k + 1])
        if frost_tip_frac > 0.0 or blood_tip_frac > 0.0:
            better = seg < d
            t_closest = np.where(better, np.float32((k + 0.5) / max(1, n_segs)), t_closest)
        d = smin(d, seg, k=smin_k) if smin_k > 0.0 else np.minimum(d, seg)

    if noise_amp > 1e-4:
        n1 = value_noise_3d(x, y, z, scale=noise_scale, seed=seed) - np.float32(0.5)
        n2 = value_noise_3d(
            x, y, z,
            scale=(noise_scale[0] * 0.45, noise_scale[1] * 0.45, noise_scale[2] * 0.45),
            seed=seed + 37,
        ) - np.float32(0.5)
        d = d + (n1 * np.float32(0.68) + n2 * np.float32(0.32)) * np.float32(noise_amp * 2.0)

    if bark_striations:
        # Crisp micro-voxel charred-bark / sinew muscle grain running along limbs!
        st = (
            np.sin(x * np.float32(0.95) + y * np.float32(0.88)) * np.float32(0.65)
            + np.sin(x * np.float32(1.90) - y * np.float32(1.65) + z * np.float32(0.25)) * np.float32(0.32)
        )
        d = d + st

    if bone_flutes:
        # Organic longitudinal weathered antler ridges & subtle pearling knots!
        fl = np.sin(x * np.float32(0.85) + y * np.float32(0.92) + z * np.float32(0.18)) * np.float32(0.52)
        d = d + fl

    mask = d <= np.float32(0.0)
    if z_floor is not None:
        mask = mask & (z >= np.float32(z_floor))

    if not np.any(mask):
        return

    mottled_fill(
        canvas, sl, x, y, z, mask, pal,
        mat=mat, part=part, scale=(4.8, 4.8, 6.4), seed=seed + 11, overwrite=overwrite,
    )

    if frost_tip_frac > 0.0:
        n_f = value_noise_3d(x, y, z, scale=(4.0, 4.0, 4.0), seed=seed + 61) * np.float32(0.12)
        fm = mask & ((t_closest + n_f) >= np.float32(1.0 - frost_tip_frac))
        if np.any(fm):
            mottled_fill(
                canvas, sl, x, y, z, fm, FUR_FROST_PAL,
                mat=MAT_FROST_FUR, part=part, scale=(3.6, 3.6, 3.6), seed=seed + 67, overwrite=True,
            )

    if blood_tip_frac > 0.0:
        # Crisp subtle dark dried-crimson strictly at the terminal claw tip!
        n_b = value_noise_3d(x, y, z, scale=(3.5, 3.5, 4.5), seed=seed + 83) * np.float32(0.08)
        bm = mask & ((t_closest + n_b) >= np.float32(1.0 - blood_tip_frac))
        if np.any(bm):
            bpal = blood_pal if blood_pal is not None else BLOOD_DRIED_PAL
            mottled_fill(
                canvas, sl, x, y, z, bm, bpal,
                mat=MAT_BLOOD, part=part, scale=(3.0, 3.0, 3.5), seed=seed + 89, overwrite=True,
            )


def _add_fur_spike(
    canvas: VoxelCanvas,
    base: tuple[float, float, float],
    tip: tuple[float, float, float],
    r_base: float,
    r_tip: float = 1.35,
    curve_offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
    frost_tip: float = 0.42,
    part: int = PART_SPINE2,
    seed: int = 200,
):
    """Sculpt a razor-tapered dark-charcoal fur/mane tuft spike with frosted pale bone-ash tip."""
    mid = (
        0.5 * (base[0] + tip[0]) + curve_offset[0],
        0.5 * (base[1] + tip[1]) + curve_offset[1],
        0.5 * (base[2] + tip[2]) + curve_offset[2],
    )
    _add_organic_spline(
        canvas,
        [base, mid, tip],
        [r_base, r_base * 0.58, r_tip],
        FUR_CHARCOAL_PAL,
        mat=MAT_CHAR_FUR,
        part=part,
        seed=seed,
        noise_amp=0.58,
        noise_scale=(4.0, 4.0, 4.8),
        smin_k=0.75,
        subdiv=4,
        frost_tip_frac=frost_tip,
        overwrite=True,
    )


def _add_crimson_bead_chain(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    n_beads: int = 5,
    bead_r: float = 2.5,
    cord_r: float = 1.15,
    pendant: bool = True,
    part: int = PART_ANTLERS,
    seed: int = 400,
):
    """Hang a delicate thin dark-crimson cord with tiny alternating bone/crimson beads + diamond charm."""
    _add_organic_spline(
        canvas, pts, [cord_r] * len(pts), BLOOD_DARK_PAL,
        mat=MAT_WOVEN, part=part, seed=seed, noise_amp=0.14, subdiv=4, z_floor=4.0,
    )
    sp, _ = _sample_polyline(pts, [1.0] * len(pts), max(16, n_beads * 4))
    for i in range(1, n_beads + 1):
        idx = min(len(sp) - 1, int(round(i * (len(sp) - 1) / float(n_beads + 0.35))))
        bx, by, bz = float(sp[idx, 0]), float(sp[idx, 1]), float(sp[idx, 2])
        if bz < 4.0:
            continue
        r = bead_r * (1.0 - 0.10 * (i / float(n_beads)))
        sl, x, y, z = canvas.bbox_slice(bx - r - 3, bx + r + 3, by - r - 3, by + r + 3, bz - r * 1.6 - 3, bz + r * 1.6 + 3)
        if sl is None:
            continue
        m = sd_ellipsoid(x, y, z, bx, by, bz, r, r, r * 1.38) <= np.float32(0.0)
        is_bone = (i % 2 == 0)
        pal = BONE_SKULL_PAL if is_bone else BLOOD_RITUAL_PAL
        mat = MAT_BONE if is_bone else MAT_BLOOD
        mottled_fill(canvas, sl, x, y, z, m, pal, mat=mat, part=part, scale=(3.0, 3.0, 3.0), seed=seed + i * 7)

    if pendant:
        px, py, pz = float(sp[-1, 0]), float(sp[-1, 1]), float(sp[-1, 2]) - 2.6
        if pz > 8.0:
            pr = bead_r * 1.65
            sl, x, y, z = canvas.bbox_slice(px - pr - 3, px + pr + 3, py - pr - 3, py + pr + 3, pz - pr * 2.2 - 3, pz + pr * 2.2 + 3)
            if sl is not None:
                # Faceted bone & dark-crimson diamond talisman charm at tip of chain!
                dx = np.abs(x - np.float32(px)) * np.float32(1.15)
                dy = np.abs(y - np.float32(py)) * np.float32(1.15)
                dz = np.abs(z - np.float32(pz)) * np.float32(0.62)
                d_dia = (dx + dy + dz) - np.float32(pr * 1.28)
                outer = d_dia <= np.float32(0.0)
                inner = d_dia <= np.float32(-pr * 0.50)
                mottled_fill(canvas, sl, x, y, z, outer, BONE_ANTLER_PAL, mat=MAT_BONE, part=part, scale=(3.0, 3.0, 3.0), seed=seed + 91)
                mottled_fill(canvas, sl, x, y, z, inner, BLOOD_RITUAL_PAL, mat=MAT_BLOOD, part=part, scale=(3.0, 3.0, 3.0), seed=seed + 97)


def _add_beaded_cuff(
    canvas: VoxelCanvas,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    part: int,
    seed: int = 500,
    n_rings: int = 2,
    red_accent: bool = True,
):
    """Wrap a finely sculpted bone-and-sinew ritual cuff band around a wrist, forearm, ankle, or antler base."""
    a = np.asarray(p0, dtype=np.float32)
    b = np.asarray(p1, dtype=np.float32)
    ab = b - a
    L = max(float(np.linalg.norm(ab)), 1e-4)
    u = ab / L
    ref = np.array([0.0, 0.0, 1.0], dtype=np.float32) if abs(u[2]) < 0.85 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
    v1 = np.cross(u, ref)
    v1 = v1 / max(float(np.linalg.norm(v1)), 1e-5)
    v2 = np.cross(u, v1)

    pad = radius + 8.0
    lo = np.minimum(a, b) - pad
    hi = np.maximum(a, b) + pad
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    px = x - a[0]
    py = y - a[1]
    pz = z - a[2]
    axial = px * u[0] + py * u[1] + pz * u[2]
    rx = px - axial * u[0]
    ry = py - axial * u[1]
    rz = pz - axial * u[2]
    rad = np.sqrt(rx * rx + ry * ry + rz * rz)
    ang = np.arctan2(rx * v2[0] + ry * v2[1] + rz * v2[2], rx * v1[0] + ry * v1[1] + rz * v1[2])

    in_len = (axial >= np.float32(-1.0)) & (axial <= np.float32(L + 1.0))
    # Dark leather/sinew ritual cuff wrap
    base_m = in_len & (rad >= np.float32(radius - 2.6)) & (rad <= np.float32(radius + 2.2))
    mottled_fill(canvas, sl, x, y, z, base_m, SINEW_DARK_PAL, mat=MAT_WOVEN, part=part, scale=(4.0, 4.0, 4.0), seed=seed)

    # Fine individual weathered bone-bead rings with restrained dark-crimson accent thread!
    for ri in range(n_rings):
        frac = (ri + 0.5) / float(n_rings)
        zc = frac * L
        bead_bump = np.cos(ang * np.float32(14.0 + ri * 2.0)) * np.float32(1.05)
        r_ring = np.float32(radius + 2.55) + bead_bump
        d_tor = np.sqrt((rad - r_ring) ** 2 + (axial - np.float32(zc)) ** 2)
        ring_m = d_tor <= np.float32(2.35)
        if red_accent and n_rings >= 3 and ri == 1:
            is_red = np.cos(ang * np.float32(7.0)) > np.float32(-0.15)
        elif red_accent:
            is_red = np.sin(ang * np.float32(5.0) + np.float32(ri * 1.5)) > np.float32(0.72)
        else:
            is_red = np.zeros(ring_m.shape, dtype=bool)
        mottled_fill(canvas, sl, x, y, z, ring_m & (~is_red), BONE_ANTLER_PAL, mat=MAT_BONE, part=part, scale=(3.2, 3.2, 3.2), seed=seed + ri * 13)
        if np.any(ring_m & is_red):
            mottled_fill(canvas, sl, x, y, z, ring_m & is_red, BLOOD_DARK_PAL, mat=MAT_BLOOD, part=part, scale=(3.0, 3.0, 3.0), seed=seed + ri * 17 + 5)


def _add_spirit_ribbon(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    radii: list[float],
    part: int = PART_SPIRIT_RIBBONS,
    seed: int = 800,
    wisp_noise: float = 0.45,
    gap_thresh: float = 0.08,
):
    """Sculpt a fine, delicate, wispy ruby-magenta spirit-smoke ribbon (much thinner than v1!)."""
    n_sub = max(16, (len(pts) - 1) * 6)
    sp, sr = _sample_polyline(pts, radii, n_sub)
    rmax = float(sr.max()) + wisp_noise + 3.0
    lo = sp.min(axis=0) - rmax
    hi = sp.max(axis=0) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    shape = np.broadcast_shapes(x.shape, y.shape, z.shape)
    d = np.full(shape, np.float32(1e4), dtype=np.float32)
    for k in range(len(sp) - 1):
        a, b = sp[k], sp[k + 1]
        seg = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], sr[k], sr[k + 1])
        d = smin(d, seg, k=0.90)

    n1 = value_noise_3d(x, y, z, scale=(5.2, 5.2, 6.4), seed=seed) - np.float32(0.5)
    n_gap = value_noise_3d(x, y, z, scale=(4.8, 4.8, 5.8), seed=seed + 53)
    d_w = d + n1 * np.float32(wisp_noise * 2.0)

    outer = (d_w <= np.float32(0.55)) & (n_gap > np.float32(gap_thresh))
    mid = (d_w <= np.float32(-0.15)) & (n_gap > np.float32(gap_thresh * 0.5))
    core = (d_w <= np.float32(-0.80))

    mottled_fill(canvas, sl, x, y, z, outer & (~mid), SPIRIT_EDGE_PAL, mat=MAT_BLOOD, part=part, scale=(3.6, 3.6, 3.6), seed=seed + 19, overwrite=False)
    canvas.fill_mask(sl, mid & (~core), color=SPIRIT_MID_LIN, mat=MAT_SPIRIT_GLOW, part=part, overwrite=True)
    canvas.fill_mask(sl, core, color=SPIRIT_CORE_LIN, mat=MAT_SPIRIT_GLOW, part=part, overwrite=True)


# -----------------------------------------------------------------------------
# Local Per-Part Baked Crevice AO & Tactile Edge Lift (Fast & Crisp at 1/168 u!)
# -----------------------------------------------------------------------------

def _bake_wendigo_shading_local(canvas: VoxelCanvas):
    """Apply subtle crevice AO & crisp bone/fur top-edge lift on a local part canvas."""
    occ = canvas.occ
    if not np.any(occ):
        return
    xs = np.where(occ.any(axis=(1, 2)))[0]
    ys = np.where(occ.any(axis=(0, 2)))[0]
    zs = np.where(occ.any(axis=(0, 1)))[0]
    pad = 8
    x0, x1 = max(0, int(xs[0]) - pad), min(canvas.nx, int(xs[-1]) + pad + 1)
    y0, y1 = max(0, int(ys[0]) - pad), min(canvas.ny, int(ys[-1]) + pad + 1)
    z0, z1 = max(0, int(zs[0]) - pad), min(canvas.nz, int(zs[-1]) + pad + 1)
    sl = (slice(x0, x1), slice(y0, y1), slice(z0, z1))
    occ_sub = occ[sl]
    occ_f = occ_sub.astype(np.float32)

    fc = face_neighbor_count(occ_sub)
    surface = occ_sub & (fc < 6)
    si, sj, sk = np.where(surface)
    if len(si) == 0:
        return

    # Scaled AO neighborhoods for 1/168 u micro-voxels (fast O(N) integral box sums!)
    dens_sm = box_sum_3d(occ_f, r=3)[si, sj, sk] / np.float32(343.0)
    dens_lg = box_sum_3d(occ_f, r=7)[si, sj, sk] / np.float32(3375.0)
    pocket = np.clip((dens_lg - np.float32(0.18)) * np.float32(1.0 / 0.42), np.float32(0.0), np.float32(1.0))
    tip_expose = np.clip((np.float32(0.32) - dens_sm) * np.float32(1.0 / 0.24), np.float32(0.0), np.float32(1.0))

    smooth = gaussian_smooth_3d(occ_f, sigma=2.4)
    sp = np.pad(smooth, 1, mode="constant", constant_values=0.0)
    gx = (sp[si + 2, sj + 1, sk + 1] - sp[si, sj + 1, sk + 1]) * np.float32(0.5)
    gy = (sp[si + 1, sj + 2, sk + 1] - sp[si + 1, sj, sk + 1]) * np.float32(0.5)
    gz = (sp[si + 1, sj + 1, sk + 2] - sp[si + 1, sj + 1, sk]) * np.float32(0.5)
    inv_g = np.float32(1.0) / np.sqrt(gx * gx + gy * gy + gz * gz + np.float32(1e-8))
    nz_s = -gz * inv_g

    up = np.clip(nz_s, np.float32(0.0), np.float32(1.0))
    down = np.clip(-nz_s, np.float32(0.0), np.float32(1.0))

    mat_s = canvas.mat[sl][si, sj, sk]
    part_s = canvas.part[sl][si, sj, sk]

    w = np.ones(len(si), dtype=np.float32)
    w[mat_s == MAT_SPIRIT_GLOW] = np.float32(0.0)
    w[mat_s == MAT_BLOOD] = np.float32(0.25)
    w[part_s == PART_LOINCLOTH] = np.float32(0.35)

    sh = w * (
        np.float32(0.27) * pocket
        + np.float32(0.14) * down * (np.float32(0.5) + np.float32(0.5) * pocket)
    )
    mul_r = np.clip(np.float32(1.0) - np.float32(0.92) * sh, np.float32(0.42), np.float32(1.0))
    mul_g = np.clip(np.float32(1.0) - np.float32(0.96) * sh, np.float32(0.40), np.float32(1.0))
    mul_b = np.clip(np.float32(1.0) - np.float32(0.95) * sh, np.float32(0.40), np.float32(1.0))

    lift = w * (np.float32(0.14) * up + np.float32(0.09) * tip_expose * (np.float32(0.45) + np.float32(0.55) * up))
    mul_r = mul_r * (np.float32(1.0) + lift * np.float32(1.04))
    mul_g = mul_g * (np.float32(1.0) + lift * np.float32(1.01))
    mul_b = mul_b * (np.float32(1.0) + lift * np.float32(0.96))

    cols = canvas.rgb[sl][si, sj, sk]
    cols[:, 0] *= mul_r
    cols[:, 1] *= mul_g
    cols[:, 2] *= mul_b

    non_em = mat_s != MAT_SPIRIT_GLOW
    cols[non_em] = np.clip(cols[non_em], np.float32(0.0), np.float32(1.0))
    canvas.rgb[sl][si, sj, sk] = cols


# -----------------------------------------------------------------------------
# Zone 1: Shorter, Low-Crouched Muscular Digitigrade Legs & Skeletal Clawed Feet
# -----------------------------------------------------------------------------

def _build_clawed_foot(
    canvas: VoxelCanvas,
    ankle: tuple[float, float, float],
    side: int,  # -1 = right (-X), +1 = left (+X)
    yaw_deg: float,
    part: int,
    seed: int,
):
    """Sculpt a huge articulated pale-bone digitigrade foot with 4 splayed toes & subtle blood-tipped talons."""
    ax, ay, az = ankle
    yr = math.radians(yaw_deg)
    fx, fy = math.sin(yr), -math.cos(yr)
    rx, ry = math.cos(yr), math.sin(yr)

    # Low, muscular tarsus dropping swiftly from low ankle (Z=46..48) to broad splayed footpad!
    p_met = (ax + fx * 34.0, ay + fy * 34.0, 20.0)
    p_ball = (ax + fx * 54.0, ay + fy * 54.0, 12.5)

    # Dark furred / sinewy tarsus base
    _add_organic_spline(
        canvas,
        [(ax, ay, az), (ax + fx * 16.0, ay + fy * 16.0, 32.0), p_met, p_ball],
        [18.5, 16.5, 18.8, 20.5],
        FUR_CHARCOAL_PAL,
        mat=MAT_CHAR_FUR,
        part=part,
        seed=seed,
        noise_amp=1.05,
        bark_striations=True,
        z_floor=0.0,
    )
    # Sculpted bleached metatarsal bone ridges fanning across top of foot instep (iconic in ref_wendigo.jpg!)
    for bi in range(4):
        lat_m = (bi - 1.5) * 8.2
        _add_organic_spline(
            canvas,
            [
                (ax + fx * 10.0 + rx * lat_m * 0.45, ay + fy * 10.0 + ry * lat_m * 0.45, 36.0),
                (p_met[0] + rx * lat_m * 0.80, p_met[1] + ry * lat_m * 0.80, 27.5 - abs(bi - 1.5) * 1.6),
                (p_ball[0] + rx * lat_m, p_ball[1] + ry * lat_m, 20.5 - abs(bi - 1.5) * 1.4),
            ],
            [4.8, 5.4, 5.2],
            BONE_CLAW_PAL,
            mat=MAT_BONE,
            part=part,
            seed=seed + 7 + bi * 5,
            noise_amp=0.55,
            z_floor=3.0,
        )
    # Rear dewclaw / heel spur (pale bone, subtle dark crimson ONLY at tip!)
    _add_organic_spline(
        canvas,
        [(ax - fx * 4.0, ay - fy * 4.0, 24.0), (ax - fx * 22.0, ay - fy * 22.0, 15.0), (ax - fx * 34.0, ay - fy * 34.0, 4.0)],
        [6.4, 4.2, 1.4],
        BONE_CLAW_PAL,
        mat=MAT_BONE,
        part=part,
        seed=seed + 29,
        noise_amp=0.35,
        blood_tip_frac=0.20,
        z_floor=0.0,
    )

    # 4 HUGE splayed articulated pale-bone toes + long curved scythe talons (80% clean bone, 19% dried crimson tip!)
    toe_specs = [
        (-20.0 * side, -34.0 * side, 30.0, 36.0, 7.6),  # Outer toe
        ( -7.2 * side, -11.0 * side, 38.0, 44.0, 8.6),  # Outer-mid toe
        (  7.2 * side,  10.0 * side, 39.0, 45.0, 8.8),  # Inner-mid toe
        ( 19.5 * side,  32.0 * side, 29.0, 34.0, 7.2),  # Inner toe
    ]
    for ti, (lat, sdeg, tlen, clen, brad) in enumerate(toe_specs):
        tr = math.radians(yaw_deg + sdeg)
        tfx, tfy = math.sin(tr), -math.cos(tr)
        bx = p_ball[0] + rx * lat
        by = p_ball[1] + ry * lat
        kn = (bx + tfx * (tlen * 0.52), by + tfy * (tlen * 0.52), 21.5)
        jt = (bx + tfx * tlen, by + tfy * tlen, 17.5)
        c_mid = (jt[0] + tfx * (clen * 0.58), jt[1] + tfy * (clen * 0.58), 12.2)
        c_tip = (jt[0] + tfx * clen, jt[1] + tfy * clen, 1.5)

        # Articulated bony phalanx with distinct sculpted knuckle joint!
        _add_organic_spline(
            canvas,
            [(bx, by, 15.5), kn, jt],
            [brad, brad * 0.92, brad * 0.72],
            BONE_CLAW_PAL,
            mat=MAT_BONE,
            part=part,
            seed=seed + 40 + ti * 11,
            noise_amp=0.45,
            bone_flutes=True,
            z_floor=0.0,
        )
        # Sculpted knuckle condyle bump at mid-toe joint
        sl_k, xk, yk, zk = canvas.bbox_slice(kn[0] - brad - 4, kn[0] + brad + 4, kn[1] - brad - 4, kn[1] + brad + 4, kn[2] - brad - 4, kn[2] + brad + 4)
        if sl_k is not None:
            mk = sd_ellipsoid(xk, yk, zk, kn[0], kn[1], kn[2] + 1.5, brad * 0.98, brad * 0.98, brad * 0.85) <= np.float32(0.0)
            mottled_fill(canvas, sl_k, xk, yk, zk, mk, BONE_SKULL_PAL, mat=MAT_BONE, part=part, scale=(3.5, 3.5, 3.5), seed=seed + 60 + ti)

        # Razor-curved pale-ivory talon with ONLY terminal ~19% subtle dark dried crimson!
        _add_organic_spline(
            canvas,
            [jt, c_mid, c_tip],
            [brad * 0.70, brad * 0.44, 1.5],
            BONE_CLAW_PAL,
            mat=MAT_BONE,
            part=part,
            seed=seed + 80 + ti * 11,
            noise_amp=0.25,
            blood_tip_frac=0.19,
            z_floor=0.0,
        )

    # Heavy bone-and-sinew ankle cuff sitting tightly above the low ankle!
    _add_beaded_cuff(
        canvas,
        (ax, ay, az - 5.0),
        (ax + fx * 5.0, ay + fy * 5.0, az + 19.0),
        radius=19.8,
        part=part,
        seed=seed + 130,
        n_rings=3,
        red_accent=True,
    )


def _build_single_leg_canvas(side: int) -> VoxelCanvas:
    """Build one compact, low-crouched muscular digitigrade hind leg in its own tight local grid."""
    if side < 0:
        s_tag, p_th, p_sh, p_ft, y_foot, seed_base = "r", PART_THIGH_R, PART_SHIN_R, PART_FOOT_R, -18.0, 1000
        canvas = VoxelCanvas.from_bounds(xmin=-212.0, xmax=-8.0, ymin=-40.0, ymax=212.0, zmin=0.0, zmax=205.0)
    else:
        s_tag, p_th, p_sh, p_ft, y_foot, seed_base = "l", PART_THIGH_L, PART_SHIN_L, PART_FOOT_L, 16.0, 1200
        canvas = VoxelCanvas.from_bounds(xmin=8.0, xmax=206.0, ymin=-62.0, ymax=202.0, zmin=0.0, zmax=205.0)

    hip = WENDIGO_JOINTS_V[f"thigh_{s_tag}"]
    knee = WENDIGO_JOINTS_V[f"shin_{s_tag}"]
    ankle = WENDIGO_JOINTS_V[f"foot_{s_tag}"]

    # Compact, powerful, crouched thigh angling forward from low pelvis to tight folded knee!
    th_mid = (
        0.5 * (hip[0] + knee[0]) + side * 8.0,
        0.5 * (hip[1] + knee[1]) - 6.0,
        0.5 * (hip[2] + knee[2]) + 11.0,
    )
    _add_organic_spline(
        canvas,
        [hip, th_mid, knee],
        [33.0, 31.5, 25.0],
        FUR_CHARCOAL_PAL,
        mat=MAT_CHAR_FUR,
        part=p_th,
        seed=seed_base,
        noise_amp=1.55,
        bark_striations=True,
    )
    # Frosted bone-ash shaggy knee crest & sculpted patella spikes (matching ref_wendigo.jpg!)
    for ki in range(7):
        ang = (ki - 3) * 0.28
        base_k = (knee[0] + side * 5.0 + math.sin(ang) * 7.5, knee[1] - 11.0, knee[2] + 9.0 - abs(ki - 3) * 3.8)
        tip_k = (base_k[0] + side * 14.0, base_k[1] - 19.0, base_k[2] + 10.0 - ki * 2.5)
        _add_fur_spike(canvas, base_k, tip_k, 6.2, 1.4, frost_tip=0.58, part=p_th, seed=seed_base + 20 + ki * 5)

    # Compact, muscular digitigrade shin folding steeply down-back from knee to low ankle!
    sh_mid = (
        0.5 * (knee[0] + ankle[0]) + side * 4.0,
        0.5 * (knee[1] + ankle[1]) + 8.0,
        0.5 * (knee[2] + ankle[2]) + 3.0,
    )
    _add_organic_spline(
        canvas,
        [knee, sh_mid, ankle],
        [24.5, 21.5, 18.2],
        FUR_CHARCOAL_PAL,
        mat=MAT_CHAR_FUR,
        part=p_sh,
        seed=seed_base + 50,
        noise_amp=1.35,
        bark_striations=True,
    )
    # Jagged dark-charcoal calf fur spikes trailing behind shin
    for si in range(5):
        f = 0.20 + si * 0.16
        bx = knee[0] * (1.0 - f) + ankle[0] * f
        by = knee[1] * (1.0 - f) + ankle[1] * f + 12.0
        bz = knee[2] * (1.0 - f) + ankle[2] * f
        _add_fur_spike(
            canvas, (bx, by, bz), (bx + side * 7.0, by + 22.0, bz - 12.0),
            5.6, 1.35, frost_tip=0.36, part=p_sh, seed=seed_base + 70 + si * 7,
        )

    _build_clawed_foot(canvas, ankle, side=side, yaw_deg=y_foot, part=p_ft, seed=seed_base + 100)
    return canvas


# -----------------------------------------------------------------------------
# Zone 2: Low Predatory Pelvis, Crisp 1/168 u Navajo Diamond Loincloth & Fur Skirt
# -----------------------------------------------------------------------------

def _add_navajo_woven_banner(
    canvas: VoxelCanvas,
    top_center: tuple[float, float, float],
    width_top: float,
    width_bot: float,
    height: float,
    yaw_deg: float = 0.0,
    tilt_out: float = 0.10,
    thick: float = 5.4,
    part: int = PART_LOINCLOTH,
    seed: int = 1500,
):
    """Sculpt a razor-crisp 1/168 u Navajo stepped-diamond & chevron woven crimson/ivory loincloth!"""
    cx, cy, cz_top = top_center
    yr = math.radians(yaw_deg)
    nx_u, ny_u = -math.sin(yr), -math.cos(yr)
    wx_u, wy_u = math.cos(yr), -math.sin(yr)

    w_max = max(width_top, width_bot) * 0.5 + 14.0
    lo_x = cx - w_max - abs(nx_u * height * tilt_out) - 8.0
    hi_x = cx + w_max + abs(nx_u * height * tilt_out) + 8.0
    lo_y = cy - w_max - abs(ny_u * height * tilt_out) - 8.0
    hi_y = cy + w_max + abs(ny_u * height * tilt_out) + 8.0
    lo_z = max(4.0, cz_top - height - 16.0)
    hi_z = cz_top + 6.0

    sl, x, y, z = canvas.bbox_slice(lo_x, hi_x, lo_y, hi_y, lo_z, hi_z, pad=1.0)
    if sl is None:
        return

    v = np.float32(cz_top) - z
    frac = np.clip(v / np.float32(max(height, 1.0)), np.float32(0.0), np.float32(1.2))
    billow = frac * np.float32(height * tilt_out) + np.sin(frac * np.float32(4.2)) * np.float32(2.8)
    dx = x - np.float32(cx)
    dy = y - np.float32(cy)
    u_w = dx * np.float32(wx_u) + dy * np.float32(wy_u)
    u_n = dx * np.float32(nx_u) + dy * np.float32(ny_u) - billow
    pleat = np.cos(u_w * np.float32(0.16)) * np.float32(1.1)
    u_n = u_n - pleat

    half_w = (
        np.float32(width_top) * (np.float32(1.0) - np.minimum(frac, np.float32(1.0)))
        + np.float32(width_bot) * np.minimum(frac, np.float32(1.0))
    ) * np.float32(0.5)
    # Sharp V-tapered Navajo banner hem + fine crimson fringe tassels!
    v_hem = np.float32(height) - np.abs(u_w) * np.float32(0.62)
    fringe_wave = np.sin(u_w * np.float32(1.15) + np.float32(seed)) * np.float32(6.5)
    in_body = (
        (v >= np.float32(0.0))
        & (v <= v_hem + np.maximum(fringe_wave, np.float32(0.0)))
        & (np.abs(u_w) <= half_w)
        & (np.abs(u_n) <= np.float32(thick * 0.5))
    )
    in_fringe = v > (v_hem - np.float32(3.0))
    fringe_gap = in_fringe & (np.cos(u_w * np.float32(1.35)) < np.float32(-0.10))
    mask = in_body & (~fringe_gap)
    if not np.any(mask):
        return

    # Base rich desert crimson hand-loomed wool
    mottled_fill(
        canvas, sl, x, y, z, mask, NAVAJO_CRIMSON_PAL,
        mat=MAT_WOVEN, part=part, scale=(4.0, 4.0, 5.0), seed=seed, overwrite=True,
    )

    # --- RAZOR-CRISP 2X-RESOLUTION NAVAJO STEPPED-DIAMOND & CHEVRON TEXTILE PATTERN! ---
    # Quantized onto crisp 2.0-voxel loom steps -> unmistakable stepped-diamond weaving!
    qu = np.floor(np.abs(u_w) / np.float32(2.0)) * np.float32(2.0)
    # Vertical repeat = 48 voxels along v -> 2-3 bold nested stepped diamonds!
    v_mod = np.mod(v - np.float32(14.0), np.float32(48.0)) - np.float32(24.0)
    qv = np.floor(np.abs(v_mod) / np.float32(2.0)) * np.float32(2.0)
    d_dia = qu * np.float32(1.12) + qv * np.float32(0.74)

    # Double-nested crisp ivory stepped diamonds + center ivory star + dark obsidian loom outlines!
    ivory_dia = (
        ((d_dia >= np.float32(13.2)) & (d_dia <= np.float32(17.4)))
        | ((d_dia >= np.float32(5.6)) & (d_dia <= np.float32(8.8)))
        | (d_dia <= np.float32(2.8))
    )
    dark_dia = (
        ((d_dia > np.float32(17.4)) & (d_dia <= np.float32(19.8)))
        | ((d_dia > np.float32(11.0)) & (d_dia < np.float32(13.2)))
        | ((d_dia > np.float32(8.8)) & (d_dia <= np.float32(10.4)))
    )

    # Side geometric ivory & obsidian border stripes with stepped zigzag teeth!
    edge_dist = half_w - np.abs(u_w)
    zig = np.mod(np.floor(v / np.float32(5.0)), np.float32(2.0)) * np.float32(1.4)
    ivory_edge = (edge_dist >= np.float32(2.2)) & (edge_dist <= np.float32(5.0) + zig) & (~in_fringe)
    dark_edge = (edge_dist < np.float32(2.2)) & (~in_fringe)

    # Top woven Navajo header chevron band
    top_band = (v >= np.float32(3.0)) & (v <= np.float32(11.5))
    ivory_top = top_band & (np.abs(np.mod(np.abs(u_w) + v * np.float32(0.9), np.float32(9.0)) - np.float32(4.5)) < np.float32(2.1))
    dark_top = ((v >= np.float32(11.5)) & (v <= np.float32(13.5))) | ((v >= np.float32(1.0)) & (v < np.float32(3.0)))

    dark_m = mask & (dark_dia | dark_edge | dark_top) & (~in_fringe)
    ivory_m = mask & (ivory_dia | ivory_edge | ivory_top) & (~in_fringe)
    mottled_fill(canvas, sl, x, y, z, dark_m, NAVAJO_DARK_PAL, mat=MAT_WOVEN, part=part, scale=(3.0, 3.0, 3.0), seed=seed + 19)
    mottled_fill(canvas, sl, x, y, z, ivory_m, NAVAJO_IVORY_PAL, mat=MAT_WOVEN, part=part, scale=(3.0, 3.0, 3.0), seed=seed + 29)


def _build_pelvis_and_regalia_canvas() -> VoxelCanvas:
    """Zone 2: Low lean pelvis, frosted fur hip mantle & crisp Navajo geometric diamond loincloths."""
    px, py, pz = WENDIGO_JOINTS_V["pelvis"]  # (0, 132, 128)
    canvas = VoxelCanvas.from_bounds(xmin=-116.0, xmax=116.0, ymin=42.0, ymax=232.0, zmin=4.0, zmax=186.0)

    # Compact lean athletic pelvic block
    sl, x, y, z = canvas.bbox_slice(px - 68, px + 68, py - 46, py + 52, pz - 38, pz + 44)
    if sl is not None:
        d_pel = sd_ellipsoid(x, y, z, px, py, pz, 48.0, 32.0, 30.0)
        d_hip_l = sd_ellipsoid(x, y, z, px + 34.0, py + 4.0, pz - 4.0, 25.0, 24.0, 24.0)
        d_hip_r = sd_ellipsoid(x, y, z, px - 34.0, py + 4.0, pz - 4.0, 25.0, 24.0, 24.0)
        d = smin(d_pel, np.minimum(d_hip_l, d_hip_r), k=5.5)
        n = value_noise_3d(x, y, z, scale=(7.0, 7.0, 7.0), seed=1400) - np.float32(0.5)
        m = (d + n * np.float32(2.8)) <= np.float32(0.0)
        mottled_fill(canvas, sl, x, y, z, m, FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=PART_PELVIS, scale=(5.8, 5.8, 6.8), seed=1405)

    # Woven crimson-and-bone ceremonial waist sash belt cinching the low lean hips!
    belt_pts = []
    for k in range(17):
        ang = (k / 16.0) * math.tau
        bx = px + math.sin(ang) * 53.0
        by = py - math.cos(ang) * 36.5
        bz = pz + 11.0 - math.cos(ang) * 6.5
        belt_pts.append((bx, by, bz))
    _add_organic_spline(
        canvas, belt_pts, [6.2] * len(belt_pts), NAVAJO_CRIMSON_PAL,
        mat=MAT_WOVEN, part=PART_PELVIS, seed=1420, noise_amp=0.55, subdiv=3,
    )
    # Frosted pale-bone hip mantle pelts draped over top of both haunches (iconic in ref_wendigo.jpg!)
    for side in (-1, 1):
        for k in range(9):
            ang = math.radians(side * (26.0 + k * 16.5))
            bx = px + math.sin(ang) * 48.0
            by = py - math.cos(ang) * 34.0
            bz = pz + 14.0
            tx = px + math.sin(ang) * 84.0
            ty = py - math.cos(ang) * 50.0
            tz = pz - 38.0 - (k % 3) * 11.0
            _add_fur_spike(
                canvas, (bx, by, bz), (tx, ty, tz),
                r_base=10.5, r_tip=2.0,
                curve_offset=(side * 7.0, 0.0, 7.0),
                frost_tip=0.64,
                part=PART_LOINCLOTH,
                seed=1450 + side * 40 + k * 7,
            )

    # Layered ragged dark-charcoal fur skirt strips framing the Navajo banners
    for k in range(12):
        ang = math.radians(-162.0 + k * 29.5)
        if abs(ang) < math.radians(32.0):
            continue  # Wide open front window for Navajo diamond banners!
        bx = px + math.sin(ang) * 44.0
        by = py - math.cos(ang) * 31.0
        bz = pz - 2.0
        tx = px + math.sin(ang) * 62.0
        ty = py - math.cos(ang) * 40.0
        tz = pz - 84.0 - (k % 3) * 12.0
        _add_fur_spike(
            canvas, (bx, by, bz), (tx, ty, tz),
            r_base=9.2, r_tip=1.8,
            curve_offset=(math.sin(ang) * 8.0, -math.cos(ang) * 5.0, 0.0),
            frost_tip=0.25,
            part=PART_LOINCLOTH,
            seed=1490 + k * 9,
        )

    # --- PRIMARY FRONT-RIGHT NAVAJO GEOMETRIC DIAMOND LOINCLOTH (100% Unobstructed in SE All-Fours Stance!) ---
    # Hangs cleanly between the crouched rear right haunch (Y=132) and the forward grounded right arm (Y=-12..-110)!
    _add_navajo_woven_banner(
        canvas,
        top_center=(px - 22.0, py - 30.0, pz),
        width_top=58.0,
        width_bot=48.0,
        height=112.0,
        yaw_deg=-38.0,
        tilt_out=0.11,
        thick=5.4,
        part=PART_LOINCLOTH,
        seed=1520,
    )
    # --- SECONDARY FRONT-CENTER NAVAJO BANNER (Visible from S / SW / Mid-Slash!) ---
    _add_navajo_woven_banner(
        canvas,
        top_center=(px + 12.0, py - 42.0, pz),
        width_top=44.0,
        width_bot=36.0,
        height=106.0,
        yaw_deg=14.0,
        tilt_out=0.08,
        thick=5.0,
        part=PART_LOINCLOTH,
        seed=1550,
    )
    # --- BACK NAVAJO GEOMETRIC WOVEN SASH PANEL (NW Back-Quarter Showcase!) ---
    _add_navajo_woven_banner(
        canvas,
        top_center=(px, py + 36.0, pz - 2.0),
        width_top=54.0,
        width_bot=44.0,
        height=102.0,
        yaw_deg=180.0,
        tilt_out=0.10,
        thick=5.2,
        part=PART_LOINCLOTH,
        seed=1580,
    )
    return canvas


# -----------------------------------------------------------------------------
# Zone 3: Elongated Low-Sloping Gaunt Torso, Sculpted Ribcage, Shoulder Mantle & Spiky Mane
# -----------------------------------------------------------------------------

def _build_lower_torso_canvas() -> VoxelCanvas:
    """Zone 3A: Long, gaunt, low-sloping quadrupedal lumbar waist & sculpted predatory ribcage (PART_SPINE1)."""
    p_pel = WENDIGO_JOINTS_V["pelvis"]  # (0, 132, 128)
    p_sp1 = WENDIGO_JOINTS_V["spine1"]  # (0, 56, 184)
    p_sp2 = WENDIGO_JOINTS_V["spine2"]  # (0, -24, 256)
    p_mid = (0.0, -8.0, 242.0)
    canvas = VoxelCanvas.from_bounds(xmin=-76.0, xmax=76.0, ymin=-56.0, ymax=178.0, zmin=94.0, zmax=298.0)

    # Elongated gaunt predatory spine sweeping low & forward from pelvis to hunched ribcage!
    _add_organic_spline(
        canvas,
        [p_pel, (0.0, 94.0, 155.0), p_sp1, (0.0, 18.0, 218.0), p_mid],
        [32.5, 25.5, 26.5, 33.5, 40.5],
        FUR_CHARCOAL_PAL,
        mat=MAT_CHAR_FUR,
        part=PART_SPINE1,
        seed=1600,
        noise_amp=1.55,
        bark_striations=True,
    )

    # 6 pairs of sculpted gaunt ribcage arches wrapping perpendicular to the low sloping spine!
    for side in (-1, 1):
        for ri in range(6):
            frac = ri / 5.0
            ry_c = 104.0 - frac * 102.0
            rz_c = 152.0 + frac * 84.0
            w_rib = 24.0 + frac * 16.5
            _add_organic_spline(
                canvas,
                [
                    (side * 10.0, ry_c + 12.0, rz_c + 20.0),
                    (side * w_rib, ry_c + 1.0, rz_c + 2.0),
                    (side * (w_rib * 0.65), ry_c - 12.0, rz_c - 18.0),
                ],
                [3.8, 4.5, 3.2],
                FUR_DEEP_PAL,
                mat=MAT_CHAR_FUR,
                part=PART_SPINE1,
                seed=1620 + side * 20 + ri * 5,
                noise_amp=0.55,
            )

    # Sweeping shaggy dark-charcoal dorsal fur mantle tufts cascading backward along the low arched back!
    for vi in range(5):
        frac = vi / 4.0
        vy = 116.0 - frac * 112.0
        vz = 148.0 + frac * 94.0
        _add_fur_spike(
            canvas,
            (0.0, vy + 12.0, vz + 18.0),
            (0.0, vy + 46.0 + frac * 12.0, vz + 26.0 + frac * 8.0),
            r_base=8.8, r_tip=1.6,
            curve_offset=(0.0, 8.0, 10.0),
            frost_tip=0.26,
            part=PART_SPINE1,
            seed=1645 + vi * 7,
        )
        for side in (-1, 1):
            _add_fur_spike(
                canvas,
                (side * (12.0 + frac * 6.0), vy + 10.0, vz + 12.0),
                (side * (24.0 + frac * 8.0), vy + 38.0 + frac * 10.0, vz + 6.0),
                r_base=7.2, r_tip=1.5,
                curve_offset=(side * 4.0, 6.0, 4.0),
                frost_tip=0.20,
                part=PART_SPINE1,
                seed=1670 + side * 20 + vi * 7,
            )
    return canvas


def _build_upper_torso_mane_canvas() -> VoxelCanvas:
    """Zone 3B: Broad hunched all-fours chest, frosted shoulder mantle, sweeping spiky mane & neck."""
    p_sp2 = WENDIGO_JOINTS_V["spine2"]  # (0, -24, 256)
    p_nk = WENDIGO_JOINTS_V["neck"]     # (0, -86, 294)
    p_hd = WENDIGO_JOINTS_V["head"]     # (0, -140, 304)
    canvas = VoxelCanvas.from_bounds(xmin=-142.0, xmax=142.0, ymin=-178.0, ymax=140.0, zmin=112.0, zmax=408.0)

    # Broad hunched predatory chest, sculpted shoulder blades & upper ribcage (PART_SPINE2)
    sl, x, y, z = canvas.bbox_slice(-102, 102, -108, 60, 198, 344)
    if sl is not None:
        d_chest = sd_rotated_ellipsoid(x, y, z, 0.0, -26.0, 258.0, 46.0, 40.0, 56.0, rot=(-50.0, 0.0, 0.0))
        d_sh_l = sd_ellipsoid(x, y, z,  54.0, -32.0, 260.0, 28.5, 28.0, 26.5)
        d_sh_r = sd_ellipsoid(x, y, z, -54.0, -32.0, 260.0, 28.5, 28.0, 26.5)
        d_hump = sd_rotated_ellipsoid(x, y, z, 0.0, -6.0, 294.0, 38.0, 32.0, 34.0, rot=(-52.0, 0.0, 0.0))
        # Prominent dorsal scapulae (protruding shoulder blade ridges!) for awesome NW & SE silhouette!
        d_scap_l = sd_rotated_ellipsoid(x, y, z,  27.0, 4.0, 284.0, 14.5, 13.5, 30.0, rot=(-44.0, 0.0, 15.0))
        d_scap_r = sd_rotated_ellipsoid(x, y, z, -27.0, 4.0, 284.0, 14.5, 13.5, 30.0, rot=(-44.0, 0.0, -15.0))
        d = smin(smin(d_chest, d_hump, k=6.5), np.minimum(d_sh_l, d_sh_r), k=6.0)
        d = smin(d, np.minimum(d_scap_l, d_scap_r), k=3.8)
        n = value_noise_3d(x, y, z, scale=(6.2, 6.2, 7.6), seed=1650) - np.float32(0.5)
        st = np.sin(x * np.float32(0.80) + z * np.float32(0.42)) * np.float32(0.75)
        m = (d + n * np.float32(3.0) + st) <= np.float32(0.0)
        mottled_fill(canvas, sl, x, y, z, m, FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=PART_SPINE2, scale=(5.4, 5.4, 6.8), seed=1655)

    # Frosted pale-bone layered shaggy shoulder mantle pauldrons + exposed scapula ridge crest!
    for side in (-1, 1):
        cap_pts = [
            (side * 28.0, -56.0, 282.0),
            (side * 58.0, -38.0, 286.0),
            (side * 82.0, -14.0, 274.0),
            (side * 72.0,  16.0, 260.0),
        ]
        _add_organic_spline(
            canvas, cap_pts, [10.0, 13.5, 11.8, 7.5], FUR_FROST_PAL,
            mat=MAT_FROST_FUR, part=PART_SPINE2, seed=1680 + side * 11, noise_amp=1.10,
        )
        # Exposed pale-bone scapula spine ridge cresting over top of shoulder blade!
        _add_organic_spline(
            canvas,
            [(side * 24.0, 14.0, 294.0), (side * 46.0, -12.0, 292.0), (side * 70.0, -30.0, 280.0)],
            [5.4, 6.2, 4.8], BONE_CLAW_PAL,
            mat=MAT_BONE, part=PART_SPINE2, seed=1690 + side * 13, noise_amp=0.50, bone_flutes=True,
        )
        # Layered jagged frosted fur tufts cascading down & back off each shoulder
        for si in range(8):
            ang = math.radians(-34.0 + si * 19.0)
            bx = side * (50.0 + math.cos(ang) * 20.0)
            by = -34.0 + math.sin(ang) * 26.0
            bz = 278.0 - si * 3.2
            tx = bx + side * (28.0 - si * 1.8)
            ty = by + 22.0 + si * 4.5
            tz = bz - 22.0 - (si % 2) * 12.0
            _add_fur_spike(
                canvas, (bx, by, bz), (tx, ty, tz),
                r_base=8.0, r_tip=1.5, frost_tip=0.60,
                part=PART_SPINE2, seed=1700 + side * 40 + si * 7,
            )

    # --- HUNCHED SPIKY DARK-CHARCOAL BACK & NECK MANE WITH FROSTED BONE TIPS! ---
    mane_rows = [
        # (bx, by, bz, tx, ty, tz, r_base, frost)
        (  0.0, -78.0, 310.0,   0.0, -16.0, 384.0, 10.8, 0.48),
        (-18.0, -72.0, 304.0, -40.0, -10.0, 374.0, 10.0, 0.50),
        ( 18.0, -72.0, 304.0,  40.0, -10.0, 374.0, 10.0, 0.50),
        (  0.0, -52.0, 304.0,   0.0,  22.0, 370.0, 11.2, 0.52),
        (-28.0, -50.0, 296.0, -64.0,  16.0, 354.0, 10.2, 0.54),
        ( 28.0, -50.0, 296.0,  64.0,  16.0, 354.0, 10.2, 0.54),
        (  0.0, -24.0, 296.0,   0.0,  56.0, 354.0, 11.0, 0.54),
        (-30.0, -22.0, 288.0, -68.0,  46.0, 334.0,  9.8, 0.50),
        ( 30.0, -22.0, 288.0,  68.0,  46.0, 334.0,  9.8, 0.50),
        (  0.0,   2.0, 282.0,   0.0,  78.0, 326.0, 10.2, 0.46),
        (-26.0,   4.0, 274.0, -56.0,  68.0, 308.0,  8.8, 0.44),
        ( 26.0,   4.0, 274.0,  56.0,  68.0, 308.0,  8.8, 0.44),
        (  0.0,  24.0, 260.0,   0.0,  84.0, 292.0,  9.2, 0.42),
        (-20.0,  26.0, 252.0, -44.0,  76.0, 278.0,  7.8, 0.40),
        ( 20.0,  26.0, 252.0,  44.0,  76.0, 278.0,  7.8, 0.40),
        (  0.0,  42.0, 234.0,   0.0,  92.0, 256.0,  8.2, 0.38),
    ]
    for mi, (bx, by, bz, tx, ty, tz, rb, fr) in enumerate(mane_rows):
        _add_fur_spike(
            canvas, (bx, by, bz), (tx, ty, tz),
            r_base=rb, r_tip=1.6,
            curve_offset=(0.0, 7.0, 9.0),
            frost_tip=fr,
            part=PART_SPINE2,
            seed=1760 + mi * 11,
        )

    # Shamanic bone-and-crimson-beaded neck necklace & hanging bone/red chest fetish strips
    neck_cord = [
        (-36.0, -68.0, 264.0),
        (-22.0, -82.0, 238.0),
        (  0.0, -86.0, 224.0),
        ( 22.0, -82.0, 238.0),
        ( 36.0, -68.0, 264.0),
    ]
    _add_crimson_bead_chain(canvas, neck_cord, n_beads=9, bead_r=3.4, cord_r=1.5, pendant=False, part=PART_SPINE2, seed=1840)
    for ci, (cx_t, cy_t, clen) in enumerate([(-20.0, -80.0, 68.0), (-6.5, -86.0, 84.0), (8.0, -85.0, 76.0), (22.0, -78.0, 62.0)]):
        tpts = [
            (cx_t, cy_t, 230.0),
            (cx_t + (ci - 1.5) * 2.8, cy_t - 5.0, 230.0 - clen * 0.5),
            (cx_t + (ci - 1.5) * 4.2, cy_t - 2.5, 230.0 - clen),
        ]
        _add_crimson_bead_chain(canvas, tpts, n_beads=4, bead_r=2.45, cord_r=1.15, pendant=True, part=PART_SPINE2, seed=1860 + ci * 13)

    # Long forward-thrusting predatory neck (PART_NECK)
    _add_organic_spline(
        canvas,
        [p_sp2, (0.0, -56.0, 278.0), p_nk, p_hd],
        [27.0, 22.5, 20.5, 18.0],
        FUR_CHARCOAL_PAL,
        mat=MAT_CHAR_FUR,
        part=PART_NECK,
        seed=1900,
        noise_amp=1.20,
        bark_striations=True,
    )
    # Jagged charcoal/frosted neck hackle ruff framing the bleached skull mask!
    for side in (-1, 1):
        for ni in range(5):
            bz = 298.0 - ni * 8.5
            _add_fur_spike(
                canvas,
                (side * 18.0, -114.0 + ni * 6.0, bz),
                (side * 46.0, -76.0 + ni * 9.0, bz + 20.0 - ni * 6.5),
                r_base=7.2, r_tip=1.5, frost_tip=0.40,
                part=PART_NECK, seed=1920 + side * 25 + ni * 7,
            )
    return canvas


# -----------------------------------------------------------------------------
# Zone 4A: Ultra-Crisp 1/168 u Bleached Deer/Canid Skull Mask & Articulated Jaw
# -----------------------------------------------------------------------------

def _build_head_and_jaw_canvas() -> VoxelCanvas:
    """Zone 4A: Razor-crisp 1/168 u deer/canid skull, 22 distinct fangs, forehead mark & gaping mandible."""
    hx, hy, hz = WENDIGO_JOINTS_V["head"]  # (0, -140, 304)
    jx, jy, jz = WENDIGO_JOINTS_V["jaw"]   # (0, -136, 274)
    canvas = VoxelCanvas.from_bounds(xmin=-84.0, xmax=84.0, ymin=hy - 94.0, ymax=hy + 62.0, zmin=hz - 130.0, zmax=hz + 66.0)

    # --- 1. BLEACHED ELONGATED DEER/CANID UPPER SKULL MASK (PART_HEAD_SKULL) ---
    sl, x, y, z = canvas.bbox_slice(hx - 54, hx + 54, hy - 86, hy + 46, hz - 84, hz + 58)
    if sl is not None:
        pr = math.radians(12.0)
        cp, sp = np.float32(math.cos(pr)), np.float32(math.sin(pr))
        dx = x - np.float32(hx)
        dy0 = y - np.float32(hy)
        dz0 = z - np.float32(hz)
        ly = dy0 * cp + dz0 * sp
        lz = -dy0 * sp + dz0 * cp
        lx = dx

        # Elongated predatory cranium + sagittal ridge + sloping forehead + razor-sculpted cheekbones & snout!
        d_cran = sd_ellipsoid(lx, ly, lz, 0.0, 4.0, 12.5, 27.5, 31.5, 25.5)
        d_sag = sd_tapered_capsule(lx, ly, lz, 0.0, 20.0, 31.0, 0.0, -10.0, 29.0, 4.5, 6.0)
        d_forehead = sd_rounded_box(lx, ly, lz, 0.0, -18.5, 16.5, 21.5, 14.5, 14.0, r=5.8)
        # Sharp supraorbital brow ridges overhanging sunken eye sockets
        d_brow_l = sd_tapered_capsule(lx, ly, lz,  11.0, -22.0, 12.5,  24.5, -14.0,  7.5, 5.5, 4.5)
        d_brow_r = sd_tapered_capsule(lx, ly, lz, -11.0, -22.0, 12.5, -24.5, -14.0,  7.5, 5.5, 4.5)
        # Sculpted hollow zygomatic cheekbone arches!
        d_cheek_l = sd_tapered_capsule(lx, ly, lz,  25.5, -3.0, -2.5,  17.5, -32.0, -11.5, 5.8, 4.6)
        d_cheek_r = sd_tapered_capsule(lx, ly, lz, -25.5, -3.0, -2.5, -17.5, -32.0, -11.5, 5.8, 4.6)
        # Elongated deer/canid snout & sharp nasal bridge crest
        d_snout = sd_tapered_capsule(lx, ly, lz, 0.0, -19.0, -4.0, 0.0, -64.0, -21.5, 19.5, 9.2)
        d_bridge = sd_tapered_capsule(lx, ly, lz, 0.0, -15.0, 10.5, 0.0, -57.0, -12.5, 11.0, 5.4)
        # Crisp upper maxillary dental arch
        d_arch = sd_ellipsoid(lx, ly, lz, 0.0, -41.5, -21.2, 13.8, 26.0, 7.6)

        d_skull = smin(d_cran, d_sag, k=3.5)
        d_skull = smin(d_skull, d_forehead, k=5.0)
        d_skull = smin(d_skull, np.minimum(d_brow_l, d_brow_r), k=3.2)
        d_skull = smin(d_skull, np.minimum(d_cheek_l, d_cheek_r), k=3.0)
        d_skull = smin(d_skull, smin(d_snout, d_bridge, k=3.6), k=3.6)
        d_skull = smin(d_skull, d_arch, k=2.8)

        n_b = value_noise_3d(lx, ly, lz, scale=(5.8, 5.8, 5.8), seed=2001) - np.float32(0.5)
        d_skull = d_skull + n_b * np.float32(0.85)

        # Carve deeply sunken angular eye sockets, elongated narrow nasal slit, temporal fossae & hollow palate!
        c_eye_l = sd_ellipsoid(lx, ly, lz,  17.5, -28.8,  1.2, 10.8, 15.8, 9.8)
        c_eye_r = sd_ellipsoid(lx, ly, lz, -17.5, -28.8,  1.2, 10.8, 15.8, 9.8)
        # Crisp elongated nasal aperture (narrow twin nostrils separated by a razor-thin central bone septum!)
        c_nose_l = sd_tapered_capsule(lx, ly, lz,  2.8, -50.0, -12.5,  2.2, -68.0, -19.5, 3.6, 2.5)
        c_nose_r = sd_tapered_capsule(lx, ly, lz, -2.8, -50.0, -12.5, -2.2, -68.0, -19.5, 3.6, 2.5)
        c_nose_top = sd_tapered_capsule(lx, ly, lz, 0.0, -45.0, -10.5, 0.0, -56.0, -15.0, 4.4, 3.4)
        c_nose = np.minimum(np.minimum(c_nose_l, c_nose_r), c_nose_top)
        c_temp = np.minimum(
            sd_ellipsoid(lx, ly, lz,  26.5, -2.0, 5.0, 6.2, 11.5, 11.0),
            sd_ellipsoid(lx, ly, lz, -26.5, -2.0, 5.0, 6.2, 11.5, 11.0),
        )
        c_palate = sd_ellipsoid(lx, ly, lz, 0.0, -35.0, -29.8, 11.2, 24.5, 9.8)

        carve = np.minimum(np.minimum(c_eye_l, c_eye_r), np.minimum(c_nose, np.minimum(c_temp, c_palate)))
        bone_m = (d_skull <= np.float32(0.0)) & (carve > np.float32(0.0))

        # Pitch-black deep interior backing inside eye sockets & nasal cavity!
        void_eye_l = sd_ellipsoid(lx, ly, lz,  14.8, -21.5, 1.2, 9.5, 12.2, 8.8) <= np.float32(0.0)
        void_eye_r = sd_ellipsoid(lx, ly, lz, -14.8, -21.5, 1.2, 9.5, 12.2, 8.8) <= np.float32(0.0)
        void_nose = sd_ellipsoid(lx, ly, lz, 0.0, -48.0, -15.5, 5.2, 10.5, 5.8) <= np.float32(0.0)
        void_m = void_eye_l | void_eye_r | void_nose

        canvas.fill_mask(sl, void_m, color=hex_to_lin(VOID_CAVITY_HEX), mat=MAT_CHAR_FUR, part=PART_HEAD_SKULL)
        mottled_fill(canvas, sl, x, y, z, bone_m, BONE_SKULL_PAL, mat=MAT_BONE, part=PART_HEAD_SKULL, scale=(5.2, 5.2, 5.2), seed=2010)

        # Delicate fine weathered cranial suture/crack lines on bleached skull!
        suture = bone_m & (np.abs(lx) <= np.float32(0.85)) & (ly > np.float32(-14.0)) & (lz > np.float32(16.0))
        cheek_crack = bone_m & (np.abs(np.abs(lx) - np.float32(12.0) - (lz + np.float32(6.0)) * np.float32(0.35)) < np.float32(0.8)) & (ly < np.float32(-18.0)) & (ly > np.float32(-36.0)) & (lz < np.float32(-2.0))
        canvas.fill_mask(sl, suture | cheek_crack, color=hex_to_lin(BONE_CRACK_HEX), mat=MAT_BONE, part=PART_HEAD_SKULL)

        # Tiny glowing crimson predatory pinpoint embers deep inside pitch-black orbital sockets!
        ember_l = sd_sphere(lx, ly, lz,  16.2, -26.2, 1.2, 2.4) <= np.float32(0.0)
        ember_r = sd_sphere(lx, ly, lz, -16.2, -26.2, 1.2, 2.4) <= np.float32(0.0)
        canvas.fill_mask(sl, ember_l | ember_r, color=EYE_EMBER_LIN, mat=MAT_SPIRIT_GLOW, part=PART_HEAD_SKULL)

        # --- RAZOR-CRISP CONCENTRIC CRIMSON RITUAL TARGET / SUN MARK ON FOREHEAD! ---
        r_mark = np.sqrt(lx * lx + (lz - np.float32(16.8)) ** 2)
        on_forehead = bone_m & (ly <= np.float32(-21.0)) & (lz >= np.float32(1.5)) & (lz <= np.float32(31.5))
        ring_outer = (r_mark >= np.float32(8.0)) & (r_mark <= np.float32(11.6))
        ring_dot = r_mark <= np.float32(4.4)
        # Crisp thin ritual vertical line running down the nasal bridge
        bridge_streak = (np.abs(lx) <= np.float32(1.8)) & (lz >= np.float32(-7.0)) & (lz <= np.float32(7.0)) & (ly <= np.float32(-26.0))
        mark_m = on_forehead & (ring_outer | ring_dot | bridge_streak)
        mottled_fill(canvas, sl, x, y, z, mark_m, BLOOD_RITUAL_PAL, mat=MAT_BLOOD, part=PART_HEAD_SKULL, scale=(3.0, 3.0, 3.0), seed=2025)

        # 12 RAZOR-SHARP INDIVIDUALLY SEPARATED UPPER FANGS (canines, incisors, premolars, molars)!
        fang_specs = [
            (-11.2, -55.0, -24.5, -42.5, 3.0),  # Right huge recurved canine!
            ( 11.2, -55.0, -24.5, -42.5, 3.0),  # Left huge recurved canine!
            ( -6.2, -60.5, -24.8, -35.5, 2.0),  # Outer incisors
            (  6.2, -60.5, -24.8, -35.5, 2.0),
            ( -2.2, -62.5, -25.0, -34.0, 1.8),  # Central incisors
            (  2.2, -62.5, -25.0, -34.0, 1.8),
            (-12.6, -46.0, -23.5, -36.5, 2.4),  # Premolar 1
            ( 12.6, -46.0, -23.5, -36.5, 2.4),
            (-13.4, -37.5, -22.5, -34.5, 2.3),  # Premolar 2
            ( 13.4, -37.5, -22.5, -34.5, 2.3),
            (-13.8, -29.0, -21.5, -31.5, 2.1),  # Molar
            ( 13.8, -29.0, -21.5, -31.5, 2.1),
        ]
        tooth_col = hex_to_lin(BONE_SKULL_PAL[-1])
        for fx_t, fy_t, fz0, fz1, fr_t in fang_specs:
            d_f = sd_tapered_capsule(lx, ly, lz, fx_t, fy_t, fz0, fx_t * 0.90, fy_t - 1.4, fz1, fr_t, 0.72)
            canvas.fill_mask(sl, d_f <= np.float32(0.0), color=tooth_col, mat=MAT_BONE, part=PART_HEAD_SKULL)

    # Dark furred pointed deer/wolf ears flaring out cleanly from sides of skull!
    for side in (-1, 1):
        _add_fur_spike(
            canvas,
            (side * 24.0, hy + 8.0, hz + 10.0),
            (side * 66.0, hy + 20.0, hz + 18.0),
            r_base=8.4, r_tip=1.6,
            curve_offset=(side * 5.0, 4.0, 7.0),
            frost_tip=0.22,
            part=PART_HEAD_SKULL,
            seed=2040 + side * 7,
        )
        # Ultra-delicate crimson ritual cords & small bone/red charms hanging from skull temples!
        _add_crimson_bead_chain(
            canvas,
            [(side * 27.5, hy - 12.0, hz + 4.0), (side * 32.0, hy - 15.0, hz - 44.0), (side * 29.0, hy - 11.0, hz - 84.0)],
            n_beads=4, bead_r=2.4, cord_r=1.1, pendant=True, part=PART_HEAD_SKULL, seed=2060 + side * 13,
        )

    # --- 2. ARTICULATED GAPING FANGED LOWER JAW (PART_JAW — 100% rigged to `jaw` bone!) ---
    sl_j, xj, yj, zj = canvas.bbox_slice(jx - 34, jx + 34, jy - 76, jy + 20, jz - 82, jz + 20)
    if sl_j is not None:
        jr = math.radians(44.0)
        cj, sj = np.float32(math.cos(jr)), np.float32(math.sin(jr))
        dxj = xj - np.float32(jx)
        dyj0 = yj - np.float32(jy)
        dzj0 = zj - np.float32(jz)
        lyj = dyj0 * cj + dzj0 * sj
        lzj = -dyj0 * sj + dzj0 * cj
        lxj = dxj

        # Crisp bony mandible rami meeting at sharp predatory chin!
        d_rl = sd_tapered_capsule(lxj, lyj, lzj,  16.6, 0.0, 0.0,  9.8, -56.0, -6.2, 6.2, 4.5)
        d_rr = sd_tapered_capsule(lxj, lyj, lzj, -16.6, 0.0, 0.0, -9.8, -56.0, -6.2, 6.2, 4.5)
        d_chin = sd_ellipsoid(lxj, lyj, lzj, 0.0, -58.0, -6.6, 10.8, 9.2, 6.2)
        d_j = smin(np.minimum(d_rl, d_rr), d_chin, k=2.6)
        m_jaw = d_j <= np.float32(0.0)
        mottled_fill(canvas, sl_j, xj, yj, zj, m_jaw, BONE_SKULL_PAL, mat=MAT_BONE, part=PART_JAW, scale=(4.6, 4.6, 4.6), seed=2100)

        # Dark crimson inner gullet deep inside gaping jaw
        d_maw = sd_ellipsoid(lxj, lyj, lzj, 0.0, -28.0, -1.0, 10.2, 23.0, 5.6)
        m_maw = (d_maw <= np.float32(0.0)) & (~m_jaw)
        mottled_fill(canvas, sl_j, xj, yj, zj, m_maw, BLOOD_DARK_PAL, mat=MAT_BLOOD, part=PART_JAW, scale=(4.0, 4.0, 4.0), seed=2110)

        # 10 needle-sharp lower fangs pointing UP into the snarl!
        lo_fangs = [
            ( -8.6, -53.5, -2.0, 12.2, 2.6),
            (  8.6, -53.5, -2.0, 12.2, 2.6),
            ( -3.6, -56.5, -2.0,  7.5, 1.8),
            (  3.6, -56.5, -2.0,  7.5, 1.8),
            (-10.4, -42.5, -1.0,  9.6, 2.2),
            ( 10.4, -42.5, -1.0,  9.6, 2.2),
            (-11.8, -32.0,  0.0,  8.2, 2.0),
            ( 11.8, -32.0,  0.0,  8.2, 2.0),
            (-12.8, -22.5,  0.5,  7.0, 1.8),
            ( 12.8, -22.5,  0.5,  7.0, 1.8),
        ]
        tooth_col = hex_to_lin(BONE_SKULL_PAL[-1])
        for fx_t, fy_t, fz0, fz1, fr_t in lo_fangs:
            d_f = sd_tapered_capsule(lxj, lyj, lzj, fx_t, fy_t, fz0, fx_t * 0.92, fy_t - 1.0, fz1, fr_t, 0.70)
            canvas.fill_mask(sl_j, d_f <= np.float32(0.0), color=tooth_col, mat=MAT_BONE, part=PART_JAW)

    return canvas


# -----------------------------------------------------------------------------
# Zone 4B: Towering 1/168 u Gnarled Pale-Bone Antlers (95%+ Pure Bone, ZERO Red on Tips!)
# -----------------------------------------------------------------------------

def _build_single_antler_canvas(side: int) -> VoxelCanvas:
    """Build one sweeping, finely branching weathered pale-ivory antler crown + thin dangling charms."""
    ax0, ay0, az0 = WENDIGO_JOINTS_V["antlers"]  # (0, -128, 330)
    if side < 0:
        canvas = VoxelCanvas.from_bounds(xmin=-268.0, xmax=12.0, ymin=ay0 - 66.0, ymax=ay0 + 66.0, zmin=az0 - 82.0, zmax=az0 + 236.0)
    else:
        canvas = VoxelCanvas.from_bounds(xmin=-12.0, xmax=264.0, ymin=ay0 - 66.0, ymax=ay0 + 66.0, zmin=az0 - 82.0, zmax=az0 + 236.0)

    asym_z = 6.0 if side < 0 else -3.0
    asym_x = 1.04 if side < 0 else 0.98

    # Primary sweeping U/lyre-curved stag antler main beam: 100% pure weathered bone, ZERO red painted on beam!
    main_beam = [
        (side * 12.0,          ay0 - 4.0,  az0 - 6.0),
        (side * 66.0 * asym_x, ay0 + 4.0,  az0 + 22.0),
        (side * 138.0 * asym_x, ay0 + 14.0, az0 + 54.0 + asym_z * 0.4),
        (side * 204.0 * asym_x, ay0 + 10.0, az0 + 104.0 + asym_z * 0.7),
        (side * 224.0 * asym_x, ay0 - 4.0,  az0 + 168.0 + asym_z),
        (side * 186.0 * asym_x, ay0 - 18.0, az0 + 214.0 + asym_z),  # Peak Z ~ 688v = 4.095 u!
    ]
    _add_organic_spline(
        canvas, main_beam, [12.2, 11.0, 9.8, 8.2, 5.8, 1.8],
        BONE_ANTLER_PAL, mat=MAT_BONE, part=PART_ANTLERS,
        seed=2200 + side * 17, noise_amp=0.88, bone_flutes=True, blood_tip_frac=0.0,
    )

    # Subtle weathered bone & dark sinew collar around antler coronet base (minimal red accent!)
    _add_beaded_cuff(
        canvas,
        (side * 16.0, ay0 - 2.0, az0 + 2.0),
        (side * 42.0 * asym_x, ay0 + 2.0, az0 + 14.0),
        radius=11.4, part=PART_ANTLERS, seed=2220 + side * 11, n_rings=2, red_accent=True,
    )

    # 7 Finely Branching Gnarled Weathered Bone Tines & Sub-Forks (ZERO red on branches or tips!)
    tine_specs = [
        # Tine 1: Inner forward brow-tine curving upward & inward
        (
            [
                (side * 48.0 * asym_x, ay0 + 2.0,  az0 + 18.0),
                (side * 54.0 * asym_x, ay0 - 26.0, az0 + 82.0),
                (side * 30.0 * asym_x, ay0 - 34.0, az0 + 146.0 + asym_z * 0.5),
            ],
            [7.6, 5.0, 1.6],
        ),
        # Tine 1b: Delicate inner bez sub-fork off Tine 1
        (
            [
                (side * 50.0 * asym_x, ay0 - 20.0, az0 + 72.0),
                (side * 72.0 * asym_x, ay0 - 26.0, az0 + 104.0),
                (side * 64.0 * asym_x, ay0 - 32.0, az0 + 132.0),
            ],
            [4.8, 3.2, 1.4],
        ),
        # Tine 2: Inner-mid soaring cathedral crescent tine curving inward at crown
        (
            [
                (side * 100.0 * asym_x, ay0 + 11.0, az0 + 40.0),
                (side * 112.0 * asym_x, ay0 + 18.0, az0 + 116.0),
                (side * 82.0 * asym_x,  ay0 + 4.0,  az0 + 204.0 + asym_z),
            ],
            [8.2, 5.6, 1.7],
        ),
        # Tine 2b: Gnarled inner fork off Tine 2
        (
            [
                (side * 108.0 * asym_x, ay0 + 16.0, az0 + 108.0),
                (side * 138.0 * asym_x, ay0 + 24.0, az0 + 152.0),
                (side * 126.0 * asym_x, ay0 + 14.0, az0 + 194.0),
            ],
            [5.4, 3.6, 1.45],
        ),
        # Tine 3: Outer-mid soaring sweeping crescent tine
        (
            [
                (side * 158.0 * asym_x, ay0 + 14.0, az0 + 68.0),
                (side * 182.0 * asym_x, ay0 + 18.0, az0 + 144.0),
                (side * 150.0 * asym_x, ay0 + 0.0,  az0 + 212.0 + asym_z),
            ],
            [7.4, 5.0, 1.6],
        ),
        # Tine 3b: Delicate high crown sub-fork off Tine 3
        (
            [
                (side * 176.0 * asym_x, ay0 + 16.0, az0 + 136.0),
                (side * 198.0 * asym_x, ay0 + 10.0, az0 + 168.0),
                (side * 190.0 * asym_x, ay0 - 2.0,  az0 + 196.0),
            ],
            [4.5, 3.0, 1.35],
        ),
        # Tine 4: Outer lateral flared sickle tine curving upward
        (
            [
                (side * 204.0 * asym_x, ay0 + 8.0,  az0 + 108.0),
                (side * 240.0 * asym_x, ay0 + 6.0,  az0 + 148.0),
                (side * 228.0 * asym_x, ay0 - 8.0,  az0 + 194.0 + asym_z * 0.5),
            ],
            [6.4, 4.2, 1.5],
        ),
    ]
    for ti, (tpts, trads) in enumerate(tine_specs):
        _add_organic_spline(
            canvas, tpts, trads, BONE_ANTLER_PAL,
            mat=MAT_BONE, part=PART_ANTLERS,
            seed=2250 + side * 60 + ti * 11, noise_amp=0.65, bone_flutes=True, blood_tip_frac=0.0,
        )

    # 4 Ultra-delicate thin dangling crimson-beaded chains & small bone/red diamond pendants under antler arch!
    charm_anchors = [
        (side * 72.0 * asym_x,  ay0 + 5.0,  az0 + 28.0, 62.0),
        (side * 134.0 * asym_x, ay0 + 14.0, az0 + 52.0, 82.0),
        (side * 184.0 * asym_x, ay0 + 11.0, az0 + 88.0, 86.0),
        (side * 218.0 * asym_x, ay0 + 0.0,  az0 + 144.0, 78.0),
    ]
    for ci, (cx_a, cy_a, cz_a, clen) in enumerate(charm_anchors):
        sway = math.sin(ci * 1.7 + side) * 4.5
        cpts = [
            (cx_a, cy_a, cz_a),
            (cx_a + sway * 0.5, cy_a - 2.0, cz_a - clen * 0.5),
            (cx_a + sway, cy_a - 1.0, cz_a - clen),
        ]
        _add_crimson_bead_chain(
            canvas, cpts, n_beads=4, bead_r=2.45, cord_r=1.08,
            pendant=True, part=PART_ANTLERS, seed=2350 + side * 40 + ci * 11,
        )

    # ONE single delicate wispy ruby-magenta spirit-smoke curl trailing BEHIND the upper crown (sparse & fine!)
    _add_spirit_ribbon(
        canvas,
        [
            (side * 64.0 * asym_x, ay0 + 18.0, az0 + 60.0),
            (side * 96.0 * asym_x, ay0 + 38.0, az0 + 116.0),
            (side * 70.0 * asym_x, ay0 + 30.0, az0 + 174.0),
            (side * 44.0 * asym_x, ay0 + 16.0, az0 + 210.0),
        ],
        [2.0, 1.7, 1.3, 0.85], part=PART_ANTLERS, seed=3100 + side * 31,
    )
    return canvas


# -----------------------------------------------------------------------------
# Zone 5: Distinct, Sculpted Non-Cylindrical Anatomical Arms & Grounded Claws
# -----------------------------------------------------------------------------

def _build_skeletal_claw_hand(
    canvas: VoxelCanvas,
    wrist: tuple[float, float, float],
    palm: tuple[float, float, float],
    side: int,          # -1 = right (-X), +1 = left (+X) — BOTH planted on Z=0 in all-fours stance!
    part_hand: int,
    part_claws: int,
    seed: int,
):
    """Sculpt a grounded articulated 1/168 u skeletal hand flaring from narrow wrist into pale scythe claws."""
    wx, wy, wz = wrist
    px, py, pz = palm
    yaw_rad = math.radians(side * 10.0)
    cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)

    def _rot_xy(dx: float, dy: float) -> tuple[float, float]:
        return (dx * cy - dy * sy, dx * sy + dy * cy)

    # Lean gaunt wrist flaring dramatically into broad dark-sinew skeletal palm base!
    _add_organic_spline(
        canvas,
        [(wx, wy, wz), (0.5 * (wx + px), 0.5 * (wy + py), 0.5 * (wz + pz)), (px, py, pz)],
        [9.8, 12.6, 15.8],
        FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=part_hand, seed=seed, noise_amp=0.68, z_floor=0.0,
    )
    # 4 Exposed slender weathered-ivory metacarpal bone shafts fanning across back of hand (100% clean bone!)
    for bi in range(4):
        lat_raw = (bi - 1.5) * 7.8
        ox0, oy0 = _rot_xy(lat_raw * 0.42, -2.0)
        ox1, oy1 = _rot_xy(lat_raw, -4.5)
        _add_organic_spline(
            canvas,
            [(wx + ox0, wy + oy0, wz + 3.5), (px + ox1, py + oy1, pz + 7.5)],
            [3.5, 4.3], BONE_CLAW_PAL, mat=MAT_BONE, part=part_hand, seed=seed + 10 + bi * 3, noise_amp=0.32,
        )

    # 4 GIGANTIC articulated pale-bone skeletal fingers arched over sand + curved scythe claws (19% dried crimson tip!)
    # Mirror-symmetric splay indexed outward from medial (inner) to lateral (outer)
    finger_specs = [
        # (lat_local * side, fwd_local, kn_z, tip_lat * side, tip_fwd, tip_z, rad)
        (-19.5 * side, -16.0, 27.0, -35.0 * side, -52.0, 1.5, 6.4),  # Inner index claw
        ( -6.8 * side, -22.5, 29.0, -10.0 * side, -68.0, 1.2, 7.2),  # Middle claw (longest!)
        (  6.8 * side, -21.5, 28.5,  16.0 * side, -64.0, 1.2, 7.0),  # Ring claw
        ( 19.5 * side, -14.5, 26.5,  44.0 * side, -44.0, 1.5, 6.2),  # Outer pinky claw
    ]
    # Inner opposable pale-bone thumb-claw bracing medially on sand
    th0 = _rot_xy(-14.0 * side, 6.0)
    th1 = _rot_xy(-30.0 * side, -8.0)
    th2 = _rot_xy(-44.0 * side, -24.0)
    _add_organic_spline(
        canvas,
        [(px + th0[0], py + th0[1], pz + 1.0), (px + th1[0], py + th1[1], 19.0), (px + th2[0], py + th2[1], 2.5)],
        [5.8, 4.2, 1.5], BONE_CLAW_PAL, mat=MAT_BONE, part=part_claws, seed=seed + 90,
        noise_amp=0.28, blood_tip_frac=0.19, z_floor=0.0,
    )

    for fi, (lx_r, fy_r, knz, tx_r, ty_r, tz, frad) in enumerate(finger_specs):
        lx, fy = _rot_xy(lx_r, fy_r)
        tx_o, ty_o = _rot_xy(tx_r, ty_r)
        p_base = (px + lx * 0.44, py + fy * 0.34, pz + 1.5)
        p_kn = (px + lx, py + fy, knz)
        p_j1 = (px + lx * 1.42 + tx_o * 0.36, py + fy * 1.32 + ty_o * 0.36, 0.58 * knz + 0.42 * tz + 10.5)
        p_j2 = (px + lx * 0.72 + tx_o * 0.72, py + fy * 0.65 + ty_o * 0.72, 0.28 * knz + 0.72 * tz + 5.0)
        p_tip = (px + tx_o, py + ty_o, tz)

        # Articulated bony finger phalanx (100% clean weathered ivory bone!)
        _add_organic_spline(
            canvas,
            [p_base, p_kn, p_j1],
            [frad, frad * 0.88, frad * 0.68],
            BONE_CLAW_PAL, mat=MAT_BONE, part=part_claws,
            seed=seed + 30 + fi * 13, noise_amp=0.32, bone_flutes=True, blood_tip_frac=0.0, z_floor=0.0,
        )
        # Sculpted MCP & PIP bony knuckle condyles!
        for jpt, jr in ((p_kn, frad * 0.96), (p_j1, frad * 0.78)):
            sl_k, xk, yk, zk = canvas.bbox_slice(jpt[0] - jr - 3, jpt[0] + jr + 3, jpt[1] - jr - 3, jpt[1] + jr + 3, jpt[2] - jr - 3, jpt[2] + jr + 3)
            if sl_k is not None:
                mk = sd_sphere(xk, yk, zk, jpt[0], jpt[1], jpt[2], jr) <= np.float32(0.0)
                mottled_fill(canvas, sl_k, xk, yk, zk, mk, BONE_SKULL_PAL, mat=MAT_BONE, part=part_claws, scale=(3.2, 3.2, 3.2), seed=seed + 50 + fi)

        # Sweeping razor-curved scythe talon: upper ~80% clean pale bone, ONLY terminal ~19% subtle dried crimson!
        _add_organic_spline(
            canvas,
            [p_j1, p_j2, p_tip],
            [frad * 0.66, frad * 0.42, 1.45],
            BONE_CLAW_PAL, mat=MAT_BONE, part=part_claws,
            seed=seed + 70 + fi * 13, noise_amp=0.22, blood_tip_frac=0.20, z_floor=0.0,
        )


def _build_anatomical_arm_canvas(side: int) -> VoxelCanvas:
    """Zone 5: Distinct, non-cylindrical gaunt predatory arm sculpted at 1/168 u!

    Anatomical landmarks sculpted in local limb frames (ZERO uniform cylindrical tubes!):
      1. Broad, faceted teardrop deltoid shoulder cap + exposed pale-bone acromion ridge + frosted spines.
      2. Lean corded biceps & triceps bellies separated by a carved lateral bicipital groove,
         bulging near mid-humerus and pinching dramatically tight right above the elbow!
      3. Sharp angular protruding pale-bone olecranon elbow spur + epicondyle knobs + 3 ragged
         frosted/charcoal elbow fur tufts jutting backward off the bend!
      4. Flattened gaunt forearm: broad brachioradialis flare below elbow, twin lengthwise
         radius & ulna bone ridges with recessed interosseous groove & exposed ulnar bone crest,
         tapering sharply into a narrow bone-and-crimson-beaded wrist cuff!
    """
    if side < 0:
        s_tag = "r"
        p_up, p_fo, p_ha, p_cl = PART_UPPER_ARM_R, PART_FOREARM_R, PART_HAND_R, PART_CLAWS_R
        seed_base = 2500
        canvas = VoxelCanvas.from_bounds(xmin=-178.0, xmax=-12.0, ymin=-238.0, ymax=72.0, zmin=0.0, zmax=302.0)
    else:
        s_tag = "l"
        p_up, p_fo, p_ha, p_cl = PART_UPPER_ARM_L, PART_FOREARM_L, PART_HAND_L, PART_CLAWS_L
        seed_base = 2700
        canvas = VoxelCanvas.from_bounds(xmin=12.0, xmax=182.0, ymin=-256.0, ymax=58.0, zmin=0.0, zmax=302.0)

    sh = np.asarray(WENDIGO_JOINTS_V[f"upper_arm_{s_tag}"], dtype=np.float32)
    el = np.asarray(WENDIGO_JOINTS_V[f"forearm_{s_tag}"], dtype=np.float32)
    wr = np.asarray(WENDIGO_JOINTS_V[f"hand_{s_tag}"], dtype=np.float32)
    pm = np.asarray(WENDIGO_JOINTS_V[f"claws_{s_tag}"], dtype=np.float32)

    # =========================================================================
    # PART A: UPPER ARM — Deltoid Cap + Corded Biceps/Triceps + Dramatic Pinch!
    # =========================================================================
    ab_up = el - sh
    L_up = float(np.linalg.norm(ab_up))
    u_up = ab_up / max(L_up, 1e-5)

    fwd_ref = np.array([0.0, -1.0, 0.0], dtype=np.float32)
    v_ant_up = fwd_ref - float(np.dot(fwd_ref, u_up)) * u_up
    v_ant_up = v_ant_up / max(float(np.linalg.norm(v_ant_up)), 1e-5)
    v_lat_up = np.cross(v_ant_up, u_up)
    v_lat_up = v_lat_up / max(float(np.linalg.norm(v_lat_up)), 1e-5)
    if float(v_lat_up[0] * side) < 0.0:
        v_lat_up = -v_lat_up

    lo_u = np.minimum(sh, el) - 34.0
    hi_u = np.maximum(sh, el) + 34.0
    sl_u, xu, yu, zu = canvas.bbox_slice(lo_u[0], hi_u[0], lo_u[1], hi_u[1], lo_u[2], hi_u[2], pad=1.0)
    if sl_u is not None:
        px = xu - sh[0]
        py = yu - sh[1]
        pz = zu - sh[2]
        ax = px * u_up[0] + py * u_up[1] + pz * u_up[2]
        c_lat = px * v_lat_up[0] + py * v_lat_up[1] + pz * v_lat_up[2]
        c_ant = px * v_ant_up[0] + py * v_ant_up[1] + pz * v_ant_up[2]
        t_ax = np.clip(ax / np.float32(L_up), np.float32(0.0), np.float32(1.0))

        # 1. Lean bony humerus shaft core: dramatically thinner above elbow (r ~ 6.8v at t=0.82!)
        r_shaft = (
            np.float32(10.8) * (np.float32(1.0) - t_ax)
            + np.float32(6.6) * t_ax
            + np.float32(2.6) * np.maximum(np.float32(0.0), (t_ax - np.float32(0.84)) / np.float32(0.16))
        )
        # Flattened slightly laterally near supracondylar pinch so it NEVER reads as a pipe!
        pinch_w = np.clip((t_ax - np.float32(0.58)) * np.float32(3.0), np.float32(0.0), np.float32(1.0))
        d_rad_sh = np.sqrt((c_lat * (np.float32(1.0) + np.float32(0.22) * pinch_w)) ** 2 + (c_ant * (np.float32(1.0) + np.float32(0.30) * pinch_w)) ** 2)
        d_end_sh = np.maximum(-ax - np.float32(6.0), ax - np.float32(L_up + 5.0))
        d_shaft = np.maximum(d_rad_sh - r_shaft, d_end_sh)

        # 2. Broad, sculpted teardrop Deltoid shoulder cap flaring laterally & tapering to V-insertion!
        d_delt = sd_ellipsoid(ax, c_lat, c_ant, L_up * 0.09, 8.5, -1.5, L_up * 0.28, 19.0, 19.5)

        # 3. Lean corded anterior Biceps muscle belly bulging at mid-humerus, pinching sharply before elbow!
        d_bicep = sd_ellipsoid(ax, c_lat, c_ant, L_up * 0.41, 1.5, 10.6, L_up * 0.25, 9.6, 12.2)

        # 4. Sculpted posterior-lateral Triceps horseshoe head dropping sharply into flat distal tendon!
        d_tricep = sd_ellipsoid(ax, c_lat, c_ant, L_up * 0.34, 5.4, -10.8, L_up * 0.25, 11.2, 13.0)

        d_up = smin(d_shaft, d_delt, k=3.8)
        d_up = smin(d_up, d_bicep, k=3.2)
        d_up = smin(d_up, d_tricep, k=3.2)

        # 5. Deep longitudinal bicipital groove carved between biceps & triceps bellies!
        groove_env = np.exp(-((c_ant + np.float32(0.5)) / np.float32(4.2)) ** 2) * np.clip(
            (t_ax - np.float32(0.16)) * np.float32(6.0), np.float32(0.0), np.float32(1.0)
        ) * np.clip((np.float32(0.78) - t_ax) * np.float32(6.0), np.float32(0.0), np.float32(1.0))
        groove = np.where(c_lat > np.float32(2.0), groove_env * np.float32(2.8), np.float32(0.0))

        # Crisp longitudinal sinew/bark muscle grain + subtle organic noise
        n_u = value_noise_3d(xu, yu, zu, scale=(5.0, 5.0, 6.2), seed=seed_base) - np.float32(0.5)
        st_u = np.sin(c_ant * np.float32(0.85) + c_lat * np.float32(0.75)) * np.float32(0.65)
        d_up = d_up + groove + n_u * np.float32(1.9) + st_u

        m_up = d_up <= np.float32(0.0)
        mottled_fill(canvas, sl_u, xu, yu, zu, m_up, FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=p_up, scale=(4.8, 4.8, 6.0), seed=seed_base + 5)

        # Exposed weathered pale-bone Acromion / Scapular Shoulder Ridge cresting top of deltoid!
        d_acro = sd_tapered_capsule(
            ax, c_lat, c_ant,
            -L_up * 0.10, 4.0, -4.0,
             L_up * 0.14, 18.5, -2.5,
            5.8, 4.2,
        )
        m_acro = d_acro <= np.float32(0.0)
        mottled_fill(canvas, sl_u, xu, yu, zu, m_acro, BONE_CLAW_PAL, mat=MAT_BONE, part=p_up, scale=(3.5, 3.5, 3.5), seed=seed_base + 11)

    # 3 Ragged frosted-bone & dark-charcoal shoulder spines flaring backward-outward off the deltoid cap!
    for si in range(3):
        frac = 0.04 + si * 0.11
        b_pt = sh + u_up * (L_up * frac) + v_lat_up * (14.5 - si * 1.5) - v_ant_up * (4.0 + si * 2.5)
        t_pt = b_pt + v_lat_up * (22.0 - si * 3.0) - v_ant_up * (24.0 + si * 4.0) - u_up * (10.0 - si * 3.0)
        _add_fur_spike(
            canvas, tuple(b_pt.tolist()), tuple(t_pt.tolist()),
            r_base=6.8 - si * 0.7, r_tip=1.35, frost_tip=0.58,
            part=p_up, seed=seed_base + 15 + si * 7,
        )

    # Lean snug dark-sinew & bone-bead bicep wrap right above the dramatic supracondylar pinch!
    p_cuff0 = sh + u_up * (L_up * 0.68)
    p_cuff1 = sh + u_up * (L_up * 0.80)
    _add_beaded_cuff(
        canvas, tuple(p_cuff0.tolist()), tuple(p_cuff1.tolist()),
        radius=9.8, part=p_up, seed=seed_base + 35, n_rings=2, red_accent=True,
    )

    # =========================================================================
    # PART B: PROTRUDING BONY ELBOW + FLATTENED TWIN-BONE GAUNT FOREARM!
    # =========================================================================
    ab_fo = wr - el
    L_fo = float(np.linalg.norm(ab_fo))
    u_fo = ab_fo / max(L_fo, 1e-5)

    dir_to_sh = -u_up
    v_ant_fo = dir_to_sh - float(np.dot(dir_to_sh, u_fo)) * u_fo
    v_ant_fo = v_ant_fo / max(float(np.linalg.norm(v_ant_fo)), 1e-5)
    v_lat_fo = np.cross(v_ant_fo, u_fo)
    v_lat_fo = v_lat_fo / max(float(np.linalg.norm(v_lat_fo)), 1e-5)
    if float(v_lat_fo[0] * side) < 0.0:
        v_lat_fo = -v_lat_fo

    # Exact outward elbow bisector pointing sharply back-out off the bent elbow joint!
    b_el = -(dir_to_sh + u_fo)
    b_el = b_el / max(float(np.linalg.norm(b_el)), 1e-5)

    lo_f = np.minimum(el, wr) - 34.0
    hi_f = np.maximum(el, wr) + 34.0
    sl_f, xf, yf, zf = canvas.bbox_slice(lo_f[0], hi_f[0], lo_f[1], hi_f[1], lo_f[2], hi_f[2], pad=1.0)
    if sl_f is not None:
        px = xf - el[0]
        py = yf - el[1]
        pz = zf - el[2]
        ax = px * u_fo[0] + py * u_fo[1] + pz * u_fo[2]
        c_lat = px * v_lat_fo[0] + py * v_lat_fo[1] + pz * v_lat_fo[2]
        c_ant = px * v_ant_fo[0] + py * v_ant_fo[1] + pz * v_ant_fo[2]
        t_ax = np.clip(ax / np.float32(L_fo), np.float32(0.0), np.float32(1.0))

        # 1. Broad, FLATTENED Brachioradialis & Flexor flare right below the elbow (WIDE in c_ant, FLAT in c_lat!)
        d_brach = sd_ellipsoid(ax, c_lat, c_ant, L_fo * 0.22, 1.8, 5.2, L_fo * 0.27, 9.4, 17.5)
        d_flex = sd_ellipsoid(ax, c_lat, c_ant, L_fo * 0.25, -2.0, -5.2, L_fo * 0.25, 8.8, 15.0)

        # 2. Visible Twin-Bone RADIUS (anterior) & ULNA (posterior) lengthwise ridges tapering to gaunt wrist!
        d_radius = sd_tapered_capsule(
            ax, c_lat, c_ant,
            0.0, 2.2, 6.4,
            L_fo * 0.98, 1.4, 3.8,
            6.8, 4.2,
        )
        d_ulna = sd_tapered_capsule(
            ax, c_lat, c_ant,
            -8.0, -1.5, -7.2,
            L_fo * 0.98, -1.4, -4.0,
            7.4, 4.3,
        )

        # Thin flattened interosseous sinew web linking radius & ulna (recessed cleanly between the twin bones!)
        r_web_ant = np.float32(9.2) * (np.float32(1.0) - t_ax) + np.float32(5.8) * t_ax
        r_web_lat = np.float32(6.8) * (np.float32(1.0) - t_ax) + np.float32(4.4) * t_ax
        d_web = np.maximum(
            np.sqrt((c_ant / np.maximum(r_web_ant, np.float32(1.0))) ** 2 + (c_lat / np.maximum(r_web_lat, np.float32(1.0))) ** 2) * r_web_lat - r_web_lat,
            np.maximum(-ax - np.float32(4.0), ax - np.float32(L_fo + 2.0)),
        )

        d_fo = smin(d_web, np.minimum(d_radius, d_ulna), k=2.2)
        d_fo = smin(d_fo, smin(d_brach, d_flex, k=3.0), k=3.2)

        # Crisp carved recessed interosseous groove down BOTH flat sides of lower forearm!
        io_env = np.exp(-(c_ant / np.float32(2.8)) ** 2) * np.clip((t_ax - np.float32(0.32)) * np.float32(4.0), np.float32(0.0), np.float32(1.0))
        d_fo = d_fo + io_env * np.float32(1.85)

        n_f = value_noise_3d(xf, yf, zf, scale=(4.6, 4.6, 5.8), seed=seed_base + 40) - np.float32(0.5)
        st_f = np.sin(c_ant * np.float32(0.95) - c_lat * np.float32(0.80)) * np.float32(0.55)
        d_fo = d_fo + n_f * np.float32(1.55) + st_f

        m_fo = d_fo <= np.float32(0.0)
        mottled_fill(canvas, sl_f, xf, yf, zf, m_fo, FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=p_fo, scale=(4.4, 4.4, 5.8), seed=seed_base + 45)

        # Exposed weathered pale-bone ULNAR CREST ridge peeking cleanly along the posterior forearm edge + styloid wrist knob!
        d_ulna_ridge = sd_tapered_capsule(
            ax, c_lat, c_ant,
            -6.0, -1.2, -9.2,
            L_fo * 0.72, -1.0, -6.2,
            4.2, 2.5,
        )
        d_styloid = sd_sphere(ax, c_lat, c_ant, L_fo * 0.92, -1.8, -6.2, 4.4)
        m_bone_fo = (d_ulna_ridge <= np.float32(0.0)) | (d_styloid <= np.float32(0.0))
        mottled_fill(canvas, sl_f, xf, yf, zf, m_bone_fo, BONE_CLAW_PAL, mat=MAT_BONE, part=p_fo, scale=(3.4, 3.4, 3.4), seed=seed_base + 52)

    # 3. SHARP, ANGULAR PROTRUDING BONY ELBOW JOINT (Pale-Ivory Olecranon Spur + Twin Epicondyle Knobs!)
    el_base = el - b_el * 3.0
    el_mid = el + b_el * 11.0
    el_tip = el + b_el * 24.0 + v_lat_fo * 3.5
    _add_organic_spline(
        canvas,
        [tuple(el_base.tolist()), tuple(el_mid.tolist()), tuple(el_tip.tolist())],
        [9.2, 6.6, 2.2],
        BONE_CLAW_PAL, mat=MAT_BONE, part=p_fo, seed=seed_base + 60,
        noise_amp=0.45, bone_flutes=True, z_floor=2.0,
    )
    # Prominent bony inner & outer elbow epicondyle knobs so elbow joint reads angular & skeletal!
    for ep_s in (-1.0, 1.0):
        ep_c = el + v_lat_fo * (ep_s * 10.2) - v_ant_fo * 1.5
        sl_e, xe, ye, ze = canvas.bbox_slice(ep_c[0] - 9, ep_c[0] + 9, ep_c[1] - 9, ep_c[1] + 9, ep_c[2] - 9, ep_c[2] + 9)
        if sl_e is not None:
            me = sd_ellipsoid(xe, ye, ze, float(ep_c[0]), float(ep_c[1]), float(ep_c[2]), 5.8, 5.8, 5.8) <= np.float32(0.0)
            mottled_fill(canvas, sl_e, xe, ye, ze, me, BONE_SKULL_PAL, mat=MAT_BONE, part=p_fo, scale=(3.2, 3.2, 3.2), seed=seed_base + 66 + int(ep_s))

    # 3 Ragged dark-charcoal & frosted-bone-tipped elbow fur/tendon tufts streaming off the elbow spur!
    elbow_tufts = [
        (0.0,  2.5,  36.0, 6.2, 0.56),
        (5.5, -6.0,  30.0, 5.4, 0.52),
        (-4.5, 8.5,  26.0, 5.0, 0.48),
    ]
    for ti, (lat_o, ax_o, tlen, r_b, fr_t) in enumerate(elbow_tufts):
        tb = el + u_fo * ax_o + v_lat_fo * lat_o + b_el * 6.5
        tt = tb + b_el * tlen + v_lat_fo * (lat_o * 0.9 + 5.0) - u_fo * (4.0 - ti * 3.5)
        _add_fur_spike(
            canvas, tuple(tb.tolist()), tuple(tt.tolist()),
            r_base=r_b, r_tip=1.35, frost_tip=fr_t,
            part=p_fo, seed=seed_base + 72 + ti * 7,
        )

    # 4. Crisp snug bone-and-crimson-beaded wrist cuff around the narrow tapered wrist!
    w_cuff0 = el + u_fo * (L_fo * 0.80)
    w_cuff1 = el + u_fo * (L_fo * 0.95)
    _add_beaded_cuff(
        canvas, tuple(w_cuff0.tolist()), tuple(w_cuff1.tolist()),
        radius=9.0, part=p_fo, seed=seed_base + 90, n_rings=3, red_accent=True,
    )

    # 5. Grounded splayed pale-ivory skeletal claw hand!
    _build_skeletal_claw_hand(
        canvas, tuple(wr.tolist()), tuple(pm.tolist()), side=side,
        part_hand=p_ha, part_claws=p_cl, seed=seed_base + 120,
    )
    return canvas


# -----------------------------------------------------------------------------
# Zone 6: Long Sinuous Barbed Tail with Delicate Crimson Bead Charms
# -----------------------------------------------------------------------------

def _build_sinuous_tail_canvas() -> VoxelCanvas:
    """Zone 6: Sweeping barbed tail curling low behind & around right haunch with delicate charms."""
    t1 = WENDIGO_JOINTS_V["tail1"]
    t2 = WENDIGO_JOINTS_V["tail2"]
    t3 = WENDIGO_JOINTS_V["tail3"]
    t4 = WENDIGO_JOINTS_V["tail4"]
    t5 = (-218.0, 140.0, 102.0)
    canvas = VoxelCanvas.from_bounds(xmin=-248.0, xmax=28.0, ymin=120.0, ymax=266.0, zmin=4.0, zmax=152.0)

    _add_organic_spline(
        canvas, [t1, (-26.0, 186.0, 96.0), t2], [13.2, 10.2, 8.2],
        FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=PART_TAIL1, seed=2900, noise_amp=0.75,
    )
    _add_organic_spline(
        canvas, [t2, (-96.0, 224.0, 58.0), t3], [8.2, 7.2, 6.2],
        FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=PART_TAIL2, seed=2920, noise_amp=0.65,
    )
    _add_organic_spline(
        canvas, [t3, (-170.0, 222.0, 48.0), t4], [6.2, 5.4, 4.6],
        FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=PART_TAIL3, seed=2940, noise_amp=0.55,
    )
    _add_organic_spline(
        canvas, [t4, (-214.0, 166.0, 82.0), t5], [4.6, 3.6, 1.5],
        FUR_CHARCOAL_PAL, mat=MAT_CHAR_FUR, part=PART_TAIL4, seed=2960, noise_amp=0.45, blood_tip_frac=0.18,
    )

    tail_charms = [
        (t2, PART_TAIL2, 40.0, 2970),
        ((-98.0, 224.0, 58.0), PART_TAIL2, 34.0, 2980),
        (t3, PART_TAIL3, 30.0, 2990),
        ((-174.0, 220.0, 49.0), PART_TAIL3, 28.0, 3000),
        (t4, PART_TAIL4, 32.0, 3010),
    ]
    for (cx_t, cy_t, cz_t), tp, clen, sd in tail_charms:
        _add_organic_spline(
            canvas,
            [(cx_t, cy_t, cz_t + 2.5), (cx_t - 7.0, cy_t + 5.0, cz_t + 16.0)],
            [3.2, 1.1], BONE_ANTLER_PAL, mat=MAT_BONE, part=tp, seed=sd, noise_amp=0.25,
        )
        _add_crimson_bead_chain(
            canvas,
            [(cx_t, cy_t, cz_t - 2.5), (cx_t - 2.0, cy_t, cz_t - clen * 0.5), (cx_t, cy_t, cz_t - clen)],
            n_beads=3, bead_r=2.1, cord_r=1.0, pendant=True, part=tp, seed=sd + 5,
        )
    return canvas


# -----------------------------------------------------------------------------
# Zone 7: Sparse, Delicate, Wispy Ruby-Magenta Spirit-Smoke Ribbons (Restrained!)
# -----------------------------------------------------------------------------

def _build_spirit_ribbons_canvas() -> VoxelCanvas:
    """Zone 7: Thin, sparse, graceful ruby-magenta incense wisps trailing behind hunched mane & crown."""
    canvas = VoxelCanvas.from_bounds(xmin=-195.0, xmax=185.0, ymin=-120.0, ymax=155.0, zmin=250.0, zmax=530.0)

    # 3 delicate wispy incense trails streaming gracefully BEHIND the hunched shoulders & spine
    mane_ribbons = [
        [(-44.0, -4.0, 290.0), (-102.0, 38.0, 322.0), (-148.0, 62.0, 312.0), (-174.0, 84.0, 340.0)],
        [( 44.0, -4.0, 288.0), (  94.0, 36.0, 316.0), ( 134.0, 58.0, 300.0), ( 162.0, 78.0, 326.0)],
        [(  0.0, 24.0, 308.0), ( -34.0, 74.0, 352.0), ( -68.0, 104.0, 340.0), ( -96.0, 126.0, 372.0)],
        # Center subtle rising crown incense curl behind antler base
        [( -8.0, -86.0, 356.0), ( 12.0, -70.0, 412.0), ( -18.0, -74.0, 464.0), ( 8.0, -84.0, 506.0)],
    ]
    for ri, pts in enumerate(mane_ribbons):
        rads = [2.4, 2.0, 1.45, 0.90]
        _add_spirit_ribbon(canvas, pts, rads, part=PART_SPIRIT_RIBBONS, seed=3200 + ri * 19)
    return canvas


# -----------------------------------------------------------------------------
# Main Boss Builder Entrypoint (Per-Part Sparse Assembly @ 1/168 u!)
# -----------------------------------------------------------------------------

def build_crimson_wendigo() -> WendigoSurfaceAssembly:
    """Build 2x-resolution Quadrupedal Crimson Wendigo Boss v3 (@ VOX_SIZE = 1/168 u)."""
    asm = WendigoSurfaceAssembly(vox_size=VOX_SIZE)

    part_builders = [
        ("leg_r",          lambda: _build_single_leg_canvas(-1),        (PART_FOOT_R,)),
        ("leg_l",          lambda: _build_single_leg_canvas(1),         (PART_FOOT_L,)),
        ("pelvis_navajo",  _build_pelvis_and_regalia_canvas,            (PART_LOINCLOTH,)),
        ("lower_torso",    _build_lower_torso_canvas,                   ()),
        ("upper_mane",     _build_upper_torso_mane_canvas,              (PART_SPINE2,)),
        ("head_jaw",       _build_head_and_jaw_canvas,                  (PART_HEAD_SKULL, PART_JAW)),
        ("antler_r",       lambda: _build_single_antler_canvas(-1),     (PART_ANTLERS,)),
        ("antler_l",       lambda: _build_single_antler_canvas(1),      (PART_ANTLERS,)),
        ("arm_r",          lambda: _build_anatomical_arm_canvas(-1),    (PART_FOREARM_R, PART_HAND_R, PART_CLAWS_R)),
        ("arm_l",          lambda: _build_anatomical_arm_canvas(1),     (PART_FOREARM_L, PART_HAND_L, PART_CLAWS_L)),
        ("tail",           _build_sinuous_tail_canvas,                  (PART_TAIL2, PART_TAIL3, PART_TAIL4)),
        ("spirit_ribbons", _build_spirit_ribbons_canvas,                (PART_SPIRIT_RIBBONS,)),
    ]

    for _name, fn, protect in part_builders:
        c = fn()
        asm.add_part_canvas(c, protect_parts=protect, clean_passes=1, bake_ao=True)
        del c

    asm.finalize()
    return asm


if __name__ == "__main__":
    import time
    t0 = time.perf_counter()
    asm = build_crimson_wendigo()
    dt = time.perf_counter() - t0
    st = asm.stats()
    bb = st["bbox_voxels"]
    world_w = bb["width_v"] * VOX_SIZE
    world_d = bb["depth_v"] * VOX_SIZE
    world_h = bb["height_v"] * VOX_SIZE
    print(
        f"VOX Crimson Wendigo v3 (1/168u): solid={st['solid_voxels']:,} exposed={st['exposed_voxels']:,} "
        f"quads={st['total_quads']:,} dim={world_w:.3f}W x {world_d:.3f}D x {world_h:.3f}H u "
        f"({bb['width_v']}x{bb['depth_v']}x{bb['height_v']}v) HeroRatio={world_h / 1.655:.2f}x Time={dt:.2f}s",
        flush=True,
    )
