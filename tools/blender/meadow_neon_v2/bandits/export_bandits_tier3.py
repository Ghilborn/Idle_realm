"""IdleRealm Meadow Neon V2 — Tier 3 Production Atlas Exporter for `bandit_outlaw` & `bandit_captain`.

Exports final production animated sprite sheets directly into `A:/IdleRealm/assets/rendered/layers/`:
  1. `bandit_outlaw` (approved `bandit_archer.py`, weapon-free hands, shared by Rogue & Archer):
     - Anims: stance(8), run(16), die(16), block(8), stab(10), shoot(12) = 70 x 8 dirs = 560 frames
     - Output: `bandit_outlaw.json` + `bandit_outlaw.png` (and `_1.png` if needed)
  2. `bandit_captain` (approved `bandit_captain.py` V2 dark-medieval warlord, weapon-free hands):
     - Anims: stance(8), run(16), die(16), block(8), heavy(12), slash(12) = 72 x 8 dirs = 576 frames
     - Output: `bandit_captain.json` + `bandit_captain.png` (and `_1.png` if needed)

Exact IdleRealm Production Contract:
  - KIT_ART_SCALE=2, Cycles 20 samples + OIDN denoise, F=256, base_from_bottom=60, anchor=(128, 196)
  - Real `common.lights()` + `common.shadow_catcher()`, 8-dir order W..SW via `R.row_yaws(cam)`
  - Exact JSON schema via `render_layers.pack()`:
    `{"scale": 2, "pages": ["<name>.png", ...], "anims": {"<anim>": [[[page, x, y, w, h, ox, oy], ...], ...8 rows]}}`
  - Tight alpha trim (`cutoff=0.025` preserves crisp ground shadow while dropping invisible denoiser haze),
    2px padding onto 4096-wide RGBA PNG page(s).
  - Scratch frames stored strictly under `A:/IdleRealm/build/meadow_tier3_work/bandits/`.

Usage (Blender 5.3 headless):
    $env:KIT_ART_SCALE="2"; A:/Tools/blender/blender.exe -b --python \
        A:/IdleRealm/tools/blender/meadow_neon_v2/bandits/export_bandits_tier3.py -- --only=bandit_outlaw
"""

from __future__ import annotations

import json
import math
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
import hero_anims as H
import render_characters as R
import render_layers as RL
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
    PART_BEARD,
    PART_BRACER,
    PART_FUR_MANTLE,
    PART_GLOVE,
    PART_HAT,
    PART_HOOD,
    PART_MASK,
    PART_PAULDRON,
    PART_POUCH,
    PART_QUIVER,
    PART_SCARF,
    PART_SKIRT,
)
from bandit_archer import build_bandit_archer
from bandit_captain import build_bandit_captain

DEFAULT_OUT_DIR = "A:/IdleRealm/assets/rendered/layers"
DEFAULT_WORK_DIR = "A:/IdleRealm/build/meadow_tier3_work/bandits"

EXPORT_SPECS = {
    "bandit_outlaw": {
        "builder": build_bandit_archer,
        "anims": ["stance", "run", "die", "block", "stab", "shoot"],
    },
    "bandit_captain": {
        "builder": build_bandit_captain,
        "anims": ["stance", "run", "die", "block", "heavy", "slash"],
    },
}


