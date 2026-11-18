"""Renders seamless wall and roof textures for buildings (original, procedural).

    blender -b --python tools/blender/render_materials.py -- <out_dir>

Each is a 64x64 tile that repeats in both directions (bricks, planks and roof tiles are
laid out in whole numbers per tile; noise is periodic), lit softly from the upper left
so the relief shows. The game's Building draws its walls and roofs with them.
"""
import math
import os
import sys

import bpy
import mathutils

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

SIZE = 128 if "--voxel" in sys.argv else 64  # the voxel world is drawn at 2x
SS = 4  # supersampling: render 4x larger, then shrink for crisp detail


def top_camera():
    scene = bpy.context.scene
    scene.render.resolution_x = SIZE * SS
    scene.render.resolution_y = SIZE * SS
    scene.render.film_transparent = False
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 1.0
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = (0, 0, 10)
    scene.collection.objects.link(cam)
    scene.camera = cam
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 3.0
    sun_obj = bpy.data.objects.new("Sun", sun)
    sun_obj.rotation_euler = mathutils.Vector((0.6, -0.5, -1.0)).normalized().to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun_obj)


def periodic_noise(nt, scale):
    """A 4D noise node fed a torus mapping of the plane: repeats every 1 unit."""
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])

    def m(op, a, value):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        nt.links.new(a, n.inputs[0])
        n.inputs[1].default_value = value
        return n.outputs[0]

    def f(op, a):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        nt.links.new(a, n.inputs[0])
        return n.outputs[0]

    u = m("MULTIPLY", sep.outputs["X"], 2 * math.pi)
    v = m("MULTIPLY", sep.outputs["Y"], 2 * math.pi)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(f("COSINE", u), comb.inputs["X"])
    nt.links.new(f("SINE", u), comb.inputs["Y"])
    nt.links.new(f("COSINE", v), comb.inputs["Z"])
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions = "4D"
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 6.0
    nt.links.new(comb.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(f("SINE", v), n.inputs["W"])
    return n, tex


def brick_material(name, brick, mortar, rows, cols, offset=0.5, mortar_size=0.02, noise_scale=3.0, bump=0.6, squash=1.0,
                   wobble=0.022):
    """Bricks / stone blocks / planks / roof tiles: Brick texture with whole counts per tile."""
    mat, nt, bsdf = C._nodes(name)
    noise, tex = periodic_noise(nt, noise_scale)
    br = nt.nodes.new("ShaderNodeTexBrick")
    # Brick sizes in a 1x1 tile: width 1/cols, height 1/rows (scale 1).
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 1.0 / cols
    br.inputs["Row Height"].default_value = 1.0 / rows
    br.inputs["Mortar Size"].default_value = mortar_size
    br.inputs["Mortar Smooth"].default_value = 0.3
    br.offset = offset
    br.offset_frequency = 2
    br.squash = squash
    br.squash_frequency = 2
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (0.5, 0.5, 0.0)  # plane spans -0.5..0.5
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    # Wobble the courses a little with periodic noise, so stones and planks are uneven
    # but the tile still repeats seamlessly.
    wob, _ = periodic_noise(nt, noise_scale * 1.5)
    wv = nt.nodes.new("ShaderNodeVectorMath")
    wv.operation = "MULTIPLY_ADD"
    nt.links.new(wob.outputs["Color"], wv.inputs[0])
    wv.inputs[1].default_value = (wobble, wobble, 0.0)
    nt.links.new(mapping.outputs["Vector"], wv.inputs[2])
    nt.links.new(wv.outputs["Vector"], br.inputs["Vector"])
    ramp = C._ramp(nt, brick, noise.outputs["Fac"])
    nt.links.new(ramp.outputs["Color"], br.inputs["Color1"])
    ramp2 = C._ramp(nt, [(p, c) for p, c in brick[::-1]], noise.outputs["Fac"])
    nt.links.new(ramp2.outputs["Color"], br.inputs["Color2"])
    br.inputs["Mortar"].default_value = (*C.hex_rgb(mortar), 1.0)
    br.inputs["Bias"].default_value = 0.0
    # Grime: a periodic noise darkening some bricks and streaking the wall.
    grime, _ = periodic_noise(nt, noise_scale * 2.5)
    gramp = C._ramp(nt, [(0.0, "#6a6a6a"), (0.5, "#d8d8d8"), (1.0, "#ffffff")], grime.outputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(br.outputs["Color"], mix.inputs[6])
    nt.links.new(gramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    # Height: mortar grooves plus pitted, chipped faces.
    pit, _ = periodic_noise(nt, noise_scale * 6.0)
    hmix = nt.nodes.new("ShaderNodeMix")
    hmix.data_type = "FLOAT"
    hmix.inputs["Factor"].default_value = 0.3
    nt.links.new(br.outputs["Fac"], hmix.inputs["A"])
    nt.links.new(pit.outputs["Fac"], hmix.inputs["B"])
    nt.links.new(hmix.outputs["Result"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def plain_material(name, colors, scale, bump=0.4):
    mat, nt, bsdf = C._nodes(name)
    noise, _ = periodic_noise(nt, scale)
    ramp = C._ramp(nt, colors, noise.outputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    nt.links.new(noise.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


MATERIALS = {
    "stone": lambda: brick_material("stone", [(0.0, "#55524c"), (0.5, "#7a766d"), (1.0, "#9a9488")], "#2e2b27", rows=4, cols=2, mortar_size=0.014, wobble=0.045),
    "plaster": lambda: plain_material("plaster", [(0.0, "#a89a80"), (0.5, "#c9bc9f"), (1.0, "#ddd2b8")], scale=5.0, bump=0.5),
    "wood": lambda: brick_material("wood", [(0.0, "#4a3220"), (0.5, "#6a4a2e"), (1.0, "#8a643e")], "#24170c", rows=6, cols=1, offset=0.0, mortar_size=0.015, noise_scale=6.0),
    "red": lambda: brick_material("red", [(0.0, "#6a2a1c"), (0.5, "#94402a"), (1.0, "#b4583a")], "#3a160e", rows=4, cols=4, mortar_size=0.018, bump=0.9),
    "slate": lambda: brick_material("slate", [(0.0, "#343a42"), (0.5, "#4a525c"), (1.0, "#626c76")], "#1a1e22", rows=4, cols=3, mortar_size=0.014, bump=0.8),
    "blue": lambda: brick_material("blue", [(0.0, "#22385e"), (0.5, "#34507e"), (1.0, "#4a6a98")], "#121e30", rows=4, cols=4, mortar_size=0.018, bump=0.9),
    "thatch": lambda: brick_material("thatch", [(0.0, "#5a4420"), (0.35, "#80652e"), (0.7, "#a3843e"), (1.0, "#c0a258")], "#2e2210", rows=12, cols=3, mortar_size=0.012, noise_scale=12.0, bump=1.6, wobble=0.04),
}


def _voxelate(px, name):
    """Voxel look at the 2x world scale: 2px blocks, each one colour with a little jitter."""
    import numpy as np
    rnd = np.random.default_rng(abs(hash(name)) % 1000)
    h, w = px.shape[:2]
    blocks = px.reshape(h // 2, 2, w // 2, 2, 4).mean(axis=(1, 3))
    blocks[..., 0:3] *= rnd.uniform(0.94, 1.06, size=blocks.shape[:2] + (1,))
    return np.repeat(np.repeat(np.clip(blocks, 0, 1), 2, axis=0), 2, axis=1)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    voxel = "--voxel" in argv
    os.makedirs(out_dir, exist_ok=True)
    for name, fn in MATERIALS.items():
        C.reset()
        top_camera()
        bpy.ops.mesh.primitive_plane_add(size=1.04, location=(0, 0, 0))  # overscan: no edge seam
        C.assign(bpy.context.active_object, fn())
        path = os.path.join(out_dir, f"{name}.png")
        C.render(path)
        px = C.downsample(C.load_rgba(path), SS)
        if voxel:
            px = _voxelate(px, name)
        C.save_rgba(px, path)
        print("material", name, flush=True)


main()
