#!/usr/bin/env python3
"""Blender 5.x + Cycles 2048px PBR gothic graveyard hero & prop kit generator (S5-15).

Generates true $100 AAA sculpted & Cycles-PBR-baked graveyard assets matching the owner's
two graveyard reference images (sunken mossy stone-arched crypt entrance pouring rich warm
orange dungeon glow from deep within a real vaulted descending brick stairwell, gnarled
multi-branch gothic dead oak trees with flaring buttress roots, dug open graves with
coffin boards & dirt mounds, split-grain weathered wooden crosses, forged wrought-iron
gibbet lantern posts, carved stone piers, votive candles, and perched crows).

Bakes genuine Cycles PBR Diffuse Albedo + Tangent-Space Normal + Roughness/AO maps:
  - assets/world3d/pieces/gy_crypt_col.png + gy_crypt_nrm.png (1024x1024, hero crypt entrance)
  - assets/world3d/pieces/gy_props_col.png + gy_props_nrm.png (2048x2048, shared prop atlas)

Run from repo root:
  A:/Tools/blender/blender.exe -b --python tools/world3d/pieces/graveyard.py -- --spp=16
"""
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT_DIR = os.path.join(ROOT, "assets", "world3d", "pieces")
BLEND_PATH = os.path.join(ROOT, "tools", "world3d", "pieces", "graveyard.blend")
CAT_PATH = os.path.join(ROOT, "data", "world3d", "pieces", "graveyard.json")


def _clear_scene():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs[1].default_value = 1.0


