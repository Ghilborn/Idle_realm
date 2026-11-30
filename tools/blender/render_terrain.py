"""Renders Idle Realm's terrain sprite sheet in Blender (original, procedural art).

    blender -b --python tools/blender/render_terrain.py -- <out_atlas.png> <work_dir> [only_name]

Produces a 1280x1024 atlas of 64x64 cells laid out at the same coordinates TerrainArt
uses (ground tiles 1x1; trees 1x2, 1x3 or 3x3 cells), so the game can switch sheets.
Style: pre-rendered 3D in the classic isometric RPG manner: light from the upper left,
earthy, slightly dark and gritty palettes, painterly noise textures.
"""
import json
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

CELL = 64
ATLAS_W = 1280  # 20 cells: the old sheet's 10 columns plus 10 for roomy trees
ATLAS_H = 1024
SS = 2  # supersampling: render twice as large, then shrink (crisper fine detail)
VOXEL = 0.0  # set by --voxel; shapes some foliage differently for voxels


# --- Ground tiles: seamless (periodic) texture + interior-only details -----------------

def _periodic_ground(name, colors, scale, seed, decal_colors=None, decal_density=0.0, roughness=0.9,
                     specular=0.15, bump=0.25, clumps=0.0, clump_strength=0.8, decal_share=0.3):
    mat, nt, bsdf = C._nodes(name)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])

    def math_node(op, a, b=None, value=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        if isinstance(a, float):
            n.inputs[0].default_value = a
        else:
            nt.links.new(a, n.inputs[0])
        if b is not None:
            nt.links.new(b, n.inputs[1])
        elif value is not None:
            n.inputs[1].default_value = value
        return n.outputs[0]

    # Map the tile onto a torus in 4D noise space: the texture repeats every 1 unit, so
    # every tile matches its neighbours at the edges.
    u = math_node("MULTIPLY", sep.outputs["X"], value=2.0 * math.pi)
    v = math_node("MULTIPLY", sep.outputs["Y"], value=2.0 * math.pi)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_node("COSINE", u), comb.inputs["X"])
    nt.links.new(math_node("SINE", u), comb.inputs["Y"])
    nt.links.new(math_node("COSINE", v), comb.inputs["Z"])
    noises = []
    for s, det in ((scale, 7.0), (scale * 4.5, 4.0)):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value = s
        n.inputs["Detail"].default_value = det
        n.inputs["Roughness"].default_value = 0.6
        nt.links.new(comb.outputs["Vector"], n.inputs["Vector"])
        nt.links.new(math_node("SINE", v), n.inputs["W"])
        noises.append(n)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.45
    nt.links.new(noises[0].outputs["Fac"], mix.inputs["A"])
    nt.links.new(noises[1].outputs["Fac"], mix.inputs["B"])
    ramp = C._ramp(nt, colors, mix.outputs["Result"])
    color_out = ramp.outputs["Color"]
    height = mix.outputs["Result"]
    w_in = math_node("SINE", v)

    def vor4(scale_, offset, feature="F1"):
        n = nt.nodes.new("ShaderNodeTexVoronoi")
        n.voronoi_dimensions = "4D"
        n.feature = feature
        n.inputs["Scale"].default_value = scale_
        nt.links.new(comb.outputs["Vector"], n.inputs["Vector"])
        nt.links.new(math_node("ADD", w_in, value=offset), n.inputs["W"])
        return n

    if clumps > 0:
        # Clumps / tufts: small cells, each a little lighter or darker, shaded toward the
        # gaps, so the ground reads as many tufts or grains rather than a smooth wash.
        cl = vor4(clumps, seed * 1.7)
        csep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(cl.outputs["Color"], csep.inputs["Color"])
        shade = C._ramp(nt, [(0.0, "#6e6e6e"), (0.45, "#c4c4c4"), (1.0, "#ffffff")], csep.outputs[0])
        rim = C._ramp(nt, [(0.0, "#ffffff"), (0.5, "#d8d8d8"), (1.0, "#585858")], cl.outputs["Distance"])
        for factor_src in (shade, rim):
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs["Factor"].default_value = clump_strength
            nt.links.new(color_out, mul.inputs[6])
            nt.links.new(factor_src.outputs["Color"], mul.inputs[7])
            color_out = mul.outputs[2]
        inv = math_node("SUBTRACT", 1.0, cl.outputs["Distance"])
        hmix = nt.nodes.new("ShaderNodeMix")
        hmix.data_type = "FLOAT"
        hmix.inputs["Factor"].default_value = 0.5
        nt.links.new(height, hmix.inputs["A"])
        nt.links.new(inv, hmix.inputs["B"])
        height = hmix.outputs["Result"]
    if decal_colors:
        # Specks (flowers, pebbles, dry stalks) in a few cells of a periodic Voronoi, so they
        # can sit anywhere, edges included, and still tile seamlessly.
        dv = vor4(13.0, seed * 3.1 + 11.0)
        dsep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(dv.outputs["Color"], dsep.inputs["Color"])
        spot = math_node("LESS_THAN", dv.outputs["Distance"], value=decal_density)
        chosen = math_node("GREATER_THAN", dsep.outputs[1], value=1.0 - decal_share)
        mask = math_node("MULTIPLY", spot, chosen)
        dramp = C._ramp(nt, decal_colors, dsep.outputs[2])
        mix2 = nt.nodes.new("ShaderNodeMix")
        mix2.data_type = "RGBA"
        nt.links.new(mask, mix2.inputs["Factor"])
        nt.links.new(color_out, mix2.inputs[6])
        nt.links.new(dramp.outputs["Color"], mix2.inputs[7])
        color_out = mix2.outputs[2]
        hm = math_node("ADD", height, b=math_node("MULTIPLY", mask, value=0.6))
        height = hm
    nt.links.new(color_out, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    b.inputs["Distance"].default_value = 0.03
    nt.links.new(height, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


GROUNDS = {
    "grass": dict(colors=[(0.0, "#26391c"), (0.3, "#3d5a26"), (0.55, "#557532"), (0.8, "#728a3e"), (1.0, "#99994c")], scale=4.2, bump=1.2,
                  clumps=15.0, clump_strength=0.9, decal_share=0.3,
                  decal_colors=[(0.0, "#d8c860"), (0.3, "#e8e0c8"), (0.55, "#a8a090"), (0.75, "#9a6ab0"), (1.0, "#c84a3a")], decal_density=0.13),
    "wet_grass": dict(colors=[(0.0, "#1e2e18"), (0.4, "#2c3d22"), (0.7, "#3c4a2c"), (1.0, "#4f5434")], scale=2.8, bump=0.6,
                      clumps=13.0, clump_strength=0.75, decal_share=0.35,
                      decal_colors=[(0.0, "#3a3426"), (0.6, "#2a3a2e"), (1.0, "#5a6a3a")], decal_density=0.14),
    "dirt": dict(colors=[(0.0, "#2f271e"), (0.4, "#433829"), (0.7, "#584a37"), (1.0, "#6e604a")], scale=3.6, bump=0.8,
                 clumps=16.0, clump_strength=0.6, decal_share=0.35,
                 decal_colors=[(0.0, "#8c8476"), (0.5, "#6d675c"), (1.0, "#5d5850")], decal_density=0.1),
    "water": dict(colors=[(0.0, "#13283a"), (0.45, "#1c3a52"), (0.75, "#28506b"), (1.0, "#3a6c88")], scale=2.2,
                  roughness=0.7, specular=0.08, bump=0.3),
}


def _periodic_cobble(name, seed, stones, gap, scale=5.0, worn=0.0):
    """Cobblestones (or packed earth when worn is high) that repeat every tile, so streets
    run on seamlessly: 4D Voronoi on the same torus trick as the ground."""
    mat, nt, bsdf = C._nodes(name)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])

    def m(op, a, value=None, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        nt.links.new(a, n.inputs[0])
        if b is not None:
            nt.links.new(b, n.inputs[1])
        elif value is not None:
            n.inputs[1].default_value = value
        return n.outputs[0]

    u = m("MULTIPLY", sep.outputs["X"], 2.0 * math.pi)
    v = m("MULTIPLY", sep.outputs["Y"], 2.0 * math.pi)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(m("COSINE", u), comb.inputs["X"])
    nt.links.new(m("SINE", u), comb.inputs["Y"])
    nt.links.new(m("COSINE", v), comb.inputs["Z"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "4D"
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = scale
    nt.links.new(comb.outputs["Vector"], vor.inputs["Vector"])
    nt.links.new(m("SINE", v), vor.inputs["W"])
    cells = nt.nodes.new("ShaderNodeTexVoronoi")
    cells.voronoi_dimensions = "4D"
    cells.inputs["Scale"].default_value = scale
    nt.links.new(comb.outputs["Vector"], cells.inputs["Vector"])
    nt.links.new(m("SINE", v), cells.inputs["W"])
    grit = nt.nodes.new("ShaderNodeTexNoise")
    grit.noise_dimensions = "4D"
    grit.inputs["Scale"].default_value = scale * 6.0
    nt.links.new(comb.outputs["Vector"], grit.inputs["Vector"])
    nt.links.new(m("SINE", v), grit.inputs["W"])
    stone_col = C._ramp(nt, stones, cells.outputs["Color"])
    edge = C._ramp(nt, [(0.0, gap), (0.08 + worn * 0.1, gap), (0.16 + worn * 0.2, "#ffffff"), (1.0, "#ffffff")], vor.outputs["Distance"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0 - worn
    nt.links.new(stone_col.outputs["Color"], mul.inputs[6])
    nt.links.new(edge.outputs["Color"], mul.inputs[7])
    dust = C._ramp(nt, [(0.0, "#000000"), (1.0, "#ffffff")], grit.outputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "OVERLAY"
    mix.inputs["Factor"].default_value = 0.35
    nt.links.new(mul.outputs[2], mix.inputs[6])
    nt.links.new(dust.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8 * (1.0 - worn)
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_street(kind, seed):
    if kind == "cobble":
        mat = _periodic_cobble(f"cobble{seed}", seed, [(0.0, "#4a463f"), (0.5, "#6d675c"), (1.0, "#8c8476")], "#1e1b17", scale=5.0)
    else:
        mat = _periodic_cobble(f"road{seed}", seed, [(0.0, "#5a4a36"), (0.5, "#6d5a42"), (1.0, "#7c6a50")], "#3e3224", scale=3.0, worn=0.75)
    bpy.ops.mesh.primitive_plane_add(size=1.03, location=(0, 0, 0))
    C.assign(bpy.context.active_object, mat)


def build_floor(seed):
    """Wooden floorboards for building interiors: whole planks per tile, so it repeats."""
    mat, nt, bsdf = C._nodes(f"floor{seed}")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0 / 5.0
    br.inputs["Mortar Size"].default_value = 0.012
    br.offset = 0.5 if seed == 0 else 0.3
    br.offset_frequency = 2
    nt.links.new(mapping.outputs["Vector"], br.inputs["Vector"])
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 3.0
    grain.inputs["Detail"].default_value = 8.0
    sep = nt.nodes.new("ShaderNodeMapping")
    sep.inputs["Scale"].default_value = (1.0, 14.0, 1.0)  # long grain along the boards
    nt.links.new(mapping.outputs["Vector"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Vector"], grain.inputs["Vector"])
    wood = C._ramp(nt, [(0.0, "#3a2614"), (0.5, "#5a3c22"), (1.0, "#7a5634")], grain.outputs["Fac"])
    nt.links.new(wood.outputs["Color"], br.inputs["Color1"])
    wood2 = C._ramp(nt, [(0.0, "#4a321c"), (0.5, "#664628"), (1.0, "#86603a")], grain.outputs["Fac"])
    nt.links.new(wood2.outputs["Color"], br.inputs["Color2"])
    br.inputs["Mortar"].default_value = (*C.hex_rgb("#1a120a"), 1.0)
    nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.7
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.5
    nt.links.new(br.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=1.03, location=(0, 0, 0))
    C.assign(bpy.context.active_object, mat)


def build_ground(kind, seed):
    spec = dict(GROUNDS[kind])
    mat = _periodic_ground(f"{kind}{seed}", seed=seed, **spec)
    bpy.ops.mesh.primitive_plane_add(size=1.03, location=(0, 0, 0))
    C.assign(bpy.context.active_object, mat)


# --- Trees -----------------------------------------------------------------------------

def _bark(seed):
    return C.bark_material(f"bark{seed}", seed=seed)


def _leaves(seed, palette, cluster_scale=26.0):
    return C.leaf_material(f"leaf{seed}", palette, seed=seed, cluster_scale=cluster_scale)


def _knobbly(center, rad, seed, mat, count):
    """Smaller leaf clumps poking out of a canopy blob, so its outline breaks into many
    rounded bunches instead of one smooth lump."""
    r = C.rng(seed)
    for k in range(count):
        z = r.uniform(-0.3, 1.0)
        a = r.uniform(0, math.tau)
        s = math.sqrt(max(0.0, 1.0 - z * z))
        p = (center[0] + math.cos(a) * s * rad * 0.85, center[1] + math.sin(a) * s * rad * 0.85, center[2] + z * rad * 0.8)
        cr = rad * r.uniform(0.28, 0.42)
        obj = C.ico(cr, p, subdiv=2)
        C.roughen(obj, amount=cr * 0.35, scale=3.0 / cr, seed=seed * 31 + k, levels=1, fine=0.5)
        C.assign(obj, mat)


def _clumps(center, rad, seed, mat):
    """Voxel foliage: a canopy blob built from many small round leaf bunches (a hidden
    core plus bunches over its surface), so it reads as bumpy clusters with deep gaps."""
    r = C.rng(seed)
    C.assign(C.ico(rad * 0.62, center, subdiv=3), mat)
    for k in range(26):
        z = r.uniform(-0.45, 1.0)
        a = r.uniform(0, math.tau)
        s = math.sqrt(max(0.0, 1.0 - z * z))
        d = rad * r.uniform(0.62, 0.9)
        p = (center[0] + math.cos(a) * s * d, center[1] + math.sin(a) * s * d, center[2] + z * d * 0.85)
        C.assign(C.ico(rad * r.uniform(0.2, 0.34), p, subdiv=3), mat)


LEAF_GREEN = [(0.0, "#1c3014"), (0.3, "#2d4b1c"), (0.65, "#46682a"), (1.0, "#6e8a3a")]
PINE_GREEN = [(0.0, "#132418"), (0.4, "#1f3a24"), (0.75, "#2f5230"), (1.0, "#4e7040")]


def build_pine(seed, height=2.4, width=0.62):
    r = C.rng(seed)
    bark = _bark(seed)
    leaves = _leaves(seed, PINE_GREEN)
    C.assign(C.cylinder(0.08, height * 0.4, (0, 0, height * 0.2)), bark)
    layers = 10
    for i in range(layers):
        t = i / (layers - 1)
        rad = width * (1.0 - t * 0.85) * r.uniform(0.92, 1.08)
        z = height * (0.16 + t * 0.72)
        # Each tier is a short, wide, drooping skirt of boughs so the layers read clearly;
        # a star-shaped cone (alternate rim points pulled in) gives separate bough tips.
        obj = C.cone(rad, rad * 0.12, height * 0.13, (r.uniform(-0.03, 0.03), r.uniform(-0.03, 0.03), z), verts=16)
        for v in obj.data.vertices:
            if v.co.z < 0 and abs(v.co.length) > rad * 0.5:
                ang = math.atan2(v.co.y, v.co.x)
                k = 0.72 + 0.28 * abs(math.cos(ang * 4))
                v.co.x *= k
                v.co.y *= k
                v.co.z -= rad * 0.12 * (1.0 - k) * 3
        C.roughen(obj, amount=rad * 0.2, scale=6.0 / max(rad, 0.1), seed=seed * 10 + i, levels=2, fine=0.7)
        C.assign(obj, leaves)


def build_leafy(seed, height=2.2, spread=0.55, blobs=9, trunk=0.09):
    r = C.rng(seed)
    bark = _bark(seed)
    leaves = _leaves(seed, LEAF_GREEN)
    top = height * 0.38
    C.assign(C.cylinder(trunk, top, (0, 0, top / 2.0)), bark)
    for i in range(3):
        a = r.uniform(0, math.tau)
        C.branch((0, 0, top * 0.75), (math.cos(a) * spread * 0.6, math.sin(a) * spread * 0.6, top * 1.05), trunk * 0.6, trunk * 0.25, bark)
    for i in range(blobs):
        a = r.uniform(0, math.tau)
        d = r.uniform(0.0, spread)
        z = top + r.uniform(0.1, height - top) * 0.75
        rad = r.uniform(0.28, 0.45) * (spread / 0.55)
        at = (math.cos(a) * d, math.sin(a) * d, z)
        if VOXEL > 0.0:
            _clumps(at, rad, seed * 50 + i, leaves)
            continue
        obj = C.ico(rad, at, subdiv=2)
        C.roughen(obj, amount=rad * 0.42, scale=2.6 / rad, seed=seed * 20 + i, levels=2, fine=0.45)
        C.assign(obj, leaves)
        _knobbly(at, rad, seed * 50 + i, leaves, 7)
    # A few limbs showing through gaps in the canopy.
    for i in range(4):
        a = r.uniform(0, math.tau)
        C.branch((0, 0, top * 0.95), (math.cos(a) * spread * 0.85, math.sin(a) * spread * 0.85, top + (height - top) * 0.35),
                 trunk * 0.45, trunk * 0.15, bark)


def build_dead(seed, height=2.4, spread=0.6, trunk=0.1):
    r = C.rng(seed)
    bark = C.bark_material(f"deadbark{seed}", ("#221d19", "#3a332c", "#55493e", "#76695a"), seed=seed)
    # Shaped like a living tree without its leaves: a flared, tapering trunk that forks
    # into a few main limbs, each splitting again and again into a crown as wide and full
    # as a leafy tree's.
    import mathutils
    V = mathutils.Vector
    fork = height * r.uniform(0.36, 0.46)
    top = V((r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), fork))
    C.branch((0, 0, 0), top, trunk * 1.2, trunk * 0.85, bark)
    for i in range(5):
        a = i * math.tau / 5 + r.uniform(-0.3, 0.3)
        C.branch((0, 0, trunk * 1.3), (math.cos(a) * trunk * 2.8, math.sin(a) * trunk * 2.8, -0.03), trunk * 0.55, trunk * 0.15, bark)
    wide = spread / 0.6
    reach = height - fork

    def grow(start, d, length, radius, depth):
        end = start + d * length
        C.branch(start, end, radius, radius * 0.72, bark)
        if depth == 0:
            return
        for _ in range(3 if depth == 1 else 2):
            a = r.uniform(0.0, math.tau)
            side = V((math.cos(a), math.sin(a), 0.0)) * r.uniform(0.4, 0.85) * wide
            nd = (d + side + V((0, 0, 0.12))).normalized()
            grow(end, nd, length * r.uniform(0.62, 0.78), max(0.008, radius * 0.68), depth - 1)

    for i in range(3):
        a = i * math.tau / 3 + r.uniform(-0.4, 0.4)
        d = V((math.cos(a) * 0.55 * wide, math.sin(a) * 0.55 * wide, 0.85)).normalized()
        grow(top, d, reach * 0.42, trunk * 0.75, 4)
    grow(top, V((0, 0, 1)), reach * 0.45, trunk * 0.7, 3)


# --- Rocks, cliffs and details ------------------------------------------------------------

ROCK = [(0.0, "#3f3c37"), (0.45, "#5f5a52"), (0.8, "#7c766b"), (1.0, "#958e80")]


def _rock_mat(seed, mossy=True):
    mat = C.noise_material(f"rock{seed}", ROCK, scale=3.0, fine_scale=22.0, bump=0.9, seed=seed)
    return mat


def rock(seed, size=(0.38, 0.32, 0.26), at=(0, 0, 0), strength=0.12):
    """An angular, weathered boulder: a squashed cube, beveled by subdivision, broken up by
    Voronoi displacement, with mossy, cracked stone."""
    r = C.rng(seed)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(at[0], at[1], at[2] + size[2] * 0.8))
    obj = bpy.context.active_object
    obj.scale = size
    obj.rotation_euler = (r.uniform(-0.15, 0.15), r.uniform(-0.15, 0.15), r.uniform(0, math.pi))
    C.roughen(obj, amount=0.32 + strength, scale=1.3, seed=seed, levels=3, simple=True, fine=0.25)
    return C.assign(obj, C.mossy_rock_material(f"rockm{seed}", seed))


def build_rocks(seed):
    r = C.rng(seed)
    rock(seed, (r.uniform(0.3, 0.42), r.uniform(0.26, 0.36), r.uniform(0.2, 0.3)))
    if r.random() < 0.6:
        rock(seed + 99, (0.14, 0.12, 0.1), (r.uniform(-0.3, 0.3), r.uniform(0.15, 0.35), 0))


def build_crag(seed):
    r = C.rng(seed)
    for i in range(r.randint(3, 4)):
        rock(seed * 7 + i, (r.uniform(0.18, 0.3), r.uniform(0.16, 0.26), r.uniform(0.3, 0.55)),
             (r.uniform(-0.22, 0.22), r.uniform(-0.22, 0.22), 0), strength=0.1)


## Meadow grass heights against the hero (1.75 tall), stepping up toward a meadow's middle.
MEADOW = {"ankle": (0.07, 0.17, 70), "shin": (0.17, 0.32, 100), "knee": (0.3, 0.5, 130),
          "thigh": (0.5, 0.72, 150), "waist": (0.7, 0.95, 170)}


def build_meadow(seed, height, part="all"):
    """A tile of grass: bent blades, golden seed heads on the tall kinds. `part` keeps only
    the blades rooted in the back or the front half of the tile (as the camera sees it)."""
    r = C.rng(seed)
    lo, hi, count = MEADOW[height]
    greens = [C.noise_material(f"mblade{seed}_{k}", cols, scale=2.0, bump=0.0, seed=seed + k) for k, cols in enumerate((
        [(0.0, "#2c4419"), (1.0, "#4f6e2a")], [(0.0, "#3a5422"), (1.0, "#6b8a3a")], [(0.0, "#55602a"), (1.0, "#8f8a42")]))]
    seedhead = C.flat_material(f"mseed{seed}", "#b49a5a", 0.8)
    cam = bpy.context.scene.camera.location
    toward = mathutils.Vector((cam.x, cam.y, 0.0)).normalized()
    for i in range(count):
        p = mathutils.Vector((r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 0.0))
        front = p.dot(toward) > 0.0
        if (part == "back" and front) or (part == "front" and not front):
            continue
        h = r.uniform(lo, hi)
        lean = mathutils.Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0.0)) * h * 0.18
        mid = p + mathutils.Vector((0, 0, h * 0.55)) + lean * 0.35
        tip = p + mathutils.Vector((0, 0, h)) + lean
        mat = greens[r.randrange(3)] if height != "ankle" else greens[r.randrange(2)]
        C.branch(p, mid, 0.016, 0.011, mat)
        C.branch(mid, tip, 0.011, 0.004, mat)
        if height == "waist" and r.random() < 0.15:
            C.assign(C.ico(0.016, tip, 1), seedhead)


def build_cliff(seed, waterfall=False):
    r = C.rng(seed)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.45))
    block = bpy.context.active_object
    block.scale = (0.98, 0.98, 0.9)
    C.roughen(block, amount=0.09, scale=3.0, seed=seed, levels=3, simple=True, fine=0.4)
    C.assign(block, C.mossy_rock_material(f"cliff{seed}", seed, moss=0.55))  # grassy, mossy top
    if waterfall:
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.5, 0.0, 0.45), rotation=(0, math.pi / 2, 0))
        fall = bpy.context.active_object
        fall.scale = (0.9, 0.35, 1.0)
        C.assign(fall, C.noise_material(f"fall{seed}", [(0.0, "#2a5a7a"), (0.6, "#7fb0c8"), (1.0, "#e4f2f8")],
                                        scale=14.0, fine_scale=60.0, bump=0.2, roughness=0.15, seed=seed))
    for i in range(r.randint(0, 2)):
        rock(seed * 11 + i, (0.15, 0.13, 0.12), (r.uniform(0.35, 0.55), r.uniform(-0.4, 0.4), 0))


def build_bush(seed, size=0.32, berries=False, dead=False):
    r = C.rng(seed)
    leaves = _leaves(seed, LEAF_GREEN if not dead else [(0.0, "#3b3326"), (1.0, "#6a5c44")])
    if VOXEL > 0.0:
        # Sized against the hero: small bushes knee high, big ones waist to chest.
        size *= 1.45 if size >= 0.35 else 1.15
        for i in range(5):
            a = r.uniform(0, math.tau)
            d = r.uniform(0, size * 0.55)
            rad = size * r.uniform(0.42, 0.6)
            _clumps((math.cos(a) * d, math.sin(a) * d, size * 0.55 + r.uniform(0, size * 0.3)), rad, seed * 7 + i, leaves)
        if berries:
            red = C.flat_material(f"berry{seed}", "#8e1f22", 0.4)
            for i in range(22):
                a = r.uniform(0, math.tau)
                C.assign(C.ico(0.03, (math.cos(a) * size * 0.85, math.sin(a) * size * 0.85, r.uniform(0.35, 1.0) * size), 1), red)
        return
    for i in range(5):
        a = r.uniform(0, math.tau)
        d = r.uniform(0, size * 0.6)
        rad = size * r.uniform(0.45, 0.7)
        obj = C.ico(rad, (math.cos(a) * d, math.sin(a) * d, size * 0.45), subdiv=2)
        C.roughen(obj, amount=rad * 0.4, scale=2.6 / rad, seed=seed * 5 + i, levels=1, fine=0.45)
        C.assign(obj, leaves)
    if berries:
        red = C.flat_material(f"berry{seed}", "#8e1f22", 0.4)
        for i in range(14):
            a = r.uniform(0, math.tau)
            C.assign(C.ico(0.025, (math.cos(a) * size * 0.7, math.sin(a) * size * 0.7, r.uniform(0.2, 0.55) * size * 1.6), 1), red)


def build_dead_bush(seed):
    r = C.rng(seed)
    twig = C.flat_material(f"twig{seed}", "#4a3e30")
    for i in range(9):
        a = r.uniform(0, math.tau)
        C.branch((0, 0, 0), (math.cos(a) * 0.25, math.sin(a) * 0.25, r.uniform(0.2, 0.38)), 0.018, 0.005, twig)


def build_log(seed):
    r = C.rng(seed)
    a = r.uniform(0, math.pi)
    log = C.cylinder(0.11, 0.8, (0, 0, 0.1), rotation=(math.pi / 2, 0, a))
    C.roughen(log, amount=0.015, scale=12.0, seed=seed, levels=1)
    C.assign(log, _bark(seed))


def build_fern(seed):
    r = C.rng(seed)
    leaf = _leaves(seed, [(0.0, "#24401a"), (1.0, "#5c8a34")])
    for i in range(9):
        a = i * math.tau / 9 + r.uniform(-0.2, 0.2)
        frond = C.cone(0.06, 0.0, 0.42, (math.cos(a) * 0.17, math.sin(a) * 0.17, 0.1),
                       verts=4, rotation=(math.radians(70), 0, a + math.pi / 2))
        frond.scale = (1.0, 0.25, 1.0)
        C.assign(frond, leaf)


def build_pebbles(seed):
    r = C.rng(seed)
    for i in range(r.randint(4, 6)):
        rock(seed * 13 + i, (r.uniform(0.05, 0.1),) * 2 + (r.uniform(0.04, 0.07),),
             (r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 0), strength=0.02)


def build_slab(seed):
    rock(seed, (0.4, 0.3, 0.09), strength=0.04)


def build_tall_grass(seed):
    r = C.rng(seed)
    blade = C.noise_material(f"blade{seed}", [(0.0, "#3a5422"), (0.7, "#6b8a3a"), (1.0, "#a3a050")], scale=2.0, bump=0.0, seed=seed)
    for i in range(70):
        a = r.uniform(0, math.tau)
        d = math.sqrt(r.random()) * 0.4
        h = r.uniform(0.18, 0.36)
        C.assign(C.cone(0.018, 0.0, h, (math.cos(a) * d, math.sin(a) * d, h / 2.0), verts=3,
                        rotation=(r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), 0)), blade)


