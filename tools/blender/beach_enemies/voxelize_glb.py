"""Option 1 Pipeline — Import Image-to-3D .glb/.obj -> Crisp Chunky Voxelizer & Studio/In-Game Renderer.

Converts any textured 3D mesh (from Tripo3D, Meshy, Rodin, Hunyuan3D, MagicaVoxel)
into IdleRealm's crisp ~80-90-voxel-tall dark gothic cube aesthetic with:
  - True discrete cubic voxels (Remesh BLOCKS / voxel grid)
  - Exact nearest-surface texture color transfer from the source .glb's albedo map
  - Micro-beveled cube edges + Cycles Ambient Occlusion crevice shading
  - Dramatic dusk studio renders (Front 3/4 + Back 3/4 with ground shadow) + 1:1 In-Game SE sprite

Usage:
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/voxelize_glb.py -- ^
        --glb reference_art/enemies/beach/drowned_mariner_v1.glb ^
        --name drowned_mariner_v1 ^
        --voxels-tall 84 ^
        --world-height 1.65
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
import bmesh
import mathutils
from mathutils.bvhtree import BVHTree

import common as C
from hero_v6.render_engine import setup_dark_studio_scene, render_view
from meadow_neon_v2.animals.render_animals import draw_text_centered


def _parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True, help="Path to input .glb/.gltf/.obj mesh")
    p.add_argument("--name", default="voxel_enemy", help="Output base name")
    p.add_argument("--out", default=os.path.join(_REPO_ROOT, "build", "mockups", "beach", "option1_glb"))
    p.add_argument("--voxels-tall", type=int, default=84, help="Target discrete voxel height (75-95 matches concept art)")
    p.add_argument("--world-height", type=float, default=1.65, help="Target world height in meters/units")
    p.add_argument("--bevel", type=float, default=0.08, help="Micro-bevel fraction of voxel size (0 to disable)")
    p.add_argument("--rot-z", type=float, default=0.0, help="Extra Z rotation in degrees to align front to -Y")
    p.add_argument("--samples", type=int, default=24)
    return p.parse_args(argv)


def _import_and_normalize(path: str, world_height: float, rot_z_deg: float) -> bpy.types.Object:
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        raise ValueError(f"Unsupported mesh format: {ext}")

    meshes = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes imported from {path}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    if abs(rot_z_deg) > 1e-3:
        obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # Normalize height to world_height, center X/Y at 0, ground Z=0
    verts_w = [obj.matrix_world @ v.co for v in obj.data.vertices]
    xs = [v.x for v in verts_w]
    ys = [v.y for v in verts_w]
    zs = [v.z for v in verts_w]
    cur_h = max(zs) - min(zs)
    scale = world_height / max(cur_h, 1e-5)
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    zmin = min(zs)

    for v in obj.data.vertices:
        v.co.x = (v.co.x - cx) * scale
        v.co.y = (v.co.y - cy) * scale
        v.co.z = (v.co.z - zmin) * scale
    obj.data.update()
    return obj


def _extract_source_albedo_sampler(src_obj: bpy.types.Object):
    """Build a fast UV -> linear RGBA sampler from the source mesh's material texture (or base color)."""
    mat = src_obj.data.materials[0] if src_obj.data.materials else None
    img_arr = None
    fallback = np.array([0.25, 0.28, 0.30, 1.0], dtype=np.float32)

    if mat and mat.node_tree:
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image is not None:
                img = node.image
                w, h = img.size
                if w > 0 and h > 0:
                    img_arr = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
                    break
            elif node.type == "BSDF_PRINCIPLED":
                c = node.inputs["Base Color"].default_value
                fallback = np.array([c[0], c[1], c[2], 1.0], dtype=np.float32)

    uv_layer = src_obj.data.uv_layers.active
    mesh = src_obj.data
    mesh.calc_loop_triangles()
    tris = mesh.loop_triangles

    def sample(tri_idx: int, bary: tuple[float, float, float]) -> tuple[float, float, float, float]:
        if img_arr is None or uv_layer is None or tri_idx < 0 or tri_idx >= len(tris):
            return tuple(float(v) for v in fallback)
        tri = tris[tri_idx]
        uv0 = uv_layer.data[tri.loops[0]].uv
        uv1 = uv_layer.data[tri.loops[1]].uv
        uv2 = uv_layer.data[tri.loops[2]].uv
        u = (uv0.x * bary[0] + uv1.x * bary[1] + uv2.x * bary[2]) % 1.0
        v = (uv0.y * bary[0] + uv1.y * bary[1] + uv2.y * bary[2]) % 1.0
        h, w = img_arr.shape[:2]
        px = min(w - 1, max(0, int(u * w)))
        py = min(h - 1, max(0, int(v * h)))
        c = img_arr[py, px]
        # Convert sRGB image pixels to linear for Cycles Color Attribute
        rgb = np.where(c[:3] <= 0.04045, c[:3] / 12.92, ((c[:3] + 0.055) / 1.055) ** 2.4)
        return (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)

    return sample