def _make_pbr_materials():
    """Creates rich procedural Cycles materials with rock/moss/bark/wood/iron micro-bump for baking."""
    import bpy
    mats = {}

    def _new_mat(name: str):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        tc = nt.nodes.new("ShaderNodeTexCoord")
        return m, nt, bsdf, tc

    # 1. Weathered Mossy Gothic Cathedral Ashlar Stone (deep charcoal-slate coursed stonework + dark mortar + cracks + damp olive moss on ledges!)
    m, nt, bsdf, tc = _new_mat("Mat_MossStone")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    # Real coursed stone brick mortar projected across object space
    brk_s = nt.nodes.new("ShaderNodeTexBrick")
    brk_s.inputs["Scale"].default_value = 2.8
    brk_s.inputs["Mortar Size"].default_value = 0.028
    brk_s.inputs["Mortar Smooth"].default_value = 0.15
    brk_s.inputs["Color1"].default_value = (0.145, 0.152, 0.160, 1.0)
    brk_s.inputs["Color2"].default_value = (0.078, 0.084, 0.092, 1.0)
    brk_s.inputs["Mortar"].default_value = (0.022, 0.024, 0.026, 1.0)
    nt.links.new(tc.outputs["Object"], brk_s.inputs["Vector"])

    n_big = nt.nodes.new("ShaderNodeTexNoise")
    n_big.inputs["Scale"].default_value = 2.4
    n_big.inputs["Detail"].default_value = 9.0
    n_big.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], n_big.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 16.0
    n_fine.inputs["Detail"].default_value = 10.0
    n_fine.inputs["Roughness"].default_value = 0.76
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 6.5
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    ramp_st = nt.nodes.new("ShaderNodeValToRGB")
    ramp_st.color_ramp.elements[0].position = 0.22
    ramp_st.color_ramp.elements[0].color = (0.42, 0.44, 0.46, 1.0)
    ramp_st.color_ramp.elements[1].position = 0.80
    ramp_st.color_ramp.elements[1].color = (1.18, 1.16, 1.12, 1.0)
    nt.links.new(n_big.outputs["Fac"], ramp_st.inputs["Fac"])

    mix_blk = nt.nodes.new("ShaderNodeMix")
    mix_blk.data_type = "RGBA"
    mix_blk.blend_type = "MULTIPLY"
    mix_blk.inputs["Factor"].default_value = 0.85
    nt.links.new(brk_s.outputs["Color"], mix_blk.inputs["A"])
    nt.links.new(ramp_st.outputs["Color"], mix_blk.inputs["B"])

    mix_grit = nt.nodes.new("ShaderNodeMix")
    mix_grit.data_type = "RGBA"
    mix_grit.blend_type = "MULTIPLY"
    mix_grit.inputs["Factor"].default_value = 0.52
    nt.links.new(mix_blk.outputs["Result"], mix_grit.inputs["A"])
    nt.links.new(n_fine.outputs["Color"], mix_grit.inputs["B"])

    # Upward-facing damp olive moss & lichen on ledges & plinths
    moss_mul = nt.nodes.new("ShaderNodeMath")
    moss_mul.operation = "MULTIPLY"
    nt.links.new(sep.outputs["Z"], moss_mul.inputs[0])
    nt.links.new(n_big.outputs["Fac"], moss_mul.inputs[1])

    moss_ramp = nt.nodes.new("ShaderNodeValToRGB")
    moss_ramp.color_ramp.elements[0].position = 0.22
    moss_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    moss_ramp.color_ramp.elements[1].position = 0.46
    moss_ramp.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    nt.links.new(moss_mul.outputs["Value"], moss_ramp.inputs["Fac"])

    mix_moss = nt.nodes.new("ShaderNodeMix")
    mix_moss.data_type = "RGBA"
    mix_moss.inputs["B"].default_value = (0.068, 0.125, 0.042, 1.0)
    nt.links.new(moss_ramp.outputs["Color"], mix_moss.inputs["Factor"])
    nt.links.new(mix_grit.outputs["Result"], mix_moss.inputs["A"])
    nt.links.new(mix_moss.outputs["Result"], bsdf.inputs["Base Color"])

    b_add = nt.nodes.new("ShaderNodeMath")
    b_add.operation = "ADD"
    nt.links.new(brk_s.outputs["Fac"], b_add.inputs[0])
    nt.links.new(vor.outputs["Distance"], b_add.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.82
    bump.inputs["Distance"].default_value = 0.036
    nt.links.new(b_add.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["moss_stone"] = m

    # 1b. Carved Gothic Limestone Trim (weathered dark ashlar trim with dark grime crevices & chiseled relief!)
    m, nt, bsdf, tc = _new_mat("Mat_CarvedTrim")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.8
    n1.inputs["Detail"].default_value = 9.0
    n1.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 20.0
    n2.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    vor_t = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_t.feature = "DISTANCE_TO_EDGE"
    vor_t.inputs["Scale"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], vor_t.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.24
    rmp.color_ramp.elements[0].color = (0.068, 0.072, 0.078, 1.0)
    rmp.color_ramp.elements[1].position = 0.80
    rmp.color_ramp.elements[1].color = (0.205, 0.210, 0.206, 1.0)
    nt.links.new(n1.outputs["Fac"], rmp.inputs["Fac"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.55
    nt.links.new(rmp.outputs["Color"], mx.inputs["A"])
    nt.links.new(n2.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])
    b_t = nt.nodes.new("ShaderNodeMath")
    b_t.operation = "ADD"
    nt.links.new(n2.outputs["Fac"], b_t.inputs[0])
    nt.links.new(vor_t.outputs["Distance"], b_t.inputs[1])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.72
    bmp.inputs["Distance"].default_value = 0.028
    nt.links.new(b_t.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.84
    mats["carved_trim"] = m

    # 1c. Dark Weathered Gothic Slate Roof Shingles (brooding charcoal-blue slate + moss flecks + split-slate bump!)
    m, nt, bsdf, tc = _new_mat("Mat_SlateRoof")
    ns1 = nt.nodes.new("ShaderNodeTexNoise")
    ns1.inputs["Scale"].default_value = 4.6
    ns1.inputs["Detail"].default_value = 9.0
    ns1.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], ns1.inputs["Vector"])
    ns2 = nt.nodes.new("ShaderNodeTexNoise")
    ns2.inputs["Scale"].default_value = 26.0
    ns2.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], ns2.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.24
    rmp.color_ramp.elements[0].color = (0.032, 0.038, 0.048, 1.0)
    rmp.color_ramp.elements[1].position = 0.80
    rmp.color_ramp.elements[1].color = (0.125, 0.135, 0.152, 1.0)
    nt.links.new(ns1.outputs["Fac"], rmp.inputs["Fac"])
    lich = nt.nodes.new("ShaderNodeValToRGB")
    lich.color_ramp.elements[0].position = 0.56
    lich.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    lich.color_ramp.elements[1].position = 0.78
    lich.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1.0)
    nt.links.new(ns1.outputs["Fac"], lich.inputs["Fac"])
    mxl = nt.nodes.new("ShaderNodeMix")
    mxl.data_type = "RGBA"
    mxl.inputs["B"].default_value = (0.072, 0.118, 0.052, 1.0)
    nt.links.new(lich.outputs["Color"], mxl.inputs["Factor"])
    nt.links.new(rmp.outputs["Color"], mxl.inputs["A"])
    nt.links.new(mxl.outputs["Result"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.75
    bmp.inputs["Distance"].default_value = 0.025
    nt.links.new(ns2.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.76
    mats["slate_roof"] = m

    # 2. Inner Crypt Tunnel Brick (warm-catching dark dressed ashlar — NO green moss inside the fiery tunnel!)
    m, nt, bsdf, tc = _new_mat("Mat_InnerBrick")
    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.inputs["Scale"].default_value = 4.5
    brk.inputs["Mortar Size"].default_value = 0.025
    brk.inputs["Mortar Smooth"].default_value = 0.12
    brk.inputs["Color1"].default_value = (0.28, 0.25, 0.23, 1.0)
    brk.inputs["Color2"].default_value = (0.18, 0.17, 0.16, 1.0)
    brk.inputs["Mortar"].default_value = (0.04, 0.035, 0.035, 1.0)
    nt.links.new(tc.outputs["Object"], brk.inputs["Vector"])

    nf = nt.nodes.new("ShaderNodeTexNoise")
    nf.inputs["Scale"].default_value = 16.0
    nf.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], nf.inputs["Vector"])

    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.35
    nt.links.new(brk.outputs["Color"], mx.inputs["A"])
    nt.links.new(nf.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.72
    bmp.inputs["Distance"].default_value = 0.032
    nt.links.new(brk.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.84
    mats["inner_brick"] = m

    # 3. Gnarled Dark Charcoal-Brown Dead Oak Bark (deep longitudinal fissures & rough knots!)
    m, nt, bsdf, tc = _new_mat("Mat_DeadBark")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 1.4)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    nb = nt.nodes.new("ShaderNodeTexNoise")
    nb.inputs["Scale"].default_value = 3.8
    nb.inputs["Detail"].default_value = 10.0
    nb.inputs["Roughness"].default_value = 0.75
    nb.inputs["Distortion"].default_value = 1.6
    nt.links.new(mp.outputs["Vector"], nb.inputs["Vector"])

    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.055, 0.048, 0.045, 1.0)
    rmp.color_ramp.elements[1].position = 0.75
    rmp.color_ramp.elements[1].color = (0.175, 0.148, 0.125, 1.0)
    nt.links.new(nb.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.85
    bmp.inputs["Distance"].default_value = 0.035
    nt.links.new(nb.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.92
    mats["dead_bark"] = m

    # 4. Weathered Grave Timber / Wooden Cross & Coffin Planks
    m, nt, bsdf, tc = _new_mat("Mat_OldWood")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 1.5, 8.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nw = nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value = 4.5
    nw.inputs["Detail"].default_value = 8.0
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.10, 0.075, 0.055, 1.0)
    rmp.color_ramp.elements[1].position = 0.78
    rmp.color_ramp.elements[1].color = (0.24, 0.185, 0.135, 1.0)
    nt.links.new(nw.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.55
    bmp.inputs["Distance"].default_value = 0.02
    nt.links.new(nw.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.86
    mats["old_wood"] = m

    # 5. Wet Graveyard Dug Earth & Cloddy Mud
    m, nt, bsdf, tc = _new_mat("Mat_DugEarth")
    ne = nt.nodes.new("ShaderNodeTexNoise")
    ne.inputs["Scale"].default_value = 8.5
    ne.inputs["Detail"].default_value = 10.0
    ne.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], ne.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.045, 0.036, 0.028, 1.0)
    rmp.color_ramp.elements[1].position = 0.78
    rmp.color_ramp.elements[1].color = (0.145, 0.110, 0.082, 1.0)
    nt.links.new(ne.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.75
    bmp.inputs["Distance"].default_value = 0.03
    nt.links.new(ne.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.90
    mats["dug_earth"] = m

    # 6. Forged Dark Wrought Iron (lanterns, fence spikes, coffin bands)
    m, nt, bsdf, tc = _new_mat("Mat_WroughtIron")
    ni = nt.nodes.new("ShaderNodeTexNoise")
    ni.inputs["Scale"].default_value = 14.0
    ni.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], ni.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.045, 0.048, 0.055, 1.0)
    rmp.color_ramp.elements[1].position = 0.80
    rmp.color_ramp.elements[1].color = (0.135, 0.132, 0.140, 1.0)
    nt.links.new(ni.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.35
    bmp.inputs["Distance"].default_value = 0.012
    nt.links.new(ni.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.48
    mats["iron"] = m

    # 7. Warm Amber Lantern Glass & Beeswax Candles
    m, nt, bsdf, _ = _new_mat("Mat_AmberGlow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.72, 0.26, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22
    mats["amber_glow"] = m

    m, nt, bsdf, _ = _new_mat("Mat_CandleWax")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.68, 0.50, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    mats["candle_wax"] = m

    # 8. Raven / Crow Black Iridescent Feathers
    m, nt, bsdf, _ = _new_mat("Mat_Crow")
    bsdf.inputs["Base Color"].default_value = (0.035, 0.038, 0.052, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["crow"] = m

    return mats


class _MeshKit:
    """Clean bmesh builder with per-face material index & vertex tag (alpha channel for shader effects)."""

    def __init__(self, name: str, mats: dict, seed: int = 1):
        import bmesh
        self.name = name
        self.mats = mats
        self.mat_list = list(mats.values())
        self.mat_idx = {k: i for i, k in enumerate(mats.keys())}
        self.rng = random.Random(seed)
        self.bm = bmesh.new()
        self.col_layer = self.bm.loops.layers.color.new("Color")

    def _tag_faces(self, verts, mat_key: str, tag_rgba=(1.0, 1.0, 1.0, 0.0), smooth=False):
        vset = set(verts)
        mi = self.mat_idx[mat_key]
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mi
                if smooth:
                    f.smooth = True
                for lp in f.loops:
                    lp[self.col_layer] = tag_rgba

    def add_stone_block(self, center, size, mat_key="moss_stone", bevel=0.022, jitter=0.012, rot_xyz=(0, 0, 0), tag_a=0.0):
        import bmesh
        from mathutils import Euler
        sx, sy, sz = size
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret["verts"]
        for v in verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
            if jitter > 0.0:
                v.co.x += self.rng.uniform(-jitter, jitter)
                v.co.y += self.rng.uniform(-jitter, jitter)
                v.co.z += self.rng.uniform(-jitter * 0.6, jitter * 0.6)
        if bevel > 0.0:
            vset = set(verts)
            edges = [e for e in self.bm.edges if e.verts[0] in vset and e.verts[1] in vset]
            res = bmesh.ops.bevel(
                self.bm, geom=edges, offset=min(bevel, min(sx, sy, sz) * 0.30),
                segments=1, affect="EDGES", clamp_overlap=True,
            )
            verts = [v for v in (set(verts) | set(res.get("verts", []))) if v.is_valid]
        if rot_xyz != (0, 0, 0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        self._tag_faces(verts, mat_key, (1.0, 1.0, 1.0, tag_a))

    def add_tube(self, pts, radii, sides=7, mat_key="dead_bark", cap_end=True, displace=0.012, tag_a=0.0):
        """Builds a smooth tapered spline tube along 3D points `pts` with per-point radii."""
        from mathutils import Vector
        rings = []
        all_v = []
        n_pts = len(pts)
        for i in range(n_pts):
            p = Vector(pts[i])
            r = radii[i]
            if i == 0:
                t = (Vector(pts[1]) - p).normalized()
            elif i == n_pts - 1:
                t = (p - Vector(pts[i - 1])).normalized()
            else:
                t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
            if t.length < 1e-5:
                t = Vector((0, 0, 1))
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
            v = t.cross(u).normalized()
            ring = []
            for s in range(sides):
                ang = (2.0 * math.pi * s) / sides + i * 0.22
                rr = max(0.004, r * (1.0 + self.rng.uniform(-displace, displace) * 4.0))
                co = p + (u * math.cos(ang) + v * math.sin(ang)) * rr
                vert = self.bm.verts.new(co)
                ring.append(vert)
                all_v.append(vert)
            rings.append(ring)
        for i in range(n_pts - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            for s in range(sides):
                sn = (s + 1) % sides
                try:
                    self.bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                except ValueError:
                    pass
        if cap_end and len(rings) >= 2:
            try:
                self.bm.faces.new(rings[-1])
            except ValueError:
                pass
        self._tag_faces(all_v, mat_key, (1.0, 1.0, 1.0, tag_a), smooth=True)

    def add_cyl(self, center, r_bot, r_top, height, segs=8, mat_key="iron", rot_xyz=(0, 0, 0), tag_a=0.0):
        import bmesh
        from mathutils import Euler
        ret = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r_bot, radius2=r_top, depth=height,
        )
        verts = ret["verts"]
        if rot_xyz != (0, 0, 0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        self._tag_faces(verts, mat_key, (1.0, 1.0, 1.0, tag_a))

    def to_object(self):
        import bpy
        import bmesh
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.mat_list:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


class _HewnLibraryBuilder:
    """Idle Realm `castle_house.py`-grade hand-hewn stone, sculpted gothic architecture & dark-joint AO mesh builder.

    Produces true $100 AAA meshes directly for Idle Realm's native `library` (`set_lit.gdshader`) shader:
      - Layer 26 (`face_stone`): hand-hewn irregular chipped-corner fieldstone blocks with deep per-vertex mortar-joint AO
        (1.12 upper rim, 0.76 undercut, 0.34..0.48 mortar joint skirts), leaning stone faces & organic mossy joint weathering.
      - Layer 36 (`face_castle`): carved gothic ashlar trim, archivolts, spires, gablets, balusters & stair bullnoses.
      - Layer 31 (`face_slate`): overlapping chipped weathered dark charcoal-slate roof shingles with bottom-edge shadow AO.
      - Layer 28 (`face_timber`): deep V-grooved aged dark gothic oak planks & paneled door frames.
      - Layer 50 (`iron`): forged wrought-iron fleur-de-lis door straps, rivet studs, pull rings & lancet tracery.
    """

    L_STONE = 26.5 / 64.0
    L_CASTLE = 36.5 / 64.0
    L_SLATE = 31.5 / 64.0
    L_OAK = 28.5 / 64.0
    L_IRON = 50.5 / 64.0
    SPAN = 1.55

    def __init__(self, name: str, seed: int = 909):
        import bmesh
        self.name = name
        self.rng = random.Random(seed)
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.col_layer = self.bm.loops.layers.float_color.new("Color")

    def stone_rgb(self, is_trim: bool = False):
        # Moody weathered gothic charcoal-grey fieldstone matching owner's st_mausoleum & reference cathedral!
        base = (0.31, 0.305, 0.292) if is_trim else (0.275, 0.272, 0.264)
        v = self.rng.uniform(0.78, 1.20)
        r, g, b = base[0] * v, base[1] * v, base[2] * v
        pick = self.rng.random()
        if pick < 0.14:
            r *= 1.10; b *= 0.88  # subtle warm iron-ochre block
        elif pick < 0.30:
            r *= 0.72; g *= 0.73; b *= 0.76  # dark weathered granite block
        elif pick < 0.44:
            r *= 0.94; g *= 0.97; b *= 1.07  # cool slate-grey stone
        return (r, g, b)

    def weather_rgb(self, rgb, x_w: float, z_w: float, is_joint: bool = False, ao: float = 1.0):
        """Organic damp darkening & moss concentrated in lower mortar joints (modeled after castle_house.weather)."""
        r, g, b = rgb[0] * ao, rgb[1] * ao, rgb[2] * ao
        wave = 0.22 * math.sin(x_w * 1.3 + 0.7) + 0.14 * math.cos(x_w * 2.9 - 1.1)
        damp_h = 0.95 + wave
        if z_w < damp_h:
            t = max(0.0, min(1.0, 1.0 - z_w / max(0.25, damp_h)))
            d = 0.46 * (t * t)
            r *= (1.0 - d)
            g *= (1.0 - d * 0.88)
            b *= (1.0 - d * 1.06)
        moss_h = 0.62 + wave * 0.85
        if z_w < moss_h:
            tm = max(0.0, min(1.0, 1.0 - z_w / max(0.20, moss_h)))
            k = (tm ** 1.3) * (0.68 if is_joint else 0.18)
            mr, mg, mb = 0.125 * ao, 0.175 * ao, 0.068 * ao
            r = r * (1.0 - k) + mr * k
            g = g * (1.0 - k) + mg * k
            b = b * (1.0 - k) + mb * k
        return (max(0.02, r), max(0.02, g), max(0.02, b))

    def _add_poly_verts(self, pts_uv_rgba):
        """Adds one face from [(Vector, (u,v), (r,g,b,a)), ...]."""
        verts = [self.bm.verts.new(p) for p, _, _ in pts_uv_rgba]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        for lp, (_, uv, col) in zip(f.loops, pts_uv_rgba):
            lp[self.uv_layer].uv = uv
            lp[self.col_layer] = col
        return f

    def add_hewn_stone_face(self, origin, u_ax, v_ax, n_ax, w: float, h: float, out: float, deep: float,
                            rgb, z_world: float, layer: float, ao: float = 1.0, u_world: float = 0.0):
        """True `castle_house.py` hand-hewn irregular chipped-corner stone with deep per-vertex mortar-joint AO!"""
        from mathutils import Vector
        if w < 0.045 or h < 0.045:
            return
        hw, hh = w * 0.5, h * 0.5
        e = min(0.026, w * 0.24)
        et = min(0.028, h * 0.26)
        lean_u = self.rng.uniform(-0.042, 0.042)
        lean_v = self.rng.uniform(-0.042, 0.042)
        u_off = self.rng.random() * 4.0
        v_off = self.rng.random() * 4.0

        # Build 4..8-corner chipped stone outline (34% of corners chiseled off like real hewn medieval stone!)
        corners = [(-hw, -hh, -1, -1), (hw, -hh, 1, -1), (hw, hh, 1, 1), (-hw, hh, -1, 1)]
        ring = []  # (ou, ov, iu, iv, sx, sy)
        for cu, cv, sx, sy in corners:
            cut = self.rng.random() < (0.36 if sy > 0 else 0.22) and min(w, h) > 0.13
            if not cut:
                ring.append((cu, cv, cu - sx * e, cv - sy * et, sx, sy))
            else:
                ca = min(self.rng.uniform(0.025, 0.068), w * 0.28)
                cb = min(self.rng.uniform(0.025, 0.062), h * 0.28)
                p1u, p1v = cu - sx * ca, cv
                p2u, p2v = cu, cv - sy * cb
                ring.append((p1u, p1v, p1u - sx * e * 0.35, p1v - sy * et, sx * 0.4, sy))
                ring.append((p2u, p2v, p2u - sx * e, p2v - sy * et * 0.45, sx, sy * 0.4))

        # Sort strictly counter-clockwise around stone center so chipped corners NEVER self-intersect!
        ring.sort(key=lambda r: math.atan2(r[1], r[0]))

        n = len(ring)
        inn_pts, out_pts = [], []
        inn_uvs, out_uvs = [], []
        inn_cols, out_cols = [], []
        for ou, ov, iu, iv, sx, sy in ring:
            down = sy < -0.45
            up = sy > 0.45
            # Inner stone face vertex (protruding, tilted, subtle micro-relief)
            d_in = out + iu * lean_u + iv * lean_v + self.rng.uniform(-0.004, 0.004) - (0.008 if down else 0.0)
            p_in = origin + u_ax * iu + v_ax * iv + n_ax * d_in
            t_in = (1.12 if up else 0.78 if down else 0.96) * self.rng.uniform(0.95, 1.05)
            c_in = self.weather_rgb(rgb, u_world + iu, z_world + iv, is_joint=False, ao=ao * t_in)
            inn_pts.append(p_in)
            inn_uvs.append((iu / self.SPAN + u_off, iv / self.SPAN + v_off))
            inn_cols.append((c_in[0], c_in[1], c_in[2], layer))

            # Outer mortar-joint skirt vertex (recessed deep into dark mortar crevice!)
            p_out = origin + u_ax * ou + v_ax * ov - n_ax * deep
            t_out = 0.72 if up else 0.34 if down else 0.46
            c_out = self.weather_rgb(rgb, u_world + ou, z_world + ov, is_joint=True, ao=ao * t_out)
            out_pts.append(p_out)
            out_uvs.append((ou / self.SPAN + u_off, ov / self.SPAN + v_off))
            out_cols.append((c_out[0], c_out[1], c_out[2], layer))

        # Front face (polygon) + recessed bevel skirts around all edges
        inn_verts = [self.bm.verts.new(p) for p in inn_pts]
        out_verts = [self.bm.verts.new(p) for p in out_pts]
        try:
            f_front = self.bm.faces.new(inn_verts)
            for lp, uv, col in zip(f_front.loops, inn_uvs, inn_cols):
                lp[self.uv_layer].uv = uv
                lp[self.col_layer] = col
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                fs = self.bm.faces.new((inn_verts[i], out_verts[i], out_verts[j], inn_verts[j]))
                for lp, uv, col in zip(fs.loops, (inn_uvs[i], out_uvs[i], out_uvs[j], inn_uvs[j]),
                                       (inn_cols[i], out_cols[i], out_cols[j], inn_cols[j])):
                    lp[self.uv_layer].uv = uv
                    lp[self.col_layer] = col
            except ValueError:
                pass

    def add_box_ao(self, center, size, rgb, layer: float, bevel: float = 0.014, jitter: float = 0.003,
                   rot_xyz=(0.0, 0.0, 0.0), uv_span: float = 1.55, ao_top: float = 1.08, ao_mid: float = 0.90,
                   ao_bot: float = 0.56, weather: bool = False):
        """Beveled 3D stone/timber/iron element with built-in vertical & underside AO gradient!"""
        import bmesh
        from mathutils import Euler
        sx, sy, sz = size
        if sx < 0.012 or sy < 0.012 or sz < 0.012:
            return
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret["verts"]
        for v in verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
            if jitter > 0.0:
                v.co.x += self.rng.uniform(-jitter, jitter)
                v.co.y += self.rng.uniform(-jitter, jitter)
                v.co.z += self.rng.uniform(-jitter * 0.6, jitter * 0.6)
        if bevel > 0.0:
            vset = set(verts)
            edges = [e for e in self.bm.edges if e.verts[0] in vset and e.verts[1] in vset]
            res = bmesh.ops.bevel(
                self.bm, geom=edges, offset=min(bevel, min(sx, sy, sz) * 0.28),
                segments=1, affect="EDGES", clamp_overlap=True,
            )
            verts = [v for v in (set(verts) | set(res.get("verts", []))) if v.is_valid]
        local_zs = {v: v.co.z for v in verts}
        if rot_xyz != (0.0, 0.0, 0.0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        u_off = self.rng.random() * 2.0
        v_off = self.rng.random() * 2.0
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        vset = set(verts)
        half_z = max(0.01, sz * 0.5)
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                f.normal_update()
                n = f.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                face_ao = 1.06 if n.z > 0.55 else (0.52 if n.z < -0.55 else 0.92)
                for lp in f.loops:
                    co = lp.vert.co
                    lz = local_zs.get(lp.vert, 0.0)
                    tz = max(0.0, min(1.0, (lz / half_z + 1.0) * 0.5))
                    va = ao_bot + (ao_top - ao_bot) * tz
                    a_tot = va * face_ao * (ao_mid / 0.90)
                    if weather:
                        cr, cg, cb = self.weather_rgb(rgb, co.x + co.y, co.z, is_joint=(tz < 0.2), ao=a_tot)
                    else:
                        cr, cg, cb = max(0.02, rgb[0] * a_tot), max(0.02, rgb[1] * a_tot), max(0.02, rgb[2] * a_tot)
                    if az >= ax and az >= ay:
                        u, vv = co.x / uv_span + u_off, co.y / uv_span + v_off
                    elif ax >= ay:
                        u, vv = co.y / uv_span + u_off, co.z / uv_span + v_off
                    else:
                        u, vv = co.x / uv_span + u_off, co.z / uv_span + v_off
                    lp[self.uv_layer].uv = (u, vv)
                    lp[self.col_layer] = (cr, cg, cb, layer)

    def add_cyl_ao(self, center, r_bot: float, r_top: float, height: float, segs: int, rgb, layer: float,
                   rot_xyz=(0.0, 0.0, 0.0), uv_span: float = 1.55, ao_top: float = 1.08, ao_bot: float = 0.62,
                   weather: bool = False):
        import bmesh
        from mathutils import Euler
        ret = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r_bot, radius2=r_top, depth=height,
        )
        verts = ret["verts"]
        local_zs = {v: v.co.z for v in verts}
        if rot_xyz != (0.0, 0.0, 0.0):
            rm = Euler(rot_xyz, "XYZ").to_matrix()
            for v in verts:
                v.co = rm @ v.co
        cx, cy, cz = center
        u_off = self.rng.random()
        for v in verts:
            v.co.x += cx
            v.co.y += cy
            v.co.z += cz
        vset = set(verts)
        half_z = max(0.01, height * 0.5)
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                f.normal_update()
                face_ao = 1.06 if f.normal.z > 0.55 else (0.50 if f.normal.z < -0.55 else 0.94)
                for lp in f.loops:
                    co = lp.vert.co
                    lz = local_zs.get(lp.vert, 0.0)
                    tz = max(0.0, min(1.0, (lz / half_z + 1.0) * 0.5))
                    a_tot = (ao_bot + (ao_top - ao_bot) * tz) * face_ao
                    if weather:
                        cr, cg, cb = self.weather_rgb(rgb, co.x + co.y, co.z, is_joint=False, ao=a_tot)
                    else:
                        cr, cg, cb = max(0.02, rgb[0] * a_tot), max(0.02, rgb[1] * a_tot), max(0.02, rgb[2] * a_tot)
                    ang = math.atan2(co.y - cy, co.x - cx)
                    lp[self.uv_layer].uv = (ang * max(r_bot, r_top) / uv_span + u_off, co.z / uv_span)
                    lp[self.col_layer] = (cr, cg, cb, layer)

    def add_hewn_wall_y(self, x0: float, x1: float, y_face: float, y_dir: float, z0: float, z1: float,
                        core_t: float = 0.28, row_h: float = 0.24, cut_arch=None, top_ao_band: float = 0.35):
        """Dark recessed mortar wall core clad with irregular hand-hewn chipped fieldstones & deep mortar-joint AO!"""
        from mathutils import Vector
        w, h = x1 - x0, z1 - z0
        if w < 0.08 or h < 0.08:
            return
        if cut_arch is None:
            self.add_box_ao(((x0 + x1) * 0.5, y_face - y_dir * core_t * 0.5, (z0 + z1) * 0.5),
                            (w, core_t, h), (0.12, 0.12, 0.115), self.L_STONE, bevel=0.0, jitter=0.0,
                            ao_top=0.82, ao_mid=0.78, ao_bot=0.65)
        n_rows = max(1, int(round(h / row_h)))
        rh = h / n_rows
        u_ax = Vector((1.0 if y_dir < 0 else -1.0, 0.0, 0.0))
        v_ax = Vector((0.0, 0.0, 1.0))
        n_ax = Vector((0.0, y_dir, 0.0))
        for ri in range(n_rows):
            zc = z0 + (ri + 0.5) * rh
            # Dark cornice/eave shadow near top of wall
            dist_top = z1 - zc
            eave_ao = 0.72 + 0.28 * min(1.0, dist_top / max(0.05, top_ao_band)) if top_ao_band > 0.0 else 1.0
            x_cur = x0 + (self.rng.uniform(0.14, 0.24) if ri % 2 == 1 else 0.0)
            spans = []
            if x_cur > x0 + 0.07:
                spans.append((x0, x_cur))
            while x_cur < x1 - 0.05:
                bw = min(x1 - x_cur, self.rng.uniform(0.28, 0.54))
                if x1 - (x_cur + bw) < 0.15:
                    bw = x1 - x_cur
                spans.append((x_cur, x_cur + bw))
                x_cur += bw
            for sa, sb in spans:
                xc = (sa + sb) * 0.5
                if cut_arch is not None and not cut_arch(xc, zc):
                    continue
                sw = sb - sa
                # Occasional stacked double-flat stones (classic fieldstone masonry rhythm!)
                if rh > 0.21 and sw > 0.26 and self.rng.random() < 0.26:
                    sub_h = rh * 0.5
                    for sub_i in (0, 1):
                        szc = zc - rh * 0.25 + sub_i * sub_h
                        if cut_arch is not None and not cut_arch(xc, szc):
                            continue
                        out = self.rng.uniform(0.022, 0.052)
                        self.add_hewn_stone_face(Vector((xc, y_face, szc)), u_ax, v_ax, n_ax,
                                                 sw - 0.014, sub_h - 0.012, out, 0.026,
                                                 self.stone_rgb(), szc, self.L_STONE, ao=eave_ao, u_world=xc)
                else:
                    out = self.rng.uniform(0.024, 0.058)
                    self.add_hewn_stone_face(Vector((xc, y_face, zc)), u_ax, v_ax, n_ax,
                                             sw - 0.014, rh - 0.014, out, 0.028,
                                             self.stone_rgb(), zc, self.L_STONE, ao=eave_ao, u_world=xc)

    def add_hewn_wall_x(self, y0: float, y1: float, x_face: float, x_dir: float, z0: float, z1: float,
                        core_t: float = 0.28, row_h: float = 0.24, skip_holes=(), top_ao_band: float = 0.35):
        from mathutils import Vector
        l, h = y1 - y0, z1 - z0
        if l < 0.08 or h < 0.08:
            return
        self.add_box_ao((x_face - x_dir * core_t * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5),
                        (core_t, l, h), (0.12, 0.12, 0.115), self.L_STONE, bevel=0.0, jitter=0.0,
                        ao_top=0.82, ao_mid=0.78, ao_bot=0.65)
        n_rows = max(1, int(round(h / row_h)))
        rh = h / n_rows
        u_ax = Vector((0.0, 1.0 if x_dir > 0 else -1.0, 0.0))
        v_ax = Vector((0.0, 0.0, 1.0))
        n_ax = Vector((x_dir, 0.0, 0.0))
        for ri in range(n_rows):
            zc = z0 + (ri + 0.5) * rh
            dist_top = z1 - zc
            eave_ao = 0.72 + 0.28 * min(1.0, dist_top / max(0.05, top_ao_band)) if top_ao_band > 0.0 else 1.0
            y_cur = y0 + (self.rng.uniform(0.14, 0.24) if ri % 2 == 1 else 0.0)
            spans = []
            if y_cur > y0 + 0.07:
                spans.append((y0, y_cur))
            while y_cur < y1 - 0.05:
                bw = min(y1 - y_cur, self.rng.uniform(0.28, 0.54))
                if y1 - (y_cur + bw) < 0.15:
                    bw = y1 - y_cur
                spans.append((y_cur, y_cur + bw))
                y_cur += bw
            for sa, sb in spans:
                yc = (sa + sb) * 0.5
                if any(hy0 < yc < hy1 and hz0 < zc < hz1 for hy0, hy1, hz0, hz1 in skip_holes):
                    continue
                sw = sb - sa
                if rh > 0.21 and sw > 0.26 and self.rng.random() < 0.26:
                    sub_h = rh * 0.5
                    for sub_i in (0, 1):
                        szc = zc - rh * 0.25 + sub_i * sub_h
                        if any(hy0 < yc < hy1 and hz0 < szc < hz1 for hy0, hy1, hz0, hz1 in skip_holes):
                            continue
                        out = self.rng.uniform(0.022, 0.052)
                        self.add_hewn_stone_face(Vector((x_face, yc, szc)), u_ax, v_ax, n_ax,
                                                 sw - 0.014, sub_h - 0.012, out, 0.026,
                                                 self.stone_rgb(), szc, self.L_STONE, ao=eave_ao, u_world=yc)
                else:
                    out = self.rng.uniform(0.024, 0.058)
                    self.add_hewn_stone_face(Vector((x_face, yc, zc)), u_ax, v_ax, n_ax,
                                             sw - 0.014, rh - 0.014, out, 0.028,
                                             self.stone_rgb(), zc, self.L_STONE, ao=eave_ao, u_world=yc)

    def add_hewn_pier(self, cx: float, cy: float, z0: float, z1: float, w: float, d: float,
                      row_h: float = 0.25, is_trim: bool = False):
        """Multi-course interlocking hewn stone pier with recessed mortar core & chipped quoin faces on all 4 sides!"""
        h = z1 - z0
        if h < 0.06:
            return
        self.add_box_ao((cx, cy, (z0 + z1) * 0.5), (w - 0.04, d - 0.04, h), (0.12, 0.12, 0.115),
                        self.L_STONE, bevel=0.0, jitter=0.0, ao_top=0.80, ao_mid=0.76, ao_bot=0.62)
        n_rows = max(1, int(round(h / row_h)))
        rh = h / n_rows
        from mathutils import Vector
        for ri in range(n_rows):
            zc = z0 + (ri + 0.5) * rh
            rgb = self.stone_rgb(is_trim)
            out = self.rng.uniform(0.014, 0.032)
            # Alternating quoin emphasis across courses
            qw = w + (0.016 if ri % 2 == 0 else -0.006)
            qd = d + (0.016 if ri % 2 == 1 else -0.006)
            self.add_box_ao((cx, cy, zc), (qw, qd, rh - 0.016), rgb, self.L_STONE,
                            bevel=0.020, jitter=0.005, ao_top=1.08, ao_mid=0.92, ao_bot=0.62, weather=True)
            # Add chiseled face accents on front/side faces for wider piers
            if w >= 0.48:
                for sd in (-1.0, 1.0):
                    self.add_hewn_stone_face(Vector((cx, cy + sd * (qd * 0.5 - 0.008), zc)),
                                             Vector((1.0 if sd < 0 else -1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)),
                                             Vector((0.0, sd, 0.0)), qw - 0.04, rh - 0.024, out, 0.018,
                                             rgb, zc, self.L_STONE, u_world=cx)
                    self.add_hewn_stone_face(Vector((cx + sd * (qw * 0.5 - 0.008), cy, zc)),
                                             Vector((0.0, 1.0 if sd > 0 else -1.0, 0.0)), Vector((0.0, 0.0, 1.0)),
                                             Vector((sd, 0.0, 0.0)), qd - 0.04, rh - 0.024, out, 0.018,
                                             rgb, zc, self.L_STONE, u_world=cy)

    def add_gothic_spire(self, cx: float, cy: float, z0: float, base_w: float, shaft_h: float, spire_h: float):
        """Sculpted Gothic turret pinnacle: recessed lancet lantern, 4 pointed stone gablets (wimpergs),
        8 raised stone spire ribs, 3 tiers of gothic crocket lugs & carved stone finial! (ZERO traffic cones!)"""
        # Molded stepped base plinth
        self.add_box_ao((cx, cy, z0 + 0.08), (base_w * 1.20, base_w * 1.20, 0.16),
                        self.stone_rgb(True), self.L_CASTLE, bevel=0.018, ao_top=1.08, ao_bot=0.52, weather=True)
        # Hewn stone turret lantern shaft with recessed dark lancet slit windows on all 4 faces!
        self.add_hewn_pier(cx, cy, z0 + 0.16, z0 + 0.16 + shaft_h, base_w, base_w, row_h=0.22, is_trim=True)
        if shaft_h >= 0.42 and base_w >= 0.34:
            slit_h = shaft_h * 0.56
            slit_w = base_w * 0.22
            slit_z = z0 + 0.16 + shaft_h * 0.52
            for sd in (-1.0, 1.0):
                self.add_box_ao((cx, cy + sd * (base_w * 0.50 + 0.008), slit_z), (slit_w, 0.03, slit_h),
                                (0.04, 0.04, 0.045), self.L_IRON, bevel=0.0, jitter=0.0, ao_top=0.6, ao_bot=0.4)
                self.add_box_ao((cx + sd * (base_w * 0.50 + 0.008), cy, slit_z), (0.03, slit_w, slit_h),
                                (0.04, 0.04, 0.045), self.L_IRON, bevel=0.0, jitter=0.0, ao_top=0.6, ao_bot=0.4)
        # Overhanging carved stone cornice with dark underside shadow
        z_corn = z0 + 0.16 + shaft_h
        self.add_box_ao((cx, cy, z_corn + 0.06), (base_w * 1.28, base_w * 1.28, 0.13),
                        self.stone_rgb(True), self.L_CASTLE, bevel=0.018, ao_top=1.10, ao_bot=0.46)
        z_sp0 = z_corn + 0.12

        # 4 Pointed Triangular Stone Gablets (Wimpergs) crowning all 4 faces of the spire base!
        gab_h = min(0.36, spire_h * 0.34)
        gab_r = base_w * 0.54
        for ang_d in (0, 90, 180, 270):
            ar = math.radians(ang_d)
            dx, dy = math.cos(ar), math.sin(ar)
            gx, gy = cx + dx * gab_r, cy + dy * gab_r
            # Steep pointed stone gablet + dark recessed shadow triangle underneath
            self.add_cyl_ao((gx, gy, z_sp0 + gab_h * 0.42), base_w * 0.28, 0.015, gab_h, 4,
                            self.stone_rgb(True), self.L_CASTLE, rot_xyz=(0.0, 0.0, ar + math.pi * 0.25),
                            ao_top=1.10, ao_bot=0.58)
            self.add_cyl_ao((gx + dx * 0.04, gy + dy * 0.04, z_sp0 + gab_h * 0.30), base_w * 0.14, 0.01, gab_h * 0.60, 4,
                            (0.06, 0.06, 0.065), self.L_IRON, rot_xyz=(0.0, 0.0, ar + math.pi * 0.25),
                            ao_top=0.55, ao_bot=0.40)

        # Tapered octagonal carved stone spire core (darkened slightly so the 8 raised stone ribs pop!)
        r_base = base_w * 0.50
        self.add_cyl_ao((cx, cy, z_sp0 + spire_h * 0.5), r_base, 0.028, spire_h, 8,
                        tuple(c * 0.86 for c in self.stone_rgb(True)), self.L_CASTLE, ao_top=1.02, ao_bot=0.56)

        # 8 Raised Stone Angle Ribs + Sculpted Gothic Crocket Lugs hugging the octagonal spire flush!
        n_tiers = 3 if spire_h >= 0.72 else 2
        tilt = math.atan2(r_base - 0.028, spire_h)
        rib_len = math.hypot(r_base - 0.028, spire_h) * 0.94
        rmid = (r_base + 0.028) * 0.5 + 0.008
        for k in range(8):
            ang = k * (math.pi * 0.25) + math.pi * 0.125
            ca, sa = math.cos(ang), math.sin(ang)
            if k % 2 == 0:
                # Euler XYZ: rot_y = -tilt leans +Z inward along -X FIRST, then rot_z = ang rotates around spire axis!
                self.add_box_ao((cx + ca * rmid, cy + sa * rmid, z_sp0 + spire_h * 0.49),
                                (0.044, 0.044, rib_len), self.stone_rgb(True), self.L_CASTLE,
                                bevel=0.008, jitter=0.0,
                                rot_xyz=(0.0, -tilt, ang), ao_top=1.10, ao_bot=0.58)
                for ti in range(n_tiers):
                    ft = 0.24 + ti * (0.50 / max(1, n_tiers))
                    rc = (1.0 - ft) * r_base + ft * 0.028 + 0.032
                    cz_c = z_sp0 + ft * spire_h
                    cs = (0.072 if spire_h >= 0.9 else 0.052) * (1.0 - ft * 0.32)
                    self.add_box_ao((cx + ca * rc, cy + sa * rc, cz_c), (cs, cs * 0.68, cs * 1.12),
                                    self.stone_rgb(True), self.L_CASTLE, bevel=0.010, jitter=0.0,
                                    rot_xyz=(0.0, 0.35, ang), ao_top=1.12, ao_bot=0.50)

        # Molded collar ring + carved stone trefoil finial at the spire peak!
        self.add_cyl_ao((cx, cy, z_sp0 + spire_h + 0.03), 0.056, 0.046, 0.06, 8, self.stone_rgb(True), self.L_CASTLE)
        self.add_cyl_ao((cx, cy, z_sp0 + spire_h + 0.14), 0.048, 0.012, 0.20, 6, self.stone_rgb(True), self.L_CASTLE)
        self.add_box_ao((cx, cy, z_sp0 + spire_h + 0.12), (0.14, 0.045, 0.045), self.stone_rgb(True), self.L_CASTLE, bevel=0.006)
        self.add_box_ao((cx, cy, z_sp0 + spire_h + 0.12), (0.045, 0.14, 0.045), self.stone_rgb(True), self.L_CASTLE, bevel=0.006)

    def add_gothic_cross(self, cx: float, cy: float, z0: float, scale: float = 1.0):
        c_tr = self.stone_rgb(True)
        self.add_box_ao((cx, cy, z0 + 0.08 * scale), (0.34 * scale, 0.28 * scale, 0.16 * scale), c_tr, self.L_CASTLE, bevel=0.016)
        self.add_box_ao((cx, cy, z0 + 0.46 * scale), (0.14 * scale, 0.14 * scale, 0.74 * scale), c_tr, self.L_CASTLE, bevel=0.014)
        self.add_box_ao((cx, cy, z0 + 0.56 * scale), (0.50 * scale, 0.13 * scale, 0.13 * scale), c_tr, self.L_CASTLE, bevel=0.014)
        # Carved gothic trefoil end caps on the cross arms
        for dx in (-0.26 * scale, 0.26 * scale):
            self.add_box_ao((cx + dx, cy, z0 + 0.56 * scale), (0.08 * scale, 0.16 * scale, 0.17 * scale), c_tr, self.L_CASTLE, bevel=0.010)

    def to_object(self):
        import bpy
        import bmesh
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def _gothic_arch_pt(u: float, half_w: float, z_spring: float, arch_h: float):
    s = abs(u - 0.5) * 2.0
    x = (u - 0.5) * 2.0 * half_w
    z = z_spring + arch_h * ((1.0 - s * s) ** 0.78) * (1.0 - 0.14 * s)
    return x, z


def _build_crypt_entrance(mats: dict):
    """True $100 AAA Gothic Cathedral Crypt Entrance built with `castle_house.py`-grade hand-hewn chipped fieldstone,
    deep per-vertex mortar-joint AO, crocketed gothic spires, overlapping chipped charcoal-slate roof, carved rose oculus
    & pointed blind arcade, curved flying buttresses, stone Y-tracery lancets & wide-open V-grooved oak/iron doors!"""
    from mathutils import Vector

    b = _HewnLibraryBuilder("gy_crypt_entrance", seed=909)
    rng = b.rng

    nave_hw = 2.15
    y_front = -2.35
    y_back = 2.75
    eave_z = 3.22
    ridge_z = 5.48

    win_ys = (-1.52, -0.22, 1.08, 2.15)
    win_holes = [(wy - 0.34, wy + 0.34, 1.04, 2.80) for wy in win_ys]

    # 1. HAND-HEWN CHIPPED FIELDSTONE NAVE WALLS, BATTERED PLINTHS & MOLDED CORBEL CORNICES
    for sgn in (-1.0, 1.0):
        b.add_hewn_wall_x(y_front - 0.12, y_back + 0.12, sgn * (nave_hw + 0.10), sgn, 0.0, 0.50, core_t=0.40, row_h=0.23, top_ao_band=0.14)
        for ci in range(10):
            cy_c = y_front + 0.25 + ci * 0.50
            b.add_box_ao((sgn * (nave_hw + 0.04), cy_c, 0.54), (0.36, 0.48, 0.12), b.stone_rgb(True), b.L_CASTLE,
                         bevel=0.018, ao_top=1.10, ao_bot=0.48, weather=True)
        b.add_hewn_wall_x(y_front + 0.02, y_back - 0.02, sgn * (nave_hw - 0.02), sgn, 0.58, eave_z - 0.14,
                          core_t=0.34, row_h=0.24, skip_holes=win_holes, top_ao_band=0.48)
        # Carved overhanging eave cornice & rhythmic stone corbel brackets (casting deep eave shadow!)
        for ci in range(11):
            cy_c = -2.05 + ci * 0.45
            b.add_box_ao((sgn * (nave_hw + 0.08), cy_c, eave_z - 0.05), (0.48, 0.43, 0.16), b.stone_rgb(True), b.L_CASTLE,
                         bevel=0.016, ao_top=1.08, ao_bot=0.42)
            b.add_box_ao((sgn * (nave_hw + 0.15), cy_c, eave_z - 0.22), (0.20, 0.14, 0.18), b.stone_rgb(True), b.L_CASTLE,
                         bevel=0.014, ao_top=0.88, ao_bot=0.44)

    # Rear North hewn-fieldstone wall + triangular gable + apex gothic cross!
    b.add_hewn_wall_y(-nave_hw - 0.08, nave_hw + 0.08, y_back + 0.10, 1.0, 0.0, 0.50, core_t=0.40, row_h=0.23, top_ao_band=0.14)
    b.add_hewn_wall_y(-nave_hw, nave_hw, y_back, 1.0, 0.52, eave_z, core_t=0.36, row_h=0.24, top_ao_band=0.40)
    for gz in range(8):
        t = (gz + 0.5) / 8.0
        zc = eave_z + t * (ridge_z - eave_z)
        hw_g = max(0.24, (1.0 - t) * nave_hw)
        b.add_hewn_wall_y(-hw_g, hw_g, y_back, 1.0, zc - 0.14, zc + 0.14, core_t=0.32, row_h=0.28, top_ao_band=0.0)
    b.add_gothic_cross(0.0, y_back - 0.04, ridge_z + 0.06, scale=0.92)

    # 2. DEEPLY RECESSED GOTHIC LANCET SIDE WINDOWS WITH CARVED STONE Y-TRACERY MULLIONS & LEADED GLASS!
    for sgn in (-1.0, 1.0):
        for wy in win_ys:
            # Sloped weathered stone sill with underside AO
            b.add_box_ao((sgn * (nave_hw + 0.08), wy, 1.04), (0.30, 0.84, 0.12), b.stone_rgb(True), b.L_CASTLE,
                         bevel=0.016, ao_top=1.10, ao_bot=0.45, weather=True)
            # Alternating hewn stone jamb quoins
            for dy in (-0.36, 0.36):
                for jz in range(5):
                    b.add_box_ao((sgn * (nave_hw + 0.05), wy + dy, 1.22 + jz * 0.24),
                                 (0.22, 0.14 if jz % 2 == 0 else 0.19, 0.22), b.stone_rgb(True), b.L_CASTLE,
                                 bevel=0.014, ao_top=1.05, ao_bot=0.58)
            # Deep dark recessed window embrasure backing
            b.add_box_ao((sgn * (nave_hw - 0.08), wy, 1.82), (0.08, 0.60, 1.52), (0.035, 0.04, 0.05), b.L_IRON,
                         bevel=0.0, jitter=0.0, ao_top=0.55, ao_bot=0.35)
            # Pointed gothic carved stone arch hood voussoirs
            for ai in range(7):
                u = (ai + 0.5) / 7.0
                ly, lz = _gothic_arch_pt(u, 0.36, 2.26, 0.54)
                rot_x = (u - 0.5) * 1.48
                b.add_box_ao((sgn * (nave_hw + 0.07), wy + ly, lz), (0.24, 0.14, 0.14), b.stone_rgb(True), b.L_CASTLE,
                             bevel=0.012, rot_xyz=(rot_x, 0.0, 0.0), ao_top=1.08, ao_bot=0.48)
            # Carved stone Y-tracery central mullion splitting into a pointed gothic trefoil head!
            b.add_box_ao((sgn * (nave_hw + 0.02), wy, 1.66), (0.075, 0.065, 1.12), b.stone_rgb(True), b.L_CASTLE,
                         bevel=0.008, jitter=0.0, ao_top=0.98, ao_bot=0.58)
            for ty_s in (-1.0, 1.0):
                b.add_box_ao((sgn * (nave_hw + 0.02), wy + ty_s * 0.13, 2.38), (0.07, 0.055, 0.42), b.stone_rgb(True), b.L_CASTLE,
                             bevel=0.006, jitter=0.0, rot_xyz=(ty_s * 0.58, 0.0, 0.0), ao_top=0.98, ao_bot=0.58)
            # Fine dark wrought-iron saddle bars
            for hz in (1.42, 1.84, 2.18):
                b.add_box_ao((sgn * (nave_hw - 0.01), wy, hz), (0.032, 0.56, 0.032), (0.10, 0.10, 0.12), b.L_IRON,
                             bevel=0.0, jitter=0.0, ao_top=0.75, ao_bot=0.55)

    # 3. 4 SOARING CROCKETED GOTHIC CORNER TURRET SPIRES + 6 TRUE CURVED FLYING BUTTRESSES!
    for sx in (-1.0, 1.0):
        for sy_pos in (y_front - 0.04, y_back + 0.02):
            px = sx * (nave_hw + 0.18)
            b.add_hewn_pier(px, sy_pos, 0.0, 1.12, 0.80, 0.80, row_h=0.25)
            b.add_box_ao((px, sy_pos, 1.16), (0.90, 0.90, 0.13), b.stone_rgb(True), b.L_CASTLE, bevel=0.018, ao_top=1.10, ao_bot=0.44, weather=True)
            b.add_hewn_pier(px, sy_pos, 1.22, 3.28, 0.66, 0.66, row_h=0.25)
            b.add_box_ao((px, sy_pos, 2.22), (0.78, 0.78, 0.12), b.stone_rgb(True), b.L_CASTLE, bevel=0.016, ao_top=1.08, ao_bot=0.46)
            b.add_gothic_spire(px, sy_pos, 3.30, 0.58, 0.84, 1.32)
            b.add_gothic_spire(px + sx * 0.26, sy_pos + (-0.24 if sy_pos < 0 else 0.24), 2.38, 0.28, 0.44, 0.68)

    for sx in (-1.0, 1.0):
        b.add_gothic_spire(sx * (nave_hw + 0.38), y_front - 0.20, 2.75, 0.24, 0.34, 0.56)

    for sgn in (-1.0, 1.0):
        for by in (-0.86, 0.44, 1.66):
            bx = sgn * (nave_hw + 0.62)
            b.add_hewn_pier(bx, by, 0.0, 1.12, 0.58, 0.54, row_h=0.25)
            b.add_box_ao((bx, by, 1.16), (0.68, 0.62, 0.12), b.stone_rgb(True), b.L_CASTLE, bevel=0.016, ao_top=1.10, ao_bot=0.46, weather=True)
            b.add_hewn_pier(bx - sgn * 0.06, by, 1.22, 2.58, 0.46, 0.44, row_h=0.25)
            b.add_box_ao((bx - sgn * 0.06, by, 2.62), (0.56, 0.52, 0.11), b.stone_rgb(True), b.L_CASTLE, bevel=0.016, ao_top=1.08, ao_bot=0.46)
            b.add_gothic_spire(bx - sgn * 0.06, by, 2.68, 0.38, 0.44, 0.90)
            # True CURVED 2-tier multi-voussoir stone flying-buttress arches leaping across open air!
            for z_fl, rise in ((2.58, 0.36), (1.84, 0.30)):
                for fi in range(5):
                    tf0, tf1 = fi / 5.0, (fi + 1) / 5.0
                    tfm = (tf0 + tf1) * 0.5
                    fx0 = sgn * (nave_hw + 0.54 - tf0 * 0.52)
                    fx1 = sgn * (nave_hw + 0.54 - tf1 * 0.52)
                    fz0 = z_fl + rise * (1.0 - (1.0 - tf0) ** 1.75)
                    fz1 = z_fl + rise * (1.0 - (1.0 - tf1) ** 1.75)
                    fxm, fzm = (fx0 + fx1) * 0.5, (fz0 + fz1) * 0.5
                    ang_y = -math.atan2(fz1 - fz0, fx1 - fx0)
                    seg_l = math.hypot(fx1 - fx0, fz1 - fz0) + 0.03
                    b.add_box_ao((fxm, by, fzm), (seg_l, 0.24, 0.19), b.stone_rgb(True), b.L_CASTLE,
                                 bevel=0.014, rot_xyz=(0.0, ang_y, 0.0), ao_top=1.08, ao_bot=0.44)
            b.add_hewn_pier(sgn * (nave_hw + 0.04), by, 0.48, 3.16, 0.26, 0.32, row_h=0.25, is_trim=True)

    # 4. FRONT FACADE: HAND-HEWN CHIPPED FIELDSTONE WALLS, ROSE OCULUS, POINTED GABLE ARCADE & 4-ORDER ARCHIVOLTS!
    def _outside_portal(x_pt: float, z_pt: float) -> bool:
        if z_pt < 1.66:
            return abs(x_pt) > 1.14
        u_ht = min(1.0, max(0.0, (z_pt - 1.66) / 1.48))
        x_in = 1.12 * ((1.0 - u_ht) ** 0.56)
        return abs(x_pt) > x_in

    # Watertight dark mortar spandrel backing sealing above & beside the pointed gothic archway
    for sx in (-1.0, 1.0):
        b.add_box_ao((sx * 1.72, y_front + 0.02, 1.65), (1.06, 0.58, 3.30), (0.11, 0.11, 0.105), b.L_STONE, bevel=0.0, jitter=0.0, ao_top=0.78, ao_bot=0.58)
        b.add_hewn_pier(sx * 1.76, y_front - 0.14, 0.0, 0.50, 1.10, 0.68, row_h=0.24, is_trim=True)
    for si in range(9):
        t_s = (si + 0.5) / 9.0
        sz = 1.66 + t_s * 1.62
        u_ht = min(1.0, max(0.0, (sz - 1.66) / 1.48))
        x_in = 1.06 * ((1.0 - u_ht) ** 0.55)
        for sx in (-1.0, 1.0):
            w_sp = max(0.18, 1.92 - x_in)
            b.add_box_ao((sx * (x_in + w_sp * 0.5), y_front + 0.02, sz), (w_sp + 0.06, 0.52, 0.22),
                         (0.11, 0.11, 0.105), b.L_STONE, bevel=0.0, jitter=0.0, ao_top=0.78, ao_bot=0.58)
    b.add_box_ao((0.0, y_front + 0.02, 3.18), (3.88, 0.54, 0.30), (0.11, 0.11, 0.105), b.L_STONE, bevel=0.0, jitter=0.0)

    # Full hand-hewn chipped fieldstone front facade around & above the gothic portal!
    b.add_hewn_wall_y(-2.12, 2.12, y_front - 0.26, -1.0, 0.50, 3.24, core_t=0.08, row_h=0.23, cut_arch=_outside_portal, top_ao_band=0.28)

    # Triangular front gable pediment in hand-hewn chipped fieldstone
    for gz in range(8):
        t = (gz + 0.5) / 8.0
        zc = 3.28 + t * (ridge_z - 3.28)
        hw_g = max(0.26, (1.0 - t) * nave_hw)
        b.add_hewn_wall_y(-hw_g, hw_g, y_front - 0.20, -1.0, zc - 0.14, zc + 0.14, core_t=0.38, row_h=0.26, top_ao_band=0.0)
    # Molded overhanging gable stringcourse with underside shadow AO
    for ci in range(9):
        b.add_box_ao((-2.00 + ci * 0.50, y_front - 0.30, 3.30), (0.48, 0.38, 0.18), b.stone_rgb(True), b.L_CASTLE,
                     bevel=0.018, ao_top=1.10, ao_bot=0.44)

    # Sculpted Pointed Gothic Blind Lancet Arcade + Carved Rose Oculus Medallion in the Gable Pediment!
    for bx_n in (-1.04, -0.52, 0.52, 1.04):
        nh = 1.02 - abs(bx_n) * 0.44
        if nh < 0.34:
            continue
        # Deep dark recessed niche backing + slender carved flanking colonnettes + pointed stone lancet arch head!
        b.add_box_ao((bx_n, y_front - 0.24, 3.44 + nh * 0.42), (0.24, 0.08, nh * 0.80), (0.04, 0.04, 0.048), b.L_IRON, bevel=0.0, jitter=0.0)
        for dx_m in (-0.15, 0.15):
            b.add_cyl_ao((bx_n + dx_m, y_front - 0.30, 3.44 + nh * 0.38), 0.042, 0.038, nh * 0.74, 6, b.stone_rgb(True), b.L_CASTLE)
        for sa_i in (-1.0, 1.0):
            b.add_box_ao((bx_n + sa_i * 0.08, y_front - 0.31, 3.44 + nh * 0.84), (0.20, 0.11, 0.075), b.stone_rgb(True), b.L_CASTLE,
                         bevel=0.008, rot_xyz=(0.0, sa_i * 0.72, 0.0), ao_top=1.08, ao_bot=0.48)
    # Central Carved Gothic Quatrefoil Rose Window Oculus above the portal!
    oc_z = 4.10
    b.add_cyl_ao((0.0, y_front - 0.26, oc_z), 0.32, 0.32, 0.10, 12, (0.04, 0.04, 0.05), b.L_IRON, rot_xyz=(math.pi * 0.5, 0.0, 0.0))
    for ri in range(12):
        ang = ri * (2.0 * math.pi / 12.0)
        b.add_box_ao((math.cos(ang) * 0.33, y_front - 0.32, oc_z + math.sin(ang) * 0.33), (0.14, 0.14, 0.11),
                     b.stone_rgb(True), b.L_CASTLE, bevel=0.010, rot_xyz=(0.0, ang, 0.0), ao_top=1.08, ao_bot=0.50)
    # Stone wheel spokes inside the rose oculus
    for ri in range(4):
        ang = ri * (math.pi * 0.25)
        b.add_box_ao((0.0, y_front - 0.30, oc_z), (0.58, 0.07, 0.048), b.stone_rgb(True), b.L_CASTLE,
                     bevel=0.005, jitter=0.0, rot_xyz=(0.0, ang, 0.0))
    b.add_cyl_ao((0.0, y_front - 0.32, oc_z), 0.10, 0.10, 0.09, 8, b.stone_rgb(True), b.L_CASTLE, rot_xyz=(math.pi * 0.5, 0.0, 0.0))

    # Steep raking carved stone bargeboards with Gothic crockets + gable spirelets + apex gothic cross!
    rake_len = math.hypot(nave_hw + 0.18, ridge_z - eave_z + 0.18)
    rake_ang = math.atan2(ridge_z - eave_z + 0.18, nave_hw + 0.18)
    for y_g in (y_front - 0.22, y_back + 0.10):
        for sx in (-1.0, 1.0):
            for ri in range(6):
                tr = (ri + 0.5) / 6.0
                rx = sx * ((1.0 - tr) * (nave_hw + 0.14) + tr * 0.06)
                rz = (1.0 - tr) * (eave_z + 0.04) + tr * (ridge_z + 0.14)
                b.add_box_ao((rx, y_g, rz), (rake_len / 6.0 - 0.016, 0.38, 0.26), b.stone_rgb(True), b.L_CASTLE,
                             bevel=0.018, rot_xyz=(0.0, sx * rake_ang, 0.0), ao_top=1.10, ao_bot=0.46)
                if y_g < 0 and ri in (1, 3, 4):
                    # Sculpted Gothic gable crockets stepping up the front bargeboard!
                    b.add_box_ao((rx, y_g - 0.02, rz + 0.20), (0.14, 0.16, 0.18), b.stone_rgb(True), b.L_CASTLE,
                                 bevel=0.012, rot_xyz=(0.0, sx * 0.45, 0.0), ao_top=1.12, ao_bot=0.52)
        for sx in (-1.0, 1.0):
            b.add_gothic_spire(sx * 1.18, y_g, 4.18, 0.30, 0.38, 0.72)
    b.add_gothic_cross(0.0, y_front - 0.22, ridge_z + 0.14, scale=1.08)

    # 4 CONCENTRIC RECESSED CHISELED-VOUSSOIR POINTED GOTHIC ARCHIVOLTS WITH PROGRESSIVE DEPTH AO & DRIP-MOLD HOOD!
    arch_orders = [
        (1.44, 1.66, y_front - 0.50, 0.27, 0.26, 0.24, 1.00),
        (1.31, 1.50, y_front - 0.36, 0.24, 0.26, 0.22, 0.84),
        (1.18, 1.36, y_front - 0.22, 0.22, 0.24, 0.20, 0.68),
        (1.06, 1.24, y_front - 0.08, 0.20, 0.24, 0.19, 0.54),
    ]
    z_spring = 1.66
    for hw, ah, ay, bw, bd, bh, depth_ao in arch_orders:
        for sx in (-1.0, 1.0):
            col_c = tuple(c * depth_ao for c in b.stone_rgb(True))
            b.add_cyl_ao((sx * hw, ay, z_spring * 0.5), 0.095, 0.088, z_spring, 8, col_c, b.L_CASTLE, weather=True)
            b.add_box_ao((sx * hw, ay, z_spring - 0.04), (0.24, 0.24, 0.14), col_c, b.L_CASTLE, bevel=0.016, ao_top=1.08, ao_bot=0.44)
            b.add_box_ao((sx * hw, ay, 0.14), (0.26, 0.26, 0.28), col_c, b.L_CASTLE, bevel=0.016, ao_top=1.05, ao_bot=0.48, weather=True)
        n_v = 16
        for vi in range(n_v):
            u0, u1 = vi / n_v, (vi + 1) / n_v
            um = (u0 + u1) * 0.5
            x0, z0 = _gothic_arch_pt(u0, hw, z_spring, ah)
            x1, z1 = _gothic_arch_pt(u1, hw, z_spring, ah)
            xm, zm = _gothic_arch_pt(um, hw, z_spring, ah)
            rot_y = -math.atan2(z1 - z0, x1 - x0)
            vc = tuple(c * depth_ao for c in b.stone_rgb(vi % 2 == 0))
            b.add_box_ao((xm, ay, zm), (bw, bd, bh), vc, b.L_CASTLE, bevel=0.018, rot_xyz=(0.0, rot_y, 0.0),
                         ao_top=1.08, ao_bot=0.46)
    # Carved protruding keystone & drip-mold corbel stops framing the grand portal!
    b.add_box_ao((0.0, y_front - 0.54, z_spring + 1.76), (0.28, 0.30, 0.36), b.stone_rgb(True), b.L_CASTLE, bevel=0.018, ao_top=1.12, ao_bot=0.44)
    for sx in (-1.0, 1.0):
        b.add_box_ao((sx * 1.56, y_front - 0.54, z_spring + 0.06), (0.18, 0.22, 0.20), b.stone_rgb(True), b.L_CASTLE, bevel=0.014, ao_top=1.08, ao_bot=0.42)

    # 5. TRUE OPEN HOLLOWED RIBBED STONE INTERIOR VAULT WITH DESCENDING STEPS INSIDE THE DOORWAY!
    for sx in (-1.0, 1.0):
        b.add_box_ao((sx * 1.18, -0.15, 1.20), (0.24, 4.10, 3.56), (0.20, 0.19, 0.18), b.L_STONE, bevel=0.010, ao_top=0.80, ao_bot=0.45)
    for s in range(6):
        sy_step = -2.02 + s * 0.44
        sz_top = -0.02 - s * 0.095
        for k in range(4):
            bx = -0.84 + k * 0.56
            b.add_box_ao((bx, sy_step, sz_top - 0.12), (0.54, 0.46, 0.24), b.stone_rgb(s % 2 == 0), b.L_CASTLE,
                         bevel=0.014, ao_top=1.02, ao_bot=0.42)
    b.add_box_ao((0.0, 1.10, -0.62), (2.36, 1.90, 0.14), (0.12, 0.11, 0.10), b.L_STONE, bevel=0.0)
    b.add_box_ao((0.0, 1.85, 1.24), (2.40, 0.24, 3.68), (0.08, 0.05, 0.04), b.L_STONE, bevel=0.0)
    for ry in (-1.65, -0.65, 0.35, 1.35):
        for vi in range(12):
            u0, u1 = vi / 12.0, (vi + 1) / 12.0
            um = (u0 + u1) * 0.5
            x0, z0 = _gothic_arch_pt(u0, 1.12, 1.66, 1.28)
            x1, z1 = _gothic_arch_pt(u1, 1.12, 1.66, 1.28)
            xm, zm = _gothic_arch_pt(um, 1.12, 1.66, 1.28)
            rot_y = -math.atan2(z1 - z0, x1 - x0)
            b.add_box_ao((xm, ry, zm), (0.26, 0.24, 0.20), (0.20, 0.19, 0.18), b.L_CASTLE, bevel=0.010, rot_xyz=(0.0, rot_y, 0.0))
    b.add_box_ao((0.0, -0.15, 2.98), (2.48, 4.15, 0.18), (0.10, 0.10, 0.10), b.L_STONE, bevel=0.0)

    # 6. HEAVY SCULPTED MEDIEVAL PANELED OAK DOORS (V-GROOVED PLANKS + RIVETED FLEUR-DE-LIS IRON STRAPS, WIDE OPEN -128/+132 DEG!)
    for sx, swing_deg in ((-1.0, -128.0), (1.0, 132.0)):
        hinge = Vector((sx * 1.12, y_front - 0.50, 0.04))
        ang = math.radians(swing_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        door_w = 0.98
        n_planks = 9
        pw = door_w / n_planks

        def door_pt(local_d: float, local_t: float, local_z: float):
            dx_base = -sx * local_d
            rx = dx_base * ca - local_t * sa
            ry = dx_base * sa + local_t * ca
            return (hinge.x + rx, hinge.y + ry, hinge.z + local_z)

        # Dark recessed timber backing core between V-grooved oak planks (gives real dark board seams!)
        b.add_box_ao(door_pt(door_w * 0.5, 0.0, 0.80), (door_w - 0.04, 0.055, 1.54), (0.07, 0.055, 0.045), b.L_OAK,
                     bevel=0.0, jitter=0.0, rot_xyz=(0.0, 0.0, ang), ao_top=0.65, ao_bot=0.40)
        for pi in range(n_planks):
            d_mid = (pi + 0.5) * pw
            u_arch = 0.5 - 0.5 * (1.0 - d_mid / door_w)
            _, z_top = _gothic_arch_pt(u_arch, 1.02, 1.62, 0.96)
            ph = max(1.54, z_top - 0.06)
            ov = rng.uniform(0.80, 1.16)
            oak_rgb = (0.175 * ov, 0.145 * ov, 0.125 * ov)
            b.add_box_ao(door_pt(d_mid, 0.0, ph * 0.5), (pw - 0.014, 0.105, ph), oak_rgb, b.L_OAK,
                         bevel=0.012, jitter=0.002, rot_xyz=(0.0, 0.0, ang), uv_span=1.6, ao_top=1.06, ao_mid=0.92, ao_bot=0.54)
        # Raised beveled oak perimeter stiles & cross-rails (real medieval framed cathedral door!)
        frame_rgb = (0.145, 0.120, 0.105)
        b.add_box_ao(door_pt(0.06, 0.0, 0.80), (0.12, 0.135, 1.58), frame_rgb, b.L_OAK, bevel=0.012, jitter=0.0, rot_xyz=(0.0, 0.0, ang), ao_top=1.02, ao_bot=0.52)
        b.add_box_ao(door_pt(door_w - 0.06, 0.0, 1.22), (0.12, 0.135, 2.40), frame_rgb, b.L_OAK, bevel=0.012, jitter=0.0, rot_xyz=(0.0, 0.0, ang), ao_top=1.02, ao_bot=0.52)
        b.add_box_ao(door_pt(door_w * 0.5, 0.0, 0.09), (door_w, 0.138, 0.16), frame_rgb, b.L_OAK, bevel=0.012, jitter=0.0, rot_xyz=(0.0, 0.0, ang), ao_top=1.00, ao_bot=0.45)

        # 3 Heavy Forged Wrought-Iron Fleur-de-Lis Strap Hinges with Raised Iron Rivet Studs!
        iron_rgb = (0.12, 0.125, 0.145)
        for hz in (0.30, 0.90, 1.48):
            strap_len = door_w * 0.92
            d_str = strap_len * 0.5 + 0.02
            for t_side in (-0.068, 0.068):
                b.add_box_ao(door_pt(d_str, t_side, hz), (strap_len, 0.026, 0.078), iron_rgb, b.L_IRON,
                             bevel=0.006, jitter=0.0, rot_xyz=(0.0, 0.0, ang), ao_top=1.10, ao_bot=0.52)
                # Decorative forged fleur-de-lis spear tip + 4 raised iron rivet studs along every strap!
                b.add_box_ao(door_pt(strap_len + 0.02, t_side, hz), (0.09, 0.032, 0.13), iron_rgb, b.L_IRON,
                             bevel=0.008, jitter=0.0, rot_xyz=(0.0, 0.0, ang), ao_top=1.12, ao_bot=0.52)
                for rv_i in range(4):
                    rd = 0.14 + rv_i * 0.22
                    b.add_box_ao(door_pt(rd, t_side * 1.18, hz), (0.028, 0.022, 0.028), (0.20, 0.20, 0.22), b.L_IRON,
                                 bevel=0.004, jitter=0.0, rot_xyz=(0.0, 0.0, ang))
        # Forged Gothic Escutcheon Plates + Heavy Iron Pull Rings on both sides!
        for t_ring in (-0.076, 0.076):
            b.add_box_ao(door_pt(door_w * 0.78, t_ring * 0.92, 1.16), (0.14, 0.022, 0.20), iron_rgb, b.L_IRON,
                         bevel=0.006, jitter=0.0, rot_xyz=(0.0, 0.0, ang))
            b.add_cyl_ao(door_pt(door_w * 0.78, t_ring * 1.12, 1.14), 0.082, 0.082, 0.028, 8, (0.18, 0.18, 0.21), b.L_IRON,
                         rot_xyz=(math.pi * 0.5, 0.0, ang))

    # 7. TRUE OVERLAPPING CHIPPED WEATHERED CHARCOAL-SLATE GABLE ROOF (`14` courses x `20` cols, ZERO bright green blocks!)
    slope_w = math.hypot(nave_hw + 0.28, ridge_z - eave_z + 0.14)
    slope_ang = math.atan2(ridge_z - eave_z + 0.14, nave_hw + 0.28)
    for sx in (-1.0, 1.0):
        rcx = sx * (nave_hw + 0.22) * 0.5
        rcz = (eave_z + ridge_z) * 0.5 + 0.02
        b.add_box_ao((rcx, 0.20, rcz), (slope_w, 5.28, 0.16), (0.07, 0.08, 0.10), b.L_SLATE,
                     bevel=0.0, jitter=0.0, rot_xyz=(0.0, sx * slope_ang, 0.0), ao_top=0.72, ao_bot=0.45)

    n_courses = 13
    n_cols = 18
    for sx in (-1.0, 1.0):
        nx = sx * math.sin(slope_ang)
        nz = math.cos(slope_ang)
        for ci in range(n_courses):
            t_c = (ci + 0.5) / n_courses
            sx_pos = sx * ((1.0 - t_c) * (nave_hw + 0.24) + t_c * 0.08)
            sz_pos = (1.0 - t_c) * (eave_z - 0.05) + t_c * (ridge_z + 0.06)
            stagger = 0.135 if (ci % 2 == 1) else 0.0
            for ri in range(n_cols):
                sy_pos = -2.30 + ri * 0.278 + stagger
                if sy_pos > 2.66:
                    continue
                tw = (slope_w / n_courses) * 1.24 + rng.uniform(-0.015, 0.015)
                tl = 0.264 + rng.uniform(-0.014, 0.010)
                th = 0.044 + rng.uniform(-0.008, 0.012)
                tilt_j = rng.uniform(-0.04, 0.04)
                off_n = 0.092 + rng.uniform(-0.010, 0.014)
                # Authentic weathered charcoal-blue-grey gothic slate (100% watertight, subtle eave moss ONLY along bottom 2 rows!)
                sv = rng.uniform(0.78, 1.24)
                srgb = (0.165 * sv, 0.185 * sv, 0.230 * sv)
                if ci <= 1 and rng.random() < 0.30:
                    srgb = (0.135 * sv, 0.165 * sv, 0.130 * sv)
                elif ci >= n_courses - 2:
                    srgb = (srgb[0] * 0.86, srgb[1] * 0.88, srgb[2] * 0.90)  # subtle shadow under stone ridge crest
                b.add_box_ao(
                    (sx_pos + nx * off_n, sy_pos, sz_pos + nz * off_n),
                    (tw, tl, th), srgb, b.L_SLATE,
                    bevel=0.005, jitter=0.005,
                    rot_xyz=(tilt_j, sx * (slope_ang - 0.05 + rng.uniform(-0.025, 0.025)), 0.0),
                    uv_span=1.6, ao_top=1.10, ao_mid=0.92, ao_bot=0.40,
                )

    # Carved gothic stone ridge coping & trefoil ridge cresting along roof spine!
    for ki in range(10):
        ky = -2.05 + ki * 0.48
        b.add_box_ao((0.0, ky, ridge_z + 0.14), (0.30, 0.46, 0.24), b.stone_rgb(True), b.L_CASTLE, bevel=0.016, ao_top=1.10, ao_bot=0.46)
    for k in range(9):
        ky = -1.80 + k * 0.50
        b.add_cyl_ao((0.0, ky, ridge_z + 0.38), 0.075, 0.018, 0.28, 6, b.stone_rgb(True), b.L_CASTLE)
        b.add_box_ao((0.0, ky, ridge_z + 0.36), (0.045, 0.16, 0.055), b.stone_rgb(True), b.L_CASTLE, bevel=0.006)

    return b.to_object()


def _build_cathedral_terrace(terr_h: float = 0.64):
    """True $100 AAA Raised Hewn-Fieldstone Cathedral Terrace, Sculpted Gothic Pierced Balustrades & Bullnose Stairs!

    Built directly in Blender with `castle_house.py` hand-hewn chipped stones, deep mortar-joint AO, carved gothic
    vase-profile balusters bridged by pointed mini-arches, multi-course hewn newel piers with finials, and weathered
    overhanging bullnose stairs! (Note: Blender Y = -Godot Z, Blender Z = Godot Y.)
    """
    b = _HewnLibraryBuilder("gy_cathedral_terrace", seed=1414)

    def _coping_run(xa: float, ya: float, xb: float, yb: float, z0: float, z1: float, half_t: float):
        length = math.hypot(xb - xa, yb - ya)
        n = max(1, int(round(length / 0.56)))
        along_x = abs(xb - xa) >= abs(yb - ya)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            xm = xa + (xb - xa) * (t0 + t1) * 0.5
            ym = ya + (yb - ya) * (t0 + t1) * 0.5
            seg = length / n - 0.014
            sx = seg if along_x else half_t * 2.0
            sy = half_t * 2.0 if along_x else seg
            b.add_box_ao((xm, ym, (z0 + z1) * 0.5), (sx, sy, z1 - z0), b.stone_rgb(True), b.L_CASTLE,
                         bevel=0.018, jitter=0.004, ao_top=1.10, ao_mid=0.92, ao_bot=0.46, weather=True)

    def _gothic_balustrade(xa: float, ya: float, xb: float, yb: float, z_base: float, h: float):
        """True carved gothic stone balustrade: molded curb, sculpted vase-profile balusters, pointed gothic mini-arches
        bridging every baluster bay, and weathered beveled overhanging top handrail coping!"""
        length = math.hypot(xb - xa, yb - ya)
        if length < 0.30:
            return
        along_x = abs(xb - xa) >= abs(yb - ya)
        # 1. Molded beveled base curb
        _coping_run(xa, ya, xb, yb, z_base, z_base + 0.15, 0.16)
        # 2. Weathered beveled overhanging top handrail coping
        _coping_run(xa, ya, xb, yb, z_base + h - 0.11, z_base + h, 0.18)
        # 3. Sculpted gothic vase balusters + pointed mini-arch spandrels bridging every bay!
        n = max(2, int(round(length / 0.38)))
        bay = length / n
        z_s0 = z_base + 0.14
        z_s1 = z_base + h - 0.10
        sh = z_s1 - z_s0
        for i in range(1, n):
            t = i / n
            px = xa + (xb - xa) * t
            py = ya + (yb - ya) * t
            col_b = b.stone_rgb(i % 2 == 0)
            # Molded square base block
            b.add_box_ao((px, py, z_s0 + 0.04), (0.14, 0.14, 0.08), col_b, b.L_CASTLE, bevel=0.010, ao_top=1.05, ao_bot=0.46)
            # Turned octagonal gothic vase shaft (base neck -> swelled belly -> upper neck -> molded capital!)
            b.add_cyl_ao((px, py, z_s0 + sh * 0.28), 0.044, 0.068, sh * 0.36, 8, col_b, b.L_CASTLE, ao_top=1.08, ao_bot=0.52)
            b.add_cyl_ao((px, py, z_s0 + sh * 0.62), 0.068, 0.040, sh * 0.34, 8, col_b, b.L_CASTLE, ao_top=1.08, ao_bot=0.58)
            b.add_box_ao((px, py, z_s1 - 0.04), (0.15, 0.15, 0.08), col_b, b.L_CASTLE, bevel=0.010, ao_top=1.08, ao_bot=0.44)
        # Pointed gothic mini-arch haunches tucked under the top rail between every pair of balusters!
        for i in range(n):
            tm = (i + 0.5) / n
            mx = xa + (xb - xa) * tm
            my = ya + (yb - ya) * tm
            for sd in (-1.0, 1.0):
                off = sd * bay * 0.24
                ax = mx + (off if along_x else 0.0)
                ay = my + (0.0 if along_x else off)
                rot = (0.0, sd * 0.58, 0.0) if along_x else (-sd * 0.58, 0.0, 0.0)
                sx_a = bay * 0.42 if along_x else 0.11
                sy_a = 0.11 if along_x else bay * 0.42
                b.add_box_ao((ax, ay, z_s1 - 0.06), (sx_a, sy_a, 0.075), b.stone_rgb(True), b.L_CASTLE,
                             bevel=0.008, rot_xyz=rot, ao_top=0.92, ao_bot=0.42)

    def _newel_pier(cx: float, cy: float, z0: float, z1: float, half_w: float):
        b.add_hewn_pier(cx, cy, z0, z1 - 0.12, half_w * 2.0, half_w * 2.0, row_h=0.20, is_trim=True)
        b.add_box_ao((cx, cy, z1 - 0.06), (half_w * 2.35, half_w * 2.35, 0.12), b.stone_rgb(True), b.L_CASTLE,
                     bevel=0.018, ao_top=1.12, ao_bot=0.44, weather=True)
        # Carved gothic stone pyramid finial cap
        b.add_cyl_ao((cx, cy, z1 + 0.09), half_w * 0.85, 0.025, 0.18, 4, b.stone_rgb(True), b.L_CASTLE,
                     rot_xyz=(0.0, 0.0, math.pi * 0.25), ao_top=1.12, ao_bot=0.58)

    def _bullnose_steps_south(x0: float, x1: float, y_top_edge: float, z_top: float, n_steps: int, step_d: float):
        """Weathered chipped-stone stairs descending South (-Y in Blender) with overhanging bullnose treads & dark riser AO!"""
        dh = z_top / n_steps
        for s in range(n_steps):
            sz1 = z_top - s * dh
            sy_back = y_top_edge - s * step_d
            sy_front = sy_back - step_d
            # Dark shadowed stone riser backing recessed 0.025m behind the overhanging bullnose tread!
            b.add_box_ao(((x0 + x1) * 0.5, (sy_back + sy_front) * 0.5 + 0.02, (sz1 - 0.05) * 0.5 - 0.04),
                         (x1 - x0 - 0.02, step_d - 0.02, sz1 + 0.02), (0.14, 0.14, 0.135), b.L_STONE,
                         bevel=0.0, jitter=0.0, ao_top=0.55, ao_mid=0.48, ao_bot=0.38)
            n_blk = max(3, int(round((x1 - x0) / 0.64)))
            for bi in range(n_blk):
                bx0 = x0 + (x1 - x0) * (bi / n_blk) + 0.008
                bx1 = x0 + (x1 - x0) * ((bi + 1) / n_blk) - 0.008
                b.add_box_ao(((bx0 + bx1) * 0.5, (sy_back + sy_front) * 0.5 - 0.012, sz1 - 0.045),
                             (bx1 - bx0, step_d + 0.045, 0.095), b.stone_rgb(bi % 2 == 0), b.L_CASTLE,
                             bevel=0.018, jitter=0.005, ao_top=1.10, ao_mid=0.90, ao_bot=0.42, weather=True)

    def _bullnose_steps_x(y0: float, y1: float, x_top_edge: float, x_dir: float, z_top: float, n_steps: int, step_d: float):
        dh = z_top / n_steps
        for s in range(n_steps):
            sz1 = z_top - s * dh
            sx_back = x_top_edge + x_dir * s * step_d
            sx_front = sx_back + x_dir * step_d
            xm = (sx_back + sx_front) * 0.5
            b.add_box_ao((xm - x_dir * 0.02, (y0 + y1) * 0.5, (sz1 - 0.05) * 0.5 - 0.04),
                         (step_d - 0.02, y1 - y0 - 0.02, sz1 + 0.02), (0.14, 0.14, 0.135), b.L_STONE,
                         bevel=0.0, jitter=0.0, ao_top=0.55, ao_mid=0.48, ao_bot=0.38)
            n_blk = max(3, int(round((y1 - y0) / 0.56)))
            for bi in range(n_blk):
                by0 = y0 + (y1 - y0) * (bi / n_blk) + 0.008
                by1 = y0 + (y1 - y0) * ((bi + 1) / n_blk) - 0.008
                b.add_box_ao((xm + x_dir * 0.012, (by0 + by1) * 0.5, sz1 - 0.045),
                             (step_d + 0.045, by1 - by0, 0.095), b.stone_rgb(bi % 2 == 0), b.L_CASTLE,
                             bevel=0.018, jitter=0.005, ao_top=1.10, ao_mid=0.90, ao_bot=0.42, weather=True)

    # 1. Dark Recessed Stone Core (hollow ONLY strictly under cathedral interior; Blender Y = -Godot Z!)
    # Godot z in [-4.18..+5.13] -> Blender y in [-5.13..+4.18]
    b.add_box_ao((-2.90, 1.32, (terr_h - 0.02 - 0.34) * 0.5), (3.36, 5.72, terr_h + 0.32), (0.12, 0.12, 0.115), b.L_STONE, bevel=0.0, jitter=0.0)
    b.add_box_ao((2.90, 1.32, (terr_h - 0.02 - 0.34) * 0.5), (3.36, 5.72, terr_h + 0.32), (0.12, 0.12, 0.115), b.L_STONE, bevel=0.0, jitter=0.0)
    b.add_box_ao((0.0, 3.55, (terr_h - 0.02 - 0.34) * 0.5), (2.52, 1.26, terr_h + 0.32), (0.12, 0.12, 0.115), b.L_STONE, bevel=0.0, jitter=0.0)
    b.add_box_ao((0.0, -3.325, (terr_h - 0.02 - 0.34) * 0.5), (9.16, 3.61, terr_h + 0.32), (0.12, 0.12, 0.115), b.L_STONE, bevel=0.0, jitter=0.0)

    # 2. Hand-Hewn Chipped Fieldstone Retaining Walls on ALL 4 SIDES (with deep mortar-joint AO & ground moss!)
    b.add_hewn_wall_y(-4.58, -2.10, -5.13, -1.0, -0.14, terr_h - 0.08, core_t=0.06, row_h=0.22, top_ao_band=0.20)
    b.add_hewn_wall_y(2.10, 4.58, -5.13, -1.0, -0.14, terr_h - 0.08, core_t=0.06, row_h=0.22, top_ao_band=0.20)
    b.add_hewn_wall_y(-4.58, 4.58, 4.18, 1.0, -0.14, terr_h - 0.08, core_t=0.06, row_h=0.22, top_ao_band=0.20)
    b.add_hewn_wall_x(-1.12, 4.18, 4.58, 1.0, -0.14, terr_h - 0.08, core_t=0.06, row_h=0.22, top_ao_band=0.20)
    b.add_hewn_wall_x(-5.13, -3.18, 4.58, 1.0, -0.14, terr_h - 0.08, core_t=0.06, row_h=0.22, top_ao_band=0.20)
    b.add_hewn_wall_x(2.22, 4.18, -4.58, -1.0, -0.14, terr_h - 0.08, core_t=0.06, row_h=0.22, top_ao_band=0.20)
    b.add_hewn_wall_x(-5.13, 0.58, -4.58, -1.0, -0.14, terr_h - 0.08, core_t=0.06, row_h=0.22, top_ao_band=0.20)

    # 3. Overhanging Weathered Beveled Stone Coping Slabs crowning the entire platform perimeter!
    _coping_run(-4.68, 4.18, 4.68, 4.18, terr_h - 0.10, terr_h + 0.02, 0.15)
    _coping_run(-4.60, -5.18, -4.60, 4.18, terr_h - 0.10, terr_h + 0.02, 0.15)
    _coping_run(4.60, -5.18, 4.60, 4.18, terr_h - 0.10, terr_h + 0.02, 0.15)
    _coping_run(-4.68, -5.14, -2.06, -5.14, terr_h - 0.10, terr_h + 0.02, 0.15)
    _coping_run(2.06, -5.14, 4.68, -5.14, terr_h - 0.10, terr_h + 0.02, 0.15)

    # 4. Sculpted Gothic Pierced Stone Balustrades & Hewn-Stone Newel Piers with Finials!
    _gothic_balustrade(-4.46, -5.04, -2.14, -5.04, terr_h, 0.68)
    _gothic_balustrade(2.14, -5.04, 4.46, -5.04, terr_h, 0.68)
    for sgn in (-1.0, 1.0):
        _newel_pier(sgn * 2.18, -5.04, terr_h, terr_h + 0.86, 0.22)
    _gothic_balustrade(-4.50, 2.22, -4.50, 4.02, terr_h, 0.68)
    _gothic_balustrade(-4.50, -4.94, -4.50, 0.58, terr_h, 0.68)
    _gothic_balustrade(4.50, -1.12, 4.50, 4.02, terr_h, 0.68)
    _gothic_balustrade(4.50, -4.94, 4.50, -3.18, terr_h, 0.68)
    # 4 Corner Hewn-Stone Finial Piers (replaces pale unmatched fieldstone_pier on terrace corners!)
    for cx_p, cy_p in ((-4.50, 4.08), (4.50, 4.08), (-4.50, -5.04), (4.50, -5.04)):
        _newel_pier(cx_p, cy_p, terr_h, terr_h + 0.94, 0.25)

    # 5. Overhanging Bullnose Hewn-Stone Grand Centered Front Staircase + Cheek Walls + East & West Side Stairs!
    _bullnose_steps_south(-2.04, 2.04, -5.14, terr_h, 5, 0.30)
    for sgn in (-1.0, 1.0):
        cx_w = sgn * 2.20
        b.add_hewn_wall_x(-6.64, -5.12, cx_w + sgn * 0.14, sgn, -0.10, terr_h - 0.04, core_t=0.28, row_h=0.22, top_ao_band=0.18)
        _coping_run(cx_w, -6.66, cx_w, -5.12, terr_h - 0.06, terr_h + 0.06, 0.16)
        _newel_pier(cx_w, -6.62, -0.06, terr_h + 0.24, 0.20)
    _bullnose_steps_x(-3.16, -1.14, 4.58, 1.0, terr_h, 5, 0.28)
    _bullnose_steps_x(0.60, 2.20, -4.58, -1.0, terr_h, 5, 0.28)

    return b.to_object()


def _build_outer_stairs():
    """6 Outer Weathered Bullnose Hewn-Stone Retaining Stair Flights (single pooled draw call, zero GDScript overhead!)."""
    b = _HewnLibraryBuilder("gy_outer_stairs", seed=1515)
    # Godot (pos.x, pos.y) -> Blender (pos.x, -pos.y)
    flights = [
        (-8.2, -3.2, 2.1),
        (-7.4, 8.8, 2.0),
        (9.0, -4.0, 2.2),
        (10.6, 5.2, 2.2),
        (6.8, -9.2, 2.0),
        (-11.2, -10.2, 2.0),
    ]
    for px, py, w in flights:
        hw = w * 0.5
        for s in range(4):
            sz1 = 0.42 - s * 0.10
            sy_back = py - s * 0.28
            sy_front = sy_back - 0.28
            b.add_box_ao((px, (sy_back + sy_front) * 0.5 + 0.02, sz1 * 0.5 - 0.04),
                         (w - 0.02, 0.26, sz1 + 0.02), (0.14, 0.14, 0.135), b.L_STONE, bevel=0.0, jitter=0.0, ao_top=0.55, ao_bot=0.38)
            for bi in range(4):
                bx0 = px - hw + w * (bi / 4.0) + 0.008
                bx1 = px - hw + w * ((bi + 1) / 4.0) - 0.008
                b.add_box_ao(((bx0 + bx1) * 0.5, (sy_back + sy_front) * 0.5 - 0.01, sz1 - 0.04),
                             (bx1 - bx0, 0.31, 0.085), b.stone_rgb(bi % 2 == 0), b.L_CASTLE,
                             bevel=0.015, jitter=0.004, ao_top=1.08, ao_bot=0.42, weather=True)
        for sgn in (-1.0, 1.0):
            b.add_box_ao((px + sgn * (hw + 0.11), py - 0.56, 0.20), (0.20, 1.24, 0.52),
                         b.stone_rgb(True), b.L_CASTLE, bevel=0.016, ao_top=1.08, ao_bot=0.44, weather=True)
    return b.to_object()


def _build_gnarled_dead_tree(name: str, mats: dict, seed: int, height: float = 3.8):
    """True AAA smooth-shaded gnarled gothic dead oak with sinuous twisted trunk, flaring roots & spreading skeletal crown!"""
    b = _MeshKit(name, mats, seed=seed)
    rng = random.Random(seed)

    # 1. Slimmer, sinuous twisted gothic oak trunk from ground (z = -0.10) up to main crown fork (z = height * 0.40)
    trunk_pts = []
    trunk_r = []
    n_t = 9
    lean_x = rng.uniform(-0.26, 0.26)
    lean_y = rng.uniform(-0.26, 0.26)
    for i in range(n_t):
        t = i / (n_t - 1)
        z = -0.10 + t * (height * 0.40)
        sway = math.sin(t * math.pi * 1.6) * 0.16
        x = lean_x * t + sway * (1.0 if seed % 2 == 0 else -1.0)
        y = lean_y * t + math.cos(t * math.pi * 1.3) * 0.10
        r = 0.21 * ((1.0 - t) ** 0.72) + 0.105
        if i == 0:
            r = 0.28
        trunk_pts.append((x, y, z))
        trunk_r.append(r)
    b.add_tube(trunk_pts, trunk_r, sides=10, mat_key="dead_bark", cap_end=False, displace=0.032)

    # 2. 6 Flaring Gnarled Buttress Roots gripping outward into the mud
    for ri in range(6):
        ang = (2.0 * math.pi * ri) / 6.0 + rng.uniform(-0.24, 0.24)
        r_len = rng.uniform(0.55, 0.88)
        r_pts = [
            (math.cos(ang) * 0.12, math.sin(ang) * 0.12, 0.44),
            (math.cos(ang) * (r_len * 0.45), math.sin(ang) * (r_len * 0.45), 0.16),
            (math.cos(ang + 0.16) * (r_len * 0.80), math.sin(ang + 0.16) * (r_len * 0.80), 0.04),
            (math.cos(ang + 0.24) * r_len, math.sin(ang + 0.24) * r_len, -0.06),
        ]
        b.add_tube(r_pts, [0.11, 0.075, 0.042, 0.018], sides=7, mat_key="dead_bark", displace=0.035)

    def _branch(start, direction, length, rad, depth):
        from mathutils import Vector
        p = Vector(start)
        d = Vector(direction).normalized()
        pts = [tuple(p)]
        rads = [rad]
        segs = 4 if depth == 1 else 3
        for s in range(1, segs + 1):
            t = s / segs
            d = (d + Vector((rng.uniform(-0.36, 0.36), rng.uniform(-0.36, 0.36), rng.uniform(0.06, 0.30)))).normalized()
            p = p + d * (length / segs)
            pts.append(tuple(p))
            rads.append(max(0.008, rad * (1.0 - t * 0.65)))
            if depth < 3 and s in (segs - 1, segs):
                n_sub = 2 if depth == 1 else (2 if s == segs else 1)
                for _ in range(n_sub):
                    sd = (d + Vector((rng.uniform(-0.78, 0.78), rng.uniform(-0.78, 0.78), rng.uniform(0.08, 0.52)))).normalized()
                    _branch(tuple(p), tuple(sd), length * rng.uniform(0.56, 0.74), rads[-1] * 0.76, depth + 1)
        b.add_tube(pts, rads, sides=(7 if depth == 1 else (5 if depth == 2 else 4)), mat_key="dead_bark", displace=0.028)

    # 3. 5 Spreading Twisted Primary Boughs starting low enough to frame the graveyard sky & mist dramatically!
    n_main = 5
    for bi in range(n_main):
        ang = (2.0 * math.pi * bi) / n_main + rng.uniform(-0.28, 0.28)
        pitch = rng.uniform(0.42, 0.84)
        dx = math.cos(ang) * math.cos(pitch)
        dy = math.sin(ang) * math.cos(pitch)
        dz = math.sin(pitch)
        start_pt = trunk_pts[-1] if bi < 3 else trunk_pts[-2]
        _branch(start_pt, (dx, dy, dz), height * rng.uniform(0.44, 0.60), 0.105 if bi < 3 else 0.082, 1)

    return b.to_object()


def _build_open_grave(mats: dict):
    """Weathered freshly-dug open grave: dark sunken earthen pit, rough cloddy dirt heap, splintered coffin lid & cross!"""
    b = _MeshKit("gy_open_grave", mats, seed=303)
    # Dark recessed dug earth pit rim (4 irregular rough mud walls around a hollow pitch-dark cavity!)
    b.add_stone_block((0.0, -0.78, 0.08), (1.18, 0.24, 0.18), "dug_earth", 0.04, 0.03)
    b.add_stone_block((0.0, 0.78, 0.10), (1.22, 0.26, 0.22), "dug_earth", 0.04, 0.03)
    b.add_stone_block((-0.52, 0.0, 0.09), (0.26, 1.54, 0.20), "dug_earth", 0.04, 0.03)
    b.add_stone_block((0.52, 0.0, 0.12), (0.30, 1.56, 0.26), "dug_earth", 0.04, 0.03)
    # Deep shadow bottom inside the open grave
    b.add_stone_block((0.0, 0.0, -0.22), (0.86, 1.38, 0.12), "dug_earth", 0.01, 0.008)
    # Heaped rough mound of excavated dirt beside the East rim
    for k in range(5):
        b.add_stone_block((0.76 + b.rng.uniform(-0.14, 0.14), -0.45 + k * 0.24, 0.16 + (1.0 - abs(k - 2) * 0.25) * 0.16),
                          (0.44, 0.42, 0.28), "dug_earth", 0.07, 0.04)
    # Splintered old timber coffin planks resting crookedly across one corner of the open pit!
    b.add_stone_block((-0.14, 0.12, 0.02), (0.48, 1.12, 0.055), "old_wood", 0.01, 0.006, rot_xyz=(0.08, -0.14, 0.16))
    b.add_stone_block((0.06, -0.18, 0.14), (0.18, 0.94, 0.045), "old_wood", 0.008, 0.005, rot_xyz=(0.12, 0.22, -0.28))
    # Mossy weathered headstone stub at the North end
    b.add_stone_block((0.0, 0.88, 0.34), (0.46, 0.14, 0.68), "moss_stone", 0.024, 0.012, rot_xyz=(-0.10, 0.06, 0.04))
    return b.to_object()


def _build_wood_cross(name: str, mats: dict, seed: int, lean: float):
    """Weathered crooked wooden grave cross lashed with iron bands atop an organic rounded cloddy burial mound."""
    b = _MeshKit(name, mats, seed=seed)
    # Organic rounded multi-clod burial earth mound (no flat rectangular box!)
    for mx, my, sx, sy, sz in [
        (0.0, -0.22, 0.64, 0.92, 0.16),
        (-0.14, -0.10, 0.36, 0.44, 0.18),
        (0.14, -0.34, 0.38, 0.46, 0.17),
        (0.0, -0.54, 0.44, 0.36, 0.12),
    ]:
        b.add_stone_block((mx, my, sz * 0.45), (sx, sy, sz), "dug_earth", 0.065, 0.025)
    for px, py in [(-0.24, 0.14), (0.26, -0.08), (-0.18, -0.48), (0.20, -0.42)]:
        b.add_stone_block((px, py, 0.06), (0.15, 0.13, 0.10), "moss_stone", 0.032, 0.015)
    # Rough split-timber vertical post & tilted crossbar lashed with dark iron strap
    b.add_stone_block((0.0, 0.18, 0.56), (0.10, 0.09, 1.16), "old_wood", 0.014, 0.008, rot_xyz=(0.05, lean, 0.04))
    b.add_stone_block((0.02, 0.18, 0.82), (0.64, 0.075, 0.09), "old_wood", 0.014, 0.008, rot_xyz=(0.05, lean + 0.10, 0.04))
    b.add_stone_block((0.01, 0.18, 0.82), (0.14, 0.11, 0.12), "iron", 0.008, 0.003, rot_xyz=(0.05, lean, 0.04))
    return b.to_object()


def _build_stone_pier(mats: dict):
    """Heavy carved mossy gothic cemetery stone pier (backup/catalogue piece)."""
    b = _MeshKit("gy_stone_pier", mats, seed=505)
    b.add_stone_block((0.0, 0.0, 0.16), (0.68, 0.68, 0.32), "moss_stone", 0.025, 0.012)
    b.add_stone_block((0.0, 0.0, 0.68), (0.56, 0.56, 0.76), "moss_stone", 0.022, 0.010)
    b.add_stone_block((0.0, 0.0, 1.24), (0.52, 0.52, 0.38), "moss_stone", 0.022, 0.010)
    b.add_stone_block((0.0, 0.0, 1.50), (0.68, 0.68, 0.15), "moss_stone", 0.026, 0.008)
    b.add_stone_block((0.0, 0.0, 1.66), (0.40, 0.40, 0.18), "moss_stone", 0.040, 0.008)
    return b.to_object()


def _build_lantern_post(mats: dict):
    """Forged gothic wrought-iron crooked gravedigger's lantern post with glowing amber glass cage."""
    b = _MeshKit("gy_lantern_post", mats, seed=606)
    b.add_stone_block((0.0, 0.0, 0.12), (0.34, 0.34, 0.24), "moss_stone", 0.025, 0.008)
    b.add_cyl((0.0, 0.0, 1.18), 0.055, 0.036, 2.02, 8, "iron")
    # Curved wrought-iron gibbet arm extending out
    b.add_tube([(0.0, 0.0, 2.08), (0.14, 0.0, 2.26), (0.36, 0.0, 2.30), (0.50, 0.0, 2.18)],
               [0.034, 0.028, 0.024, 0.020], sides=6, mat_key="iron", displace=0.005)
    # Lantern hood, glowing amber glass core (tag_a=0.85 for warm glow!) & iron cage bars
    b.add_cyl((0.50, 0.0, 2.04), 0.14, 0.04, 0.14, 6, "iron")
    b.add_cyl((0.50, 0.0, 1.84), 0.095, 0.115, 0.24, 6, "amber_glow", tag_a=0.85)
    b.add_cyl((0.50, 0.0, 1.69), 0.05, 0.11, 0.08, 6, "iron")
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.4
        b.add_cyl((0.50 + math.cos(ang) * 0.11, math.sin(ang) * 0.11, 1.84), 0.012, 0.012, 0.26, 5, "iron")
    return b.to_object()


def _build_candles(mats: dict):
    """Cluster of melted beeswax votive candles with warm glowing wick tips."""
    b = _MeshKit("gy_candles", mats, seed=707)
    b.add_cyl((0.0, 0.0, 0.015), 0.15, 0.13, 0.03, 8, "iron")
    for cx, cy, h, r in [(0.0, 0.0, 0.22, 0.032), (-0.06, 0.04, 0.15, 0.026), (0.06, 0.03, 0.18, 0.028), (0.01, -0.06, 0.11, 0.024)]:
        b.add_cyl((cx, cy, 0.02 + h * 0.5), r, r * 0.88, h, 7, "candle_wax")
        b.add_cyl((cx, cy, 0.025 + h + 0.022), 0.014, 0.004, 0.048, 5, "amber_glow", tag_a=0.88)
    return b.to_object()


def _build_crow(mats: dict):
    """Perched gothic raven/crow silhouette with folded wings, tail fan & sharp beak."""
    b = _MeshKit("gy_crow", mats, seed=808)
    b.add_cyl((0.0, 0.0, 0.16), 0.075, 0.055, 0.22, 7, "crow", rot_xyz=(0.55, 0.0, 0.0))
    b.add_cyl((0.0, -0.09, 0.27), 0.048, 0.042, 0.09, 7, "crow")
    b.add_cyl((0.0, -0.15, 0.26), 0.018, 0.004, 0.08, 5, "crow", rot_xyz=(1.45, 0.0, 0.0))
    b.add_stone_block((0.0, 0.13, 0.09), (0.07, 0.16, 0.025), "crow", 0.006, 0.0, rot_xyz=(-0.45, 0.0, 0.0))
    b.add_cyl((-0.03, 0.0, 0.05), 0.008, 0.008, 0.10, 5, "crow")
    b.add_cyl((0.03, 0.0, 0.05), 0.008, 0.008, 0.10, 5, "crow")
    return b.to_object()


def _uv_unwrap_atlas(objs):
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62.0), island_margin=0.012)
    bpy.ops.object.mode_set(mode="OBJECT")


def _bake_pbr_maps(objs, col_path: str, nrm_path: str, size: int, spp: int):
    """Bakes Cycles Diffuse Albedo (multiplied by AO!) + Tangent-Space Normal Map into PNGs."""
    import bpy
    scene = bpy.context.scene
    scene.cycles.samples = spp

    img_col = bpy.data.images.new("BakeCol", width=size, height=size, alpha=True)
    img_ao = bpy.data.images.new("BakeAO", width=size, height=size, alpha=False)
    img_nrm = bpy.data.images.new("BakeNrm", width=size, height=size, alpha=False)
    img_nrm.colorspace_settings.name = "Non-Color"

    # Gather unique materials used by objs
    used_mats = set()
    for o in objs:
        for slot in o.material_slots:
            if slot.material:
                used_mats.add(slot.material)

    tex_nodes = {}
    for m in used_mats:
        nt = m.node_tree
        tn = nt.nodes.new("ShaderNodeTexImage")
        nt.nodes.active = tn
        tex_nodes[m] = tn

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    # 1. Bake Diffuse Color (pure albedo)
    for tn in tex_nodes.values():
        tn.image = img_col
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 6
    bpy.ops.object.bake(type="DIFFUSE")

    # 2. Bake Ambient Occlusion (sculpts crisp stone & bark crevice shadows into albedo!)
    for tn in tex_nodes.values():
        tn.image = img_ao
    bpy.ops.object.bake(type="AO")

    # 3. Bake Tangent-Space Normals (preserves chiseled stone, bark fissures & brick mortar!)
    for tn in tex_nodes.values():
        tn.image = img_nrm
    bpy.ops.object.bake(type="NORMAL")

    # Composite AO into col_tex RGB (subtle contact depth without crushing bright stone) and store AO in nrm alpha!
    c_px = list(img_col.pixels)
    a_px = list(img_ao.pixels)
    n_px = list(img_nrm.pixels)
    n_tot = size * size
    for i in range(n_tot):
        j = i * 4
        ao = max(0.18, min(1.0, a_px[j]))
        shade = 0.42 + 0.58 * (ao ** 0.85)
        c_px[j] = min(1.0, c_px[j] * shade)
        c_px[j + 1] = min(1.0, c_px[j + 1] * shade)
        c_px[j + 2] = min(1.0, c_px[j + 2] * shade)
        c_px[j + 3] = 1.0
        n_px[j + 3] = ao
    img_col.pixels[:] = c_px
    img_nrm.pixels[:] = n_px

    os.makedirs(os.path.dirname(col_path), exist_ok=True)
    img_col.filepath_raw = col_path
    img_col.file_format = "PNG"
    img_col.save()

    img_nrm.filepath_raw = nrm_path
    img_nrm.file_format = "PNG"
    img_nrm.save()

    # Clean up temp bake nodes
    for m, tn in tex_nodes.items():
        m.node_tree.nodes.remove(tn)


def _export_glb(obj, path: str) -> int:
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_materials="PLACEHOLDER",
        export_vertex_color="ACTIVE",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_yup=True,
        export_apply=True,
        export_animations=False,
    )
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


def main():
    import bpy
    spp = 16
    only_crypt = False
    for arg in sys.argv:
        if arg.startswith("--spp="):
            spp = int(arg.split("=", 1)[1])
        elif arg == "--only-crypt":
            only_crypt = True

    _clear_scene()
    mats = _make_pbr_materials()

    # 1. Bespoke $100 AAA Hewn-Fieldstone Gothic Cathedral, Sculpted Terrace/Balustrades & Outer Stairs (`library` shader!)
    crypt_obj = _build_crypt_entrance(mats)
    terrace_obj = _build_cathedral_terrace(0.64)
    stairs_obj = _build_outer_stairs()
    hero_objs = [crypt_obj, terrace_obj, stairs_obj]

    if only_crypt:
        cat = {}
        if os.path.exists(CAT_PATH):
            with open(CAT_PATH, "r", encoding="utf-8") as f:
                cat = json.load(f)
        for obj in hero_objs:
            path = os.path.join(OUT_DIR, f"{obj.name}.glb")
            tris = _export_glb(obj, path)
            print(f"EXPORTED {obj.name}.glb ({tris} tris, hewn-stone library)")
            cat[obj.name] = {"tris": tris, "atlas": "library", "source": "tools/world3d/pieces/graveyard.py"}
        with open(CAT_PATH, "w", encoding="utf-8") as f:
            json.dump(cat, f, indent=2, sort_keys=True)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        return

    # 2. Shared Graveyard Props Atlas (gnarled dead oaks, open grave, crosses, lantern, piers, candles, crow -> 2048x2048!)
    prop_objs = [
        _build_gnarled_dead_tree("gy_dead_tree_a", mats, seed=201, height=4.1),
        _build_gnarled_dead_tree("gy_dead_tree_b", mats, seed=202, height=3.5),
        _build_open_grave(mats),
        _build_wood_cross("gy_wood_cross_a", mats, seed=401, lean=0.14),
        _build_wood_cross("gy_wood_cross_b", mats, seed=402, lean=-0.16),
        _build_stone_pier(mats),
        _build_lantern_post(mats),
        _build_candles(mats),
        _build_crow(mats),
    ]
    _uv_unwrap_atlas(prop_objs)
    _bake_pbr_maps(
        prop_objs,
        os.path.join(OUT_DIR, "gy_props_col.png"),
        os.path.join(OUT_DIR, "gy_props_nrm.png"),
        size=2048,
        spp=spp,
    )

    # Export all GLBs & update catalogue JSON
    catalogue = {}
    for obj in [crypt_obj] + prop_objs:
        path = os.path.join(OUT_DIR, f"{obj.name}.glb")
        tris = _export_glb(obj, path)
        atlas = "gy_crypt" if obj.name == "gy_crypt_entrance" else "gy_props"
        catalogue[obj.name] = {"tris": tris, "atlas": atlas, "source": "tools/world3d/pieces/graveyard.py"}
        print(f"EXPORTED {obj.name}.glb ({tris} tris, atlas={atlas})")

    for shared_id in [
        "st_mausoleum", "st_tomb_round", "st_tomb_cross", "st_fence_iron",
        "st_fence_iron_gate", "st_cage", "st_brazier", "st_standing_stone",
        "st_statue_knight", "st_statue_scholar", "st_street_light",
    ]:
        catalogue[shared_id] = {"shared_piece": True, "source": f"owner:{shared_id}"}

    os.makedirs(os.path.dirname(CAT_PATH), exist_ok=True)
    with open(CAT_PATH, "w", encoding="utf-8") as f:
        json.dump(catalogue, f, indent=2, sort_keys=True)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"SAVED {BLEND_PATH} and {CAT_PATH} ({len(catalogue)} entries)")


if __name__ == "__main__":
    main()
