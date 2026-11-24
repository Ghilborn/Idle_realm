"""Tier 3 Production Sprite Atlas Exporter for 3x Undead Wolf Boss (`undead_wolf`).

Exports the approved 3x Undead Wolf Boss (with approved 3D white triple claw-swipe
`swing` FX) directly into `<worktree>/assets/rendered/layers/`:
  - undead_wolf.json + undead_wolf.png (and undead_wolf_1.png, ... if multi-page)
  - Animations: stance(4), run(8), swing(4), block(2), die(6) x 8 dirs = 192 frames

Exact Production Contract:
  - KIT_ART_SCALE=2, Cycles 20 samples + OIDN denoise
  - F=512, base_from_bottom=110, anchor=(256, 402) (exact PX_PER_UNIT=90.51 -> 3x scale in Godot!)
  - common.lights() + common.shadow_catcher(size=16.0)
  - Exact 8-dir row order: ["w", "nw", "n", "ne", "e", "se", "s", "sw"] with SE=+90 deg
  - Exact meadow_wolf.json schema: {"scale": 2, "pages": [...], "anims": {...}} (NO "art_scale"!)
  - Tightly trimmed RGBA frames (cutoff=0.02) packed with 2px padding onto 4096x4096 max pages
  - Verifies every frame fits HeroSprites 768x768 virtual canvas:
      384 + ox >= 0, 384 + ox + w <= 768, 512 + oy >= 0, 512 + oy + h <= 768
  - Stores scratch in <worktree>/build/meadow_undead_tier3_work/wolf/ and deletes it once verified.

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_undead/wolf/export_undead_wolf_tier3.py -- --art-scale=2
"""

from __future__ import annotations

import glob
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
_WORKTREE_ROOT = os.path.abspath(os.path.join(_BLENDER_DIR, "..", ".."))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
import render_layers as RL
from meadow_neon_v2.animals.quadruped_rig import QUAD_BONE_NAMES
from meadow_undead.wolf.build_undead_wolf import build_undead_wolf
from meadow_undead.wolf.undead_wolf_rig import (
    build_skinned_undead_wolf,
    apply_boss_pose,
    get_boss_pose,
)

LAYER_NAME = "undead_wolf"
OUT_DIR = os.path.join(_WORKTREE_ROOT, "assets", "rendered", "layers")
WORK_DIR = os.path.join(_WORKTREE_ROOT, "build", "meadow_undead_tier3_work", "wolf")
SAMPLES = 20
FRAME = 512
BASE_FROM_BOTTOM = 110
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (256, 402)
ALPHA_CUTOFF = 0.02  # Drop faint <2% shadow-catcher denoiser haze while preserving full claw FX & shadow

ANIM_SPECS = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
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
    C.shadow_catcher(size=16.0)
    # IdleRealm row_yaws assumes +Y front; Undead Wolf faces -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _find_emission_input(em_mat):
    if em_mat is None or not em_mat.use_nodes:
        return None
    for node in em_mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
            return node.inputs["Emission Strength"]
    return None


