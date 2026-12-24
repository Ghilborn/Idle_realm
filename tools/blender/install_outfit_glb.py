r"""Install a rigged Hero3D outfit GLB into IdleRealm. Follow docs/outfit_install_guide.md.

  1. Import the source GLB, strip helper meshes.
  2. Bake the body masks: only skin under cloth that lies on it, and only well inside the garment's edges.
  3. Open headpiece (--open-crown): seat it on the hair, and tuck in the hair that would come through it.
  4. Simplify part by part, so that no cloth, veil or shoe can disappear; coins become octagons.
  5. Fit the textures by area, export the outfit, the hair and the manifest entry.
  6. INSTALL CHECK: stops with FAIL when a material lost its surface or a mask hides bare skin.

  A:\Tools\blender\blender.exe -b --factory-startup --python-exit-code 1 --python A:\IdleRealm\tools\blender\install_outfit_glb.py -- ^
      --glb="A:\IdleRealm\3d assets\56 outfits\working\female\nomad\model\f_nomad.glb" --sex=female --outfit=nomad --open-crown
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_hero3d_all as exp
import bake_uv_masks as bum
import install_quality as iq

exp.OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "hero3d")  # the repo this file stands in
bum.OUT_DIR = os.path.join(exp.OUT_DIR, "masks")


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True, help="Path to source rigged outfit GLB")
    p.add_argument("--sex", required=True, choices=["female", "male"])
    p.add_argument("--outfit", required=True, help="Short outfit id, e.g. nomad")
    p.add_argument("--open-crown", action="store_true", help="Headpiece is an open tiara/circlet/veil: worn over the full hair")
    p.add_argument("--open-feet", action="store_true", help="Footwear is open sandals/slippers (skip feet UV body mask)")
    p.add_argument("--detail", type=float, default=1.0, help="triangle budget times this; 2 for armour of overlapping scales")
    p.add_argument("--skip-hair", action="store_true", help="Skip generating per-hat hair clearance GLBs")
    return p.parse_args(argv)


def generate_hat_hair(sex: str, outfit: str, head_obj) -> list:
    """Create per-hat hair GLB(s) tucking any hair vertices inside/near head_obj slightly inward."""
    cfg = exp.SEX_CFG[sex]
    sex_ch = cfg["short"]
    hair_dir = os.path.join(exp.OUT_DIR, "hair")
    os.makedirs(hair_dir, exist_ok=True)

    # Save head_obj mesh geometry in world space for BVH clearance check
    head_verts = [head_obj.matrix_world @ v.co for v in head_obj.data.vertices]
    head_polys = [list(p.vertices) for p in head_obj.data.polygons]
    head_bvh = BVHTree.FromPolygons(head_verts, head_polys)
    head_center = sum(head_verts, Vector((0, 0, 0))) / max(1, len(head_verts))
    head_z_min = min(v.z for v in head_verts)

    exported = []
    for style in cfg["hair"]:
        src_blend = os.path.join(cfg["work_dir"], f"hair_{style}_rigged.blend")
        if not os.path.exists(src_blend):
            continue
        bpy.ops.wm.open_mainfile(filepath=src_blend)
        rig = bpy.data.objects.get(cfg["rig"])
        hair_obj = bpy.data.objects.get(f"hair_{sex_ch}_{style}")
        if rig is None or hair_obj is None:
            continue

        for obj in list(bpy.data.objects):
            if obj not in (rig, hair_obj):
                bpy.data.objects.remove(obj, do_unlink=True)
        for act in list(bpy.data.actions):
            bpy.data.actions.remove(act, do_unlink=True)
        exp.purge_orphans()

        rig.data.pose_position = "REST"
        bone_names = {b.name for b in rig.data.bones}
        bpy.context.view_layer.update()

        # Start from the 'hat' shape key if available (already tucked at crown!)
        hat_key = exp.find_hat_shape_key(hair_obj)
        if hat_key is not None and hair_obj.data.shape_keys is not None:
            for kb in list(hair_obj.data.shape_keys.key_blocks):
                if kb.name != hat_key:
                    hair_obj.shape_key_remove(kb)
            hair_obj.shape_key_remove(hair_obj.data.shape_keys.key_blocks[hat_key])

        # Extra micro-tuck for any hair vertices within 1.5cm of the new headpiece above head_z_min
        mw = hair_obj.matrix_world
        mw_inv = mw.inverted()
        tucked = 0
        for v in hair_obj.data.vertices:
            wp = mw @ v.co
            if wp.z < head_z_min + 0.02:
                continue
            loc, norm, _idx, dist = head_bvh.find_nearest(wp)
            if loc is not None and dist < 0.018:
                inward = (head_center - wp)
                inward.z *= 0.35
                if inward.length > 1e-5:
                    wp_new = wp + inward.normalized() * (0.018 - dist + 0.004)
                    v.co = mw_inv @ wp_new
                    tucked += 1

        exp.strip_non_bone_vgroups(hair_obj, bone_names)
        exp.decimate_mesh(hair_obj, exp.HAIR_TARGET_POLYS, allow_remesh=True)
        exp.resize_images(1024)

        rig.data.pose_position = "POSE"
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        rig.select_set(True)
        hair_obj.select_set(True)
        bpy.context.view_layer.objects.active = rig

        out_name = f"{sex_ch}_{style}_on_{outfit}.glb"
        out_path = os.path.join(hair_dir, out_name)
        bpy.ops.export_scene.gltf(
            filepath=out_path,
            export_format="GLB",
            use_selection=True,
            export_apply=False,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_image_format="WEBP",
            export_image_quality=88,
            export_skins=True,
            export_all_influences=False,
            export_animations=False,
        )
        info = exp.inspect_glb(out_path)
        print(f"  [hair] Exported hair/{out_name} ({info['size_kb']:.1f} KB, polys={info['total_polys']}, tucked={tucked})")
        exported.append((f"{style}_on_{outfit}", info))
    return exported


def main() -> None:
    args = parse_args()
    cfg = exp.SEX_CFG[args.sex]
    sex_ch = cfg["short"]
    outfit = args.outfit

    print(f"[install_outfit] Importing {args.glb}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=args.glb)

    # Locate armature
    armatures = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if not armatures:
        raise RuntimeError(f"No ARMATURE found in {args.glb}")
    rig = armatures[0]
    rig.name = cfg["rig"]
    rig.data.pose_position = "REST"

    # Identify valid outfit slot meshes (strip Icosphere, body, etc.)
    prefix = f"{sex_ch}_"
    slot_meshes = []
    for obj in list(bpy.data.objects):
        if obj == rig:
            continue
        if obj.type == "MESH" and obj.name.startswith(prefix) and bum.slot_of_mesh(obj.name, sex_ch):
            slot_meshes.append(obj)
        else:
            print(f"  Stripping non-outfit object: {obj.name} ({obj.type})")
            bpy.data.objects.remove(obj, do_unlink=True)
    if not slot_meshes:
        raise RuntimeError(f"No valid {sex_ch}_<slot>_{outfit} meshes found in {args.glb}")

    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act, do_unlink=True)
    exp.purge_orphans()
    bpy.context.view_layer.update()

    # 1. Body masks, from the full-detail pieces
    ref_blend = os.path.join(cfg["work_dir"], "outfit_plate_rigged.blend")
    with bpy.data.libraries.load(ref_blend, link=False) as (_src, dst):
        dst.objects = [cfg["body"]]
    body = bpy.data.objects[cfg["body"]]
    bpy.context.collection.objects.link(body)
    body.parent = None
    body.matrix_world = body.matrix_world.Identity(4)
    for m in list(body.modifiers):
        body.modifiers.remove(m)
    bpy.context.view_layer.update()
    os.makedirs(bum.OUT_DIR, exist_ok=True)
    by_slot = {}
    for o in slot_meshes:
        sl = bum.slot_of_mesh(o.name, sex_ch)
        if sl not in ("head", "neck", "ring", "back") and not (args.open_feet and sl == "feet"):
            by_slot.setdefault(sl, []).append(o)
    masks = iq.bake_masks(body, by_slot, sex_ch, outfit, bum.OUT_DIR, bum.save_mask_png)

    head_obj = next((o for o in slot_meshes if bum.slot_of_mesh(o.name, sex_ch) == "head"), None)
    outfits_dir = os.path.join(exp.OUT_DIR, "outfits")
    hair_dir = os.path.join(exp.OUT_DIR, "hair")
    os.makedirs(outfits_dir, exist_ok=True)
    out_path = os.path.join(outfits_dir, f"{sex_ch}_{outfit}.glb")

    def export(path, arm, meshes):
        arm.data.pose_position = "POSE"
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        for ob in [arm] + meshes:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_texcoords=True, export_normals=True,
                                  export_materials="EXPORT", export_image_format="WEBP", export_image_quality=88, export_skins=True,
                                  export_all_influences=False, export_animations=False)
        return exp.inspect_glb(path)

    # 2. Open headpiece: over the hair, not under it
    hair_infos, hairs = [], []
    if head_obj is not None and not args.skip_hair and args.open_crown:
        for style in cfg["hair"]:
            src = os.path.join(hair_dir, f"{sex_ch}_{style}.glb")
            if os.path.exists(src):
                old = set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=src)
                new = [o for o in bpy.data.objects if o not in old]
                arm = next(o for o in new if o.type == "ARMATURE")
                arm.data.pose_position = "REST"
                hairs.append((style, arm, next(o for o in new if o.type == "MESH" and o.vertex_groups)))
        bpy.context.view_layer.update()
        V, F = [], []
        for _st, _arm, h in hairs:
            k = len(V)
            V += [np.array(h.matrix_world @ v.co) for v in h.data.vertices]
            F += [tuple(i + k for i in q.vertices) for q in h.data.polygons]
        iq.seat_on_hair(head_obj, np.array(V), F)

    # 3. Simplify part by part, fit textures, export
    bone_names = {b.name for b in rig.data.bones}
    rows, total_polys = {}, 0
    for obj in sorted(slot_meshes, key=lambda o: o.name):
        exp.strip_non_bone_vgroups(obj, bone_names)
        rows[obj.name] = iq.simplify(obj, int(iq.BUDGET.get(bum.slot_of_mesh(obj.name, sex_ch), 3000) * args.detail), args.detail)
        total_polys += iq.tris(obj.data)
    keep = {i for o in slot_meshes for m in o.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" for i in [n.image]}
    iq.fit_textures()
    info = export(out_path, rig, slot_meshes)
    info["blender_polys"] = total_polys
    print(f"  Exported {out_path} ({info['size_kb']:.1f} KB, tris={info['total_polys']}, meshes={info['mesh_names']}, {len(keep)} textures)")
    ok = iq.verdict(rows, iq.bare_hidden(body, slot_meshes, masks))

    if hairs:
        HV = [head_obj.matrix_world @ v.co for v in head_obj.data.vertices]
        HF = [tuple(q.vertices) for q in head_obj.data.polygons]
        for style, arm, h in hairs:
            P, n = iq.tuck_hair(np.array([h.matrix_world @ v.co for v in h.data.vertices]), HV, HF)
            inv = h.matrix_world.inverted()
            for v, q in zip(h.data.vertices, P):
                v.co = inv @ Vector(q)
            name = f"{sex_ch}_{style}_on_{outfit}.glb"
            hair_infos.append((f"{style}_on_{outfit}", export(os.path.join(hair_dir, name), arm, [h])))
            print(f"  [hair] hair/{name}: {n} points tucked under the headpiece")
    elif head_obj is not None and not args.skip_hair:
        hair_infos = generate_hat_hair(args.sex, outfit, head_obj)

    # 6. Update assets/hero3d/manifest.json
    manifest_path = os.path.join(exp.OUT_DIR, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    manifest.setdefault("outfits", {}).setdefault(args.sex, {})[outfit] = info
    for hk, hinfo in hair_infos:
        manifest.setdefault("hair", {}).setdefault(args.sex, {})[hk] = hinfo
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"  Updated {manifest_path} with outfits.{args.sex}.{outfit} (+ {len(hair_infos)} hair variants)")
    print("INSTALL_OUTFIT_DONE")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