def _compute_bandit_production_weights(
    ii: np.ndarray,
    jj: np.ndarray,
    kk: np.ndarray,
    x_hero: np.ndarray,
    z_hero: np.ndarray,
    parts: np.ndarray,
    rig_sdfs: dict,
) -> dict[str, np.ndarray]:
    """Compute zero-tear region-isolated Hero V6 bone weights for BOTH Archer & Captain Warlord."""
    n = len(ii)
    weights = {b: np.zeros(n, dtype=np.float32) for b in BONE_NAMES if b != "root"}

    d_core = _sample_sdf_at(rig_sdfs.get("d_core"), rig_sdfs.get("sl_core"), ii, jj, kk)
    d_arm_l = _sample_sdf_at(rig_sdfs.get("d_arm_l"), rig_sdfs.get("sl_arm_l"), ii, jj, kk)
    d_arm_r = _sample_sdf_at(rig_sdfs.get("d_arm_r"), rig_sdfs.get("sl_arm_r"), ii, jj, kk)

    # 1. Quiver + arrows (Archer): 100% rigid on `chest`
    is_quiver = parts == np.uint8(PART_QUIVER)
    if np.any(is_quiver):
        weights["chest"][is_quiver] = np.float32(1.0)

    # 2. Head, face, eyes, brows, hair, mask, iron skullcap (`PART_HAT`), beard (`PART_BEARD`):
    #    100% rigid on `neck` (the canonical head bone in Hero V6's BONE_HIERARCHY).
    is_head_rigid = np.isin(
        parts,
        np.array([PART_HEAD, PART_HAIR, PART_EYE, PART_BROW, PART_MASK, PART_HAT, PART_BEARD], dtype=np.uint8),
    )
    if np.any(is_head_rigid):
        weights["neck"][is_head_rigid] = np.float32(1.0)

    # 3. Hood & Neck Wrap/Scarf: upper (>=226) tracks `neck` rigidly, lower cowl blends `chest -> neck`
    is_hood_scarf = (parts == np.uint8(PART_HOOD)) | (parts == np.uint8(PART_SCARF))
    if np.any(is_hood_scarf):
        hz = z_hero[is_hood_scarf]
        t_nk = _smoothstep(212.0, 226.0, hz)
        weights["chest"][is_hood_scarf] = np.float32(1.0) - t_nk
        weights["neck"][is_hood_scarf] = t_nk

    # 4. Captain Shaggy Wolf-Pelt Fur Mantle (`PART_FUR_MANTLE`):
    #    Anchored solidly on `chest` across collar/back, with gentle 42% shoulder follow across outer
    #    deltoids so it lifts naturally during overhead `heavy` swings without flipping or tearing!
    is_fur = parts == np.uint8(PART_FUR_MANTLE)
    if np.any(is_fur):
        fx = x_hero[is_fur]
        fax = np.abs(fx)
        w_sh = np.float32(0.42) * _smoothstep(26.0, 44.0, fax)
        is_l = fx >= np.float32(0.0)
        weights["chest"][is_fur] = np.float32(1.0) - w_sh
        fur_idx = np.flatnonzero(is_fur)
        weights["shoulder_l"][fur_idx[is_l]] = w_sh[is_l]
        weights["shoulder_r"][fur_idx[~is_l]] = w_sh[~is_l]

    # 5. Rigid Utility Pouches (`PART_POUCH`): waist pouches -> `pelvis`, upper back baldric pouch -> `chest`
    is_pouch = parts == np.uint8(PART_POUCH)
    if np.any(is_pouch):
        pz = z_hero[is_pouch]
        t_ch = _smoothstep(156.0, 164.0, pz)
        weights["pelvis"][is_pouch] = np.float32(1.0) - t_ch
        weights["chest"][is_pouch] = t_ch

    rem = (~is_quiver) & (~is_head_rigid) & (~is_hood_scarf) & (~is_fur) & (~is_pouch)
    is_arm_gear = np.isin(parts, np.array([PART_PAULDRON, PART_BRACER, PART_GLOVE], dtype=np.uint8))

    # 6. Left Arm (anatomical left: x_hero > 0)
    is_arm_l = rem & (
        (is_arm_gear & (x_hero >= np.float32(0.0)))
        | (
            (z_hero >= np.float32(100.0))
            & (x_hero > np.float32(22.0))
            & ((d_arm_l <= d_core + np.float32(0.5)) | (x_hero > np.float32(34.0)))
        )
    )

    # 7. Right Arm (anatomical right: x_hero < 0)
    is_arm_r = rem & (~is_arm_l) & (
        (is_arm_gear & (x_hero < np.float32(0.0)))
        | (
            (z_hero >= np.float32(100.0))
            & (x_hero < np.float32(-22.0))
            & ((d_arm_r <= d_core + np.float32(0.5)) | (x_hero < np.float32(-34.0)))
        )
    )

    not_arms = rem & (~is_arm_l) & (~is_arm_r)

    # 8. Left & Right Legs + Split Coat-Tails / Tassets below z = 134
    is_leg_l = not_arms & (z_hero < np.float32(134.0)) & (x_hero >= np.float32(0.0))
    is_leg_r = not_arms & (z_hero < np.float32(134.0)) & (x_hero < np.float32(0.0))

    # 9. Core Torso / Belt / Brigandine / Chest Harness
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

    # Leg chains (pelvis -> hip -> knee -> ankle; split skirt/tassets stay smooth across stride)
    for mask, side in ((is_leg_l, "l"), (is_leg_r, "r")):
        if not np.any(mask):
            continue
        lz = z_hero[mask]
        lx = np.abs(x_hero[mask])
        p_m = parts[mask]

        t_hip = np.float32(1.0) - _smoothstep(118.0, 134.0, lz)
        t_kn = np.float32(1.0) - _smoothstep(74.0, 90.0, lz)
        t_an = np.float32(1.0) - _smoothstep(13.0, 23.0, lz)

        is_sk = p_m == np.uint8(PART_SKIRT)
        if np.any(is_sk):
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


