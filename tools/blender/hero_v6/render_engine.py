"""IdleRealm Hero V6 — Fast Culled-Quad Blender Mesh Builder & Dark Studio Renderer.

Canonical Coordinate Contract:
    - Scale: 1.0 unit = 1 voxel (target_height = 300 voxels -> target_world_height = 1.65u)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera
    - +Z: up (Z = 0 floor sole to Z = 300 top hair spike)

Requires Blender 5.x (`bpy`, `mathutils`) and NumPy.
"""

from __future__ import annotations

import json
import math
import os
import sys
import numpy as np

from .sdf_core import (
    TARGET_HEIGHT,
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_STEEL,
    MAT_GOLD,
    MAT_EMISSIVE,
    VoxelCanvas,
    hex_to_lin,
)

# -----------------------------------------------------------------------------
# Exact 1:1:1 Cubic Voxel Face Definitions (counter-clockwise outward winding)
# -----------------------------------------------------------------------------

_FACE_DEFS = [
    (( 1,  0,  0), (( 0.5, -0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5,  0.5,  0.5), ( 0.5, -0.5,  0.5))),
    ((-1,  0,  0), ((-0.5, -0.5, -0.5), (-0.5, -0.5,  0.5), (-0.5,  0.5,  0.5), (-0.5,  0.5, -0.5))),
    (( 0,  1,  0), ((-0.5,  0.5, -0.5), (-0.5,  0.5,  0.5), ( 0.5,  0.5,  0.5), ( 0.5,  0.5, -0.5))),
    (( 0, -1,  0), ((-0.5, -0.5, -0.5), ( 0.5, -0.5, -0.5), ( 0.5, -0.5,  0.5), (-0.5, -0.5,  0.5))),
    (( 0,  0,  1), ((-0.5, -0.5,  0.5), ( 0.5, -0.5,  0.5), ( 0.5,  0.5,  0.5), (-0.5,  0.5,  0.5))),
    (( 0,  0, -1), ((-0.5, -0.5, -0.5), (-0.5,  0.5, -0.5), ( 0.5,  0.5, -0.5), ( 0.5, -0.5, -0.5))),
]

# Tuned per-material Principled BSDF definitions for stylized JRPG voxel rendering
_MAT_SPECS = {
    MAT_SKIN: {
        "name": "HeroV6_Skin",
        "roughness": 0.58,
        "metallic": 0.0,
        "specular": 0.38,
        "sss_weight": 0.16,
        "sss_scale": 0.010,
        "sss_radius": (1.0, 0.48, 0.28),
    },
    MAT_HAIR: {
        "name": "HeroV6_Hair",
        "roughness": 0.58,
        "metallic": 0.0,
        "specular": 0.55,
        "coat_weight": 0.10,
        "coat_roughness": 0.35,
    },
    MAT_EYE: {
        "name": "HeroV6_Eye",
        "roughness": 0.15,
        "metallic": 0.0,
        "specular": 0.65,
        "coat_weight": 0.35,
        "coat_roughness": 0.08,
    },
    MAT_CLOTH: {
        "name": "HeroV6_Cloth",
        "roughness": 0.85,
        "metallic": 0.0,
        "specular": 0.25,
    },
    MAT_LEATHER: {
        "name": "HeroV6_Leather",
        "roughness": 0.60,
        "metallic": 0.0,
        "specular": 0.42,
    },
    MAT_STEEL: {
        "name": "HeroV6_Steel",
        "roughness": 0.25,
        "metallic": 0.88,
        "specular": 0.55,
    },
    MAT_GOLD: {
        "name": "HeroV6_Gold",
        "roughness": 0.28,
        "metallic": 0.90,
        "specular": 0.55,
    },
    MAT_EMISSIVE: {
        "name": "HeroV6_Emissive",
        "roughness": 0.20,
        "metallic": 0.0,
        "emission_strength": 3.0,
    },
}


