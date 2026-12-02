"""Shared Blender helpers for Idle Realm's pre-rendered art.

The camera matches the game's isometric grid exactly: a 1x1 world-unit square on the
ground renders as a 64x32 pixel diamond (2:1), viewed from 30 degrees above the horizon,
turned 45 degrees. Light comes from the upper left of the screen, as in the classic
isometric RPGs. Everything here is original procedural art: no external assets.

Run scripts with:  blender -b --python tools/blender/<script>.py -- <args>
"""
import json
import math
import os
import random
import sys

import bpy
import mathutils



def _art_scale():
    """ART_SCALE: pixels of art per world pixel (docs/plans/14_12_shapes_and_art_scale.md).
    From `--art-scale=<x>` on the command line, else the KIT_ART_SCALE environment variable,
    else data/art.json ("art_scale"), else 1.0."""
    for a in sys.argv:
        if a.startswith("--art-scale="):
            return float(a.split("=", 1)[1])
    env = os.environ.get("KIT_ART_SCALE", "")
    if env:
        return float(env)
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "art.json")
        with open(path, encoding="utf-8") as fh:
            return float(json.load(fh).get("art_scale", 1.0))
    except (OSError, ValueError):
        return 1.0


ART_SCALE = _art_scale()
TILE_W = 64  # ground diamond width in game (world) pixels
## A world unit along a grid axis, in rendered pixels: x ART_SCALE. Callers give frame/atlas
## sizes in rendered pixels, so a sheet for art scale s has frames s times the 1.0 size, and
## its JSON must carry "scale": s.
PX_PER_UNIT = TILE_W * ART_SCALE / math.sqrt(2.0)
ELEVATION = math.radians(30.0)  # camera height angle -> 2:1 diamonds


def reset():
    """Empty scene with our render settings."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception:
        scene.cycles.device = "CPU"
    if scene.cycles.device == "CPU" or not any(d.use and d.type != "CPU" for d in prefs.devices):
        # Leave two cores free so the PC stays usable while rendering.
        scene.render.threads_mode = "FIXED"
        scene.render.threads = max(1, (os.cpu_count() or 4) - 2)
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.66, 0.74, 1.0)  # cool sky fill
    bg.inputs["Strength"].default_value = 0.75
    return scene


def camera(width_px, height_px, base_from_bottom=16, ss=1):
    """Orthographic iso camera; the world origin lands at (width/2, height - base_from_bottom).
    `ss` supersamples: renders ss times larger (sizes given at final scale), to be shrunk
    with downsample() for crisper fine detail than rendering small."""
    width_px, height_px, base_from_bottom = width_px * ss, height_px * ss, base_from_bottom * ss
    scene = bpy.context.scene
    scene.render.resolution_x = width_px
    scene.render.resolution_y = height_px
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    biggest = max(width_px, height_px)
    cam_data.ortho_scale = biggest / (PX_PER_UNIT * ss)
    cam_data.shift_x = 0.0
    cam_data.shift_y = (height_px / 2.0 - base_from_bottom) / biggest
    cam_data.clip_start = 0.1
    cam_data.clip_end = 200.0
    cam = bpy.data.objects.new("Cam", cam_data)
    rot = mathutils.Euler((math.pi / 2.0 - ELEVATION, 0.0, math.radians(45.0)), "XYZ")
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0.0, 0.0, 60.0))
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def lights(strength=3.6, warm=True):
    """Key light from the upper left of the screen (the -x side of the map) plus a soft fill."""
    scene = bpy.context.scene
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = strength
    sun.angle = math.radians(6.0)
    sun.color = (1.0, 0.95, 0.85) if warm else (0.9, 0.95, 1.0)
    sun_obj = bpy.data.objects.new("Sun", sun)
    # Shine from the screen's upper left and a little toward the viewer (worked out in
    # camera space, so lit faces face the camera and shadows fall to the lower right).
    cam = scene.camera.matrix_world.to_3x3()
    to_light = (cam @ mathutils.Vector((-0.75, 0.55, 0.55))).normalized()
    if to_light.z < 0.45:
        to_light.z = 0.45
        to_light.normalize()
    sun_obj.rotation_euler = (-to_light).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun_obj)
    fill = bpy.data.lights.new("Fill", "SUN")
    fill.energy = 0.35
    fill.color = (0.7, 0.78, 1.0)
    fill_obj = bpy.data.objects.new("Fill", fill)
    fill_dir = (cam @ mathutils.Vector((0.6, -0.2, 0.8))).normalized()
    fill_obj.rotation_euler = (-fill_dir).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(fill_obj)


def shadow_catcher(size=6.0):
    """An invisible ground that only shows shadows (objects get a soft shadow under them)."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    plane = bpy.context.active_object
    plane.is_shadow_catcher = True
    return plane


