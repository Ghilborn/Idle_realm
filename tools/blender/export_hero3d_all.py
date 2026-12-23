"""Export modular 3D-in-2D Hero assets (anims, bodies, items, hair, outfits) to mobile-budget GLBs.

Run examples:
  A:/Tools/blender/blender.exe -b --factory-startup --python A:/IdleRealm_hero3d/tools/blender/export_hero3d_all.py -- --only=anims
  A:/Tools/blender/blender.exe -b --factory-startup --python A:/IdleRealm_hero3d/tools/blender/export_hero3d_all.py -- --only=bodies --sex=both
  A:/Tools/blender/blender.exe -b --factory-startup --python A:/IdleRealm_hero3d/tools/blender/export_hero3d_all.py -- --only=items
  A:/Tools/blender/blender.exe -b --factory-startup --python A:/IdleRealm_hero3d/tools/blender/export_hero3d_all.py -- --only=hair
  A:/Tools/blender/blender.exe -b --factory-startup --python A:/IdleRealm_hero3d/tools/blender/export_hero3d_all.py -- --only=outfits --sex=female --outfit=plate,magic,gypsy
  A:/Tools/blender/blender.exe -b --factory-startup --python A:/IdleRealm_hero3d/tools/blender/export_hero3d_all.py -- --only=manifest
"""
import argparse
import glob
import json
import math
import os
import struct
import sys
import time

import bpy
import bmesh

SRC_ROOT = r"A:\IdleRealm\art_src\characters"
ANIM_ROOT = os.path.join(SRC_ROOT, "anim")
ITEMS_BLEND = os.path.join(SRC_ROOT, "items", "working", "items_sized.blend")
ITEMS_RULES_PATH = r"A:\IdleRealm\tools\blender\char_pipeline\items_rules.json"
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "hero3d")  # the repo this file stands in

SEX_CFG = {
    "female": {
        "short": "f",
        "rig": "rig_f",
        "body": "body_f",
        "work_dir": os.path.join(SRC_ROOT, "female", "working_longarm"),
        "hair": ["loose_ponytail"],
    },
    "male": {
        "short": "m",
        "rig": "rig_m",
        "body": "body_m",
        "work_dir": os.path.join(SRC_ROOT, "male", "working"),
        "hair": ["braids", "long", "shaggy", "short", "spiky", "swept"],
    },
}

BASE_ACTIONS = {
    "Stand_and_Drink",
    "Walking",
    "Run_03",
    "Right_Hand_Sword_Slash",
    "Shield_Push_Left",
    "mage_soell_cast_3",
    "Dead",
}

CUSTOM_ANIM_SOURCES = [
    ("swing", "{sex}_swing.blend", [("swing", "swing")]),
    ("swing_axe", "{sex}_swing_axe.blend", [("swing_axe", "swing_axe")]),
    ("chop_2h", "{sex}_chop_2h.blend", [("chop_2h", "chop_2h")]),
    ("heavy_2h", "{sex}_heavy_2h.blend", [("heavy_2h", "heavy_2h")]),
    ("hammer", "{sex}_hammer.blend", [("hammer", "hammer")]),
    ("bow_fire", "{sex}_bow_fire.blend", [("bow_fire", "shoot")]),
    ("focus", "{sex}_focus.blend", [("focus", "focus")]),
    (
        "fish",
        "{sex}_fish.blend",
        [
            ("Meshy_fish__fish", "fish"),
            ("Meshy_fish_wait__fish", "fish_wait"),
            ("Meshy_fish_nibble__fish", "fish_nibble"),
            ("Meshy_fish_fight__fish", "fish_fight"),
            ("Meshy_fish_hoist__fish", "fish_hoist"),
            ("Meshy_fish_carry__fish", "fish_carry"),
        ],
    ),
]

FEMALE_SHIELD_ANIM_SOURCE = (
    "shield",
    "female_shield_pose.blend",
    [
        ("Stand_and_Drink__shield", "shield_stance"),
        ("Walking__shield", "shield_walk"),
        ("Run_03__shield", "shield_run"),
        ("Shield_Push_Left__shield", "shield_block"),
    ],
)

ITEMS_LIST = [
    "sword",
    "dagger",
    "battle_axe",
    "spear",
    "mace",
    "quarterstaff",
    "magic_staff",
    "plate_shield",
    "wooden_shield",
    "bardiche",
    "bow",
    "quiver",
    "wand",
    "spell_focus",
    "spellbook",
    "smith_hammer",
    "pickaxe",
    "wood_axe",
    "fishing_rod",
    "torch",
]

BODY_TARGET_POLYS = 56000  # about one outfit (owner 2026-12-21: the bodies as detailed as the clothes)
BODY_TEXTURE_SIZE = 1024  # as the outfits
BODY_KEEP_REGIONS = ("body_head", "body_hands")  # never simplified: face and fingers
ITEM_TARGET_POLYS = 650
HAIR_TARGET_POLYS = 800