def _build_skinned_bandit_mesh(canvas, rig_sdfs, arm_obj, prefix: str) -> tuple[list, int]:
    """Build culled-quad voxel meshes grouped by material ID and bound to `arm_obj`."""
    _height_v, k_min, _k_max = canvas.height_voxels()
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

        obj_name = f"{prefix}_{spec['name'].split('_', 1)[-1]}"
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
        q_weights = _compute_bandit_production_weights(all_ii, all_jj, all_kk, x_hero, z_hero, p_arr, rig_sdfs)
        _assign_quad_weights_fast(obj, q_weights)

        mod = obj.modifiers.new("Bandit_Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False
        mod.use_deform_preserve_volume = True
        objs.append(obj)

    return objs, total_quads


def _soft_trim_shadow_haze(px: np.ndarray, cutoff: float = 0.08) -> np.ndarray:
    """Drop invisible wide shadow-catcher sky-AO haze (< cutoff) with a smooth feather
    across [cutoff, cutoff + 0.06] so the contact shadow edge stays silky-soft while
    every frame trims tightly onto 1 compact 4096-wide PNG page."""
    a = px[..., 3]
    out = px.copy()
    hi = cutoff + 0.06
    t = np.clip((a - cutoff) / max(hi - cutoff, 1e-5), 0.0, 1.0)
    # Only feather low-alpha ground-shadow pixels; keep opaque character pixels untouched
    out[..., 3] = np.where(a < hi, a * t, a)
    out[..., 3] = np.where(out[..., 3] < 0.004, 0.0, out[..., 3])
    return out


def _pack_clean_atlas(
    layer_name: str,
    crops: list,
    out_dir: str,
    page_w: int = 4096,
) -> list[dict]:
    """Shelf-pack trimmed RGBA frames (2px padding) into 4096-wide PNG page(s) + exact IdleRealm JSON."""
    pages, x, y, shelf = [[]], 0, 0, 0
    placed = []
    for row, anim, i, img, ox, oy in crops:
        if img is None:
            placed.append((row, anim, i, [0, 0, 0, 0, 0, 0, 0]))
            continue
        h, w = img.shape[:2]
        if x + w + 2 > page_w:
            x, y, shelf = 0, y + shelf + 2, 0
        if y + h > page_w:
            pages.append([])
            x, y, shelf = 0, 0, 0
        pages[-1].append((x, y, img))
        placed.append((row, anim, i, [len(pages) - 1, x, y, w, h, ox, oy]))
        x += w + 2
        shelf = max(shelf, h)

    # Remove any stale extra pages from earlier exports
    for old_k in range(1, 6):
        old_p = os.path.join(out_dir, f"{layer_name}_{old_k}.png")
        if os.path.exists(old_p):
            os.remove(old_p)

    names = []
    page_info = []
    for k, items in enumerate(pages):
        H_ = max(yy + im.shape[0] for xx, yy, im in items) if items else 1
        sheet = np.zeros((H_, page_w, 4), dtype=np.float32)
        for xx, yy, im in items:
            sheet[yy:yy + im.shape[0], xx:xx + im.shape[1]] = im
        fn = f"{layer_name}.png" if k == 0 else f"{layer_name}_{k}.png"
        pp = os.path.join(out_dir, fn)
        C.save_rgba(sheet, pp)
        names.append(fn)
        sz_mb = os.path.getsize(pp) / (1024.0 * 1024.0)
        page_info.append({"file": fn, "width": page_w, "height": int(H_), "mb": round(sz_mb, 3)})

    anims = {}
    for row, anim, i, e in placed:
        rows = anims.setdefault(anim, [[] for _ in range(8)])
        rows[row].append(e)

    json_path = os.path.join(out_dir, f"{layer_name}.json")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump({"scale": 2, "pages": names, "anims": anims}, fh, separators=(",", ":"))
    return page_info


def repack_existing_atlas(layer_name: str, out_dir: str = DEFAULT_OUT_DIR, cutoff: float = 0.08) -> list[dict]:
    """Re-trim and shelf-pack an already-rendered layer atlas cleanly using soft shadow cutoff."""
    json_path = os.path.join(out_dir, f"{layer_name}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)
    src_pages = [C.load_rgba(os.path.join(out_dir, pfn)) for pfn in meta["pages"]]

    crops = []
    for anim, rows in meta["anims"].items():
        for row, frames in enumerate(rows):
            for i, (pidx, x, y, w, h, ox, oy) in enumerate(frames):
                if w == 0 or h == 0:
                    crops.append((row, anim, i, None, 0, 0))
                    continue
                px = _soft_trim_shadow_haze(src_pages[pidx][y:y + h, x:x + w], cutoff=cutoff)
                a = px[..., 3] > 0.004
                if not a.any():
                    crops.append((row, anim, i, None, 0, 0))
                    continue
                ys, xs = np.where(a)
                y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
                crops.append((row, anim, i, px[y0:y1, x0:x1], int(ox + x0), int(oy + y0)))

    page_info = _pack_clean_atlas(layer_name, crops, out_dir)
    print(f"[Bandits-Tier3] REPACKED {layer_name} (cutoff={cutoff}): pages={page_info}", flush=True)
    return page_info


def export_bandit_layer(
    layer_name: str,
    out_dir: str = DEFAULT_OUT_DIR,
    work_dir: str = DEFAULT_WORK_DIR,
    samples: int = 20,
    cutoff: float = 0.08,
) -> dict:
    """Build, rig, render all 8 directions x anims, and shelf-pack production layer PNG+JSON."""
    spec = EXPORT_SPECS[layer_name]
    builder_fn = spec["builder"]
    anim_list = spec["anims"]

    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    t0 = time.perf_counter()
    canvas, rig_sdfs = builder_fn(return_rig=True)
    dt_build = time.perf_counter() - t0

    F = 256
    base_from_bottom = 60
    anchor = (F // 2, F - base_from_bottom)  # exact (128, 196)

    scene, cam = setup_ingame_scene(samples=samples, frame_size=F, base_from_bottom=base_from_bottom, scale=2)
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.adaptive_min_samples = 8
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    C.shadow_catcher()

    rig = R.Rig(make_hero_v6_build())
    arm_obj, rest_info = create_hero_v6_armature(rig)
    _objs, total_quads = _build_skinned_bandit_mesh(canvas, rig_sdfs, arm_obj, prefix=layer_name)

    yaws = R.row_yaws(cam)
    order = []
    f_num = 1
    t_key = time.perf_counter()
    for row in range(8):
        yaw = yaws[row]
        for anim in anim_list:
            n_frames, _fn = H.ANIMS[anim]
            for i in range(n_frames):
                pose_rig_frame(rig, anim, i, yaw)
                sync_armature_from_rig(arm_obj, rig, rest_info, frame=f_num)
                order.append((row, anim, i, f_num))
                f_num += 1
    dt_key = time.perf_counter() - t_key

    print(
        f"[Bandits-Tier3] {layer_name}: built={dt_build:.2f}s | quads={total_quads:,} | "
        f"keyed {len(order)} frames (8 dirs x {anim_list}) in {dt_key:.2f}s. Rendering {samples} spp + OIDN...",
        flush=True,
    )

    frame_dir = os.path.join(work_dir, layer_name)
    shutil.rmtree(frame_dir, ignore_errors=True)
    os.makedirs(frame_dir, exist_ok=True)

    tr0 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = len(order)
    scene.render.filepath = os.path.join(frame_dir, "f_")
    bpy.ops.render.render(animation=True)
    dt_render = time.perf_counter() - tr0

    tp0 = time.perf_counter()
    crops = []
    for row, anim, i, f in order:
        px = _soft_trim_shadow_haze(C.load_rgba(os.path.join(frame_dir, f"f_{f:04d}.png")), cutoff=cutoff)
        a = px[..., 3] > 0.004
        if not a.any():
            crops.append((row, anim, i, None, 0, 0))
            continue
        ys, xs = np.where(a)
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        crops.append((row, anim, i, px[y0:y1, x0:x1], int(x0 - anchor[0]), int(y0 - anchor[1])))

    page_info = _pack_clean_atlas(layer_name, crops, out_dir)
    dt_pack = time.perf_counter() - tp0

    # Clean up raw temporary frame PNGs after successful pack
    shutil.rmtree(frame_dir, ignore_errors=True)

    dt_total = time.perf_counter() - t0
    print(
        f"[Bandits-Tier3] DONE {layer_name}: {len(order)} frames | pages={page_info} | "
        f"render={dt_render:.1f}s | pack={dt_pack:.1f}s | total={dt_total:.1f}s",
        flush=True,
    )
    return {
        "layer": layer_name,
        "frames": len(order),
        "quads": total_quads,
        "pages": page_info,
        "json": os.path.join(out_dir, f"{layer_name}.json"),
        "render_s": round(dt_render, 2),
        "total_s": round(dt_total, 2),
    }


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out_dir = DEFAULT_OUT_DIR
    work_dir = DEFAULT_WORK_DIR
    samples = 20
    only: list[str] | None = None
    repack: list[str] = []

    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])
        elif a.startswith("--out="):
            out_dir = a.split("=", 1)[1]
        elif a.startswith("--work="):
            work_dir = a.split("=", 1)[1]
        elif a.startswith("--only="):
            only = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
        elif a.startswith("--repack="):
            repack = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]

    for rname in repack:
        repack_existing_atlas(rname, out_dir=out_dir)

    if repack and only is None:
        return

    targets = only if only else list(EXPORT_SPECS.keys())
    for lname in targets:
        export_bandit_layer(lname, out_dir=out_dir, work_dir=work_dir, samples=samples)


if __name__ == "__main__":
    main()
