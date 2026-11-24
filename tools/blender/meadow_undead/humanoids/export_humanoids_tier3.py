"""Tier 3 Production Sprite Atlas Exporter — Meadow Cemetery Undead Humanoids.

Exports all 4 approved Meadow Undead Humanoids directly into `<repo>/assets/rendered/layers/`:
  1. skeleton.{json,png}        (Skeleton Warrior w/ Sword & Shield — 192 frames)
  2. skeleton_archer.{json,png} (Skeleton Archer w/ Bow & Quiver    — 192 frames)
  3. shade.{json,png}           (Hovering Wraith w/ Purple Swing FX — 192 frames)
  4. crypt_zombie.{json,png}    (Crypt Zombie                       — 192 frames)

Exact Production Settings:
  - KIT_ART_SCALE=2, Cycles 20 samples + OIDN denoise
  - F=256, base_from_bottom=60, anchor=(128, 196)
  - common.lights() + common.shadow_catcher()
  - Exact 8-dir row order: ["w", "nw", "n", "ne", "e", "se", "s", "sw"] (SE = +90 deg)
  - Animations: stance(4), run(8), swing(4), block(2), die(6) x 8 dirs = 192 frames each
  - Exact goblin.json / meadow_wolf.json schema: {"scale": 2, "pages": [...], "anims": {...}}
  - Tightly trimmed RGBA frames with 2px padding on 4096-wide atlas page(s)
  - Scratch frames stored in <repo>/build/meadow_undead_tier3_work/humanoids/ and deleted once verified

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/meadow_undead/humanoids/export_humanoids_tier3.py -- --art-scale=2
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
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy

import common as C
import render_characters as R
import render_layers as RL
from meadow_undead.humanoids.build_skeletons import (
    build_skeleton_warrior,
    build_skeleton_archer,
)
from meadow_undead.humanoids.build_shade import build_shade
from meadow_undead.humanoids.build_zombie import build_zombie
from meadow_undead.humanoids.humanoid_rig import (
    HUMANOID_BONE_NAMES,
    build_skinned_humanoid,
    apply_humanoid_pose,
    get_humanoid_pose,
)
from meadow_undead.humanoids.shade_fx import set_shade_fx_frame

OUT_DIR = os.path.join(_REPO_ROOT, "assets", "rendered", "layers")
WORK_DIR = os.path.join(_REPO_ROOT, "build", "meadow_undead_tier3_work", "humanoids")
SAMPLES = 20
FRAME = 256
BASE_FROM_BOTTOM = 60
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (128, 196)

ANIM_SPECS = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
]

EXPORT_SPECS = [
    ("skeleton",        "skeleton_warrior", build_skeleton_warrior, 0.06),
    ("skeleton_archer", "skeleton_archer",  build_skeleton_archer,  0.06),
    ("shade",           "shade",            build_shade,            0.03),
    ("crypt_zombie",    "zombie",           build_zombie,           0.06),
]


def _tune_emissive_strength(strength: float):
    """Keep Shade's body violet wisps richly saturated under Standard SE render."""
    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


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
    # IdleRealm row_yaws assumes +Y front; our humanoids face -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _keyframe_armature(arm_obj, fx_map, frame_num: int):
    arm_obj.keyframe_insert("location", frame=frame_num)
    arm_obj.keyframe_insert("rotation_euler", frame=frame_num)
    arm_obj.keyframe_insert("scale", frame=frame_num)
    pose_bones = arm_obj.pose.bones
    for bname in HUMANOID_BONE_NAMES:
        pb = pose_bones[bname]
        pb.keyframe_insert("location", frame=frame_num)
        pb.keyframe_insert("rotation_quaternion", frame=frame_num)
    if fx_map:
        for objs in fx_map.values():
            for obj in objs:
                obj.keyframe_insert("hide_render", frame=frame_num)
                obj.keyframe_insert("hide_viewport", frame=frame_num)


def _remove_stale_pages(layer_name: str, kept_pages: set[str]):
    """Remove any leftover multi-page PNGs from prior exports if page count shrank."""
    for k in range(1, 8):
        fn = f"{layer_name}_{k}.png"
        p = os.path.join(OUT_DIR, fn)
        if fn not in kept_pages and os.path.exists(p):
            os.remove(p)


def export_one_humanoid(layer_name: str, kind: str, builder, alpha_cutoff: float) -> dict:
    t0 = time.perf_counter()
    canvas = builder()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_tier3_scene()
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_humanoid(kind, canvas)
    _tune_emissive_strength(1.25)
    fx_map = info.get("fx_map")
    t_rig = time.perf_counter() - t1

    # Keyframe all 8 directions x 24 animation frames = 192 frames in canonical W..SW order
    t2 = time.perf_counter()
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in ANIM_SPECS:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                pose, gm = get_humanoid_pose(kind, anim_name, fi)
                set_shade_fx_frame(fx_map, anim_name, fi)
                apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=yaw, ground_mode=gm)
                _keyframe_armature(arm_obj, fx_map, f_num)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    # Render full 192-frame sequence in one warm Cycles animation pass
    work_sub = os.path.join(WORK_DIR, layer_name)
    shutil.rmtree(work_sub, ignore_errors=True)
    os.makedirs(work_sub, exist_ok=True)

    t3 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = f_num - 1
    scene.render.filepath = os.path.join(work_sub, "f_")
    bpy.ops.render.render(animation=True)
    t_render = time.perf_counter() - t3

    # Pack tightly into 4096-wide RGBA PNG page(s) + exact meadow_wolf/goblin JSON schema
    t4 = time.perf_counter()
    os.makedirs(OUT_DIR, exist_ok=True)
    RL.pack(
        layer_name,
        order,
        work_sub,
        OUT_DIR,
        anchor=ANCHOR,
        mask=False,
        cutoff=alpha_cutoff,
    )
    t_pack = time.perf_counter() - t4

    # Validate exported JSON strictly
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

    for anim_name, n_frames in ANIM_SPECS:
        rows = meta["anims"][anim_name]
        assert len(rows) == 8, f"{layer_name}.{anim_name} rows={len(rows)}"
        for r_idx, r_frames in enumerate(rows):
            assert len(r_frames) == n_frames, f"{layer_name}.{anim_name}[{r_idx}] len={len(r_frames)}"
            for fr in r_frames:
                assert len(fr) == 7 and fr[3] > 0 and fr[4] > 0, f"Empty/bad frame in {layer_name}.{anim_name}[{r_idx}]: {fr}"

    # Remove per-model scratch dir once packed & verified
    shutil.rmtree(work_sub, ignore_errors=True)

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

    only_set = None
    for i, a in enumerate(sys.argv):
        if a == "--only" and i + 1 < len(sys.argv):
            only_set = {x.strip().lower() for x in sys.argv[i + 1].split(",") if x.strip()}
        elif a.startswith("--only="):
            only_set = {x.strip().lower() for x in a.split("=", 1)[1].split(",") if x.strip()}

    for layer_name, kind, builder, alpha_cutoff in EXPORT_SPECS:
        if only_set and layer_name not in only_set and kind not in only_set:
            continue
        export_one_humanoid(layer_name, kind, builder, alpha_cutoff)

    # Clean up entire scratch directory once done
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR, ignore_errors=True)
        parent_work = os.path.dirname(WORK_DIR)
        try:
            if os.path.isdir(parent_work) and not os.listdir(parent_work):
                os.rmdir(parent_work)
        except OSError:
            pass

    print(f"[TIER3-DONE] All requested Tier 3 undead humanoid atlases exported in {time.perf_counter() - t0_all:.1f}s", flush=True)


if __name__ == "__main__":
    main()
