"""Export 1-outfit Proof of Concept (Female Plate + Sword + core anims) to mobile-budget GLBs.

Run:
  A:/Tools/blender/blender.exe -b --python A:/IdleRealm_hero3d/tools/blender/export_hero3d_poc.py
"""
import os
import bpy

SRC_ROOT = r"A:\IdleRealm\art_src\characters"
PLATE_BLEND = os.path.join(SRC_ROOT, "female", "working_longarm", "outfit_plate_rigged.blend")
ITEMS_BLEND = os.path.join(SRC_ROOT, "items", "working", "items_sized.blend")
OUT_DIR = r"A:\IdleRealm_hero3d\assets\hero3d"

# Target polygon counts per mesh (clean watertight mobile budget — avoids tearing thin armor shells)
TARGET_POLYS = {
    "body_f": 2000,
    "f_chest_plate": 3000,
    "f_legs_plate": 2000,
    "f_waist_plate": 1500,
    "f_head_plate": 1200,
    "f_feet_plate.L": 600,
    "f_feet_plate.R": 600,
    "f_hands_plate.L": 600,
    "f_hands_plate.R": 600,
}

KEEP_ACTIONS = {
    "Stand_and_Drink",
    "Walking",
    "Run_03",
    "Right_Hand_Sword_Slash",
    "Shield_Push_Left",
    "mage_soell_cast_3",
    "Dead",
}


def resize_images(max_size: int) -> None:
    for img in bpy.data.images:
        w, h = img.size[0], img.size[1]
        if w > max_size or h > max_size:
            scale = max_size / float(max(w, h))
            nw = max(4, int(round(w * scale)) // 4 * 4)
            nh = max(4, int(round(h * scale)) // 4 * 4)
            print(f"  Resizing image {img.name}: {w}x{h} -> {nw}x{nh}")
            img.scale(nw, nh)
            img.pack()


def decimate_mesh(obj, target_polys: int) -> None:
    cur = len(obj.data.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # Weld split seams before decimating so thin armor plates never tear into holes
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    cur = len(obj.data.polygons)
    if cur > target_polys:
        ratio = max(0.001, target_polys / float(cur))
        mod = obj.modifiers.new(name="PoC_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        # Move decimate BEFORE any Armature modifier so it operates on rest-pose geometry!
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # Smooth normals to eliminate faceted specular speckling on low-res viewports
    bpy.ops.object.shade_smooth()
    print(f"  Decimated {obj.name}: {cur} -> {len(obj.data.polygons)} polys")


def export_female_plate() -> str:
    print(f"Opening {PLATE_BLEND}...")
    bpy.ops.wm.open_mainfile(filepath=PLATE_BLEND)

    # Remove unused objects (cameras, lights, etc.)
    for obj in list(bpy.data.objects):
        if obj.name != "rig_f" and obj.name not in TARGET_POLYS:
            bpy.data.objects.remove(obj, do_unlink=True)

    # Keep only the needed animations
    for act in list(bpy.data.actions):
        if act.name not in KEEP_ACTIONS:
            bpy.data.actions.remove(act, do_unlink=True)

    # Resize textures to 1024px max for AAA normal/albedo/ORM armor detail
    resize_images(1024)

    # Put rig in REST pose while decimating so no posed vertices get baked or stretched
    rig = bpy.data.objects.get("rig_f")
    bone_names = set()
    if rig is not None:
        rig.data.pose_position = "REST"
        bone_names = {b.name for b in rig.data.bones}
        bpy.context.view_layer.update()

    # Apply worn_mask on body_f to delete occluded body faces, then strip non-bone vertex groups
    body_obj = bpy.data.objects.get("body_f")
    if body_obj is not None:
        for m in list(body_obj.modifiers):
            if m.type == "MASK":
                bpy.ops.object.select_all(action="DESELECT")
                body_obj.select_set(True)
                bpy.context.view_layer.objects.active = body_obj
                bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
                bpy.ops.object.modifier_apply(modifier=m.name)
        for vg in list(body_obj.vertex_groups):
            if vg.name not in bone_names:
                body_obj.vertex_groups.remove(vg)
        # Push remaining body_f vertices slightly inward (2.5mm) so skin never pokes through helmet/collar
        bpy.ops.object.select_all(action="DESELECT")
        body_obj.select_set(True)
        bpy.context.view_layer.objects.active = body_obj
        disp = body_obj.modifiers.new(name="PoC_ShrinkBody", type="DISPLACE")
        disp.strength = -0.0025
        disp.mid_level = 0.0
        bpy.ops.object.modifier_move_to_index(modifier=disp.name, index=0)
        bpy.ops.object.modifier_apply(modifier=disp.name)

    # Decimate each modular piece
    total_polys = 0
    for name, target in TARGET_POLYS.items():
        obj = bpy.data.objects.get(name)
        if obj is not None and obj.type == "MESH":
            decimate_mesh(obj, target)
            total_polys += len(obj.data.polygons)
    print(f"Total assembled polygons: {total_polys}")

    if rig is not None:
        rig.data.pose_position = "POSE"
        bpy.context.view_layer.update()

    # Select rig + all meshes
    bpy.ops.object.select_all(action="SELECT")
    out_path = os.path.join(OUT_DIR, "female_plate_hero.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=82,
        export_skins=True,
        export_all_influences=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=False,
        export_optimize_animation_size=True,
        export_anim_slide_to_zero=True,
        export_frame_step=2,  # 15 fps keyframes; Godot smoothly interpolates
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"Exported {out_path} ({size_kb:.1f} KB)")
    return out_path


def export_sword() -> str:
    print(f"Opening {ITEMS_BLEND}...")
    bpy.ops.wm.open_mainfile(filepath=ITEMS_BLEND)

    for obj in list(bpy.data.objects):
        if obj.name != "sword":
            bpy.data.objects.remove(obj, do_unlink=True)

    resize_images(512)
    sword = bpy.data.objects["sword"]
    decimate_mesh(sword, 600)

    bpy.ops.object.select_all(action="SELECT")
    out_path = os.path.join(OUT_DIR, "sword.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_image_quality=82,
        export_animations=False,
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"Exported {out_path} ({size_kb:.1f} KB)")
    return out_path


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    export_female_plate()
    export_sword()


if __name__ == "__main__":
    main()