# --- The sheet ----------------------------------------------------------------------------

def cells(*pairs):
    return [tuple(p) for p in pairs]


def jobs():
    """(name, atlas cell, size in cells, builder, has shadow) for every sprite."""
    out = []
    grass = cells((0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 0))
    for i, c in enumerate(grass):
        out.append((f"grass_{i}", c, (1, 1), lambda s=i: build_ground("grass", s), False))
    for i, c in enumerate(cells((0, 0), (1, 0), (5, 0), (6, 0))):
        out.append((f"wet_{i}", c, (1, 1), lambda s=i: build_ground("wet_grass", s), False))
    for i, c in enumerate(cells((2, 0), (3, 0))):
        out.append((f"dirt_{i}", c, (1, 1), lambda s=i: build_ground("dirt", s), False))
    for i, c in enumerate(cells((4, 8), (5, 8))):
        out.append((f"water_{i}", c, (1, 1), lambda s=i: build_ground("water", s), False))
    # Streets (cobbles, in towns) and country roads (packed earth): new cells, row 8 x 10-15.
    for i, c in enumerate(cells((10, 8), (11, 8), (12, 8), (13, 8))):
        out.append((f"cobble_{i}", c, (1, 1), lambda s=i: build_street("cobble", s), False))
    for i, c in enumerate(cells((14, 8), (15, 8))):
        out.append((f"road_{i}", c, (1, 1), lambda s=i: build_street("road", s), False))
    # Wooden floors for building interiors: row 8, columns 16-17.
    for i, c in enumerate(cells((16, 8), (17, 8))):
        out.append((f"floor_{i}", c, (1, 1), lambda s=i: build_floor(s), False))
    for i, c in enumerate(cells((0, 11), (8, 11))):
        out.append((f"tallgrass_{i}", c, (1, 1), lambda s=i: build_tall_grass(40 + s), True))
    # Meadow grass in three heights (row 9). Knee and waist grass come in back and front
    # halves: the game draws a character between them, so it wades through the field.
    meadow = [("meadow_ankle_a", (0, 9), "ankle", "all", 1), ("meadow_ankle_b", (1, 9), "ankle", "all", 2),
              ("meadow_ankle_c", (2, 9), "ankle", "all", 3),
              ("meadow_knee_back_a", (3, 9), "knee", "back", 4), ("meadow_knee_front_a", (4, 9), "knee", "front", 4),
              ("meadow_knee_back_b", (5, 9), "knee", "back", 5), ("meadow_knee_front_b", (6, 9), "knee", "front", 5),
              ("meadow_waist_back_a", (7, 9), "waist", "back", 6), ("meadow_waist_front_a", (8, 9), "waist", "front", 6),
              ("meadow_waist_back_b", (9, 9), "waist", "back", 7), ("meadow_waist_front_b", (10, 9), "waist", "front", 7),
              ("meadow_shin_back_a", (11, 9), "shin", "back", 8), ("meadow_shin_front_a", (12, 9), "shin", "front", 8),
              ("meadow_shin_back_b", (13, 9), "shin", "back", 9), ("meadow_shin_front_b", (14, 9), "shin", "front", 9),
              ("meadow_thigh_back_a", (15, 9), "thigh", "back", 10), ("meadow_thigh_front_a", (16, 9), "thigh", "front", 10),
              ("meadow_thigh_back_b", (17, 9), "thigh", "back", 11), ("meadow_thigh_front_b", (18, 9), "thigh", "front", 11)]
    for name, c, height, part, s in meadow:
        out.append((name, c, (1, 1), lambda h=height, p=part, s=s: build_meadow(700 + s, h, p), True))
    for i, c in enumerate(cells((0, 5), (1, 5), (2, 5), (9, 5), (0, 7))):
        out.append((f"rock_{i}", c, (1, 1), lambda s=i: build_rocks(100 + s), True))
    for i, c in enumerate(cells((3, 5), (6, 5), (7, 5), (8, 5))):
        out.append((f"crag_{i}", c, (1, 1), lambda s=i: build_crag(200 + s), True))
    for i, c in enumerate(cells((1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (6, 7), (7, 7), (8, 7), (9, 7), (4, 5), (5, 5))):
        out.append((f"cliff_{i}", c, (1, 1), lambda s=i: build_cliff(300 + s), True))
    for i, c in enumerate(cells((0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (5, 6))):
        out.append((f"fall_{i}", c, (1, 1), lambda s=i: build_cliff(400 + s, waterfall=True), True))
    decor = [
        ("bush_small", (0, 12), lambda: build_bush(501, 0.26)),
        ("bush_berry", (1, 12), lambda: build_bush(502, 0.28, berries=True)),
        ("log_a", (4, 12), lambda: build_log(503)),
        ("log_b", (5, 12), lambda: build_log(504)),
        ("fern_a", (6, 12), lambda: build_fern(505)),
        ("fern_b", (7, 12), lambda: build_fern(506)),
        ("bush_big_a", (8, 12), lambda: build_bush(507, 0.38)),
        ("bush_big_b", (9, 12), lambda: build_bush(508, 0.4)),
        ("dead_bush", (9, 11), lambda: build_dead_bush(509)),
        ("pebbles_a", (7, 6), lambda: build_pebbles(510)),
        ("pebbles_b", (8, 6), lambda: build_pebbles(511)),
        ("slab", (9, 6), lambda: build_slab(512)),
    ]
    for name, c, fn in decor:
        out.append((name, c, (1, 1), fn, True))
    # Trees get roomier slots than the old sheet (columns 10-19), so canopies can spread
    # wide over neighbouring cells as in classic isometric RPGs. TerrainArt.RENDERED_TREES
    # must match these cells and sizes.
    trees = [
        ("pine_tall", (10, 0), (2, 3), lambda: build_pine(601, 3.2, 0.85)),
        ("pine_small", (12, 0), (2, 3), lambda: build_pine(602, 2.4, 0.7)),
        ("leafy_tall", (14, 0), (2, 4), lambda: build_leafy(603, 3.9, 0.75, 14, 0.13)),
        ("leafy", (16, 0), (2, 3), lambda: build_leafy(604, 2.7, 0.7, 11, 0.11)),
        ("dead_tall", (18, 0), (2, 4), lambda: build_dead(605, 3.6, 0.7, 0.11)),
        ("dead_thin", (10, 4), (2, 3), lambda: build_dead(606, 2.6, 0.55, 0.08)),
        ("oak_big", (12, 4), (4, 4), lambda: build_leafy(607, 4.6, 1.45, 22, 0.24)),
        ("dead_big", (16, 4), (4, 3), lambda: build_dead(608, 3.2, 1.3, 0.2)),
    ]
    for name, c, size, fn in trees:
        out.append((name, c, size, fn, True))
    return out


def fade_shadow_edges(px, margin=12):
    """Shadows cast past the sprite's box would end in a hard line; fade dark,
    shadow-only pixels out toward the image edges instead."""
    h, w = px.shape[:2]
    ys = np.arange(h)[:, None]
    xs = np.arange(w)[None, :]
    edge = np.minimum(np.minimum(xs, w - 1 - xs), np.minimum(ys, h - 1 - ys)).astype(np.float32)
    fade = np.clip(edge / margin, 0.0, 1.0)
    shadow = (px[..., :3].max(axis=2) < 0.06) & (px[..., 3] < 0.9)
    px[..., 3] = np.where(shadow, px[..., 3] * fade, px[..., 3])
    # The shadow catcher also "catches" faint bounced light as pale, see-through pixels:
    # drop those (real edges of objects are much more opaque).
    glow = (px[..., :3].max(axis=2) > 0.1) & (px[..., 3] < 0.3)
    px[..., 3] = np.where(glow, 0.0, px[..., 3])
    return px


def load_rgba(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]  # top row first
    bpy.data.images.remove(img)
    return px


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    atlas_path = argv[0]
    work = argv[1]
    voxel, k = 0.0, C.ART_SCALE  # k: sheet scale (--scale= overrides)
    for a in argv[2:]:
        if a.startswith("--voxel="):
            voxel = float(a.split("=")[1])
        elif a.startswith("--scale="):
            k = float(a.split("=")[1])
    rest = [a for a in argv[2:] if not a.startswith("--")]
    only = rest[0] if rest else ""
    global SS, VOXEL
    VOXEL = voxel
    if voxel > 0.0:
        SS = 1  # 2px voxels need no supersampling
    os.makedirs(work, exist_ok=True)
    atlas = np.zeros((round(ATLAS_H * k), round(ATLAS_W * k), 4), dtype=np.float32)
    if os.path.exists(atlas_path) and only:
        atlas = load_rgba(atlas_path)
    for name, cell, size, fn, shadow in jobs():
        if only and only not in name:
            continue
        C.reset()
        w, h = round(size[0] * CELL * k), round(size[1] * CELL * k)
        cam = C.camera(w, h, base_from_bottom=round(16 * k), ss=SS)
        cam.data.ortho_scale /= k / C.ART_SCALE
        C.lights()
        if voxel > 0.0:
            bpy.context.scene.cycles.samples = 16
        if shadow:
            C.shadow_catcher()
        fn()
        if voxel > 0.0:
            import voxelize
            voxelize.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], voxel, world=True)
        path = os.path.join(work, f"{name}.png")
        C.render(path)
        px = fade_shadow_edges(C.downsample(load_rgba(path), SS), margin=round(12 * k))
        x0, y0 = round(cell[0] * CELL * k), round(cell[1] * CELL * k)
        atlas[y0:y0 + h, x0:x0 + w] = px[:h, :w]
        print(f"rendered {name} -> cell {cell}", flush=True)
    out = bpy.data.images.new("atlas", round(ATLAS_W * k), round(ATLAS_H * k), alpha=True)
    out.pixels = atlas[::-1].ravel()
    out.filepath_raw = atlas_path
    out.file_format = "PNG"
    out.save()
    with open(os.path.splitext(atlas_path)[0] + ".json", "w", encoding="utf-8") as fh:
        json.dump({"scale": k}, fh)  # TerrainArt.sheet_scale reads this
    print("atlas saved", atlas_path, flush=True)


if os.environ.get("TERRAIN_NO_MAIN") != "1":
    main()
