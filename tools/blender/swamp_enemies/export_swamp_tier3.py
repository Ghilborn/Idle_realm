"""Tier 3 Production Sprite Atlas Exporter — Swamp Biome Enemies (A 2.0, 4x Voxels).

Exports all 4 approved Swamp creatures directly into `<repo>/assets/rendered/layers/`:
  1. giant_serpent.{json,png} (Giant Serpent w/ spiky dorsal ridge & slither run — 192 frames)
  2. cannibal.{json,png}      (Crouching/crawling feral human Cannibal           — 192 frames)
  3. lich.{json,png}          (Bright-green Shade recolor w/ green cast FX       — 192 frames)
  4. moose.{json,png}         (Timid shaggy Bull Moose w/ palmate antlers        — 160 frames)

Exact Production Settings:
  - KIT_ART_SCALE=2, Cycles 20 samples + OIDN denoise
  - FRAME=256, base_from_bottom=60, anchor=(128, 196)
  - common.lights() + common.shadow_catcher()
  - Exact 8-dir row order: ["w", "nw", "n", "ne", "e", "se", "s", "sw"] (SE = +90 deg)
  - Exact schema: {"scale": 2, "pages": [...], "anims": {...}}
  - Tightly trimmed RGBA frames with 2px padding on 4096-wide atlas page(s)
  - Scratch frames stored in <repo>/build/swamp_enemies_tier3_work/ and deleted once verified

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/swamp_enemies/export_swamp_tier3.py -- --only=all
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
import time

os.environ.setdefault("KIT_ART_SCALE", "2")
os.environ["RL_NO_MAIN"] = "1"

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
import render_layers as RL
from hero_v6.render_engine import build_blender_mesh
from meadow_undead.humanoids.humanoid_rig import (
    HUMANOID_BONE_NAMES,
    build_skinned_humanoid,
    apply_humanoid_pose,
    get_humanoid_pose,
)
from meadow_undead.humanoids.shade_fx import set_shade_fx_frame

from swamp_enemies.swamp_common import VOX_SIZE
from swamp_enemies.build_serpent import (
    build_giant_serpent,
    build_giant_serpent_slither,
    SERPENT_ANIMS,
    rig_serpent,
    pose_serpent,
)
from swamp_enemies.build_cannibal import (
    build_cannibal,
    CANNIBAL_ANIMS,
    rig_cannibal,
    pose_cannibal,
)
from swamp_enemies.build_lich import (
    build_lich,
    LICH_ANIMS,
)
from swamp_enemies.build_moose import (
    build_moose,
    MOOSE_ANIMS,
    rig_moose,
    pose_moose,
)

OUT_DIR = os.path.join(_REPO_ROOT, "assets", "rendered", "layers")
WORK_DIR = os.path.join(_REPO_ROOT, "build", "swamp_enemies_tier3_work")
SAMPLES = 20
FRAME = 256
BASE_FROM_BOTTOM = 60
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (128, 196)

SERPENT_SCALE = 1.5
SERPENT_FRAME = 512
SERPENT_BASE_FROM_BOTTOM = 128
SERPENT_ANCHOR = (SERPENT_FRAME // 2, SERPENT_FRAME - SERPENT_BASE_FROM_BOTTOM)  # (256, 384)


def _tune_emissive_strength(strength: float):
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


def _setup_tier3_scene(frame: int = FRAME, base_from_bottom: int = BASE_FROM_BOTTOM):
    scene = C.reset()
    if scene.cycles.device != "GPU":
        scene.render.threads_mode = "FIXED"
        scene.render.threads = max(1, (os.cpu_count() or 4) - 2)
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True
    cam = C.camera(frame, frame, base_from_bottom=base_from_bottom, ss=1)
    C.lights()
    C.shadow_catcher()
    # IdleRealm row_yaws assumes +Y front; our creatures face -Y -> add +pi
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _keyframe_rig(root_obj, arm_obj, bone_names, fx_map, frame_num: int):
    if root_obj is not None:
        root_obj.keyframe_insert("location", frame=frame_num)
        root_obj.keyframe_insert("rotation_euler", frame=frame_num)
        root_obj.keyframe_insert("scale", frame=frame_num)
    arm_obj.keyframe_insert("location", frame=frame_num)
    arm_obj.keyframe_insert("rotation_euler", frame=frame_num)
    arm_obj.keyframe_insert("scale", frame=frame_num)
    pose_bones = arm_obj.pose.bones
    for bname in bone_names:
        if bname in pose_bones:
            pb = pose_bones[bname]
            pb.keyframe_insert("location", frame=frame_num)
            pb.keyframe_insert("rotation_quaternion", frame=frame_num)
    if fx_map:
        for objs in fx_map.values():
            for obj in objs:
                obj.keyframe_insert("hide_render", frame=frame_num)
                obj.keyframe_insert("hide_viewport", frame=frame_num)


def _remove_stale_pages(layer_name: str, kept_pages: set[str]):
    for k in range(1, 8):
        fn = f"{layer_name}_{k}.png"
        p = os.path.join(OUT_DIR, fn)
        if fn not in kept_pages and os.path.exists(p):
            os.remove(p)


def _pack_and_verify(
    layer_name: str,
    anim_specs: list[tuple[str, int]],
    order,
    work_sub: str,
    cutoff: float,
    anchor: tuple[int, int] = ANCHOR,
):
    os.makedirs(OUT_DIR, exist_ok=True)
    RL.pack(
        layer_name,
        order,
        work_sub,
        OUT_DIR,
        anchor=anchor,
        mask=False,
        cutoff=cutoff,
    )

    json_path = os.path.join(OUT_DIR, f"{layer_name}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)

    assert list(meta.keys()) == ["scale", "pages", "anims"], f"Bad keys in {json_path}: {list(meta.keys())}"
    assert meta["scale"] == 2 and "art_scale" not in meta, f"Bad scale schema in {json_path}"
    assert "stand" not in meta["anims"], f"Forbidden 'stand' key in {json_path}"

    _remove_stale_pages(layer_name, set(meta["pages"]))

    pages_info = []
    for pg in meta["pages"]:
        pg_path = os.path.join(OUT_DIR, pg)
        im = C.load_rgba(pg_path)
        assert im.shape[0] <= 4096 and im.shape[1] <= 4096, f"Page {pg} exceeds 4096x4096: {im.shape}"
        sz_mb = os.path.getsize(pg_path) / (1024.0 * 1024.0)
        pages_info.append(f"{pg}({im.shape[1]}x{im.shape[0]}, {sz_mb:.2f}MB)")

    for anim_name, n_frames in anim_specs:
        rows = meta["anims"][anim_name]
        assert len(rows) == 8, f"{layer_name}.{anim_name} rows={len(rows)}"
        for r_idx, r_frames in enumerate(rows):
            assert len(r_frames) == n_frames, f"{layer_name}.{anim_name}[{r_idx}] len={len(r_frames)}"
            for fr in r_frames:
                assert len(fr) == 7 and fr[3] > 0 and fr[4] > 0, (
                    f"Empty/bad frame in {layer_name}.{anim_name}[{r_idx}]: {fr}"
                )

    shutil.rmtree(work_sub, ignore_errors=True)
    return pages_info


def export_standard_creature(
    layer_name: str,
    builder,
    anim_specs: list[tuple[str, int]],
    rig_fn,
    pose_fn,
    alpha_cutoff: float,
    emissive: float = 1.25,
) -> dict:
    t0 = time.perf_counter()
    canvas = builder()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_tier3_scene()
    t1 = time.perf_counter()
    height_v, _, _ = canvas.height_voxels()
    root, mesh_objs, vox_size, _quads = build_blender_mesh(
        canvas,
        target_world_height=height_v * VOX_SIZE,
        canonical_height=height_v,
    )
    arm_obj = rig_fn(root, mesh_objs, canvas, vox_size)
    _tune_emissive_strength(emissive)
    bone_names = [b.name for b in arm_obj.pose.bones]
    t_rig = time.perf_counter() - t1

    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in anim_specs:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                root.rotation_euler = (0.0, 0.0, yaw)
                pose_fn(arm_obj, anim_name, fi, n_frames)
                _keyframe_rig(root, arm_obj, bone_names, None, f_num)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    work_sub = os.path.join(WORK_DIR, layer_name)
    shutil.rmtree(work_sub, ignore_errors=True)
    os.makedirs(work_sub, exist_ok=True)

    t3 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = f_num - 1
    scene.render.filepath = os.path.join(work_sub, "f_")
    bpy.ops.render.render(animation=True)
    t_render = time.perf_counter() - t3

    t4 = time.perf_counter()
    pages_info = _pack_and_verify(layer_name, anim_specs, order, work_sub, alpha_cutoff)
    t_pack = time.perf_counter() - t4

    total_s = time.perf_counter() - t0
    print(
        f"[TIER3] saved {layer_name}: frames={len(order)} pages=[{', '.join(pages_info)}] "
        f"Time=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, render {t_render:.1f}s, pack {t_pack:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    return {"name": layer_name, "frames": len(order), "pages": pages_info, "total_s": round(total_s, 1)}


def export_lich() -> dict:
    layer_name = "lich"
    t0 = time.perf_counter()
    canvas = build_lich()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_tier3_scene()
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_humanoid("lich", canvas)
    _tune_emissive_strength(1.25)
    fx_map = info.get("fx_map")
    t_rig = time.perf_counter() - t1

    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in LICH_ANIMS:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                pose, gm = get_humanoid_pose("lich", anim_name, fi)
                set_shade_fx_frame(fx_map, anim_name, fi)
                apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=yaw, ground_mode=gm)
                _keyframe_rig(None, arm_obj, HUMANOID_BONE_NAMES, fx_map, f_num)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    work_sub = os.path.join(WORK_DIR, layer_name)
    shutil.rmtree(work_sub, ignore_errors=True)
    os.makedirs(work_sub, exist_ok=True)

    t3 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = f_num - 1
    scene.render.filepath = os.path.join(work_sub, "f_")
    bpy.ops.render.render(animation=True)
    t_render = time.perf_counter() - t3

    t4 = time.perf_counter()
    pages_info = _pack_and_verify(layer_name, LICH_ANIMS, order, work_sub, cutoff=0.03)
    t_pack = time.perf_counter() - t4

    total_s = time.perf_counter() - t0
    print(
        f"[TIER3] saved {layer_name}: frames={len(order)} pages=[{', '.join(pages_info)}] "
        f"Time=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, render {t_render:.1f}s, pack {t_pack:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    return {"name": layer_name, "frames": len(order), "pages": pages_info, "total_s": round(total_s, 1)}


def export_serpent() -> dict:
    """Export Giant Serpent (1.5x scale): coiled rig for stance/swing/block/die + uncoiled traveling S-wave for run."""
    layer_name = "giant_serpent"
    serpent_vox = VOX_SIZE * SERPENT_SCALE
    t0 = time.perf_counter()
    canvas = build_giant_serpent()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_tier3_scene(frame=SERPENT_FRAME, base_from_bottom=SERPENT_BASE_FROM_BOTTOM)
    t1 = time.perf_counter()
    height_v, _, _ = canvas.height_voxels()
    root, mesh_objs, vox_size, _quads = build_blender_mesh(
        canvas,
        target_world_height=height_v * serpent_vox,
        canonical_height=height_v,
    )
    arm_obj = rig_serpent(root, mesh_objs, canvas, vox_size)
    _tune_emissive_strength(1.25)
    bone_names = [b.name for b in arm_obj.pose.bones]
    t_rig = time.perf_counter() - t1

    work_sub = os.path.join(WORK_DIR, layer_name)
    shutil.rmtree(work_sub, ignore_errors=True)
    os.makedirs(work_sub, exist_ok=True)

    # 1. Keyframe & render coiled animations (stance, swing, block, die) across all 8 dirs (128 frames)
    coiled_specs = [(a, n) for (a, n) in SERPENT_ANIMS if a != "run"]
    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in coiled_specs:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                root.rotation_euler = (0.0, 0.0, yaw)
                pose_serpent(arm_obj, anim_name, fi, n_frames)
                _keyframe_rig(root, arm_obj, bone_names, None, f_num)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    coiled_end = f_num - 1
    t_key = time.perf_counter() - t2

    t3 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = coiled_end
    scene.render.filepath = os.path.join(work_sub, "f_")
    bpy.ops.render.render(animation=True)

    # Remove coiled serpent before rendering uncoiled slither `run` phases
    for obj in [root, arm_obj] + list(mesh_objs):
        if obj and obj.name in bpy.data.objects:
            me = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)

    # 2. Render uncoiled traveling S-wave `run` across all 8 phases x 8 dirs (64 frames)
    run_n = dict(SERPENT_ANIMS)["run"]
    for fi in range(run_n):
        phase = 2.0 * math.pi * (fi / float(run_n))
        s_canvas = build_giant_serpent_slither(phase)
        sh_v, _, _ = s_canvas.height_voxels()
        s_root, s_meshes, _, _ = build_blender_mesh(
            s_canvas,
            target_world_height=sh_v * serpent_vox,
            canonical_height=sh_v,
        )
        _tune_emissive_strength(1.25)
        for row in range(8):
            s_root.rotation_euler = (0.0, 0.0, yaws[row])
            out_png = os.path.join(work_sub, f"f_{f_num:04d}.png")
            C.render(out_png)
            order.append((row, "run", fi, f_num))
            f_num += 1
        for obj in [s_root] + list(s_meshes):
            if obj and obj.name in bpy.data.objects:
                me = obj.data if obj.type == "MESH" else None
                bpy.data.objects.remove(obj, do_unlink=True)
                if me and me.users == 0:
                    bpy.data.meshes.remove(me)
    t_render = time.perf_counter() - t3

    t4 = time.perf_counter()
    pages_info = _pack_and_verify(
        layer_name, SERPENT_ANIMS, order, work_sub, cutoff=0.03, anchor=SERPENT_ANCHOR
    )
    t_pack = time.perf_counter() - t4

    total_s = time.perf_counter() - t0
    print(
        f"[TIER3] saved {layer_name}: frames={len(order)} pages=[{', '.join(pages_info)}] "
        f"Time=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, render {t_render:.1f}s, pack {t_pack:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    return {"name": layer_name, "frames": len(order), "pages": pages_info, "total_s": round(total_s, 1)}


def main():
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    t0_all = time.perf_counter()

    only_set = None
    if "--" in sys.argv:
        for arg in sys.argv[sys.argv.index("--") + 1:]:
            if arg.startswith("--only="):
                val = arg.split("=", 1)[1].strip().lower()
                if val and val != "all":
                    only_set = {x.strip() for x in val.split(",") if x.strip()}

    jobs = [
        ("giant_serpent", export_serpent),
        ("cannibal",      lambda: export_standard_creature("cannibal",      build_cannibal,      CANNIBAL_ANIMS, rig_cannibal, pose_cannibal, 0.03)),
        ("lich",          export_lich),
        ("moose",         lambda: export_standard_creature("moose",         build_moose,         MOOSE_ANIMS,    rig_moose,    pose_moose,    0.02)),
    ]

    for key, fn in jobs:
        if only_set and key not in only_set:
            continue
        fn()

    if os.path.exists(WORK_DIR) and not os.listdir(WORK_DIR):
        shutil.rmtree(WORK_DIR, ignore_errors=True)

    print(f"[TIER3] Time total_all={time.perf_counter() - t0_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