def downsample(px, f):
    """Box-filters an (h, w, 4) float image by an integer factor, weighting colour by alpha
    so transparent edges don't darken."""
    if f <= 1:
        return px
    import numpy as np
    h, w = px.shape[0] // f, px.shape[1] // f
    px = px[:h * f, :w * f].reshape(h, f, w, f, 4)
    a = px[..., 3:4]
    rgb = (px[..., :3] * a).sum(axis=(1, 3))
    asum = a.sum(axis=(1, 3))
    out = np.zeros((h, w, 4), dtype=np.float32)
    out[..., :3] = np.where(asum > 1e-6, rgb / np.maximum(asum, 1e-6), 0.0)
    out[..., 3] = asum[..., 0] / (f * f)
    return out


def load_rgba(path):
    """A rendered PNG as an (h, w, 4) float array, top row first."""
    import numpy as np
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    return px


def save_rgba(px, path):
    import numpy as np
    h, w = px.shape[:2]
    out = bpy.data.images.new("out", w, h, alpha=True)
    out.pixels = np.ascontiguousarray(px[::-1]).ravel()
    out.filepath_raw = path
    out.file_format = "PNG"
    out.save()
    bpy.data.images.remove(out)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# --- Materials ------------------------------------------------------------------------

def _nodes(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _ramp(nt, colors, fac_socket):
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    while len(els) < len(colors):
        els.new(0.5)
    for i, (pos, col) in enumerate(colors):
        els[i].position = pos
        els[i].color = (*hex_rgb(col), 1.0)
    nt.links.new(fac_socket, ramp.inputs["Fac"])
    return ramp


def hex_rgb(h):
    """sRGB hex -> linear RGB (Blender colours are linear)."""
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def noise_material(name, colors, scale=6.0, detail=6.0, roughness=0.85, bump=0.35,
                   seed=0.0, fine_scale=None, fine_mix=0.35, specular=0.2, coords="Object"):
    """Painterly two-scale noise colour with bump: the base for grass, rock, bark, leaves."""
    mat, nt, bsdf = _nodes(name)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (seed * 7.31, seed * 3.17, seed * 1.93)
    nt.links.new(tex.outputs[coords], mapping.inputs["Vector"])
    big = nt.nodes.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value = scale
    big.inputs["Detail"].default_value = detail
    big.inputs["Roughness"].default_value = 0.62
    nt.links.new(mapping.outputs["Vector"], big.inputs["Vector"])
    fac = big.outputs["Fac"]
    if fine_scale:
        fine = nt.nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = fine_scale
        fine.inputs["Detail"].default_value = 3.0
        nt.links.new(mapping.outputs["Vector"], fine.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "FLOAT"
        mix.inputs["Factor"].default_value = fine_mix
        nt.links.new(big.outputs["Fac"], mix.inputs["A"])
        nt.links.new(fine.outputs["Fac"], mix.inputs["B"])
        fac = mix.outputs["Result"]
    ramp = _ramp(nt, colors, fac)
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if bump > 0:
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(fac, b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def flat_material(name, color, roughness=0.8):
    mat, nt, bsdf = _nodes(name)
    bsdf.inputs["Base Color"].default_value = (*hex_rgb(color), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


# --- Mesh helpers ---------------------------------------------------------------------

def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def displace(obj, strength=0.15, size=0.35, kind="CLOUDS", seed=0, levels=2):
    """Lumpy organic surface: subdivide then push vertices along a noise texture."""
    sub = obj.modifiers.new("Sub", "SUBSURF")
    sub.levels = levels
    sub.render_levels = levels
    tex = bpy.data.textures.new(f"Disp{seed}", kind)
    if hasattr(tex, "noise_scale"):
        tex.noise_scale = size
    d = obj.modifiers.new("Disp", "DISPLACE")
    d.texture = tex
    d.strength = strength
    d.texture_coords = "OBJECT"
    # Offset the noise per object so copies differ.
    empty = bpy.data.objects.new(f"DispOrigin{seed}", None)
    bpy.context.scene.collection.objects.link(empty)
    empty.location = (seed * 1.37, seed * 2.11, seed * 0.73)
    d.texture_coords_object = empty
    return obj


def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def ico(radius, location, subdiv=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=radius, location=location)
    return smooth(bpy.context.active_object)


def cone(r1, r2, depth, location, verts=10, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=location, rotation=rotation)
    return smooth(bpy.context.active_object)


def cylinder(r, depth, location, rotation=(0, 0, 0), verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=location, rotation=rotation)
    return smooth(bpy.context.active_object)


def branch(start, end, r0, r1, mat):
    """A tapered limb from start to end."""
    s = mathutils.Vector(start)
    e = mathutils.Vector(end)
    d = e - s
    obj = cone(r0, r1, d.length, s + d / 2.0, verts=8)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = d.to_track_quat("Z", "Y")
    return assign(obj, mat)


def rng(seed):
    return random.Random(seed)


def mossy_rock_material(name, seed=0, moss=0.35):
    """Weathered stone: dark cracks, lighter faces, moss/lichen on the upward faces."""
    mat, nt, bsdf = _nodes(name)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (seed * 3.1, seed * 1.7, seed * 0.9)
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 7.0
    nt.links.new(mapping.outputs["Vector"], vor.inputs["Vector"])
    stone = _ramp(nt, [(0.0, "#2e2b27"), (0.4, "#4f4a43"), (0.75, "#6f685d"), (1.0, "#8d8577")], noise.outputs["Fac"])
    crack = _ramp(nt, [(0.0, "#141210"), (0.06, "#ffffff"), (1.0, "#ffffff")], vor.outputs["Distance"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(stone.outputs["Color"], mul.inputs[6])
    nt.links.new(crack.outputs["Color"], mul.inputs[7])
    # Moss where the surface faces up.
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    up = _ramp(nt, [(0.0, "#000000"), (1.0 - moss, "#000000"), (1.0, "#ffffff")], sep.outputs["Z"])
    moss_noise = nt.nodes.new("ShaderNodeTexNoise")
    moss_noise.inputs["Scale"].default_value = 9.0
    nt.links.new(mapping.outputs["Vector"], moss_noise.inputs["Vector"])
    moss_col = _ramp(nt, [(0.0, "#26381a"), (1.0, "#56692c")], moss_noise.outputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(up.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mul.outputs[2], mix.inputs[6])
    nt.links.new(moss_col.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.9
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def roughen(obj, amount=0.1, scale=2.5, seed=0, levels=2, simple=False, ridged=False, fine=0.35):
    """Subdivides (smooth, or SIMPLE to stay blocky) and pushes every vertex in or out
    along its normal by fractal noise: lumpy foliage, broken stone. Applied to the mesh."""
    import mathutils.noise as mn
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if levels > 0:
        sub = obj.modifiers.new("Sub", "SUBSURF")
        sub.levels = levels
        sub.render_levels = levels
        if simple:
            sub.subdivision_type = "SIMPLE"
        bpy.ops.object.modifier_apply(modifier=sub.name)
    off = mathutils.Vector((seed * 3.7, seed * 1.9, seed * 5.3))
    me = obj.data
    me.calc_normals_split() if hasattr(me, "calc_normals_split") else None
    for v in me.vertices:
        p = v.co * scale + off
        if ridged:
            n = mn.ridged_multi_fractal(p, 1.0, 2.0, 4, 0.0, 1.5) * 0.5 - 0.5
        else:
            n = mn.fractal(p, 0.8, 2.0, 4)
        n += fine * mn.noise(p * 4.0)
        v.co = v.co + v.normal * (n * amount)
    me.update()
    return smooth(obj)


def bark_material(name, colors=("#22170e", "#3a2919", "#5a4430", "#6e5a44"), seed=0):
    """Bark with vertical furrows: noise stretched along the limb, dark grooves, bumpy."""
    mat, nt, bsdf = _nodes(name)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (seed * 3.3, seed * 1.1, 0.0)
    mapping.inputs["Scale"].default_value = (16.0, 16.0, 1.8)
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    furrow = nt.nodes.new("ShaderNodeTexNoise")
    furrow.inputs["Scale"].default_value = 1.0
    furrow.inputs["Detail"].default_value = 6.0
    furrow.inputs["Distortion"].default_value = 0.6
    nt.links.new(mapping.outputs["Vector"], furrow.inputs["Vector"])
    stops = [(0.0, colors[0]), (0.38, colors[1]), (0.62, colors[2]), (1.0, colors[3])]
    ramp = _ramp(nt, stops, furrow.outputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 1.0
    nt.links.new(furrow.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def leaf_material(name, colors, seed=0, light="#b8c060", cluster_scale=26.0):
    """Foliage: many small leaf clusters (Voronoi cells, each its own shade, dark in the
    gaps between), sun-bleached on top."""
    mat, nt, bsdf = _nodes(name)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (seed * 2.7, seed * 1.3, seed * 0.7)
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = cluster_scale
    nt.links.new(mapping.outputs["Vector"], vor.inputs["Vector"])
    big = nt.nodes.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value = 3.0
    big.inputs["Detail"].default_value = 4.0
    nt.links.new(mapping.outputs["Vector"], big.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep.inputs["Color"])
    mixf = nt.nodes.new("ShaderNodeMix")
    mixf.data_type = "FLOAT"
    mixf.inputs["Factor"].default_value = 0.55
    nt.links.new(sep.outputs[0], mixf.inputs["A"])
    nt.links.new(big.outputs["Fac"], mixf.inputs["B"])
    base = _ramp(nt, colors, mixf.outputs["Result"])
    gap = _ramp(nt, [(0.0, "#ffffff"), (0.5, "#d4d4d4"), (1.0, "#303030")], vor.outputs["Distance"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(base.outputs["Color"], mul.inputs[6])
    nt.links.new(gap.outputs["Color"], mul.inputs[7])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sepn.inputs["Vector"])
    up = nt.nodes.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value = 0.35
    up.inputs["From Max"].default_value = 1.0
    up.inputs["To Max"].default_value = 0.45
    nt.links.new(sepn.outputs["Z"], up.inputs["Value"])
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "SOFT_LIGHT"
    nt.links.new(up.outputs["Result"], tint.inputs["Factor"])
    nt.links.new(mul.outputs[2], tint.inputs[6])
    tint.inputs[7].default_value = (*hex_rgb(light), 1.0)
    nt.links.new(tint.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.7
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(vor.outputs["Distance"], inv.inputs[1])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 1.0
    b.inputs["Distance"].default_value = 0.04
    nt.links.new(inv.outputs[0], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# --- assets/rendered/grass.png: the carpet cells in index order, GRASS_COLS to a row (TerrainArt.grass_cell) ---
GRASS_COLS = 32


def load_grass(path):
    """grass.png as one strip of cells (h = one cell, index i at x = i * cell), whatever its layout: the composers
    and tools count carpet columns in this strip. A folded sheet (GRASS_COLS to a row, 4096 px wide) is unfolded;
    a strip (one cell high) is returned as it is."""
    import numpy as np
    px = load_rgba(path)
    h, w = px.shape[:2]
    cell = w // GRASS_COLS
    if w % GRASS_COLS or h % cell or h == w:  # not a folded sheet (a strip is one cell high)
        return px
    rows = h // cell
    cells = [px[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] for r in range(rows) for c in range(w // cell)]
    return np.concatenate(cells, axis=1)  # (trailing empty cells of the last row stay, transparent)


def save_grass(strip, path):
    """Writes a strip of carpet cells (see load_grass) as the folded sheet, GRASS_COLS cells to a row."""
    import numpy as np
    cell = strip.shape[0]
    n = strip.shape[1] // cell
    rows = (n + GRASS_COLS - 1) // GRASS_COLS
    out = np.zeros((rows * cell, GRASS_COLS * cell, 4), dtype=strip.dtype)
    for i in range(n):
        r, c = divmod(i, GRASS_COLS)
        out[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = strip[:, i * cell:(i + 1) * cell]
    save_rgba(out, path)

# --- assets/rendered/terrain.png (+ terrain_2.png), tall_grass.png, swamp_reeds.png: kept under 4096 px (TerrainArt.SPLIT_ROW, fold_tall) ---
TERRAIN_SPLIT_ROW = 32
TALL_PER = 10  # tall_grass.png: slots a block (20 slots, two blocks side by side)
REED_PER = 9  # swamp_reeds.png: 18 slots


def load_terrain(path):
    """The whole terrain atlas (20 x 39 cells of the unsplit sheet): terrain.png with terrain_2.png (rows 32 on) stacked under it
    if that file sits beside it. A sheet that is not split is returned as it is."""
    import numpy as np
    px = load_rgba(path)
    p2 = os.path.join(os.path.dirname(path), "terrain_2.png")
    if os.path.exists(p2) and px.shape[0] == TERRAIN_SPLIT_ROW * (px.shape[1] // 20):
        px = np.concatenate([px, load_rgba(p2)], axis=0)
    return px


def save_terrain(px, path):
    """Writes the whole terrain atlas as terrain.png (rows 0-31) and terrain_2.png (the rest) beside it."""
    cell = px.shape[1] // 20
    cut = TERRAIN_SPLIT_ROW * cell
    save_rgba(px[:cut], path)
    if px.shape[0] > cut:
        save_rgba(px[cut:], os.path.join(os.path.dirname(path), "terrain_2.png"))


def unfold_slots(px, per):
    """tall_grass.png / swamp_reeds.png as one column of 256 px slots (the layout the composers think in); a sheet already
    in one column is returned as it is."""
    import numpy as np
    w = px.shape[1]
    if w <= 1024:
        return px
    bw = 1024
    blocks = [px[:, i * bw:(i + 1) * bw] for i in range(w // bw)]
    return np.concatenate(blocks, axis=0)  # (trailing empty slots of the last block stay, transparent)


def fold_slots(px, per):
    """Writes-side of unfold_slots: a column of 256 px slots into blocks of `per` slots side by side (under 4096 px)."""
    import numpy as np
    n = px.shape[0] // 256
    blocks = (n + per - 1) // per
    out = np.zeros((per * 256, 1024 * blocks, 4), dtype=px.dtype)
    for s in range(n):
        out[(s % per) * 256:(s % per + 1) * 256, (s // per) * 1024:(s // per + 1) * 1024] = px[s * 256:(s + 1) * 256]
    return out

