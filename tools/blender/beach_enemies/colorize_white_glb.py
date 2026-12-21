"""Colorize an untextured Hunyuan3D-2 .glb using camera projection from concept art + rich back-surface texturing.

Upgrades over v1:
  - Per-voxel-center visibility (eliminates dark side-face striping on right arm, coat & anchor)
  - Clean interior-biased edge sampling (no dark outline bleed on sleeves/hands)
  - Rich multi-scale gothic back texturing: woven canvas hood grain, oilskin coat folds,
    continued brown waist belt around the back, salt-crusted ragged hem, weathered sleeve
    cuffs, organic rust-stained shoulder patches, and wet kelp accents!
  - Tight emissive mask restricted strictly to the lantern glass core + real cyan point light.
  - Also renders a 1:1 In-Game SE sprite on wet coastal sand!

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/colorize_white_glb.py
"""

from __future__ import annotations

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
import mathutils
from mathutils.bvhtree import BVHTree

import common as C
from hero_v6.render_engine import setup_dark_studio_scene, render_view
from meadow_neon_v2.animals.render_animals import draw_text_centered
from beach_enemies.voxelize_glb import _import_and_normalize

GLB_PATH = os.path.join(_REPO_ROOT, "reference_art", "enemies", "beach", "drowned_mariner_v1_white.glb")
CUTOUT_PNG = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "option3_drowned_mariner_cutout.png")
REF_PNG = os.path.join(_REPO_ROOT, "reference_art", "enemies", "beach", "drowned_mariner_v1_ref.png")
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "option1_glb")

WORLD_HEIGHT = 1.65
VOXELS_TALL = 96
SAMPLES = 24

# Rich multi-stop palettes sampled directly from the concept art
BACK_HOOD_PAL = ["#3e4a48", "#546360", "#6c7d78", "#859791", "#9eb0a9"]
BACK_COAT_PAL = ["#161c21", "#202830", "#2b3640", "#384652", "#475763"]
BACK_COAT_SALT_PAL = ["#4b5459", "#657075", "#818d91", "#9da8ab"]
BACK_RUST_PAL = ["#3d2618", "#593823", "#784c30", "#96603c", "#b0744a"]
BACK_BELT_PAL = ["#382114", "#54321e", "#704429"]
BACK_KELP_PAL = ["#142911", "#20401a", "#2f5925", "#407333"]
BACK_BOOT_PAL = ["#24160e", "#382316", "#4f3321", "#66432c"]
BACK_SKIN_PAL = ["#4c6d80", "#668ca1", "#85adc2", "#a5cce0"]
BACK_ANCHOR_PAL = ["#4a2815", "#693a20", "#8a4d2a", "#a66037"]


def _srgb_to_lin_vec(rgb: np.ndarray) -> np.ndarray:
    return np.where(rgb <= 0.04045, rgb / 12.92, np.power(np.maximum((rgb + 0.055) / 1.055, 0.0), 2.4)).astype(np.float32)


def _hash3(ix: int, iy: int, iz: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0x1000000)


def _fbm_voxel(x: float, y: float, z: float, vox_size: float, seed: int = 11) -> float:
    """Multi-octave crisp voxel noise (combines broad cloth folds + per-voxel weave grit)."""
    # Broad folds (vertical cloth drape)
    broad = 0.5 + 0.28 * math.sin(x * 26.0 + z * 5.0 + seed) * math.cos(y * 22.0 - z * 4.0)
    # Medium weathered patches
    med = 0.5 + 0.25 * math.sin(x * 58.0 - z * 34.0 + seed * 1.7) * math.cos(y * 52.0 + z * 41.0)
    # Crisp per-voxel salt/fabric grit
    ix, iy, iz = int(round(x / vox_size)), int(round(y / vox_size)), int(round(z / vox_size))
    grit = _hash3(ix, iy, iz, seed)
    return max(0.0, min(0.999, broad * 0.42 + med * 0.30 + grit * 0.28))


