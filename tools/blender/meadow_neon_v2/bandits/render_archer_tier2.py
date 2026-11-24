"""IdleRealm Meadow Neon V2 — Tier 2 Rigging & Animation Verification for Approved `bandit_archer`.

Rigs the approved weapon-free `bandit_archer` onto `hero_v6.rig_and_anim`'s canonical
Hero V6 Male armature with bandit-specific region-isolated part weighting:
  - `PART_QUIVER` (quiver + 6 fletched arrows): 100% rigid on `chest` (zero tearing/bending!)
  - `PART_MASK` & upper `PART_HOOD` (z >= 226): 100% on `neck` (tracks head cleanly);
    lower hood cowl (z < 226): smooth `chest -> neck` blend (zero neck-seam gap!)
  - `PART_PAULDRON`, `PART_BRACER`, `PART_GLOVE`: cleanly isolated on `arm_l` / `arm_r`
  - `PART_SKIRT`: split cleanly from `pelvis` into `hip_l` / `hip_r` so split coat-tails stride naturally

Renders `A:/IdleRealm/build/mockups/meadow_neon_v2/bandits_tier2/archer_tier2_sheet.png`:
  - Row 1: 8-direction `stance` turnaround (`w, nw, n, ne, e, se, s, sw`) at 1:1 256x256 A 2.0 on `#4e6b38`
  - Row 2: 8-frame SE `run` strip (frames 0..7 -> rig indices 0,2,4,6,8,10,12,14) at 1:1 256x256 on `#4e6b38`
  - Row 3: 4-frame SE `shoot` + 4-frame SE `stab` (verifying both Archer & Rogue weapon-free poses!)

Usage (Blender 5.3 headless):
    $env:KIT_ART_SCALE="2"; A:/Tools/blender/blender.exe -b --python \
        A:/IdleRealm/tools/blender/meadow_neon_v2/bandits/render_archer_tier2.py -- --samples=14
"""

from __future__ import annotations

import os
import shutil
import sys
import time
import numpy as np