# Per-slot polygon targets so an assembled full 8-piece outfit sits around 4,000-8,000 polys total
SLOT_TARGET_POLYS = {
    "chest": 2500,
    "legs": 2200,
    "waist": 1200,
    "head": 1200,
    "feet": 600,
    "hands": 600,
    "neck": 600,
    "ring": 400,
}

# Ordered bone-name keywords for splitting the base body mesh into hideable anatomical regions.
# Note: 'upleg' must be checked before 'leg', and 'forearm'/'arm' before 'hand'.
BODY_REGIONS = [
    ("body_head", ("neck", "head")),
    ("body_torso", ("spine", "shoulder")),
    ("body_arms", ("forearm", "arm")),
    ("body_hands", ("hand",)),
    ("body_legs_upper", ("hips", "upleg")),
    ("body_legs_lower", ("leg",)),
    ("body_feet", ("foot", "toe")),
]

FEMALE_SKIRT_MESHES = {
    "f_legs_magic",
    "f_legs_fancy3",
    "f_legs_brothel",
    "f_legs_gypsy",
    "f_waist_gypsy",
}

FEMALE_SKIRT_CHEST_MESHES = {
    "f_chest_gypsy",
}


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Export modular hero3d GLBs")
    parser.add_argument(
        "--only",
        default="all",
        help="Comma-separated: all,anims,bodies,items,hair,outfits,manifest",
    )
    parser.add_argument(
        "--sex",
        default="both",
        choices=["female", "male", "both"],
        help="Which sex to export",
    )
    parser.add_argument(
        "--outfit",
        default="",
        help="Optional comma-separated outfit name filter (e.g. plate,magic,gypsy)",
    )
    return parser.parse_args(argv)