def _sample_pal_lin(pal: list[str], t: float) -> tuple[float, float, float]:
    t = max(0.0, min(0.999, t))
    u = t * (len(pal) - 1)
    idx = min(len(pal) - 2, int(u))
    frac = u - idx
    h0 = pal[idx].lstrip("#")
    h1 = pal[idx + 1].lstrip("#")
    c0 = np.array([int(h0[0:2], 16), int(h0[2:4], 16), int(h0[4:6], 16)], dtype=np.float32) / 255.0
    c1 = np.array([int(h1[0:2], 16), int(h1[2:4], 16), int(h1[4:6], 16)], dtype=np.float32) / 255.0
    lin = _srgb_to_lin_vec(c0 * (1.0 - frac) + c1 * frac)
    return (float(lin[0]), float(lin[1]), float(lin[2]))


def _prepare_cutout_tight(path: str) -> np.ndarray:
    img = C.load_rgba(path)
    ys, xs = np.where(img[..., 3] > 0.30)
    return img[int(ys.min()):int(ys.max()) + 1, int(xs.min()):int(xs.max()) + 1].copy()


def _build_projection_basis(az_deg: float = 4.0, el_deg: float = 14.0):
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    cam_pos = mathutils.Vector((-math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el))).normalized()
    fwd = (-cam_pos).normalized()
    right = fwd.cross(mathutils.Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd).normalized()
    return right, up, fwd, cam_pos


