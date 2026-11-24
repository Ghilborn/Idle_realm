"""Tier 3 Production Sprite Atlas Exporter for Meadow Animals (Meadow Neon V2).

Exports all 3 approved Meadow animals directly into `A:/IdleRealm/assets/rendered/layers/`:
  - meadow_wolf.{json,png} : stance(4), run(8), swing(4), block(2), die(6) x 8 dirs = 192 frames
  - meadow_boar.{json,png} : stance(4), run(8), swing(4), block(2), die(6) x 8 dirs = 192 frames
  - meadow_deer.{json,png} : stance(4), run(8), block(2), die(6) x 8 dirs = 160 frames

Exact Production Settings:
  - KIT_ART_SCALE=2, Cycles 20 samples + OIDN denoise
  - F=256, base_from_bottom=60, anchor=(128, 196)
  - common.lights() + common.shadow_catcher()
  - Exact 8-dir row order: ["w", "nw", "n", "ne", "e", "se", "s", "sw"]
  - Exact goblin.json schema: {"scale": 2, "pages": [...], "anims": {...}}
  - Tightly trimmed RGBA frames with 2px padding on 4096-wide atlas page(s)
  - Scratch frames stored cleanly in A:/IdleRealm/build/meadow_tier3_work/animals/

Run via Blender:
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/meadow_neon_v2/animals/export_animals_tier3.py -- --art-scale=2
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
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
import render_layers as RL
from meadow_neon_v2.animals.build_wolf import build_wolf
from meadow_neon_v2.animals.build_boar import build_boar
from meadow_neon_v2.animals.build_deer import build_deer
from meadow_neon_v2.animals.quadruped_rig import (
    QUAD_BONE_NAMES,
    build_skinned_animal,
    apply_quadruped_pose,
    get_animal_pose,
)

OUT_DIR = "A:/IdleRealm/assets/rendered/layers"
WORK_DIR = "A:/IdleRealm/build/meadow_tier3_work/animals"
SAMPLES = 20
FRAME = 256
BASE_FROM_BOTTOM = 60
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (128, 196)
ALPHA_CUTOFF = 0.02  # Drop faint <2% shadow-catcher denoiser haze while preserving crisp contact shadow


EXPORT_SPECS = [
    (
        "meadow_wolf",
        "wolf",
        build_wolf,
        [("stance", 4), ("run", 8), ("swing", 4), ("block", 2), ("die", 6)],
    ),
    (
        "meadow_boar",
        "boar",
        build_boar,
        [("stance", 4), ("run", 8), ("swing", 4), ("block", 2), ("die", 6)],
    ),
    (
        "meadow_deer",
        "deer",
        build_deer,
        [("stance", 4), ("run", 8), ("block", 2), ("die", 6)],
    ),
]


def _setup_tier3_scene():
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True
    cam = C.camera(FRAME, FRAME, base_from_bottom=BASE_FROM_BOTTOM, ss=1)
    C.lights()
    C.shadow_catcher()
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _keyframe_armature(arm_obj, frame_num: int):
    arm_obj.keyframe_insert("location", frame=frame_num)
    arm_obj.keyframe_insert("rotation_euler", frame=frame_num)
    pose_bones = arm_obj.pose.bones
    for bname in QUAD_BONE_NAMES:
        pb = pose_bones[bname]
        pb.keyframe_insert("location", frame=frame_num)
        pb.keyframe_insert("rotation_quaternion", frame=frame_num)


def export_one_animal(layer_name: str, species: str, builder, anim_specs: list[tuple[str, int]]) -> dict:
    t0 = time.perf_counter()
    canvas = builder()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_tier3_scene()
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_animal(species, canvas)
    t_rig = time.perf_counter() - t1

    # Keyframe all 8 directions x animation frames in canonical order
    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in anim_specs:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                pose, gm = get_animal_pose(species, anim_name, fi)
                apply_quadruped_pose(arm_obj, mesh_objs, info, pose, yaw=yaw, ground_mode=gm)
                _keyframe_armature(arm_obj, f_num)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    # Render full sequence in one warm Cycles animation pass
    work_sub = os.path.join(WORK_DIR, layer_name)
    shutil.rmtree(work_sub, ignore_errors=True)
    os.makedirs(work_sub, exist_ok=True)

    t3 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = f_num - 1
    scene.render.filepath = os.path.join(work_sub, "f_")
    bpy.ops.render.render(animation=True)
    t_render = time.perf_counter() - t3

    # Pack tightly into 4096-wide RGBA PNG page(s) + goblin.json-compatible JSON
    t4 = time.perf_counter()
    os.makedirs(OUT_DIR, exist_ok=True)
    RL.pack(
        layer_name,
        order,
        work_sub,
        OUT_DIR,
        anchor=ANCHOR,
        mask=False,
        cutoff=ALPHA_CUTOFF,
    )
    t_pack = time.perf_counter() - t4

    # Validate exported JSON + collect page dims & file sizes
    json_path = os.path.join(OUT_DIR, f"{layer_name}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)

    assert meta.get("scale") == 2 and "art_scale" not in meta, f"Bad scale schema in {json_path}"
    pages_info = []
    for pg in meta["pages"]:
        pg_path = os.path.join(OUT_DIR, pg)
        im = C.load_rgba(pg_path)
        sz_mb = os.path.getsize(pg_path) / (1024.0 * 1024.0)
        pages_info.append(f"{pg}({im.shape[1]}x{im.shape[0]}, {sz_mb:.2f}MB)")

    for anim_name, n_frames in anim_specs:
        rows = meta["anims"][anim_name]
        assert len(rows) == 8, f"{layer_name}.{anim_name} rows={len(rows)}"
        for r_idx, r_frames in enumerate(rows):
            assert len(r_frames) == n_frames, f"{layer_name}.{anim_name}[{r_idx}] len={len(r_frames)}"
            for fr in r_frames:
                assert fr[3] > 0 and fr[4] > 0, f"Empty frame in {layer_name}.{anim_name}[{r_idx}]"

    total_s = time.perf_counter() - t0
    print(
        f"[TIER3] {layer_name}: frames={len(order)} pages=[{', '.join(pages_info)}] "
        f"times=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, render {t_render:.1f}s, pack {t_pack:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    return {
        "name": layer_name,
        "frames": len(order),
        "pages": pages_info,
        "total_s": round(total_s, 1),
    }


def main():
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    t0_all = time.perf_counter()

    only = None
    for i, a in enumerate(sys.argv):
        if a == "--only" and i + 1 < len(sys.argv):
            only = sys.argv[i + 1].strip().lower()
        elif a.startswith("--only="):
            only = a.split("=", 1)[1].strip().lower()

    for layer_name, species, builder, anim_specs in EXPORT_SPECS:
        if only and only not in (layer_name, species):
            continue
        export_one_animal(layer_name, species, builder, anim_specs)

    print(f"[TIER3-DONE] Total Tier 3 animals export time: {time.perf_counter() - t0_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