def _keyframe_boss_state(arm_obj, info: dict, frame_num: int, em_input):
    arm_obj.keyframe_insert("location", frame=frame_num)
    arm_obj.keyframe_insert("rotation_euler", frame=frame_num)
    pose_bones = arm_obj.pose.bones
    for bname in QUAD_BONE_NAMES:
        pb = pose_bones[bname]
        pb.keyframe_insert("location", frame=frame_num)
        pb.keyframe_insert("rotation_quaternion", frame=frame_num)

    # Keyframe per-frame 3D white claw-swipe FX visibility (`hide_render`)
    swing_fx = info.get("swing_fx") or {}
    for objs in swing_fx.values():
        for obj in objs:
            obj.keyframe_insert("hide_render", frame=frame_num)

    # Keyframe per-frame violet eye/maw Cycles Emission Strength
    if em_input is not None:
        em_input.keyframe_insert("default_value", frame=frame_num)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.perf_counter()

    # 1. Build approved voxel model & 15-bone rig + 3D white claw-swipe FX meshes
    canvas = build_undead_wolf()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_tier3_scene()
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_undead_wolf(canvas)
    em_input = _find_emission_input(info.get("emissive_mat"))
    t_rig = time.perf_counter() - t1

    # 2. Keyframe all 8 directions x 24 animation frames = 192 frames
    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in ANIM_SPECS:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                pose, gm = get_boss_pose(anim_name, fi)
                apply_boss_pose(arm_obj, mesh_objs, info, pose, yaw=yaw, ground_mode=gm)
                _keyframe_boss_state(arm_obj, info, f_num, em_input)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    # 3. Render all 192 frames in one warm Cycles animation pass into scratch dir
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    os.makedirs(WORK_DIR, exist_ok=True)

    t3 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = f_num - 1
    scene.render.filepath = os.path.join(WORK_DIR, "f_")
    bpy.ops.render.render(animation=True)
    t_render = time.perf_counter() - t3

    # 4. Clean any stale undead_wolf*.png / .json in OUT_DIR before packing
    for old_p in glob.glob(os.path.join(OUT_DIR, f"{LAYER_NAME}*.png")) + [
        os.path.join(OUT_DIR, f"{LAYER_NAME}.json")
    ]:
        if os.path.exists(old_p):
            os.remove(old_p)

    # 5. Trim & shelf-pack tightly with 2px padding onto 4096x4096 max pages
    t4 = time.perf_counter()
    RL.pack(
        LAYER_NAME,
        order,
        WORK_DIR,
        OUT_DIR,
        anchor=ANCHOR,
        mask=False,
        cutoff=ALPHA_CUTOFF,
    )
    t_pack = time.perf_counter() - t4

    # 6. Strict verification of schema, frame counts, non-empty rects, page bounds, & 768x768 virtual canvas
    json_path = os.path.join(OUT_DIR, f"{LAYER_NAME}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)

    assert list(meta.keys()) == ["scale", "pages", "anims"], f"Unexpected JSON keys: {list(meta.keys())}"
    assert meta["scale"] == 2 and "art_scale" not in meta, f"Bad scale schema: {meta.get('scale')}"
    assert len(meta["pages"]) >= 1, "No atlas pages written"

    pages_info = []
    page_dims = []
    for pg in meta["pages"]:
        pg_path = os.path.join(OUT_DIR, pg)
        assert os.path.exists(pg_path), f"Missing atlas page: {pg_path}"
        im = C.load_rgba(pg_path)
        ph, pw = im.shape[0], im.shape[1]
        assert pw <= 4096 and ph <= 4096, f"Page {pg} exceeds 4096x4096: {pw}x{ph}"
        sz_mb = os.path.getsize(pg_path) / (1024.0 * 1024.0)
        pages_info.append(f"{pg}({pw}x{ph}, {sz_mb:.2f}MB)")
        page_dims.append((pw, ph))

    total_frames = 0
    min_vx0, max_vx1, min_vy0, max_vy1 = 9999, -9999, 9999, -9999
    for anim_name, n_frames in ANIM_SPECS:
        assert anim_name in meta["anims"], f"Missing anim {anim_name}"
        rows = meta["anims"][anim_name]
        assert len(rows) == 8, f"{anim_name}: expected 8 rows, got {len(rows)}"
        for r_idx, r_frames in enumerate(rows):
            assert len(r_frames) == n_frames, f"{anim_name}[{r_idx}]: expected {n_frames}, got {len(r_frames)}"
            for f_idx, fr in enumerate(r_frames):
                pg_i, x, y, w, h, ox, oy = fr
                assert 0 <= pg_i < len(page_dims), f"Bad page index {pg_i}"
                pw, ph = page_dims[pg_i]
                assert w > 0 and h > 0, f"Empty frame {anim_name}[{r_idx}][{f_idx}]"
                assert x >= 0 and y >= 0 and x + w <= pw and y + h <= ph, f"Atlas OOB {fr}"
                # HeroSprites 768x768 virtual canvas check!
                vx0, vx1 = 384 + ox, 384 + ox + w
                vy0, vy1 = 512 + oy, 512 + oy + h
                assert vx0 >= 0 and vx1 <= 768 and vy0 >= 0 and vy1 <= 768, (
                    f"Virtual 768x768 OOB in {anim_name}[{r_idx}][{f_idx}]: "
                    f"x=[{vx0},{vx1}] y=[{vy0},{vy1}] (ox={ox}, oy={oy}, w={w}, h={h})"
                )
                min_vx0 = min(min_vx0, vx0)
                max_vx1 = max(max_vx1, vx1)
                min_vy0 = min(min_vy0, vy0)
                max_vy1 = max(max_vy1, vy1)
                total_frames += 1

    assert total_frames == 192, f"Expected 192 frames, got {total_frames}"

    # 7. Delete scratch work directory cleanly once packed & verified!
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    parent_work = os.path.dirname(WORK_DIR)
    if os.path.isdir(parent_work) and not os.listdir(parent_work):
        os.rmdir(parent_work)

    total_s = time.perf_counter() - t0
    print(
        f"[TIER3-DONE] {LAYER_NAME}: frames={total_frames} quads={info['total_quads']} "
        f"pages=[{', '.join(pages_info)}] "
        f"virt768_bounds=(x:[{min_vx0}..{max_vx1}], y:[{min_vy0}..{max_vy1}]) "
        f"times=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, render {t_render:.1f}s, pack {t_pack:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )


if __name__ == "__main__":
    main()