def voxelize_mesh_with_colors(src_obj: bpy.types.Object, voxels_tall: int, world_height: float, bevel_frac: float) -> bpy.types.Object:
    """Convert source mesh into crisp discrete cubic voxels with transferred albedo & micro-bevel."""
    vox_size = world_height / float(voxels_tall)
    sampler = _extract_source_albedo_sampler(src_obj)

    # Build BVH on source triangles for fast inside/surface queries & exact color lookup
    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(src_obj, deps)
    src_mesh = src_obj.data
    src_mesh.calc_loop_triangles()

    # Duplicate and apply BLOCKS remesh to get clean watertight cubic voxel geometry
    vox_obj = src_obj.copy()
    vox_obj.data = src_obj.data.copy()
    vox_obj.name = f"{src_obj.name}_Voxel"
    bpy.context.collection.objects.link(vox_obj)

    # Compute octree depth so block size ~= vox_size
    max_dim = max(vox_obj.dimensions.x, vox_obj.dimensions.y, vox_obj.dimensions.z)
    depth = max(4, min(9, int(round(math.log2(max(max_dim / vox_size, 2.0))))))

    mod = vox_obj.modifiers.new(name="BlocksRemesh", type="REMESH")
    mod.mode = "BLOCKS"
    mod.octree_depth = depth
    mod.scale = 0.99
    mod.use_remove_disconnected = False

    bpy.ops.object.select_all(action="DESELECT")
    vox_obj.select_set(True)
    bpy.context.view_layer.objects.active = vox_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

    # Transfer nearest-surface albedo from source mesh onto each voxel face
    vmesh = vox_obj.data
    if "Col" in vmesh.color_attributes:
        vmesh.color_attributes.remove(vmesh.color_attributes["Col"])
    col_attr = vmesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")

    for poly in vmesh.polygons:
        center = poly.center
        loc, _norm, tri_idx, _dist = bvh.find_nearest(center)
        if loc is not None and tri_idx is not None and tri_idx < len(src_mesh.loop_triangles):
            tri = src_mesh.loop_triangles[tri_idx]
            v0 = src_mesh.vertices[tri.vertices[0]].co
            v1 = src_mesh.vertices[tri.vertices[1]].co
            v2 = src_mesh.vertices[tri.vertices[2]].co
            bary = mathutils.geometry.barycentric_transform(loc, v0, v1, v2, mathutils.Vector((1, 0, 0)), mathutils.Vector((0, 1, 0)), mathutils.Vector((0, 0, 1)))
            rgba = sampler(tri_idx, (max(0.0, bary.x), max(0.0, bary.y), max(0.0, bary.z)))
        else:
            rgba = (0.2, 0.22, 0.25, 1.0)
        for li in poly.loop_indices:
            col_attr.data[li].color = rgba

    # Crisp micro-bevel so every voxel edge catches light like MagicaVoxel / concept sheets
    if bevel_frac > 0.0:
        actual_step = max_dim / float(2 ** depth)
        bev = vox_obj.modifiers.new(name="MicroBevel", type="BEVEL")
        bev.width = actual_step * bevel_frac
        bev.segments = 1
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(30.0)
        bpy.ops.object.modifier_apply(modifier=bev.name)

    # Build Cycles Principled BSDF with Ambient Occlusion crevice darkening
    mat = bpy.data.materials.new(name="GothicVoxelMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.35

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = vox_size * 5.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.28, 0.29, 0.34, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.85

    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(attr.outputs["Color"], mix.inputs[6])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    vox_obj.data.materials.clear()
    vox_obj.data.materials.append(mat)

    # Hide source mesh from render
    src_obj.hide_render = True
    src_obj.hide_viewport = True
    return vox_obj


def _add_studio_floor(z: float = 0.0):
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, z))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.is_shadow_catcher = True
    return floor


def main():
    args = _parse_args()
    os.makedirs(args.out, exist_ok=True)

    scene = setup_dark_studio_scene(samples=args.samples)
    if "KeySun" in bpy.data.lights:
        bpy.data.lights["KeySun"].energy = 3.8
        bpy.data.lights["KeySun"].color = (1.0, 0.92, 0.82)
        bpy.data.lights["KeySun"].angle = math.radians(8.0)
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 0.85
        bpy.data.lights["FillSun"].color = (0.60, 0.76, 0.96)
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 2.0
        bpy.data.lights["RimSun"].color = (0.72, 0.95, 1.0)

    src_obj = _import_and_normalize(args.glb, args.world_height, args.rot_z)
    vox_obj = voxelize_mesh_with_colors(src_obj, args.voxels_tall, args.world_height, args.bevel)
    _add_studio_floor(0.0)

    p_f = os.path.join(args.out, f"{args.name}_front34.png")
    p_b = os.path.join(args.out, f"{args.name}_back34.png")
    r, az, el = 6.5, math.radians(34.0), math.radians(16.0)
    z_tgt = args.world_height * 0.52
    cam_34 = (-r * math.cos(el) * math.sin(az), -r * math.cos(el) * math.cos(az), z_tgt + r * math.sin(el))

    vox_obj.rotation_mode = "XYZ"
    vox_obj.rotation_euler = (0.0, 0.0, 0.0)
    render_view(scene, p_f, cam_34, (0.0, 0.0, z_tgt), res=(512, 512), ortho_scale=args.world_height * 1.28)
    vox_obj.rotation_euler = (0.0, 0.0, math.radians(175.0))
    render_view(scene, p_b, cam_34, (0.0, 0.0, z_tgt), res=(512, 512), ortho_scale=args.world_height * 1.28)

    # Save blend file for easy rigging/export later
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out, f"{args.name}_voxelized.blend"))
    print(f"[voxelize_glb] DONE -> {p_f} & {p_b}")


if __name__ == "__main__":
    main()