def _blender_tools_dir() -> str:
    """Return `tools/blender/` directory so `common` and `render_characters` can be imported cleanly."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ensure_blender_tools_on_path():
    d = _blender_tools_dir()
    if d not in sys.path:
        sys.path.insert(0, d)


# -----------------------------------------------------------------------------
# Fast Culled-Quad Blender Mesh Builder (1:1:1 Cubic Voxels via foreach_set)
# -----------------------------------------------------------------------------

def _make_voxel_material(spec: dict):
    import bpy

    mat = bpy.data.materials.new(spec["name"])
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    attr_n = nt.nodes.new("ShaderNodeAttribute")
    attr_n.attribute_name = "Col"

    nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = spec.get("roughness", 0.6)
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)

    if "specular" in spec and "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec["specular"]

    sss_w = spec.get("sss_weight", 0.0)
    if sss_w > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss_w
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = spec.get("sss_scale", 0.006)
        if "sss_radius" in spec and "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = spec["sss_radius"]

    if "coat_weight" in spec and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = spec["coat_weight"]
        if "coat_roughness" in spec and "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = spec["coat_roughness"]

    em_strength = spec.get("emission_strength", 0.0)
    if em_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            nt.links.new(attr_n.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = em_strength

    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    return mat


def build_blender_mesh(
    canvas: VoxelCanvas,
    target_world_height: float = 1.65,
    canonical_height: int | None = 300,
):
    """Build culled-quad 1:1:1 cubic voxel Blender meshes grouped by material ID.

    Grounds the bottom face of the lowest occupied voxel strictly at Z = 0.0 and
    scales uniformly using `canonical_height` (default 300 voxels -> 1.65u) so
    equipping lower caps or taller helmets never rescales the character's body.

    Returns
    -------
    (root, objs, vox_size, total_faces)
    """
    import bpy

    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    gx0, gy0, _gz0 = canvas.origin

    height_v, k_min, _k_max = canvas.height_voxels()
    ref_h = canonical_height if (canonical_height is not None and canonical_height > 0) else max(height_v, 1)
    vox_size = float(target_world_height) / ref_h
    vs32 = np.float32(vox_size)

    root = bpy.data.objects.new("HeroV6_Root", None)
    bpy.context.scene.collection.objects.link(root)

    if height_v == 0:
        return root, [], vox_size, 0

    # Any occupied voxel without an explicit material ID falls back safely to MAT_SKIN
    eff_mats = np.where(occ & (mats == 0), np.uint8(MAT_SKIN), mats)

    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    objs = []
    total_faces = 0

    for mat_id, spec in _MAT_SPECS.items():
        mat_mask = occ & (eff_mats == mat_id)
        if not np.any(mat_mask):
            continue

        verts_list = []
        cols_list = []
        n_quads = 0

        for (dx, dy, dz), corners in _FACE_DEFS:
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if not np.any(vis):
                continue

            ii, jj, kk = np.where(vis)
            m = len(ii)

            cx = (ii.astype(np.float32) + np.float32(gx0)) * vs32
            cy = (jj.astype(np.float32) + np.float32(gy0)) * vs32
            cz = (kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)) * vs32
            centers = np.stack([cx, cy, cz], axis=1)

            c_arr = np.array(corners, dtype=np.float32) * vs32 * np.float32(float(os.environ.get('MESH_INFLATE', '1.0')))  # >1 closes hairline cracks
            quad_v = (centers[:, None, :] + c_arr[None, :, :]).reshape(-1, 3)
            verts_list.append(quad_v)

            col_rgb = rgb[ii, jj, kk]
            rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            quad_c = np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4)
            cols_list.append(quad_c)
            n_quads += m

        if n_quads == 0:
            continue

        all_verts = np.ascontiguousarray(np.concatenate(verts_list, axis=0), dtype=np.float32)
        all_cols = np.ascontiguousarray(np.concatenate(cols_list, axis=0), dtype=np.float32)
        total_faces += n_quads

        mesh = bpy.data.meshes.new(spec["name"] + "_Mesh")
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

        mat = _make_voxel_material(spec)
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(spec["name"], mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = root
        objs.append(obj)

    return root, objs, vox_size, total_faces


# -----------------------------------------------------------------------------
# Dark Charcoal Studio Scene & 3-Point Stylized Lighting
# -----------------------------------------------------------------------------

def _add_sun(scene, name: str, energy: float, color, angle_deg: float, ray_dir):
    """Create a Cycles SUN light whose rays travel along `ray_dir`."""
    import bpy
    import mathutils

    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    v = mathutils.Vector(ray_dir).normalized()
    lo.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lo)
    return lo


def setup_dark_studio_scene(samples: int = 24):
    """Set up seamless dark charcoal (#28282b) studio backdrop, contact-shadow floor, and 3-point rig.

    Canonical orientation assumed: -Y = front facing camera, +X = viewer's right, +Z = up.
    """
    import bpy

    _ensure_blender_tools_on_path()
    import common as C

    scene = C.reset()
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.render.film_transparent = False
    scene.render.filter_size = 1.0

    # AgX color management with safe look fallback
    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            scene.view_settings.look = look_name
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0

    # World: Light-Path split so camera sees seamless #28282b dark charcoal while
    # diffuse/glossy rays receive soft neutral dark-warm ambient (strength=0.48).
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")

    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs["Color"].default_value = (0.34, 0.33, 0.34, 1.0)
    bg_amb.inputs["Strength"].default_value = 0.48

    c_studio = hex_to_lin("#28282b")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (float(c_studio[0]), float(c_studio[1]), float(c_studio[2]), 1.0)
    # Compensate for AgX Medium High Contrast dark toe so rendered backdrop lands squarely on #28282b
    bg_cam.inputs["Strength"].default_value = 1.85

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_amb.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_w.inputs["Surface"])

    # Matte dark charcoal floor at Z = 0.0 catching soft grounded contact shadow seamlessly
    # visible_shadow = False prevents the floor plane from occluding the upward BounceSun
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "DarkStudioFloor"
    floor.is_shadow_catcher = True
    floor.visible_shadow = False

    fmat = bpy.data.materials.new("DarkStudioFloorMat")
    fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes["Principled BSDF"]
    fbsdf.inputs["Base Color"].default_value = (float(c_studio[0]), float(c_studio[1]), float(c_studio[2]), 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.95
    if "Specular IOR Level" in fbsdf.inputs:
        fbsdf.inputs["Specular IOR Level"].default_value = 0.05
    floor.data.materials.append(fmat)

    # Ultra-soft stylized 4-point studio rig (eliminates 1-voxel stairstep micro-shadowing!)
    # -Y = front, +X = viewer's right, +Z = up
    # 1. Wide Soft Warm Key Sun from upper-front-left (-X, -Y, +Z) -> travels toward (+X, +Y, -Z)
    _add_sun(scene, "KeySun", energy=2.55, color=(1.0, 0.96, 0.91), angle_deg=42.0, ray_dir=(0.52, 0.56, -0.64))
    # 2. Broad Warm-Neutral Fill Sun from front-right (+X, -Y, +Z) -> travels toward (-X, +Y, -Z)
    _add_sun(scene, "FillSun", energy=1.15, color=(0.95, 0.94, 0.96), angle_deg=65.0, ray_dir=(-0.62, 0.52, -0.45))
    # 3. Upward Warm-Bounce Sun to softly kiss downward-facing 1-voxel risers on cheeks/jaw/pecs
    _add_sun(scene, "BounceSun", energy=0.35, color=(1.0, 0.88, 0.78), angle_deg=78.0, ray_dir=(0.15, 0.65, 0.74))
    # 4. Crisp Back-Right Rim Sun from back-right (+X, +Y, +Z) -> travels toward (-X, -Y, -Z)
    _add_sun(scene, "RimSun", energy=0.80, color=(1.0, 0.95, 0.88), angle_deg=28.0, ray_dir=(-0.46, -0.78, -0.42))

    return scene


# -----------------------------------------------------------------------------
# Camera Render Helper
# -----------------------------------------------------------------------------

def render_view(
    scene,
    out_path: str,
    cam_loc,
    target_loc,
    res=(560, 900),
    ortho_scale=None,
    lens: float = 85.0,
):
    """Render a single still view using a temporary camera aimed from cam_loc to target_loc."""
    import bpy
    import mathutils

    cam_data = bpy.data.cameras.new("HeroV6_Cam")
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = float(ortho_scale)
    else:
        cam_data.type = "PERSP"
        cam_data.lens = float(lens)
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0

    cam_obj = bpy.data.objects.new("HeroV6_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = mathutils.Vector(cam_loc)
    direction = mathutils.Vector(target_loc) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    scene.camera = cam_obj
    scene.render.resolution_x = int(res[0])
    scene.render.resolution_y = int(res[1])
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(cam_obj, do_unlink=True)
    bpy.data.cameras.remove(cam_data, do_unlink=True)


# -----------------------------------------------------------------------------
# In-Game IdleRealm 8-Direction Sprite Strip (Exact common.py ART_SCALE=2.0)
# -----------------------------------------------------------------------------

def render_ingame_8dirs(
    canvas: VoxelCanvas,
    out_dir: str,
    target_world_height: float = 1.65,
    samples: int = 24,
):
    """Render IdleRealm's exact ART_SCALE=2.0 8-direction sprite strip & SE 256px sprite."""
    import bpy

    _ensure_blender_tools_on_path()
    import common as C
    import render_characters as R

    scene = C.reset()
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True

    F = 256
    cam = C.camera(F, F, base_from_bottom=44, ss=1)
    C.lights()
    if "Sun" in bpy.data.lights:
        bpy.data.lights["Sun"].angle = math.radians(34.0)

    root, _, _, _ = build_blender_mesh(canvas, target_world_height=target_world_height)
    yaws = R.row_yaws(cam)

    frames = []
    for row in range(8):
        # row_yaws assumes +Y-facing character; Hero V6 faces -Y, so add +pi!
        root.rotation_euler = (0.0, 0.0, yaws[row] + math.pi)
        tmp = os.path.join(out_dir, f"_v6_dir_{row}.png")
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        px = C.load_rgba(tmp)
        if row == 5:
            C.save_rgba(px, os.path.join(out_dir, "ingame_iso_se_256.png"))
        frames.append(px[54:230, 70:186])
        os.remove(tmp)

    pad = 8
    fh, fw = frames[0].shape[:2]
    strip = np.zeros((fh + pad * 2, 8 * fw + pad * 9, 4), dtype=np.float32)
    bg = np.array([0.14, 0.145, 0.16], dtype=np.float32)
    strip[..., :3] = bg
    strip[..., 3] = 1.0
    for i, fr in enumerate(frames):
        x0 = pad + i * (fw + pad)
        a = fr[..., 3:4]
        strip[pad:pad + fh, x0:x0 + fw, :3] = fr[..., :3] * a + bg * (1.0 - a)

    out_strip = os.path.join(out_dir, "ingame_8dir_strip.png")
    C.save_rgba(strip, out_strip)
    return out_strip, os.path.join(out_dir, "ingame_iso_se_256.png")


# -----------------------------------------------------------------------------
# Pure-NumPy Image Resize & Studio Mockup Board Montage
# -----------------------------------------------------------------------------

def _resize_bilinear(img: np.ndarray, new_h: int, new_w: int) -> np.ndarray:
    """Bilinear resize for (H, W, 4) float32 RGBA image."""
    h, w = img.shape[:2]
    if h == new_h and w == new_w:
        return img
    ys = np.linspace(0.0, h - 1, new_h, dtype=np.float32)
    xs = np.linspace(0.0, w - 1, new_w, dtype=np.float32)
    yi = np.floor(ys).astype(np.int32)
    xi = np.floor(xs).astype(np.int32)
    yi1 = np.minimum(yi + 1, h - 1)
    xi1 = np.minimum(xi + 1, w - 1)
    wy = (ys - yi)[:, None, None]
    wx = (xs - xi)[None, :, None]
    out = (
        img[yi][:, xi] * (1.0 - wy) * (1.0 - wx)
        + img[yi1][:, xi] * wy * (1.0 - wx)
        + img[yi][:, xi1] * (1.0 - wy) * wx
        + img[yi1][:, xi1] * wy * wx
    )
    return np.clip(out, 0.0, 1.0).astype(np.float32)


def build_mockup_board(out_dir: str, ref_crop_path: str | None = None) -> str | None:
    """Compose clean dark-charcoal studio montage `mockup_board.png`."""
    _ensure_blender_tools_on_path()
    import common as C

    top_paths = []
    if ref_crop_path and os.path.exists(ref_crop_path):
        top_paths.append(ref_crop_path)
    for fn in ("studio_34.png", "closeup_head.png", "ortho_front.png", "ortho_side.png"):
        p = os.path.join(out_dir, fn)
        if os.path.exists(p):
            top_paths.append(p)

    if not top_paths:
        return None

    target_h = 840
    top_imgs = []
    for p in top_paths:
        im = C.load_rgba(p)
        ih, iw = im.shape[:2]
        nw = max(1, int(round(iw * (target_h / ih))))
        top_imgs.append(_resize_bilinear(im, target_h, nw))

    pad = 16
    top_w = sum(im.shape[1] for im in top_imgs) + pad * (len(top_imgs) + 1)

    strip_path = os.path.join(out_dir, "ingame_8dir_strip.png")
    strip_im = None
    if os.path.exists(strip_path):
        raw_strip = C.load_rgba(strip_path)
        sh, sw = raw_strip.shape[:2]
        # Scale up to ~1.5x (or fit top_w - 2*pad) so in-game sprites read clearly
        avail_w = top_w - pad * 2
        scale = min(1.8, avail_w / max(sw, 1))
        strip_im = _resize_bilinear(raw_strip, max(1, int(round(sh * scale))), max(1, int(round(sw * scale))))

    total_w = max(top_w, (strip_im.shape[1] + pad * 2) if strip_im is not None else 0)
    total_h = target_h + pad * 2 + ((strip_im.shape[0] + pad) if strip_im is not None else 0)

    board = np.zeros((total_h, total_w, 4), dtype=np.float32)
    bg_col = np.array([0.105, 0.108, 0.120], dtype=np.float32)
    board[..., :3] = bg_col
    board[..., 3] = 1.0

    # Place top row
    x_cur = (total_w - top_w) // 2 + pad
    for im in top_imgs:
        ih, iw = im.shape[:2]
        a = im[..., 3:4]
        board[pad:pad + ih, x_cur:x_cur + iw, :3] = im[..., :3] * a + bg_col * (1.0 - a)
        x_cur += iw + pad

    # Place bottom in-game 8-direction strip centered
    if strip_im is not None:
        sh, sw = strip_im.shape[:2]
        y0 = target_h + pad * 2
        x0 = (total_w - sw) // 2
        a = strip_im[..., 3:4]
        board[y0:y0 + sh, x0:x0 + sw, :3] = strip_im[..., :3] * a + bg_col * (1.0 - a)

    out_path = os.path.join(out_dir, "mockup_board.png")
    C.save_rgba(board, out_path)
    return out_path


# -----------------------------------------------------------------------------
# Complete Studio + In-Game Mockup Pack Pipeline
# -----------------------------------------------------------------------------

def render_mockup_pack(
    canvas: VoxelCanvas,
    out_dir: str,
    ref_crop_path: str | None = None,
    samples: int = 24,
    render_ingame: bool = True,
    target_world_height: float = 1.65,
) -> dict:
    """Build mesh, export hero_v6_meta.json, render all studio + in-game views & montage."""
    os.makedirs(out_dir, exist_ok=True)

    scene = setup_dark_studio_scene(samples=samples)
    _root, _objs, vox_size, quad_count = build_blender_mesh(canvas, target_world_height=target_world_height)

    st = canvas.stats()
    height_v = st["height_v"]
    meta = {
        "height_v": height_v,
        "target_height_v": TARGET_HEIGHT,
        "height_exact_300": bool(height_v == TARGET_HEIGHT),
        "solid_voxels": st["solid_voxels"],
        "exposed_voxels": st["exposed_voxels"],
        "quad_count": int(quad_count),
        "vox_size_world": float(vox_size),
        "target_world_height": float(target_world_height),
        "bbox_voxels": st["bbox_voxels"],
        "mat_counts": st["mat_counts"],
        "part_counts": st["part_counts"],
    }
    meta_path = os.path.join(out_dir, "hero_v6_meta.json")
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)

    H = float(target_world_height)
    z_mid = H * 0.50
    ortho_full = H * 1.15

    # 1. studio_34.png — front-3/4 matching reference angle (az=30 deg, el=16 deg, -Y front)
    r_34 = 6.0
    az = math.radians(30.0)
    el = math.radians(16.0)
    z_34 = H * 0.495
    cam_34 = (
        -r_34 * math.cos(el) * math.sin(az),
        -r_34 * math.cos(el) * math.cos(az),
        z_34 + r_34 * math.sin(el),
    )
    render_view(
        scene,
        os.path.join(out_dir, "studio_34.png"),
        cam_34,
        (0.0, 0.0, z_34),
        res=(560, 900),
        ortho_scale=ortho_full,
    )

    # 2. closeup_head.png — macro head/face/hair/upper-chest bust close-up (640x640, 85mm persp)
    render_view(
        scene,
        os.path.join(out_dir, "closeup_head.png"),
        (-0.42, -1.48, H * 0.855),
        (0.0, -0.02, H * 0.815),
        res=(640, 640),
        ortho_scale=None,
        lens=85.0,
    )

    # 3. Orthographic turnaround views (front -Y, side -X facing right, back +Y)
    render_view(
        scene,
        os.path.join(out_dir, "ortho_front.png"),
        (0.0, -6.0, z_mid),
        (0.0, 0.0, z_mid),
        res=(480, 840),
        ortho_scale=ortho_full,
    )
    render_view(
        scene,
        os.path.join(out_dir, "ortho_side.png"),
        (-6.0, 0.0, z_mid),
        (0.0, 0.0, z_mid),
        res=(480, 840),
        ortho_scale=ortho_full,
    )
    render_view(
        scene,
        os.path.join(out_dir, "ortho_back.png"),
        (0.0, 6.0, z_mid),
        (0.0, 0.0, z_mid),
        res=(480, 840),
        ortho_scale=ortho_full,
    )

    # 4. Exact IdleRealm in-game ART_SCALE=2.0 8-dir strip & SE 256 sprite
    if render_ingame:
        render_ingame_8dirs(
            canvas,
            out_dir,
            target_world_height=target_world_height,
            samples=samples,
        )

    # 5. Montage board
    build_mockup_board(out_dir, ref_crop_path=ref_crop_path)
    return meta