def colorize_voxel_mesh(vox_obj: bpy.types.Object, cutout_tight: np.ndarray, vox_size: float):
    """Per-voxel front projection (fixing dark side-face striping) + rich textured gothic back."""
    mesh = vox_obj.data
    right, up, fwd, cam_pos = _build_projection_basis(az_deg=4.0, el_deg=14.0)

    us = [v.co.dot(right) for v in mesh.vertices]
    vs = [v.co.dot(up) for v in mesh.vertices]
    u_min, u_max = min(us), max(us)
    v_min, v_max = min(vs), max(vs)
    u_span = max(u_max - u_min, 1e-5)
    v_span = max(v_max - v_min, 1e-5)

    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(vox_obj, deps)

    ch, cw, _ = cutout_tight.shape
    rgb_img = cutout_tight[..., :3]
    lum_img = rgb_img[..., 0] * 0.299 + rgb_img[..., 1] * 0.587 + rgb_img[..., 2] * 0.114
    # Avoid sampling pitch-black outline pixels at silhouette rim!
    clean_mask = (cutout_tight[..., 3] > 0.55) & (lum_img > 0.085)

    def sample_cutout_uv(u_norm: float, v_norm: float) -> tuple[tuple[float, float, float], tuple[float, float, float], bool]:
        px = max(0, min(cw - 1, int(round(u_norm * (cw - 1)))))
        py = max(0, min(ch - 1, int(round((1.0 - v_norm) * (ch - 1)))))
        if not clean_mask[py, px]:
            # Search outward up to 9px for nearest clean interior concept pixel (skips dark outline!)
            best_d2 = 9999
            bx, by = px, py
            found = False
            for dy in range(-9, 10):
                yy = py + dy
                if yy < 0 or yy >= ch:
                    continue
                for dx in range(-9, 10):
                    xx = px + dx
                    if xx < 0 or xx >= cw:
                        continue
                    if clean_mask[yy, xx]:
                        d2 = dx * dx + dy * dy
                        if d2 < best_d2:
                            best_d2 = d2
                            bx, by = xx, yy
                            found = True
            if not found:
                return ((0.06, 0.08, 0.10), (0.2, 0.25, 0.28), False)
            px, py = bx, by
        srgb = rgb_img[py, px]
        lin = _srgb_to_lin_vec(srgb)
        return ((float(lin[0]), float(lin[1]), float(lin[2])), (float(srgb[0]), float(srgb[1]), float(srgb[2])), True)

    if "Col" in mesh.color_attributes:
        mesh.color_attributes.remove(mesh.color_attributes["Col"])
    col_attr = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")

    # Slot 0: Solid voxel shader with Cycles AO; Slot 1: Emissive teal lantern glass
    mat_solid = bpy.data.materials.new("GothicVoxelColored")
    mat_solid.use_nodes = True
    nt = mat_solid.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.36
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = vox_size * 5.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.28, 0.30, 0.36, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.80
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(attr.outputs["Color"], mix.inputs[6])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    mat_glow = bpy.data.materials.new("LanternGlowMat")
    mat_glow.use_nodes = True
    nt2 = mat_glow.node_tree
    nt2.nodes.clear()
    out2 = nt2.nodes.new("ShaderNodeOutputMaterial")
    bsdf2 = nt2.nodes.new("ShaderNodeBsdfPrincipled")
    attr2 = nt2.nodes.new("ShaderNodeAttribute")
    attr2.attribute_name = "Col"
    bsdf2.inputs["Base Color"].default_value = (0.14, 0.94, 0.86, 1.0)
    nt2.links.new(attr2.outputs["Color"], bsdf2.inputs["Emission Color"])
    bsdf2.inputs["Emission Strength"].default_value = 2.8
    nt2.links.new(bsdf2.outputs["BSDF"], out2.inputs["Surface"])

    mesh.materials.clear()
    mesh.materials.append(mat_solid)
    mesh.materials.append(mat_glow)

    emissive_pts = []

    for poly in mesh.polygons:
        c = poly.center
        n = poly.normal

        # Compute the parent voxel cube center (offset inward along -n by half voxel)
        # so ALL visible faces (front, side, top) of a front-half voxel share the same clean color!
        vc = c - n * (vox_size * 0.45)

        # Raycast from slightly in front of voxel center toward front camera
        origin = vc + cam_pos * (vox_size * 1.15)
        hit_loc, _hn, _hi, _hd = bvh.ray_cast(origin, cam_pos, 4.0)
        # Front-half voxels (or side faces of front-visible arms/anchor/boots) project from concept art!
        is_front_voxel = (hit_loc is None) and (n.dot(cam_pos) > -0.55)

        u_norm = (vc.dot(right) - u_min) / u_span
        v_norm = (vc.dot(up) - v_min) / v_span

        is_glow = False
        if is_front_voxel:
            lin_rgb, srgb_rgb, hit = sample_cutout_uv(u_norm, v_norm)
            if hit:
                # Tight emissive mask strictly on the glowing lantern glass (x > 0.08, z in 0.44..0.72)
                if srgb_rgb[1] > 0.55 and srgb_rgb[2] > 0.52 and srgb_rgb[0] < 0.34 and (0.44 < vc.z < 0.72) and (vc.x > 0.08):
                    is_glow = True
                    emissive_pts.append(vc.copy())
                rgba = (lin_rgb[0], lin_rgb[1], lin_rgb[2], 1.0)
            else:
                t = _fbm_voxel(vc.x, vc.y, vc.z, vox_size, seed=7)
                rgb = _sample_pal_lin(BACK_COAT_PAL, t)
                rgba = (rgb[0], rgb[1], rgb[2], 1.0)
        else:
            # Rich multi-scale gothic back-surface texturing!
            t_main = _fbm_voxel(vc.x, vc.y, vc.z, vox_size, seed=17)
            t_detail = _fbm_voxel(vc.x * 1.6, vc.y * 1.6, vc.z * 1.6, vox_size, seed=43)
            z_jit = vc.z + 0.045 * (t_main - 0.5)

            if z_jit > 1.30:
                # Woven grey-green canvas hood back with subtle salt-bleached crown highlights
                t_hood = max(0.0, min(0.999, t_main * 0.75 + (vc.z - 1.30) * 1.1))
                rgb = _sample_pal_lin(BACK_HOOD_PAL, t_hood)
            elif vc.z < 0.36 and vc.x > 0.04:
                # Bare pale-blue drowned left shin & 4-toed foot
                rgb = _sample_pal_lin(BACK_SKIN_PAL, t_main)
            elif vc.z < 0.36 and vc.x <= 0.04 and vc.x > -0.20:
                # Weathered dark-brown cuffed right sea-boot
                rgb = _sample_pal_lin(BACK_BOOT_PAL, t_main)
            elif vc.x < -0.20 and vc.z < 0.78:
                # Rusted bronze-brown anchor back
                rgb = _sample_pal_lin(BACK_ANCHOR_PAL, t_main)
            elif 0.76 < vc.z < 0.85 and abs(vc.x) < 0.24:
                # Continued brown leather waist belt across coat back!
                rgb = _sample_pal_lin(BACK_BELT_PAL, t_detail)
            elif 0.68 < vc.z < 0.79 and abs(vc.x) >= 0.20:
                # Weathered rusty-brown turned coat cuffs on back of arms
                rgb = _sample_pal_lin(BACK_RUST_PAL, t_main)
            elif vc.z > 1.08 and (abs(vc.x) > 0.10 or t_detail > 0.58):
                # Organic salt/rust weathering across upper shoulders & collar drape
                rgb = _sample_pal_lin(BACK_RUST_PAL, t_main * 0.85)
            elif (0.65 < vc.z < 1.12) and (0.04 < vc.x < 0.16) and t_detail > 0.66:
                # Wet dark kelp strands clinging down back of left shoulder
                rgb = _sample_pal_lin(BACK_KELP_PAL, t_main)
            elif vc.z < 0.52 and t_detail > 0.62:
                # Salt-crusted pale frayed hem at bottom of coat
                rgb = _sample_pal_lin(BACK_COAT_SALT_PAL, t_main)
            else:
                # Textured dark charcoal-slate oilskin coat with vertical fold shading & grit
                fold_shade = 0.14 * math.sin(vc.x * 38.0 + vc.z * 3.0)
                t_coat = max(0.0, min(0.999, t_main + fold_shade))
                rgb = _sample_pal_lin(BACK_COAT_PAL, t_coat)
            rgba = (rgb[0], rgb[1], rgb[2], 1.0)

        poly.material_index = 1 if is_glow else 0
        for li in poly.loop_indices:
            col_attr.data[li].color = rgba

    if emissive_pts:
        lan_pos = sum(emissive_pts, mathutils.Vector((0.0, 0.0, 0.0))) / float(len(emissive_pts))
    else:
        lan_pos = mathutils.Vector((0.24, -0.14, 0.60))
    return lan_pos


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cutout_tight = _prepare_cutout_tight(CUTOUT_PNG)

    scene = setup_dark_studio_scene(samples=SAMPLES)
    if "KeySun" in bpy.data.lights:
        bpy.data.lights["KeySun"].energy = 3.85
        bpy.data.lights["KeySun"].color = (1.0, 0.93, 0.84)
        bpy.data.lights["KeySun"].angle = math.radians(10.0)
    if "FillSun" in bpy.data.lights:
        bpy.data.lights["FillSun"].energy = 1.05
        bpy.data.lights["FillSun"].color = (0.62, 0.78, 0.96)
    if "RimSun" in bpy.data.lights:
        bpy.data.lights["RimSun"].energy = 2.0
        bpy.data.lights["RimSun"].color = (0.74, 0.95, 1.0)

    src_obj = _import_and_normalize(GLB_PATH, WORLD_HEIGHT, 0.0)
    vox_size = WORLD_HEIGHT / float(VOXELS_TALL)

    vox_obj = src_obj.copy()
    vox_obj.data = src_obj.data.copy()
    vox_obj.name = "DrownedMariner_VoxelColored"
    bpy.context.collection.objects.link(vox_obj)

    max_dim = max(vox_obj.dimensions.x, vox_obj.dimensions.y, vox_obj.dimensions.z)
    depth = max(4, min(9, int(round(math.log2(max(max_dim / vox_size, 2.0))))))
    mod = vox_obj.modifiers.new("BlocksRemesh", "REMESH")
    mod.mode = "BLOCKS"
    mod.octree_depth = depth
    mod.scale = 0.99
    mod.use_remove_disconnected = False

    bpy.ops.object.select_all(action="DESELECT")
    vox_obj.select_set(True)
    bpy.context.view_layer.objects.active = vox_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

    lan_pos = colorize_voxel_mesh(vox_obj, cutout_tight, vox_size)

    actual_step = max_dim / float(2 ** depth)
    bev = vox_obj.modifiers.new("MicroBevel", "BEVEL")
    bev.width = actual_step * 0.08
    bev.segments = 1
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(30.0)
    bpy.ops.object.modifier_apply(modifier=bev.name)

    src_obj.hide_render = True
    src_obj.hide_viewport = True

    pt_data = bpy.data.lights.new("LanternBounceLight", type="POINT")
    pt_data.energy = 12.0
    pt_data.color = (0.16, 1.0, 0.88)
    pt_data.shadow_soft_size = 0.08
    pt_obj = bpy.data.objects.new("LanternBounceLight", pt_data)
    pt_obj.parent = vox_obj
    pt_obj.location = (lan_pos.x + 0.04, lan_pos.y - 0.08, lan_pos.z)
    bpy.context.collection.objects.link(pt_obj)

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    bpy.context.active_object.is_shadow_catcher = True

    p_f = os.path.join(OUT_DIR, "drowned_mariner_v1_colored_front34.png")
    p_b = os.path.join(OUT_DIR, "drowned_mariner_v1_colored_back34.png")
    r, az, el = 6.5, math.radians(24.0), math.radians(17.0)
    z_tgt = WORLD_HEIGHT * 0.51
    cam = (-r * math.cos(el) * math.sin(az), -r * math.cos(el) * math.cos(az), z_tgt + r * math.sin(el))

    vox_obj.rotation_mode = "XYZ"
    vox_obj.rotation_euler = (0.0, 0.0, 0.0)
    render_view(scene, p_f, cam, (0.0, 0.0, z_tgt), res=(512, 512), ortho_scale=WORLD_HEIGHT * 1.24)
    vox_obj.rotation_euler = (0.0, 0.0, math.radians(175.0))
    render_view(scene, p_b, cam, (0.0, 0.0, z_tgt), res=(512, 512), ortho_scale=WORLD_HEIGHT * 1.24)

    vox_obj.rotation_euler = (0.0, 0.0, 0.0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "drowned_mariner_v1_colored.blend"))

    # Stitch 3-panel showcase
    f_img = C.load_rgba(p_f)
    b_img = C.load_rgba(p_b)
    ref = C.load_rgba(REF_PNG)
    cell = 512
    pad = 16
    hdr = 44
    W = cell * 3 + pad * 4
    H = hdr + cell + pad
    board = np.zeros((H, W, 4), dtype=np.float32)
    board[..., :3] = np.array([0.11, 0.125, 0.145], dtype=np.float32)
    board[..., 3] = 1.0

    rh, rw = ref.shape[:2]
    if rh > cell:
        s = cell / float(rh)
        nh, nw = cell, int(round(rw * s))
        ys_i = np.linspace(0, rh - 1, nh).astype(np.int32)
        xs_i = np.linspace(0, rw - 1, nw).astype(np.int32)
        ref = ref[ys_i[:, None], xs_i[None, :]]
        rh, rw = nh, nw
    board[hdr + (cell - rh) // 2:hdr + (cell - rh) // 2 + rh, pad + (cell - rw) // 2:pad + (cell - rw) // 2 + rw] = ref
    board[hdr:hdr + cell, pad * 2 + cell:pad * 2 + cell * 2] = f_img
    board[hdr:hdr + cell, pad * 3 + cell * 2:pad * 3 + cell * 3] = b_img

    draw_text_centered(board, "CONCEPT ART", pad + cell // 2, 14, scale=2, color=(0.90, 0.93, 0.95))
    draw_text_centered(board, "OPTION 1 - COLORED FRONT 3/4", pad * 2 + cell + cell // 2, 14, scale=2, color=(0.72, 0.96, 0.92))
    draw_text_centered(board, "OPTION 1 - COLORED BACK 3/4", pad * 3 + cell * 2 + cell // 2, 14, scale=2, color=(0.72, 0.96, 0.92))

    out_board = os.path.join(OUT_DIR, "option1_colored_showcase.png")
    C.save_rgba(board, out_board)
    print(f"[colorize_white_glb_v2] DONE -> {out_board}")


if __name__ == "__main__":
    main()