def resize_images(max_size: int) -> None:
    for img in bpy.data.images:
        if img.size[0] <= 0 or img.size[1] <= 0:
            continue
        w, h = img.size[0], img.size[1]
        if w > max_size or h > max_size:
            scale = max_size / float(max(w, h))
            nw = max(4, int(round(w * scale)) // 4 * 4)
            nh = max(4, int(round(h * scale)) // 4 * 4)
            print(f"  Resizing image {img.name}: {w}x{h} -> {nw}x{nh}")
            img.scale(nw, nh)
            if img.packed_file is not None or not img.filepath:
                img.pack()


def strip_non_bone_vgroups(obj, bone_names: set) -> None:
    for vg in list(obj.vertex_groups):
        if vg.name not in bone_names:
            obj.vertex_groups.remove(vg)


def decimate_mesh(
    obj, target_polys: int, weld_threshold: float = 0.0002, allow_remesh: bool = False
) -> int:
    obj.hide_set(False)
    obj.hide_viewport = False
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    if obj.data.shape_keys is not None:
        # Remove shape keys from last to first so the Basis shape is preserved
        for kb in reversed(list(obj.data.shape_keys.key_blocks)):
            obj.shape_key_remove(kb)

    src_copy = None
    if allow_remesh and obj.vertex_groups:
        src_copy = obj.copy()
        src_copy.data = obj.data.copy()
        bpy.context.collection.objects.link(src_copy)

    orig = len(obj.data.polygons)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.delete_loose(use_verts=True, use_edges=True, use_faces=False)
    bpy.ops.mesh.remove_doubles(threshold=weld_threshold)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    cur = len(obj.data.polygons)
    if cur > target_polys:
        ratio = max(0.001, target_polys / float(cur))
        mod = obj.modifiers.new(name="Hero3D_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod.name)

    after1 = len(obj.data.polygons)
    if after1 > int(target_polys * 1.5):
        mod_p = obj.modifiers.new(name="Hero3D_Planar", type="DECIMATE")
        mod_p.decimate_type = "DISSOLVE"
        mod_p.angle_limit = math.radians(5.0)
        mod_p.use_dissolve_boundaries = False
        bpy.ops.object.modifier_move_to_index(modifier=mod_p.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod_p.name)

        after_p = len(obj.data.polygons)
        if after_p > int(target_polys * 1.25):
            mod2 = obj.modifiers.new(name="Hero3D_Decimate2", type="DECIMATE")
            mod2.decimate_type = "COLLAPSE"
            mod2.ratio = max(0.001, target_polys / float(after_p))
            mod2.delimit = set()
            mod2.use_collapse_triangulate = True
            bpy.ops.object.modifier_move_to_index(modifier=mod2.name, index=0)
            bpy.ops.object.modifier_apply(modifier=mod2.name)

    if allow_remesh and len(obj.data.polygons) > int(target_polys * 1.5):
        # High-genus meshes (e.g. sculpted hair strands) stall COLLAPSE; voxel remesh + weight transfer resolves cleanly
        rm = obj.modifiers.new(name="Hero3D_Remesh", type="REMESH")
        rm.mode = "VOXEL"
        rm.voxel_size = 0.012
        bpy.ops.object.modifier_move_to_index(modifier=rm.name, index=0)
        bpy.ops.object.modifier_apply(modifier=rm.name)

        tri = obj.modifiers.new(name="Hero3D_Triangulate", type="TRIANGULATE")
        bpy.ops.object.modifier_move_to_index(modifier=tri.name, index=0)
        bpy.ops.object.modifier_apply(modifier=tri.name)

        cur_rm = len(obj.data.polygons)
        if cur_rm > target_polys:
            dc = obj.modifiers.new(name="Hero3D_RemeshDec", type="DECIMATE")
            dc.decimate_type = "COLLAPSE"
            dc.ratio = max(0.001, target_polys / float(cur_rm))
            dc.use_collapse_triangulate = True
            bpy.ops.object.modifier_move_to_index(modifier=dc.name, index=0)
            bpy.ops.object.modifier_apply(modifier=dc.name)

        if src_copy is not None:
            dt = obj.modifiers.new(name="Hero3D_TransferWeights", type="DATA_TRANSFER")
            dt.object = src_copy
            dt.use_vert_data = True
            dt.data_types_verts = {"VGROUP_WEIGHTS"}
            dt.vert_mapping = "NEAREST"
            bpy.ops.object.modifier_move_to_index(modifier=dt.name, index=0)
            bpy.ops.object.modifier_apply(modifier=dt.name)

    if src_copy is not None:
        bpy.data.objects.remove(src_copy, do_unlink=True)

    bpy.ops.object.shade_smooth()
    obj.data.validate(clean_customdata=False)
    final = len(obj.data.polygons)
    print(f"  Decimated {obj.name}: {orig} -> {final} polys (target {target_polys})")
    return final


def purge_orphans() -> None:
    for _ in range(3):
        for me in list(bpy.data.meshes):
            if me.users == 0:
                bpy.data.meshes.remove(me)
        for mat in list(bpy.data.materials):
            if mat.users == 0:
                bpy.data.materials.remove(mat)
        for nt in list(bpy.data.node_groups):
            if nt.users == 0:
                bpy.data.node_groups.remove(nt)
        for img in list(bpy.data.images):
            if img.users == 0:
                bpy.data.images.remove(img)


def slot_target_for_name(mesh_name: str) -> int:
    # Expected patterns: f_chest_plate, f_feet_plate.L, m_ring_magic.R, etc.
    parts = mesh_name.split("_")
    if len(parts) >= 2:
        slot = parts[1]
        if slot in SLOT_TARGET_POLYS:
            return SLOT_TARGET_POLYS[slot]
    return 1000


def export_anims(sex: str) -> dict:
    cfg = SEX_CFG[sex]
    src_blend = os.path.join(cfg["work_dir"], "outfit_plate_rigged.blend")
    out_path = os.path.join(OUT_DIR, f"anim_{cfg['short']}.glb")
    print(f"[anims:{sex}] Opening {src_blend}")
    bpy.ops.wm.open_mainfile(filepath=src_blend)

    rig = bpy.data.objects.get(cfg["rig"])
    if rig is None:
        raise RuntimeError(f"Missing rig {cfg['rig']} in {src_blend}")

    for obj in list(bpy.data.objects):
        if obj != rig:
            bpy.data.objects.remove(obj, do_unlink=True)
    purge_orphans()

    for act in list(bpy.data.actions):
        if act.name not in BASE_ACTIONS:
            bpy.data.actions.remove(act, do_unlink=True)
        else:
            act.use_fake_user = True

    sources = list(CUSTOM_ANIM_SOURCES)
    if sex == "female":
        sources.append(FEMALE_SHIELD_ANIM_SOURCE)

    for folder, fname_tmpl, pairs in sources:
        fpath = os.path.join(ANIM_ROOT, folder, fname_tmpl.format(sex=sex))
        if not os.path.exists(fpath):
            raise FileNotFoundError(f"Missing anim blend: {fpath}")
        with bpy.data.libraries.load(fpath) as (src_lib, dst_lib):
            missing = [s for s, _ in pairs if s not in src_lib.actions]
            if missing:
                raise RuntimeError(f"Missing actions {missing} in {fpath}; found {list(src_lib.actions)}")
            dst_lib.actions = [s for s, _ in pairs]
        for act, (_, game_name) in zip(dst_lib.actions, pairs):
            if game_name in bpy.data.actions and bpy.data.actions[game_name] != act:
                bpy.data.actions.remove(bpy.data.actions[game_name], do_unlink=True)
            act.name = game_name
            act.use_fake_user = True

    # Trim Stand_and_Drink to frames 0..48 (calm upright breathing loop per grip_poses.py IDLE_SPAN)
    stance_act = bpy.data.actions.get("Stand_and_Drink")
    if stance_act is not None:
        fcurves = []
        if hasattr(stance_act, "layers"):
            for layer in stance_act.layers:
                for strip in layer.strips:
                    for cb in getattr(strip, "channelbags", []):
                        fcurves.extend(cb.fcurves)
        elif hasattr(stance_act, "fcurves"):
            fcurves.extend(stance_act.fcurves)
        for fc in fcurves:
            for i in range(len(fc.keyframe_points) - 1, -1, -1):
                if fc.keyframe_points[i].co.x > 48.0:
                    fc.keyframe_points.remove(fc.keyframe_points[i])
            fc.update()
        stance_act.use_frame_range = True
        stance_act.frame_start = 0.0
        stance_act.frame_end = 48.0

    rig.hide_set(False)
    rig.hide_viewport = False
    rig.data.pose_position = "POSE"
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=False,
        export_optimize_animation_size=True,
        export_anim_slide_to_zero=True,
        export_frame_step=2,
    )
    info = inspect_glb(out_path)
    print(f"  Exported {out_path} ({info['size_kb']:.1f} KB, anims={len(info['animations'])}, meshes={info['mesh_count']})")
    return info


def bone_to_body_region(bone_name: str) -> str:
    low = bone_name.lower()
    for region_name, keywords in BODY_REGIONS:
        if any(kw in low for kw in keywords):
            return region_name
    return "body_torso"


def split_body_by_region(body_obj, rig) -> list:
    me = body_obj.data
    vgroups = body_obj.vertex_groups
    knee_bone = next((b for b in rig.data.bones if "leftleg" in b.name.lower()), None)
    knee_z = (rig.matrix_world @ knee_bone.head_local).z if knee_bone is not None else 0.55

    poly_regions = []
    for poly in me.polygons:
        bone_weights = {}
        for vid in poly.vertices:
            for g in me.vertices[vid].groups:
                bname = vgroups[g.group].name
                bone_weights[bname] = bone_weights.get(bname, 0.0) + g.weight
        if bone_weights:
            dom_bone = max(bone_weights, key=bone_weights.get)
            reg = bone_to_body_region(dom_bone)
            if reg == "body_legs_upper":
                poly_z = (body_obj.matrix_world @ poly.center).z
                reg = "body_pelvis" if poly_z > knee_z + 0.14 else "body_knees"
            poly_regions.append(reg)
        else:
            poly_regions.append("body_torso")

    region_names = []
    for name, _ in BODY_REGIONS:
        if name == "body_legs_upper":
            region_names.extend(["body_pelvis", "body_knees"])
        else:
            region_names.append(name)

    region_objs = []
    for region_name in region_names:
        keep_count = sum(1 for r in poly_regions if r == region_name)
        if keep_count == 0:
            print(f"  WARNING: region {region_name} has 0 polygons; skipping")
            continue

        reg_obj = body_obj.copy()
        reg_obj.data = body_obj.data.copy()
        reg_obj.name = region_name
        reg_obj.data.name = region_name
        for col in body_obj.users_collection:
            col.objects.link(reg_obj)
        reg_obj.parent = rig
        reg_obj.hide_set(False)
        reg_obj.hide_viewport = False

        bm = bmesh.new()
        bm.from_mesh(reg_obj.data)
        bm.faces.ensure_lookup_table()
        del_faces = [f for idx, f in enumerate(bm.faces) if poly_regions[idx] != region_name]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        loose_verts = [v for v in bm.verts if not v.link_faces]
        if loose_verts:
            bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
        bm.to_mesh(reg_obj.data)
        bm.free()

        reg_obj.data.validate(clean_customdata=False)
        reg_obj.data.update()
        print(f"  Split {region_name}: {len(reg_obj.data.polygons)} polys")
        region_objs.append(reg_obj)

    bpy.data.objects.remove(body_obj, do_unlink=True)
    purge_orphans()
    return region_objs


def decimate_body(obj, target_polys: int) -> None:
    """Simplifies the body to `target_polys`, all of it from the parts outside BODY_KEEP_REGIONS."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_set(False)
    obj.hide_viewport = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.00005)
    bpy.ops.object.mode_set(mode="OBJECT")
    orig = len(obj.data.polygons)
    if orig > target_polys:
        names = {g.index: g.name for g in obj.vertex_groups}
        free = []
        for v in obj.data.vertices:
            top = max(v.groups, key=lambda g: g.weight, default=None)
            if top is None or bone_to_body_region(names[top.group]) not in BODY_KEEP_REGIONS:
                free.append(v.index)
        vg = obj.vertex_groups.new(name="Hero3D_Free")
        vg.add(free, 1.0, "REPLACE")
        mod = obj.modifiers.new(name="Hero3D_Decimate", type="DECIMATE")
        mod.ratio = target_polys / float(orig)
        mod.use_collapse_triangulate = True
        mod.vertex_group = vg.name
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.vertex_groups.remove(obj.vertex_groups["Hero3D_Free"])
    bpy.ops.object.shade_smooth()
    obj.data.validate(clean_customdata=False)
    print(f"  Body {obj.name}: {orig} -> {len(obj.data.polygons)} polys (target {target_polys})")


def export_body(sex: str) -> dict:
    cfg = SEX_CFG[sex]
    src_blend = os.path.join(cfg["work_dir"], "outfit_plate_rigged.blend")
    out_path = os.path.join(OUT_DIR, f"body_{cfg['short']}.glb")
    print(f"[body:{sex}] Opening {src_blend}")
    bpy.ops.wm.open_mainfile(filepath=src_blend)

    rig = bpy.data.objects.get(cfg["rig"])
    body = bpy.data.objects.get(cfg["body"])
    if rig is None or body is None:
        raise RuntimeError(f"Missing rig or body in {src_blend}")

    for obj in list(bpy.data.objects):
        if obj not in (rig, body):
            bpy.data.objects.remove(obj, do_unlink=True)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act, do_unlink=True)
    purge_orphans()

    resize_images(BODY_TEXTURE_SIZE)

    rig.data.pose_position = "REST"
    bone_names = {b.name for b in rig.data.bones}
    bpy.context.view_layer.update()

    # Do NOT apply worn_mask — remove MASK modifiers so the full body stays intact
    for m in list(body.modifiers):
        if m.type == "MASK":
            body.modifiers.remove(m)
    strip_non_bone_vgroups(body, bone_names)
    decimate_body(body, BODY_TARGET_POLYS)
    region_objs = split_body_by_region(body, rig)

    rig.data.pose_position = "POSE"
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for reg_obj in region_objs:
        reg_obj.select_set(True)
    bpy.context.view_layer.objects.active = rig

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=80,
        export_skins=True,
        export_all_influences=False,
        export_animations=False,
    )
    info = inspect_glb(out_path)
    print(f"  Exported {out_path} ({info['size_kb']:.1f} KB, polys={info['total_polys']}, meshes={info['mesh_names']})")
    return info


def export_items() -> dict:
    items_dir = os.path.join(OUT_DIR, "items")
    os.makedirs(items_dir, exist_ok=True)
    print(f"[items] Opening {ITEMS_BLEND}")
    bpy.ops.wm.open_mainfile(filepath=ITEMS_BLEND)

    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act, do_unlink=True)

    resize_images(512)

    results = {}
    for name in ITEMS_LIST:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            raise RuntimeError(f"Missing item mesh {name} in {ITEMS_BLEND}")
        if obj.data.users > 1:
            obj.data = obj.data.copy()

        # Rotate battle_axe 180 deg around Z (haft axis) so big blade leads forward
        if name == "battle_axe":
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            obj.rotation_euler[2] += math.pi
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

        decimate_mesh(obj, ITEM_TARGET_POLYS)

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        out_path = os.path.join(items_dir, f"{name}.glb")
        bpy.ops.export_scene.gltf(
            filepath=out_path,
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="WEBP",
            export_image_quality=80,
            export_animations=False,
        )
        info = inspect_glb(out_path)
        print(f"  Exported items/{name}.glb ({info['size_kb']:.1f} KB, polys={info['total_polys']})")
        results[name] = info
    return results


def find_hat_shape_key(obj):
    if obj.data.shape_keys is None:
        return None
    for kb in obj.data.shape_keys.key_blocks:
        if kb.name == "hat":
            return kb.name
    for kb in obj.data.shape_keys.key_blocks:
        if kb.name != "Basis" and "hat" in kb.name.lower():
            return kb.name
    return None


def export_hair(sex: str) -> dict:
    cfg = SEX_CFG[sex]
    hair_dir = os.path.join(OUT_DIR, "hair")
    os.makedirs(hair_dir, exist_ok=True)
    results = {}

    def _export_hair_glb(rig_obj, mesh_obj, out_name: str) -> dict:
        out_path = os.path.join(hair_dir, out_name)
        rig_obj.data.pose_position = "POSE"
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        rig_obj.select_set(True)
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = rig_obj
        bpy.ops.export_scene.gltf(
            filepath=out_path,
            export_format="GLB",
            use_selection=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="WEBP",
            export_image_quality=80,
            export_skins=True,
            export_all_influences=False,
            export_animations=False,
        )
        info = inspect_glb(out_path)
        print(f"  Exported hair/{out_name} ({info['size_kb']:.1f} KB, polys={info['total_polys']})")
        return info

    for style in cfg["hair"]:
        src_blend = os.path.join(cfg["work_dir"], f"hair_{style}_rigged.blend")
        out_name = f"{cfg['short']}_{style}.glb"
        print(f"[hair:{sex}:{style}] Opening {src_blend}")
        bpy.ops.wm.open_mainfile(filepath=src_blend)

        rig = bpy.data.objects.get(cfg["rig"])
        hair_obj = bpy.data.objects.get(f"hair_{cfg['short']}_{style}")
        if rig is None or hair_obj is None:
            raise RuntimeError(f"Missing rig or hair mesh in {src_blend}")

        for obj in list(bpy.data.objects):
            if obj not in (rig, hair_obj):
                bpy.data.objects.remove(obj, do_unlink=True)
        for act in list(bpy.data.actions):
            bpy.data.actions.remove(act, do_unlink=True)
        purge_orphans()

        resize_images(512)

        rig.data.pose_position = "REST"
        bone_names = {b.name for b in rig.data.bones}
        bpy.context.view_layer.update()

        s = cfg["short"]
        variants = [(None, out_name, style)]
        if hair_obj.data.shape_keys is not None:
            key_names = [kb.name for kb in hair_obj.data.shape_keys.key_blocks]
            hat_key_name = find_hat_shape_key(hair_obj)
            if hat_key_name is not None:
                variants.append((hat_key_name, f"{s}_{style}_hat.glb", f"{style}_hat"))
            if "helm" in key_names:
                variants.append(("helm", f"{s}_{style}_helm.glb", f"{style}_helm"))
            head_prefix = f"on_{s}_head_"
            for kname in key_names:
                if kname.startswith(head_prefix):
                    outfit = kname[len(head_prefix) :]
                    variants.append((kname, f"{s}_{style}_on_{outfit}.glb", f"{style}_on_{outfit}"))

        orig_mesh_name = hair_obj.name
        orig_data_name = hair_obj.data.name
        hair_obj.name = f"__src_{orig_mesh_name}"
        hair_obj.data.name = f"__src_{orig_data_name}"
        hair_obj.hide_set(True)
        hair_obj.hide_viewport = True

        for shape_key_name, var_out_name, result_key in variants:
            var_obj = hair_obj.copy()
            var_obj.data = hair_obj.data.copy()
            for col in hair_obj.users_collection:
                col.objects.link(var_obj)
            var_obj.parent = rig
            var_obj.matrix_parent_inverse = hair_obj.matrix_parent_inverse.copy()
            var_obj.name = orig_mesh_name
            var_obj.data.name = orig_data_name
            var_obj.hide_set(False)
            var_obj.hide_viewport = False

            rig.data.pose_position = "REST"
            bpy.context.view_layer.update()

            if shape_key_name is not None and var_obj.data.shape_keys is not None:
                # Remove every shape key except the target key (including Basis first), then remove it last to bake
                for kb in list(var_obj.data.shape_keys.key_blocks):
                    if kb.name != shape_key_name:
                        var_obj.shape_key_remove(kb)
                var_obj.shape_key_remove(var_obj.data.shape_keys.key_blocks[shape_key_name])

            strip_non_bone_vgroups(var_obj, bone_names)
            decimate_mesh(var_obj, HAIR_TARGET_POLYS, allow_remesh=True)
            results[result_key] = _export_hair_glb(rig, var_obj, var_out_name)

            bpy.data.objects.remove(var_obj, do_unlink=True)
            purge_orphans()

        bpy.data.objects.remove(hair_obj, do_unlink=True)
        purge_orphans()
    return results


def transfer_skirt_weights(
    skirt_obj, body_obj, z_max: float = None, hips_z: float = None
) -> None:
    skirt_obj.hide_set(False)
    skirt_obj.hide_viewport = False
    bpy.ops.object.select_all(action="DESELECT")
    skirt_obj.select_set(True)
    bpy.context.view_layer.objects.active = skirt_obj

    mask_vg = None
    if z_max is not None:
        mw = skirt_obj.matrix_world
        below = [
            (v.index, min(1.0, (z_max - (mw @ v.co).z) / 0.05))
            for v in skirt_obj.data.vertices
            if (mw @ v.co).z < z_max
        ]
        if not below:
            return
        mask_vg = skirt_obj.vertex_groups.new(name="_Hero3D_SkirtMask")
        for vid, w in below:
            mask_vg.add([vid], w, "REPLACE")

    dt = skirt_obj.modifiers.new(name="Hero3D_SkirtWeightTransfer", type="DATA_TRANSFER")
    dt.object = body_obj
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.mix_mode = "REPLACE"
    dt.mix_factor = 1.0
    if mask_vg is not None:
        dt.vertex_group = mask_vg.name
    bpy.ops.object.modifier_move_to_index(modifier=dt.name, index=0)
    bpy.ops.object.datalayout_transfer(modifier=dt.name)
    bpy.ops.object.modifier_apply(modifier=dt.name)

    if mask_vg is not None:
        vg_rm = skirt_obj.vertex_groups.get("_Hero3D_SkirtMask")
        if vg_rm is not None:
            skirt_obj.vertex_groups.remove(vg_rm)
        skirt_obj.data.use_paint_mask_vertex = True
        mw = skirt_obj.matrix_world
        for v in skirt_obj.data.vertices:
            v.select = (mw @ v.co).z < z_max
        bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
        bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.6, repeat=8)
        bpy.ops.object.mode_set(mode="OBJECT")
        skirt_obj.data.use_paint_mask_vertex = False
    else:
        bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
        bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.6, repeat=8)
        bpy.ops.object.mode_set(mode="OBJECT")

    # Subtle +1.5 cm outward radial clearance below the waistband so thighs/knees do not clip
    disp_z_max = (hips_z - 0.04) if hips_z is not None else z_max
    disp_mask_vg = None
    apply_disp = True
    if disp_z_max is not None:
        mw = skirt_obj.matrix_world
        disp_below = [
            (v.index, min(1.0, (disp_z_max - (mw @ v.co).z) / 0.05))
            for v in skirt_obj.data.vertices
            if (mw @ v.co).z < disp_z_max
        ]
        if disp_below:
            disp_mask_vg = skirt_obj.vertex_groups.new(name="_Hero3D_SkirtDispMask")
            for vid, w in disp_below:
                disp_mask_vg.add([vid], w, "REPLACE")
        else:
            apply_disp = False

    if apply_disp:
        disp = skirt_obj.modifiers.new(name="Hero3D_SkirtClearance", type="DISPLACE")
        disp.strength = 0.015
        disp.mid_level = 0.0
        if disp_mask_vg is not None:
            disp.vertex_group = disp_mask_vg.name
        bpy.ops.object.modifier_move_to_index(modifier=disp.name, index=0)
        bpy.ops.object.modifier_apply(modifier=disp.name)
        if disp_mask_vg is not None:
            vg_disp_rm = skirt_obj.vertex_groups.get("_Hero3D_SkirtDispMask")
            if vg_disp_rm is not None:
                skirt_obj.vertex_groups.remove(vg_disp_rm)

    print(f"  Transferred, smoothed & cleared skirt weights on {skirt_obj.name} (vgroups={len(skirt_obj.vertex_groups)})")


def export_outfits(sex: str, outfit_filter: set) -> dict:
    cfg = SEX_CFG[sex]
    outfits_dir = os.path.join(OUT_DIR, "outfits")
    os.makedirs(outfits_dir, exist_ok=True)
    pattern = os.path.join(cfg["work_dir"], "outfit_*_rigged.blend")
    blends = sorted(glob.glob(pattern))
    results = {}

    for src_blend in blends:
        base = os.path.basename(src_blend)
        outfit = base[len("outfit_") : -len("_rigged.blend")]
        if outfit not in outfit_filter:  # the old outfits left the game (new ones: docs/outfit_install_guide.md); one is exported only when named
            continue

        out_name = f"{cfg['short']}_{outfit}.glb"
        out_path = os.path.join(outfits_dir, out_name)
        print(f"[outfit:{sex}:{outfit}] Opening {src_blend}")
        bpy.ops.wm.open_mainfile(filepath=src_blend)

        rig = bpy.data.objects.get(cfg["rig"])
        if rig is None:
            raise RuntimeError(f"Missing rig {cfg['rig']} in {src_blend}")

        body_obj = bpy.data.objects.get(cfg["body"])
        slot_meshes = [
            o for o in bpy.data.objects
            if o.type == "MESH" and o.name != cfg["body"]
        ]
        needs_skirt_transfer = (
            sex == "female"
            and body_obj is not None
            and any(o.name in FEMALE_SKIRT_MESHES or o.name in FEMALE_SKIRT_CHEST_MESHES for o in slot_meshes)
        )
        keep_set = {rig} | set(slot_meshes)
        scene_keep = keep_set | ({body_obj} if needs_skirt_transfer else set())
        for obj in list(bpy.data.objects):
            if obj not in scene_keep:
                bpy.data.objects.remove(obj, do_unlink=True)
        for act in list(bpy.data.actions):
            bpy.data.actions.remove(act, do_unlink=True)
        purge_orphans()

        rig.data.pose_position = "REST"
        bone_names = {b.name for b in rig.data.bones}
        if needs_skirt_transfer:
            for m in list(body_obj.modifiers):
                if m.type == "MASK":
                    body_obj.modifiers.remove(m)
            strip_non_bone_vgroups(body_obj, bone_names)
            body_obj.hide_set(False)
            body_obj.hide_viewport = False
        bpy.context.view_layer.update()

        hips_bone = next((b for b in rig.data.bones if "hips" in b.name.lower()), None)
        hips_z = (rig.matrix_world @ hips_bone.head_local).z if hips_bone is not None else None

        total_blender_polys = 0
        for obj in sorted(slot_meshes, key=lambda o: o.name):
            strip_non_bone_vgroups(obj, bone_names)
            target = slot_target_for_name(obj.name)
            total_blender_polys += decimate_mesh(obj, target)
            if sex == "female" and body_obj is not None:
                if obj.name in FEMALE_SKIRT_MESHES:
                    transfer_skirt_weights(obj, body_obj, hips_z=hips_z)
                elif obj.name in FEMALE_SKIRT_CHEST_MESHES:
                    transfer_skirt_weights(obj, body_obj, z_max=hips_z, hips_z=hips_z)

        if needs_skirt_transfer and body_obj.name in bpy.data.objects:
            bpy.data.objects.remove(body_obj, do_unlink=True)
            purge_orphans()

        resize_images(1024)

        rig.data.pose_position = "POSE"
        bpy.context.view_layer.update()

        bpy.ops.object.select_all(action="DESELECT")
        for obj in keep_set:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = rig

        bpy.ops.export_scene.gltf(
            filepath=out_path,
            export_format="GLB",
            use_selection=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="WEBP",
            export_image_quality=80,
            export_skins=True,
            export_all_influences=False,
            export_animations=False,
        )
        info = inspect_glb(out_path)
        info["blender_polys"] = total_blender_polys
        print(
            f"  Exported outfits/{out_name} ({info['size_kb']:.1f} KB, "
            f"tris={info['total_polys']}, meshes={info['mesh_names']})"
        )
        results[outfit] = info
    return results


def inspect_glb(path: str) -> dict:
    with open(path, "rb") as f:
        magic, version, length = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:
            raise ValueError(f"Not a GLB file: {path}")
        clen, ctype = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(clen).decode("utf-8"))

    accessors = gltf.get("accessors", [])
    mesh_names = []
    total_tris = 0
    for mesh in gltf.get("meshes", []):
        mesh_names.append(mesh.get("name", ""))
        for prim in mesh.get("primitives", []):
            idx_acc = prim.get("indices")
            if idx_acc is not None and idx_acc < len(accessors):
                total_tris += accessors[idx_acc].get("count", 0) // 3
            else:
                pos_acc = prim.get("attributes", {}).get("POSITION")
                if pos_acc is not None and pos_acc < len(accessors):
                    total_tris += accessors[pos_acc].get("count", 0) // 3

    anims = sorted(a.get("name", "") for a in gltf.get("animations", []))
    return {
        "file": os.path.relpath(path, OUT_DIR).replace("\\", "/"),
        "size_kb": round(os.path.getsize(path) / 1024.0, 2),
        "mesh_count": len(mesh_names),
        "mesh_names": mesh_names,
        "total_polys": total_tris,
        "animations": anims,
    }


def write_manifest() -> None:
    manifest_path = os.path.join(OUT_DIR, "manifest.json")
    lock_path = os.path.join(OUT_DIR, ".manifest.lock")

    # Simple lockfile so parallel female/male runs do not clobber manifest.json
    fd = None
    for _ in range(100):
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            time.sleep(0.1)
    try:
        items_rules = {}
        if os.path.exists(ITEMS_RULES_PATH):
            with open(ITEMS_RULES_PATH, "r", encoding="utf-8") as fh:
                items_rules = json.load(fh).get("items", {})

        manifest = {
            "anims": {},
            "bodies": {},
            "hair": {"female": {}, "male": {}},
            "items": {},
            "outfits": {"female": {}, "male": {}},
        }

        for sex, cfg in SEX_CFG.items():
            s = cfg["short"]
            anim_p = os.path.join(OUT_DIR, f"anim_{s}.glb")
            if os.path.exists(anim_p):
                manifest["anims"][sex] = inspect_glb(anim_p)
            body_p = os.path.join(OUT_DIR, f"body_{s}.glb")
            if os.path.exists(body_p):
                manifest["bodies"][sex] = inspect_glb(body_p)

        for p in sorted(glob.glob(os.path.join(OUT_DIR, "hair", "*.glb"))):
            bn = os.path.basename(p)[:-4]
            sex = "female" if bn.startswith("f_") else "male"
            style = bn[2:]
            manifest["hair"][sex][style] = inspect_glb(p)

        for p in sorted(glob.glob(os.path.join(OUT_DIR, "items", "*.glb"))):
            name = os.path.basename(p)[:-4]
            entry = inspect_glb(p)
            if name in items_rules:
                entry["rule"] = items_rules[name]
            manifest["items"][name] = entry

        for p in sorted(glob.glob(os.path.join(OUT_DIR, "outfits", "*.glb"))):
            bn = os.path.basename(p)[:-4]
            sex = "female" if bn.startswith("f_") else "male"
            outfit = bn[2:]
            info = inspect_glb(p)
            info["slots"] = info["mesh_names"]
            manifest["outfits"][sex][outfit] = info

        tmp_path = manifest_path + f".tmp.{os.getpid()}"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2)
        os.replace(tmp_path, manifest_path)
        print(
            f"[manifest] Wrote {manifest_path}: "
            f"anims={list(manifest['anims'].keys())}, "
            f"bodies={list(manifest['bodies'].keys())}, "
            f"items={len(manifest['items'])}, "
            f"hair=({len(manifest['hair']['female'])}f,{len(manifest['hair']['male'])}m), "
            f"outfits=({len(manifest['outfits']['female'])}f,{len(manifest['outfits']['male'])}m)"
        )
    finally:
        if fd is not None:
            os.close(fd)
            try:
                os.remove(lock_path)
            except OSError:
                pass


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    args = parse_args()
    steps = {s.strip().lower() for s in args.only.split(",") if s.strip()}
    do_all = "all" in steps
    sexes = ["female", "male"] if args.sex == "both" else [args.sex]
    outfit_filter = {o.strip() for o in args.outfit.split(",") if o.strip()}

    t0 = time.time()
    if do_all or "anims" in steps:
        for sex in sexes:
            export_anims(sex)
    if do_all or "bodies" in steps:
        for sex in sexes:
            export_body(sex)
    if do_all or "items" in steps:
        export_items()
    if do_all or "hair" in steps:
        for sex in sexes:
            export_hair(sex)
    if do_all or "outfits" in steps:
        for sex in sexes:
            export_outfits(sex, outfit_filter)
    if do_all or "manifest" in steps or steps & {"anims", "bodies", "items", "hair", "outfits"}:
        write_manifest()
    print(f"DONE in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
