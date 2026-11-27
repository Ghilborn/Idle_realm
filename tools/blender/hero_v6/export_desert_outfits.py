"""IdleRealm Hero V6 — Desert Outfits Tier 2 Motion Preview & Tier 3 Layer Exporter.

Bridges `hero_v6/clothing/desert_outfits.py` (15 modular pieces across `nomad`,
`stalker`, `raider`) onto `hero_v6/rig_and_anim.py`'s exact 300-voxel smooth-skinned
armature and 13-animation `render_layers.py` atlas pipeline.

Layer Naming Convention (matching `assets/rendered/layers/hero_m_*`):
    - `head`   -> `hero_m_hat_desert_<outfit>`    (`PART_HAT`)
    - `torso`  -> `hero_m_shirt_desert_<outfit>`  (`PART_SHIRT`)
    - `legs`   -> `hero_m_legs_desert_<outfit>`   (`PART_PANTS`)
    - `gloves` -> `hero_m_gloves_desert_<outfit>` (`PART_GLOVES`)
    - `boots`  -> `hero_m_boots_desert_<outfit>`  (`PART_BOOTS`)

Holdout Masking (`create_clothes_art` §4):
    Each individual piece is sculpted onto a clean clone of the bare Hero V6 Male
    canvas (`underwear=True` + head/hair) so pieces remain 100% mix-and-matchable.
    The piece's own `PART_*` voxels render visible (`is_holdout=False`) while the
    disjoint bare Hero V6 body & head voxels render as Cycles holdouts
    (`is_holdout=True`), guaranteeing crisp alpha cutouts, zero Z-fighting, and
    clean runtime stacking onto `hero_m_base` across all 13 animations x 8 dirs.

CLI Usage (Blender 5.3 headless):
    # Tier 2 fast motion check board (run F0/F3 + slash F4 x SE/E/NE x 3 outfits):
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/hero_v6/export_desert_outfits.py -- \\
        --motion-preview

    # Tier 3 individual mix-and-match layer atlas export:
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/hero_v6/export_desert_outfits.py -- \\
        --export --outfit=nomad --pieces=head,torso,legs,gloves,boots \\
        --samples=16 --out=assets/rendered/layers --work=build/desert_outfits_work
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.abspath(os.path.join(_BLENDER_DIR, "..", ".."))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.body_physique import sculpt_male_body  # noqa: E402
from hero_v6.clothing.desert_outfits import (  # noqa: E402
    DESERT_OUTFIT_PIECES,
    PART_BOOTS,
    equip_desert_outfit,
)
from hero_v6.clothing.dye_system import (  # noqa: E402
    PART_GLOVES,
    PART_HAT,
    PART_PANTS,
    PART_SHIRT,
)
from hero_v6.head_hair import sculpt_male_head_and_hair  # noqa: E402
from hero_v6.rig_and_anim import (  # noqa: E402
    BODY_ANIMS,
    CANONICAL_HEIGHT,
    HEAD_PART_IDS,
    TARGET_WORLD_HEIGHT,
    _assign_quad_weights_fast,
    _build_skinned_group,
    _draw_text,
    _import_blender_modules,
    _smoothstep,
    create_hero_v6_armature,
    make_hero_v6_build,
    pose_rig_frame,
    setup_ingame_scene,
    sync_armature_from_rig,
)
from hero_v6.sdf_core import (  # noqa: E402
    MAT_CLOTH,
    MAT_EYE,
    MAT_GOLD,
    MAT_HAIR,
    MAT_LEATHER,
    MAT_STEEL,
    VoxelCanvas,
    bake_stylized_shading,
)

# -----------------------------------------------------------------------------
# Canonical Slot -> Layer Name & Part ID Mapping
# -----------------------------------------------------------------------------

VALID_OUTFITS = ("nomad", "stalker", "raider")
VALID_PIECES = ("head", "torso", "legs", "gloves", "boots")

# Maps modular slot -> (layer_prefix, canvas_part_id)
SLOT_SPECS: dict[str, tuple[str, int]] = {
    "head":   ("hero_m_hat_desert",    PART_HAT),
    "torso":  ("hero_m_shirt_desert",  PART_SHIRT),
    "legs":   ("hero_m_legs_desert",   PART_PANTS),
    "gloves": ("hero_m_gloves_desert", PART_GLOVES),
    "boots":  ("hero_m_boots_desert",  PART_BOOTS),
}

# Direction rows from render_layers.py: 0=W, 1=NW, 2=N, 3=NE, 4=E, 5=SE, 6=S, 7=SW
DIR_LABELS = ("W", "NW", "N", "NE", "E", "SE", "S", "SW")

# Tier 2 Motion Check: front-3/4 (SE), side profile (E), back-3/4 (NE)
MOTION_PREVIEW_DIRS = (5, 4, 3)  # SE, E, NE
MOTION_PREVIEW_POSES = (
    ("run",   0, "RUN0"),
    ("run",   3, "RUN3"),
    ("slash", 4, "SLASH4"),
)

HEAD_BASE_PART_IDS = tuple(p for p in HEAD_PART_IDS if p != PART_HAT)


def layer_name_for(outfit: str, piece: str) -> str:
    """Return canonical IdleRealm layer name (e.g. `hero_m_shirt_desert_nomad`)."""
    prefix, _part_id = SLOT_SPECS[piece]
    return f"{prefix}_{outfit}"


def _resolve_repo_path(path: str) -> str:
    """Resolve relative CLI paths against the IdleRealm repository root."""
    if os.path.isabs(path):
        return path
    return os.path.normpath(os.path.join(_REPO_ROOT, path))


# -----------------------------------------------------------------------------
# Voxel Canvas Builders (Bare Base + Single Piece / Full Outfit)
# -----------------------------------------------------------------------------

def _clone_canvas(src: VoxelCanvas) -> VoxelCanvas:
    """Fast deep copy of a sculpted `VoxelCanvas` (4 NumPy buffers)."""
    dst = VoxelCanvas(nx=src.nx, ny=src.ny, nz=src.nz, x0=src.x0, y0=src.y0, z0=src.z0)
    dst.occ[...] = src.occ
    dst.rgb[...] = src.rgb
    dst.mat[...] = src.mat
    dst.part[...] = src.part
    return dst


def _finalize_canvas(canvas: VoxelCanvas, *, clean_passes: int = 1) -> None:
    """Run protected voxel cleanup and stylized AO/cavity shading bake."""
    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == MAT_EYE)
        | (canvas.mat == MAT_HAIR)
        | (canvas.mat == MAT_CLOTH)
        | (canvas.mat == MAT_LEATHER)
        | (canvas.mat == MAT_STEEL)
        | (canvas.mat == MAT_GOLD)
        | (canvas.part >= np.uint8(PART_PANTS))
        | (gz < 10.0)
        | ((gz >= 104.0) & (gz <= 136.0))
        | ((gz >= 224.0) & (gz <= 258.0))
    )
    if clean_passes > 0:
        canvas.clean(protect_mask=protect, passes=clean_passes)
    bake_stylized_shading(canvas)


def build_bare_hero_v6_base() -> tuple[VoxelCanvas, dict, int, float]:
    """Sculpt bare Hero V6 Male + Head/Hair once and return `(canvas, rig_sdfs, k_min, vox_size)`."""
    t0 = time.perf_counter()
    canvas = VoxelCanvas.from_bounds(
        xmin=-76.0,
        xmax=76.0,
        ymin=-56.0,
        ymax=56.0,
        zmin=0.0,
        zmax=304.0,
    )
    rig_sdfs = sculpt_male_body(canvas, underwear=True, return_sdfs=True)
    sculpt_male_head_and_hair(canvas)

    height_v, k_min, _k_max = canvas.height_voxels()
    ref_h = CANONICAL_HEIGHT if CANONICAL_HEIGHT > 0 else max(height_v, 1)
    vox_size = float(TARGET_WORLD_HEIGHT) / float(ref_h)

    print(
        f"[DesertOutfits] Sculpted bare Hero V6 base in {time.perf_counter() - t0:.2f}s "
        f"(height_v={height_v}, k_min={k_min}, vox_size={vox_size:.5f})",
        flush=True,
    )
    return canvas, rig_sdfs, k_min, vox_size


def build_full_desert_canvas(
    bare_canvas: VoxelCanvas,
    rig_sdfs: dict,
    outfit: str,
    *,
    clean_passes: int = 1,
) -> VoxelCanvas:
    """Clone bare Hero V6 base, equip all 5 slots of `outfit`, and bake shading."""
    t0 = time.perf_counter()
    canvas = _clone_canvas(bare_canvas)
    equip_desert_outfit(canvas, rig_sdfs, outfit=outfit, sex="male")
    _finalize_canvas(canvas, clean_passes=clean_passes)
    st = canvas.stats()
    print(
        f"[DesertOutfits] Built full '{outfit}' canvas in {time.perf_counter() - t0:.2f}s "
        f"| solid={st['solid_voxels']:,}",
        flush=True,
    )
    return canvas


def build_single_piece_canvas(
    bare_canvas: VoxelCanvas,
    rig_sdfs: dict,
    outfit: str,
    piece: str,
    *,
    clean_passes: int = 1,
) -> VoxelCanvas:
    """Clone bare Hero V6 base, equip ONLY `piece` of `outfit`, and bake shading."""
    t0 = time.perf_counter()
    canvas = _clone_canvas(bare_canvas)
    DESERT_OUTFIT_PIECES[outfit][piece](canvas, rig_sdfs, sex="male")
    _finalize_canvas(canvas, clean_passes=clean_passes)
    print(
        f"[DesertOutfits] Built piece '{outfit}/{piece}' canvas in {time.perf_counter() - t0:.2f}s",
        flush=True,
    )
    return canvas


# -----------------------------------------------------------------------------
# Skinned Mesh Builders & Holdout Helpers (Reusing rig_and_anim.py)
# -----------------------------------------------------------------------------

def _apply_hat_neck_chest_weights(hat_objs: list, vox_size: float) -> None:
    """Smoothly blend `PART_HAT` cowls/shawls across `chest -> neck` (Z = 216..228).

    Matches `rig_and_anim._compute_body_weights`'s exact neck transition:
      - Z >= 228 (hood, turban, crown, goggles, face veil): 100% rigid `neck`
      - Z = 216..228 (neck scarf / collar): smooth Hermite `chest -> neck`
      - Z <= 216 (chest V-bib shawl / trailing back veil): 100% `chest`
    """
    inv_vs = np.float32(1.0 / float(vox_size))
    for obj in hat_objs:
        mesh = obj.data
        n_verts = len(mesh.vertices)
        if n_verts == 0:
            continue
        coords = np.empty(n_verts * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", coords)
        qz_hero = coords[2::3].reshape(-1, 4).mean(axis=1) * inv_vs
        t_nk = _smoothstep(216.0, 228.0, qz_hero)
        if np.all(t_nk >= np.float32(0.999)):
            continue
        obj.vertex_groups.clear()
        q_weights = {
            "chest": (np.float32(1.0) - t_nk).astype(np.float32),
            "neck": t_nk.astype(np.float32),
        }
        _assign_quad_weights_fast(obj, q_weights)


def _build_full_outfit_meshes(
    canvas: VoxelCanvas,
    rig_sdfs: dict,
    arm_obj,
    k_min: int,
    vox_size: float,
    tag: str,
) -> list:
    """Build skinned meshes for a full outfitted Hero V6 (Body + Head + smooth-cowl Hat)."""
    head_base_mask = np.isin(canvas.part, np.array(HEAD_BASE_PART_IDS, dtype=np.uint8))
    hat_mask = canvas.part == np.uint8(PART_HAT)

    body_occ = canvas.occ & (~head_base_mask) & (~hat_mask)
    head_occ = canvas.occ & head_base_mask
    hat_occ = canvas.occ & hat_mask

    body_objs, _ = _build_skinned_group(
        canvas, body_occ, f"{tag}_Body", arm_obj, k_min, vox_size,
        rigid_bone=None, rig_sdfs=rig_sdfs,
    )
    head_objs, _ = _build_skinned_group(
        canvas, head_occ, f"{tag}_Head", arm_obj, k_min, vox_size,
        rigid_bone="neck", rig_sdfs=None,
    )
    hat_objs, _ = _build_skinned_group(
        canvas, hat_occ, f"{tag}_Hat", arm_obj, k_min, vox_size,
        rigid_bone="neck", rig_sdfs=None,
    )
    _apply_hat_neck_chest_weights(hat_objs, vox_size)
    return body_objs + head_objs + hat_objs


def _build_piece_and_holdout_meshes(
    piece_canvas: VoxelCanvas,
    rig_sdfs: dict,
    arm_obj,
    k_min: int,
    vox_size: float,
    outfit: str,
    piece: str,
) -> tuple[list, list]:
    """Build `(piece_objs, holdout_objs)` with strictly disjoint voxel sets.

    - `piece_objs`: ONLY the target slot's `PART_*` voxels (`is_holdout = False`).
    - `holdout_objs`: The disjoint bare Hero V6 body + head voxels (`is_holdout = True`),
      using the piece canvas itself so tucked hair (Stalker/Raider) never punches holes
      in hoods/headwraps while untucked hair (Nomad) and face/body mask cleanly.
    """
    _prefix, part_id = SLOT_SPECS[piece]
    piece_occ = piece_canvas.occ & (piece_canvas.part == np.uint8(part_id))

    head_base_mask = np.isin(piece_canvas.part, np.array(HEAD_BASE_PART_IDS, dtype=np.uint8))
    holdout_body_occ = piece_canvas.occ & (~piece_occ) & (~head_base_mask)
    holdout_head_occ = piece_canvas.occ & (~piece_occ) & head_base_mask

    tag = f"{outfit}_{piece}"
    if piece == "head":
        piece_objs, piece_quads = _build_skinned_group(
            piece_canvas, piece_occ, f"{tag}_Piece", arm_obj, k_min, vox_size,
            rigid_bone="neck", rig_sdfs=None,
        )
        _apply_hat_neck_chest_weights(piece_objs, vox_size)
    else:
        piece_objs, piece_quads = _build_skinned_group(
            piece_canvas, piece_occ, f"{tag}_Piece", arm_obj, k_min, vox_size,
            rigid_bone=None, rig_sdfs=rig_sdfs,
        )

    hold_body_objs, hold_b_quads = _build_skinned_group(
        piece_canvas, holdout_body_occ, f"{tag}_HoldBody", arm_obj, k_min, vox_size,
        rigid_bone=None, rig_sdfs=rig_sdfs,
    )
    hold_head_objs, hold_h_quads = _build_skinned_group(
        piece_canvas, holdout_head_occ, f"{tag}_HoldHead", arm_obj, k_min, vox_size,
        rigid_bone="neck", rig_sdfs=None,
    )

    holdout_objs = hold_body_objs + hold_head_objs
    for o in piece_objs:
        o.hide_render = False
        o.is_holdout = False
    for o in holdout_objs:
        o.hide_render = False
        o.is_holdout = True

    print(
        f"[DesertOutfits] Meshes for '{outfit}/{piece}': "
        f"piece_quads={piece_quads:,} | holdout_quads={hold_b_quads + hold_h_quads:,}",
        flush=True,
    )
    return piece_objs, holdout_objs


def _remove_blender_objs(objs: list) -> None:
    """Unlink and free Blender mesh objects and orphan mesh data blocks."""
    import bpy

    for obj in objs:
        if obj is None:
            continue
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


# -----------------------------------------------------------------------------
# Tier 2: Fast Motion Check Contact Sheet (--motion-preview)
# -----------------------------------------------------------------------------

def render_motion_preview(
    out_path: str,
    *,
    outfits: tuple[str, ...] = VALID_OUTFITS,
    samples: int = 12,
) -> str:
    """Render `run` (F0, F3) + `slash` (F4) across SE, E, NE for all requested desert outfits.

    Stitches a labeled contact sheet (rows = outfits, cols = 3 dirs x 3 poses = 9 tiles)
    at `out_path` (default `build/mockups/desert_outfits/tier2_motion_check.png`).
    """
    import bpy

    t0 = time.perf_counter()
    if out_path.lower().endswith(".png"):
        out_dir = os.path.dirname(out_path) or "."
        final_path = out_path
    else:
        out_dir = out_path
        final_path = os.path.join(out_dir, "tier2_motion_check.png")
    os.makedirs(out_dir, exist_ok=True)

    C, _, R, _ = _import_blender_modules()
    bare_canvas, rig_sdfs, k_min, vox_size = build_bare_hero_v6_base()
    scene, cam = setup_ingame_scene(samples=samples, frame_size=256, base_from_bottom=60, scale=2)

    rig = R.Rig(make_hero_v6_build())
    arm_obj, rest_info = create_hero_v6_armature(rig)
    yaws = R.row_yaws(cam)

    # Build ordered (dir_row, anim, frame_idx, col_label) list: 3 dirs x 3 poses = 9 cols
    col_specs: list[tuple[int, str, int, str]] = []
    for row in MOTION_PREVIEW_DIRS:
        d_lbl = DIR_LABELS[row]
        for anim, f_idx, p_lbl in MOTION_PREVIEW_POSES:
            col_specs.append((row, anim, f_idx, f"{d_lbl} {p_lbl}"))

    # Keyframe all 9 poses once on the shared armature
    for f_num, (row, anim, f_idx, _lbl) in enumerate(col_specs, start=1):
        pose_rig_frame(rig, anim, f_idx, yaws[row])
        sync_armature_from_rig(arm_obj, rig, rest_info, frame=f_num)

    scene.frame_start = 1
    scene.frame_end = len(col_specs)

    tmp_dir = os.path.join(out_dir, "_tier2_motion_tmp")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    os.makedirs(tmp_dir, exist_ok=True)

    rendered: dict[tuple[str, int], np.ndarray] = {}
    for outfit in outfits:
        t_out = time.perf_counter()
        scene.render.use_persistent_data = False
        outfit_canvas = build_full_desert_canvas(bare_canvas, rig_sdfs, outfit)
        objs = _build_full_outfit_meshes(outfit_canvas, rig_sdfs, arm_obj, k_min, vox_size, outfit)
        bpy.context.view_layer.update()

        scene.render.use_persistent_data = True
        sub_dir = os.path.join(tmp_dir, outfit)
        os.makedirs(sub_dir, exist_ok=True)
        scene.render.filepath = os.path.join(sub_dir, "m_")
        bpy.ops.render.render(animation=True)

        for f_num in range(1, len(col_specs) + 1):
            rendered[(outfit, f_num)] = C.load_rgba(os.path.join(sub_dir, f"m_{f_num:04d}.png"))

        scene.render.use_persistent_data = False
        _remove_blender_objs(objs)
        print(
            f"[DesertOutfits] Motion preview '{outfit}' ({len(col_specs)} frames @ {samples} spp) "
            f"done in {time.perf_counter() - t_out:.1f}s",
            flush=True,
        )

    shutil.rmtree(tmp_dir, ignore_errors=True)

    # Stitch labeled contact sheet (matching rig_and_anim.py crop & aesthetic)
    cy0, cy1 = 24, 228
    cx0, cx1 = 26, 230
    tile_h = cy1 - cy0
    tile_w = cx1 - cx0
    anchor_x = 128 - cx0
    anchor_y = 196 - cy0

    label_h = 26
    pad = 10
    header_h = 34
    n_cols = len(col_specs)
    n_rows = len(outfits)

    board_w = n_cols * tile_w + (n_cols + 1) * pad
    row_h = tile_h + label_h
    board_h = header_h + n_rows * row_h + (n_rows + 1) * pad

    board = np.zeros((board_h, board_w, 4), dtype=np.float32)
    bg_outer = np.array([0.095, 0.100, 0.115], dtype=np.float32)
    bg_tile = np.array([0.165, 0.172, 0.195], dtype=np.float32)
    bg_label = np.array([0.125, 0.130, 0.150], dtype=np.float32)
    tick_col = np.array([0.40, 0.62, 0.45], dtype=np.float32)
    board[..., :3] = bg_outer
    board[..., 3] = 1.0

    _draw_text(
        board,
        pad,
        10,
        f"HERO V6 DESERT OUTFITS TIER 2 MOTION CHECK - RUN F0/F3 + SLASH F4 (SE / E / NE) @ {samples}SPP",
        color=(0.95, 0.90, 0.72),
        scale=2,
    )

    for r_idx, outfit in enumerate(outfits):
        y_top = header_h + pad + r_idx * (row_h + pad)
        for c_idx, (_row, _anim, _f_idx, col_lbl) in enumerate(col_specs):
            x0 = pad + c_idx * (tile_w + pad)
            board[y_top:y_top + label_h, x0:x0 + tile_w, :3] = bg_label
            _draw_text(
                board,
                x0 + 6,
                y_top + 6,
                f"{outfit.upper()} {col_lbl}",
                color=(0.93, 0.94, 0.97),
                scale=2,
            )

            ty0 = y_top + label_h
            board[ty0:ty0 + tile_h, x0:x0 + tile_w, :3] = bg_tile
            board[ty0 + anchor_y, x0 + anchor_x - 10:x0 + anchor_x + 11, :3] = tick_col
            board[ty0 + anchor_y - 4:ty0 + anchor_y + 5, x0 + anchor_x, :3] = tick_col

            crop = rendered[(outfit, c_idx + 1)][cy0:cy1, cx0:cx1]
            a = crop[..., 3:4]
            dst = board[ty0:ty0 + tile_h, x0:x0 + tile_w, :3]
            board[ty0:ty0 + tile_h, x0:x0 + tile_w, :3] = crop[..., :3] * a + dst * (1.0 - a)

    C.save_rgba(board, final_path)
    print(
        f"[DesertOutfits] Saved Tier 2 motion check ({n_rows * n_cols} frames) -> {final_path} "
        f"in {time.perf_counter() - t0:.1f}s",
        flush=True,
    )
    return final_path


# -----------------------------------------------------------------------------
# Tier 3: Individual Holdout-Masked Mix-and-Match Layer Exporter (--export)
# -----------------------------------------------------------------------------

def export_desert_layers(
    outfits: tuple[str, ...],
    pieces: tuple[str, ...],
    *,
    out_dir: str,
    work_dir: str,
    samples: int = 16,
    dirs: list[int] | None = None,
    anims: list[str] | None = None,
) -> list[str]:
    """Export individual holdout-masked desert clothing layers via `render_layers.pack()`.

    Produces `<out_dir>/<layer_name>.png` + `<out_dir>/<layer_name>.json` (`scale=2`,
    `F=256`, `base_from_bottom=60`, `anchor=(128, 196)`) for each `(outfit, piece)`.
    """
    import bpy

    t_all = time.perf_counter()
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    _, H, R, RL = _import_blender_modules()
    dir_list = list(range(8)) if dirs is None else [int(d) for d in dirs]
    anim_list = list(BODY_ANIMS) if anims is None else [a for a in anims if a in H.ANIMS]
    if not anim_list:
        raise ValueError(f"No valid animations in {anims!r}")

    F = 256
    base_from_bottom = 60
    anchor = (F // 2, F - base_from_bottom)  # (128, 196)

    bare_canvas, rig_sdfs, k_min, vox_size = build_bare_hero_v6_base()
    scene, cam = setup_ingame_scene(
        samples=samples,
        frame_size=F,
        base_from_bottom=base_from_bottom,
        scale=2,
    )

    rig = R.Rig(make_hero_v6_build())
    arm_obj, rest_info = create_hero_v6_armature(rig)

    yaws = R.row_yaws(cam)
    order: list[tuple[int, str, int, int]] = []
    f_num = 1
    t_key = time.perf_counter()
    for row in dir_list:
        yaw = yaws[row]
        for anim in anim_list:
            n_frames, _fn = H.ANIMS[anim]
            for i in range(n_frames):
                pose_rig_frame(rig, anim, i, yaw)
                sync_armature_from_rig(arm_obj, rig, rest_info, frame=f_num)
                order.append((row, anim, i, f_num))
                f_num += 1

    scene.frame_start = 1
    scene.frame_end = f_num - 1
    total_layers = len(outfits) * len(pieces)
    print(
        f"[DesertOutfits-Export] Keyed {len(order)} frames "
        f"({len(dir_list)} dirs x {len(anim_list)} anims) in {time.perf_counter() - t_key:.2f}s "
        f"for {total_layers} layer(s) @ {samples} spp",
        flush=True,
    )

    exported_jsons: list[str] = []
    layer_idx = 0

    for outfit in outfits:
        for piece in pieces:
            layer_idx += 1
            lname = layer_name_for(outfit, piece)
            t_lay = time.perf_counter()
            print(
                f"[DesertOutfits-Export] [{layer_idx}/{total_layers}] Starting '{lname}' "
                f"({outfit}/{piece}, {len(order)} frames)...",
                flush=True,
            )

            # Reset persistent data before swapping meshes so Cycles builds a clean BVH
            scene.render.use_persistent_data = False
            piece_canvas = build_single_piece_canvas(bare_canvas, rig_sdfs, outfit, piece)
            piece_objs, holdout_objs = _build_piece_and_holdout_meshes(
                piece_canvas, rig_sdfs, arm_obj, k_min, vox_size, outfit, piece,
            )
            bpy.context.view_layer.update()

            scene.render.use_persistent_data = True
            d = os.path.join(work_dir, lname)
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d, exist_ok=True)
            scene.render.filepath = os.path.join(d, "f_")
            bpy.ops.render.render(animation=True)

            RL.pack(lname, order, d, out_dir, anchor, mask=False)
            json_path = os.path.join(out_dir, f"{lname}.json")
            exported_jsons.append(json_path)

            scene.render.use_persistent_data = False
            _remove_blender_objs(piece_objs + holdout_objs)

            print(
                f"[DesertOutfits-Export] [{layer_idx}/{total_layers}] Finished '{lname}' "
                f"-> {json_path} in {time.perf_counter() - t_lay:.1f}s",
                flush=True,
            )

    print(
        f"[DesertOutfits-Export] Completed {len(exported_jsons)} layer(s) in "
        f"{time.perf_counter() - t_all:.1f}s",
        flush=True,
    )
    return exported_jsons


# -----------------------------------------------------------------------------
# CLI Entrypoint
# -----------------------------------------------------------------------------

def _parse_csv_choices(raw: str, valid: tuple[str, ...], label: str, allow_all: bool = False) -> tuple[str, ...]:
    items = [x.strip().lower() for x in raw.split(",") if x.strip()]
    if allow_all and items == ["all"]:
        return valid
    bad = [x for x in items if x not in valid]
    if not items or bad:
        raise SystemExit(f"Invalid {label}: {bad or raw!r}. Valid choices: {', '.join(valid)}")
    # Preserve order, deduplicate
    return tuple(dict.fromkeys(items))


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="export_desert_outfits.py",
        description=(
            "IdleRealm Hero V6 Desert Outfits — Tier 2 motion preview board "
            "and Tier 3 holdout-masked mix-and-match layer exporter."
        ),
    )
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--motion-preview",
        action="store_true",
        help="Render Tier 2 motion check board (run F0/F3 + slash F4 x SE/E/NE x outfits).",
    )
    mode.add_argument(
        "--export",
        action="store_true",
        help="Export Tier 3 holdout-masked 13-anim x 8-dir sprite atlases per piece.",
    )
    p.add_argument(
        "--outfit",
        default="nomad",
        help="Outfit(s) to export or preview: nomad, stalker, raider, comma-separated, or 'all' (default: nomad for --export; all for --motion-preview).",
    )
    p.add_argument(
        "--outfits",
        default=None,
        help="Alias for --outfit (comma-separated list or 'all').",
    )
    p.add_argument(
        "--pieces",
        default=",".join(VALID_PIECES),
        help="Comma-separated pieces for --export: head,torso,legs,gloves,boots (default: all 5).",
    )
    p.add_argument(
        "--samples",
        type=int,
        default=None,
        help="Cycles samples per frame (default: 12 for --motion-preview, 16 for --export).",
    )
    p.add_argument(
        "--out",
        default=None,
        help=(
            "Output path: PNG/dir for --motion-preview "
            "(default: build/mockups/desert_outfits/tier2_motion_check.png), "
            "or atlas directory for --export (default: assets/rendered/layers)."
        ),
    )
    p.add_argument(
        "--work",
        default="build/desert_outfits_work",
        help="Scratch frame directory for --export (default: build/desert_outfits_work).",
    )
    p.add_argument(
        "--dirs",
        default=None,
        help="Optional comma-separated direction row indices (0..7) for --export.",
    )
    p.add_argument(
        "--anims",
        default=None,
        help="Optional comma-separated animation names for --export (default: all 13 BODY_ANIMS).",
    )
    return p


def main(argv: list[str] | None = None) -> None:
    raw = sys.argv if argv is None else argv
    cli_args = raw[raw.index("--") + 1:] if "--" in raw else raw[1:]
    parser = build_arg_parser()
    ns = parser.parse_args(cli_args)

    if not ns.motion_preview and not ns.export:
        parser.print_help()
        return

    if ns.motion_preview:
        outfit_raw = ns.outfits if ns.outfits is not None else ("all" if ns.outfit == "nomad" and "--outfit" not in " ".join(cli_args) else ns.outfit)
        outfits = _parse_csv_choices(outfit_raw, VALID_OUTFITS, "outfit", allow_all=True)
        out_path = _resolve_repo_path(
            ns.out if ns.out is not None else "build/mockups/desert_outfits/tier2_motion_check.png"
        )
        samples = 12 if ns.samples is None else int(ns.samples)
        render_motion_preview(out_path=out_path, outfits=outfits, samples=samples)
    else:
        outfit_raw = ns.outfits if ns.outfits is not None else ns.outfit
        outfits = _parse_csv_choices(outfit_raw, VALID_OUTFITS, "outfit", allow_all=True)
        pieces = _parse_csv_choices(ns.pieces, VALID_PIECES, "pieces", allow_all=True)
        out_dir = _resolve_repo_path(ns.out if ns.out is not None else "assets/rendered/layers")
        work_dir = _resolve_repo_path(ns.work)
        samples = 16 if ns.samples is None else int(ns.samples)
        dirs = [int(x.strip()) for x in ns.dirs.split(",") if x.strip()] if ns.dirs else None
        anims = [x.strip() for x in ns.anims.split(",") if x.strip()] if ns.anims else None
        export_desert_layers(
            outfits=outfits,
            pieces=pieces,
            out_dir=out_dir,
            work_dir=work_dir,
            samples=samples,
            dirs=dirs,
            anims=anims,
        )


if __name__ == "__main__":
    main()