os.environ["KIT_ART_SCALE"] = "2"
os.environ["RL_NO_MAIN"] = "1"

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
for p in (_THIS_DIR, _BLENDER_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy
import common as C
import render_characters as R
from hero_v6.sdf_core import MAT_SKIN
from hero_v6.head_hair import PART_BROW, PART_EYE, PART_HAIR, PART_HEAD
from hero_v6.render_engine import _FACE_DEFS, _MAT_SPECS, _make_voxel_material
from hero_v6.rig_and_anim import (
    BONE_NAMES,
    CANONICAL_HEIGHT,
    TARGET_WORLD_HEIGHT,
    _assign_quad_weights_fast,
    _sample_sdf_at,
    _smoothstep,
    create_hero_v6_armature,
    make_hero_v6_build,
    pose_rig_frame,
    setup_ingame_scene,
    sync_armature_from_rig,
)
from bandit_common import (
    PART_BRACER,
    PART_GLOVE,
    PART_HOOD,
    PART_MASK,
    PART_PAULDRON,
    PART_QUIVER,
    PART_SKIRT,
    draw_label,
)
from bandit_archer import build_bandit_archer

DEFAULT_OUT_DIR = "A:/IdleRealm/build/mockups/meadow_neon_v2/bandits_tier2"
DIR_LABELS = ["W", "NW", "N", "NE", "E", "SE", "S", "SW"]


def _compute_bandit_weights(
    ii: np.ndarray,
    jj: np.ndarray,
    kk: np.ndarray,
    x_hero: np.ndarray,
    z_hero: np.ndarray,
    parts: np.ndarray,
    rig_sdfs: dict,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized, zero-tear bone weights for all Hero V6 Bandit gear & body."""
    n = len(ii)
    weights = {b: np.zeros(n, dtype=np.float32) for b in BONE_NAMES if b != "root"}

    d_core = _sample_sdf_at(rig_sdfs.get("d_core"), rig_sdfs.get("sl_core"), ii, jj, kk)
    d_arm_l = _sample_sdf_at(rig_sdfs.get("d_arm_l"), rig_sdfs.get("sl_arm_l"), ii, jj, kk)
    d_arm_r = _sample_sdf_at(rig_sdfs.get("d_arm_r"), rig_sdfs.get("sl_arm_r"), ii, jj, kk)

    # 0. Special rigid/head/gear part overrides (checked FIRST so arrows/hood/gloves never tear!)
    is_quiver = parts == np.uint8(PART_QUIVER)
    is_head_rigid = np.isin(parts, np.array([PART_HEAD, PART_HAIR, PART_EYE, PART_BROW, PART_MASK], dtype=np.uint8))
    is_hood = parts == np.uint8(PART_HOOD)
    is_arm_gear = np.isin(parts, np.array([PART_PAULDRON, PART_BRACER, PART_GLOVE], dtype=np.uint8))

    # Quiver + all 6 arrows: 100% rigid on `chest`
    if np.any(is_quiver):
        weights["chest"][is_quiver] = np.float32(1.0)

    # Face, eyes, brows, hair, cloth face mask: 100% rigid on `neck`
    if np.any(is_head_rigid):
        weights["neck"][is_head_rigid] = np.float32(1.0)

    # Hood: upper hood (z >= 226) = 100% `neck`; lower draped cowl smoothly blends `chest -> neck` across 212..226
    if np.any(is_hood):
        hz = z_hero[is_hood]
        t_nk = _smoothstep(212.0, 226.0, hz)
        weights["chest"][is_hood] = np.float32(1.0) - t_nk
        weights["neck"][is_hood] = t_nk

    rem = (~is_quiver) & (~is_head_rigid) & (~is_hood)

    # 1. Left Arm (anatomical left: x_hero > 0)
    is_arm_l = rem & (
        (is_arm_gear & (x_hero >= np.float32(0.0)))
        | (
            (z_hero >= np.float32(100.0))
            & (x_hero > np.float32(22.0))
            & ((d_arm_l <= d_core + np.float32(0.5)) | (x_hero > np.float32(34.0)))
        )
    )

    # 2. Right Arm (anatomical right: x_hero < 0)
    is_arm_r = rem & (~is_arm_l) & (
        (is_arm_gear & (x_hero < np.float32(0.0)))
        | (
            (z_hero >= np.float32(100.0))
            & (x_hero < np.float32(-22.0))
            & ((d_arm_r <= d_core + np.float32(0.5)) | (x_hero < np.float32(-34.0)))
        )
    )

    not_arms = rem & (~is_arm_l) & (~is_arm_r)

    # 3. Left & Right Legs + Split Coat-Tails below z = 134
    is_leg_l = not_arms & (z_hero < np.float32(134.0)) & (x_hero >= np.float32(0.0))
    is_leg_r = not_arms & (z_hero < np.float32(134.0)) & (x_hero < np.float32(0.0))

    # 4. Core Torso / Belt / Chest Harness
    is_core = not_arms & (z_hero >= np.float32(134.0))

    # Arm chains (chest -> shoulder -> elbow -> hand)
    for mask, side, sign in ((is_arm_l, "l", 1.0), (is_arm_r, "r", -1.0)):
        if not np.any(mask):
            continue
        ax = (x_hero[mask] * np.float32(sign)).astype(np.float32)
        az = z_hero[mask]
        t_sh_x = _smoothstep(24.0, 34.0, ax)
        t_sh_z = _smoothstep(184.0, 194.0, az)
        t_sh = np.float32(1.0) - t_sh_z * (np.float32(1.0) - t_sh_x)
        t_el = np.float32(1.0) - _smoothstep(151.0, 165.0, az)
        t_ha = np.float32(1.0) - _smoothstep(123.0, 133.0, az)

        weights["chest"][mask] = np.float32(1.0) - t_sh
        weights[f"shoulder_{side}"][mask] = t_sh * (np.float32(1.0) - t_el)
        weights[f"elbow_{side}"][mask] = t_sh * t_el * (np.float32(1.0) - t_ha)
        weights[f"hand_{side}"][mask] = t_sh * t_el * t_ha

    # Leg chains (pelvis -> hip -> knee -> ankle; center front cloth stays mostly pelvis-anchored)
    for mask, side in ((is_leg_l, "l"), (is_leg_r, "r")):
        if not np.any(mask):
            continue
        lz = z_hero[mask]
        lx = np.abs(x_hero[mask])
        p_m = parts[mask]

        t_hip = np.float32(1.0) - _smoothstep(118.0, 134.0, lz)
        t_kn = np.float32(1.0) - _smoothstep(74.0, 90.0, lz)
        t_an = np.float32(1.0) - _smoothstep(13.0, 23.0, lz)

        # Keep split skirt coat-tails smoothly anchored to hip (never snapped violently by knee bend)
        is_sk = p_m == np.uint8(PART_SKIRT)
        if np.any(is_sk):
            # Center rust loincloth (|x| < 6) stays softly on pelvis so it never tears in half!
            c_keep = np.float32(1.0) - _smoothstep(3.5, 9.0, lx[is_sk])
            t_hip[is_sk] = t_hip[is_sk] * (np.float32(1.0) - np.float32(0.85) * c_keep)
            t_kn[is_sk] = t_kn[is_sk] * np.float32(0.25)

        weights["pelvis"][mask] = np.float32(1.0) - t_hip
        weights[f"hip_{side}"][mask] = t_hip * (np.float32(1.0) - t_kn)
        weights[f"knee_{side}"][mask] = t_hip * t_kn * (np.float32(1.0) - t_an)
        weights[f"ankle_{side}"][mask] = t_hip * t_kn * t_an

    # Core torso chain (pelvis -> chest -> neck)
    if np.any(is_core):
        cz = z_hero[is_core]
        t_ch = _smoothstep(148.0, 178.0, cz)
        t_nk = _smoothstep(216.0, 228.0, cz)
        weights["pelvis"][is_core] = np.float32(1.0) - t_ch
        weights["chest"][is_core] = t_ch * (np.float32(1.0) - t_nk)
        weights["neck"][is_core] = t_ch * t_nk

    return weights


def build_skinned_bandit_mesh(canvas, rig_sdfs, arm_obj) -> tuple[list, int]:
    """Build single unified skinned culled-quad voxel mesh (grouped by material) bound to `arm_obj`."""
    height_v, k_min, _k_max = canvas.height_voxels()
    vox_size = float(TARGET_WORLD_HEIGHT) / float(CANONICAL_HEIGHT)
    vs32 = np.float32(vox_size)

    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    parts_grid = canvas.part
    gx0, gy0, _gz0 = canvas.origin

    eff_mats = np.where(occ & (mats == 0), np.uint8(MAT_SKIN), mats)
    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    objs = []
    total_quads = 0

    for mat_id, spec in _MAT_SPECS.items():
        mat_mask = occ & (eff_mats == mat_id)
        if not np.any(mat_mask):
            continue

        verts_list, cols_list, ii_list, jj_list, kk_list = [], [], [], [], []
        n_quads = 0

        for (dx, dy, dz), corners in _FACE_DEFS:
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if not np.any(vis):
                continue

            ii, jj, kk = np.where(vis)
            m = len(ii)

            cx_h = ii.astype(np.float32) + np.float32(gx0)
            cy_h = jj.astype(np.float32) + np.float32(gy0)
            cz_h = kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)

            # Rotate 180 deg around Z to align Hero V6 (-Y front) onto IdleRealm Rig (+Y front)
            centers = np.stack([-cx_h * vs32, -cy_h * vs32, cz_h * vs32], axis=1)
            c_arr = np.array(corners, dtype=np.float32)
            c_rig = np.stack([-c_arr[:, 0], -c_arr[:, 1], c_arr[:, 2]], axis=1) * vs32
            verts_list.append((centers[:, None, :] + c_rig[None, :, :]).reshape(-1, 3))

            col_rgb = rgb[ii, jj, kk]
            rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            cols_list.append(np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4))

            ii_list.append(ii.astype(np.int32))
            jj_list.append(jj.astype(np.int32))
            kk_list.append(kk.astype(np.int32))
            n_quads += m

        if n_quads == 0:
            continue

        all_verts = np.ascontiguousarray(np.concatenate(verts_list, axis=0), dtype=np.float32)
        all_cols = np.ascontiguousarray(np.concatenate(cols_list, axis=0), dtype=np.float32)
        total_quads += n_quads

        obj_name = f"BanditArcher_{spec['name'].split('_', 1)[-1]}"
        mesh = bpy.data.meshes.new(obj_name + "_Mesh")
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
        mesh.materials.append(_make_voxel_material(spec))

        obj = bpy.data.objects.new(obj_name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj

        all_ii = np.concatenate(ii_list, axis=0)
        all_jj = np.concatenate(jj_list, axis=0)
        all_kk = np.concatenate(kk_list, axis=0)
        x_hero = all_ii.astype(np.float32) + np.float32(gx0)
        z_hero = all_kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)
        p_arr = parts_grid[all_ii, all_jj, all_kk]
        q_weights = _compute_bandit_weights(all_ii, all_jj, all_kk, x_hero, z_hero, p_arr, rig_sdfs)
        _assign_quad_weights_fast(obj, q_weights)

        mod = obj.modifiers.new("Bandit_Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False
        mod.use_deform_preserve_volume = True
        objs.append(obj)

    return objs, total_quads


def render_archer_tier2(out_dir: str = DEFAULT_OUT_DIR, samples: int = 14) -> str:
    """Rig approved Bandit Archer and render 3-row Tier 2 verification board at exact 1:1 256x256."""
    t0 = time.perf_counter()
    os.makedirs(out_dir, exist_ok=True)

    tb0 = time.perf_counter()
    canvas, rig_sdfs = build_bandit_archer(return_rig=True)
    dt_build = time.perf_counter() - tb0

    scene, cam = setup_ingame_scene(samples=samples, frame_size=256, base_from_bottom=60, scale=2)
    C.shadow_catcher()

    rig = R.Rig(make_hero_v6_build())
    arm_obj, rest_info = create_hero_v6_armature(rig)
    _objs, total_quads = build_skinned_bandit_mesh(canvas, rig_sdfs, arm_obj)

    yaws = R.row_yaws(cam)
    se_yaw = yaws[5]  # row 5 = SE (screen down-right)

    # Row 1: 8-dir stance turnaround (w, nw, n, ne, e, se, s, sw)
    row1 = [("stance", 0, yaws[d], f"STANCE {DIR_LABELS[d]}") for d in range(8)]
    # Row 2: 8-frame SE run strip (frames 0..7 -> rig even frames 0,2,4,6,8,10,12,14)
    row2 = [("run", i * 2, se_yaw, f"RUN SE F{i}") for i in range(8)]
    # Row 3: 4-frame SE shoot + 4-frame SE stab (verifying both Archer & Rogue poses!)
    row3 = [
        ("shoot", 0, se_yaw, "SHOOT F0"),
        ("shoot", 3, se_yaw, "SHOOT F1"),
        ("shoot", 6, se_yaw, "SHOOT F2"),
        ("shoot", 9, se_yaw, "SHOOT F3"),
        ("stab",  0, se_yaw, "STAB F0"),
        ("stab",  2, se_yaw, "STAB F1"),
        ("stab",  5, se_yaw, "STAB F2"),
        ("stab",  8, se_yaw, "STAB F3"),
    ]
    all_specs = row1 + row2 + row3

    for f_num, (anim, idx, yaw, _lbl) in enumerate(all_specs, start=1):
        pose_rig_frame(rig, anim, idx, yaw)
        sync_armature_from_rig(arm_obj, rig, rest_info, frame=f_num)

    tmp_dir = os.path.join(out_dir, "_tmp_tier2_frames")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    os.makedirs(tmp_dir, exist_ok=True)

    tr0 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = len(all_specs)
    scene.render.filepath = os.path.join(tmp_dir, "f_")
    bpy.ops.render.render(animation=True)
    dt_render = time.perf_counter() - tr0

    frames = [C.load_rgba(os.path.join(tmp_dir, f"f_{i:04d}.png")) for i in range(1, len(all_specs) + 1)]
    shutil.rmtree(tmp_dir, ignore_errors=True)

    # Compose exact 1:1 256x256 sprites on muted meadow green (#4e6b38) — 3 rows x 8 cols = 2048px wide!
    fw, fh = 256, 256
    header_h = 34
    row_lbl_h = 24
    meadow_bg = np.array([0x4E / 255.0, 0x6B / 255.0, 0x38 / 255.0], dtype=np.float32)
    bar_bg = np.array([0.16, 0.22, 0.12], dtype=np.float32)
    div_col = np.array([0.23, 0.31, 0.17], dtype=np.float32)

    board_w = 8 * fw
    board_h = header_h + 3 * (row_lbl_h + fh)
    board = np.zeros((board_h, board_w, 4), dtype=np.float32)
    board[..., :3] = meadow_bg
    board[..., 3] = 1.0

    # Title banner
    board[:header_h, :, :3] = bar_bg
    draw_label(
        board,
        "BANDIT ARCHER (APPROVED) - TIER 2 RIG: 8-DIR STANCE / SE RUN / SE SHOOT + STAB (1:1 256PX)",
        board_w // 2,
        header_h // 2,
        scale=2,
        color=(0.95, 0.92, 0.80),
    )

    for r_idx in range(3):
        y_lbl = header_h + r_idx * (row_lbl_h + fh)
        y_img = y_lbl + row_lbl_h
        board[y_lbl:y_img, :, :3] = bar_bg

        for c_idx in range(8):
            f_idx = r_idx * 8 + c_idx
            x0 = c_idx * fw
            _anim, _fi, _yaw, lbl = all_specs[f_idx]
            draw_label(board, lbl, x0 + fw // 2, y_lbl + row_lbl_h // 2, scale=2, color=(0.92, 0.93, 0.86))

            sp = frames[f_idx]
            a = sp[..., 3:4]
            board[y_img:y_img + fh, x0:x0 + fw, :3] = sp[..., :3] * a + meadow_bg * (1.0 - a)
            if c_idx > 0:
                board[y_img:y_img + fh, x0:x0 + 1, :3] = div_col

    out_path = os.path.join(out_dir, "archer_tier2_sheet.png")
    C.save_rgba(board, out_path)
    dt_tot = time.perf_counter() - t0
    print(
        f"[Bandits-Tier2] Rendered 24 frames (8-dir stance + 8 SE run + 4 shoot + 4 stab) -> {out_path} | "
        f"quads={total_quads:,} | build={dt_build:.2f}s | render={dt_render:.2f}s | total={dt_tot:.2f}s",
        flush=True,
    )
    return out_path


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out_dir = DEFAULT_OUT_DIR
    samples = 14
    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])
        elif a.startswith("--out="):
            out_dir = a.split("=", 1)[1]
    render_archer_tier2(out_dir=out_dir, samples=samples)


if __name__ == "__main__":
    main()
